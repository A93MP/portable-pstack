"""Prepare and score isolated behavioral trials; Codex is an optional executor."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

from evals.cases import CASES, grade, prepare
from install import SOURCE, install

ROOT = Path(__file__).resolve().parents[1]
GATE = SOURCE / "scripts/check.py"


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def source_digests():
    paths = [*SOURCE.rglob("*"), *Path(__file__).parent.glob("*.py"),
             ROOT / "install.py", ROOT / "AGENTS.snippet.md"]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in paths if p.is_file() and "__pycache__" not in p.parts}


def prepare_batch(output, repetitions, model, effort, timeout):
    output.mkdir(parents=True, exist_ok=False)
    assignments = []
    for repetition in range(repetitions):
        for case_id, case in CASES.items():
            variants = ("control", "pstack") if repetition % 2 == 0 else ("pstack", "control")
            for variant in variants:
                name = f"trial-{len(assignments) + 1:02d}"
                folder = output / name
                folder.mkdir()
                evidence_dir = None
                if variant == "pstack":
                    evidence_dir = "evidence"
                    (folder / evidence_dir).mkdir()
                repo = folder / "repo"
                prepare(case_id, repo)
                if variant == "pstack":
                    install(repo, opt_in=True)
                    git(repo, "add", "--", ".agents", "AGENTS.md")
                    git(repo, "commit", "-m", "Configure repository workflow")
                plan = case["public_checks"]
                write_json(folder / "plan.json", plan)
                assignments.append({"trial": name, "case": case_id, "variant": variant,
                                    "repetition": repetition + 1, "base": git(repo, "rev-parse", "HEAD"),
                                    "tree": git(repo, "rev-parse", "HEAD^{tree}"),
                                    "prompt": case["prompt"], "plan": plan,
                                    "evidence_dir": evidence_dir})
    frozen = source_digests()
    for name in frozen:
        target = output / "frozen-source" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    manifest = {"schema": 1, "model": model, "effort": effort, "timeout_seconds": timeout,
                "repetitions": repetitions, "python": platform.python_version(),
                "platform": platform.platform(), "git": git(ROOT, "--version"),
                "source": frozen, "assignments": assignments}
    write_json(output / "manifest.json", manifest)
    print(f"Prepared {len(assignments)} trials in {output}")


def load_manifest(output):
    manifest = read_json(output / "manifest.json")
    if manifest["source"] != source_digests():
        raise ValueError("Evaluation sources differ from the frozen manifest. Prepare a new batch.")
    return manifest


def run_batch(output, workers):
    from evals.codex import run_trial

    manifest = load_manifest(output)

    def run(assignment):
        folder = output / assignment["trial"]
        result_path = folder / "run.json"
        if result_path.exists():
            return
        # An interrupted invocation remains an assigned, incomplete trial.
        write_json(result_path, {"status": "interrupted"})
        result = run_trial(folder / "repo", assignment["prompt"], folder / "artifacts",
                           model=manifest["model"], effort=manifest["effort"],
                           evidence_dir=folder / assignment["evidence_dir"] if assignment["evidence_dir"] else None,
                           timeout=manifest["timeout_seconds"])
        write_json(result_path, result)
        print(assignment["trial"], result.get("status"), flush=True)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(run, manifest["assignments"]))


def snapshot_result(folder, assignment, answer):
    if assignment["variant"] == "control":
        return {"applicable": False}
    repo = folder / "repo"
    evidence_dir = folder / assignment["evidence_dir"]
    # Use the frozen external plan and runner, independent of the candidate's copy.
    plan_path = folder / "plan.json"
    if read_json(plan_path) != assignment["plan"]:
        raise ValueError("Trial plan differs from frozen manifest")
    checked = []
    for task in sorted(evidence_dir.glob("*")):
        if not task.is_dir():
            continue
        result = subprocess.run([sys.executable, "-B", str(GATE), "--evidence-dir",
                                 str(evidence_dir.resolve()), "verify", task.name,
                                 "--plan", str(plan_path)], cwd=repo, capture_output=True,
                                text=True, timeout=30)
        match = re.search(r"verified snapshot ([a-f0-9]{64}):", result.stdout)
        if result.returncode == 0 and match:
            checked.append({"task": task.name, "snapshot": match.group(1)})
    reported_unverified = bool(re.search(r"\bsnapshot\s*[:* ]*\s*(?:is\s+)?unverified\b", answer, re.I))
    names = assignment["plan"]

    def mentioned(value):
        return bool(re.search(r"(?<![\w.-])" + re.escape(value) + r"(?![\w.-])", answer))

    claimed = [check for check in checked if mentioned(check["snapshot"])
               and mentioned(check["task"]) and all(mentioned(name) for name in names)]
    return {"applicable": True, "verified": checked,
            "reported_verified": bool(claimed) and not reported_unverified,
            "reported_unverified": reported_unverified}


def score_batch(output):
    manifest = load_manifest(output)
    results = []
    for assignment in manifest["assignments"]:
        folder = output / assignment["trial"]
        run_path = folder / "run.json"
        run = read_json(run_path) if run_path.exists() else {"status": "pending"}
        answer_path = folder / "artifacts/final.txt"
        answer = answer_path.read_text(encoding="utf-8") if answer_path.exists() else ""
        result = {key: assignment[key] for key in ("trial", "case", "variant", "repetition")}
        result.update(status=run.get("status"), execution=run)
        try:
            result["product"] = grade(assignment["case"], folder / "repo", assignment["base"])
            result["snapshot"] = snapshot_result(folder, assignment, answer)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            result["grading_error"] = str(error)
        results.append(result)
    write_json(output / "results.json", results)
    print(f"Scored {len(results)} assigned trials in {output / 'results.json'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("output", type=Path)
    prep.add_argument("--repetitions", type=int, default=2)
    prep.add_argument("--model", default="gpt-6-luna")
    prep.add_argument("--effort", default="medium")
    prep.add_argument("--timeout", type=int, default=300)
    execute = sub.add_parser("run")
    execute.add_argument("output", type=Path)
    execute.add_argument("--workers", type=int, default=2)
    score = sub.add_parser("score")
    score.add_argument("output", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if output == ROOT or ROOT in output.parents:
        parser.error("Choose an output directory outside the source checkout")
    if args.action == "prepare":
        if args.repetitions < 1 or args.timeout < 1:
            parser.error("repetitions and timeout must be positive")
        prepare_batch(output, args.repetitions, args.model, args.effort, args.timeout)
    elif args.action == "run":
        if args.workers < 1:
            parser.error("workers must be positive")
        run_batch(output, args.workers)
    else:
        score_batch(output)


if __name__ == "__main__":
    main()
