#!/usr/bin/env python3
"""Run named checks and retain local, snapshot-bound evidence."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import stat
import sys
import tempfile
import time


NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, check=True).stdout


def snapshot(root):
    # Hash the logical index, not its volatile timestamps and filesystem cache.
    head = git(root, "rev-parse", "--verify", "HEAD").strip()
    index = git(root, "ls-files", "--stage", "-z")
    files = git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    state = hashlib.sha256(head + b"\0" + index)
    for rel in sorted(set(files.split(b"\0")) - {b""}):
        path = root / os.fsdecode(rel)
        state.update(rel + b"\0")
        try:
            mode = path.lstat().st_mode
        except FileNotFoundError:
            state.update(b"deleted\0")
            continue
        state.update(str(mode).encode() + b"\0")
        if stat.S_ISLNK(mode):
            state.update(hashlib.sha256(os.fsencode(os.readlink(path))).digest())
        elif stat.S_ISREG(mode):
            content = hashlib.sha256()
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    content.update(chunk)
            state.update(content.digest())
        else:
            raise OSError("unsupported directory, submodule or special file")
    return state.hexdigest()


def evidence_dir(root, task, base=None):
    if base is None:
        git_dir = Path(git(root, "rev-parse", "--git-dir").decode().strip())
        if not git_dir.is_absolute():
            git_dir = root / git_dir
        base = (git_dir / "pstack").resolve()
    else:
        if not base.is_absolute():
            raise ValueError("external evidence directory must be an absolute path")
        base = base.resolve()
        folder = base / task
        if base == root or root in base.parents or folder == root or root in folder.parents:
            raise ValueError("external evidence must be outside the repository")
    folder = base / task
    if folder.resolve() != folder:
        raise ValueError("evidence task directory must not be a symlink")
    return folder


def checkout_id(root):
    return hashlib.sha256(os.fsencode(root)).hexdigest()


def atomic_json(path, value):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".record-", delete=False) as stream:
            temp = Path(stream.name)
            stream.write(json.dumps(value, sort_keys=True) + "\n")
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def command_id(command):
    return hashlib.sha256(json.dumps(command).encode()).hexdigest()


def record(root, task, name, timeout, command, base=None):
    folder = evidence_dir(root, task, base)
    target = folder / (name + ".json")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.unlink(missing_ok=True)
    before = snapshot(root)
    started = time.monotonic()
    result = {"name": name, "snapshot": before, "command_id": command_id(command), "started": int(time.time())}
    if base is not None:
        result["checkout_id"] = checkout_id(root)
    try:
        proc = subprocess.run(command, cwd=root, stdin=subprocess.DEVNULL,
                              timeout=timeout, shell=False, check=False)
        result["status"] = "passed" if proc.returncode == 0 else "failed"
        if proc.returncode:
            result["exit_code"] = proc.returncode
    except subprocess.TimeoutExpired:
        result["status"] = "timeout"
    except OSError:
        result["status"] = "unavailable"
    after = snapshot(root)
    result["duration_ms"] = int((time.monotonic() - started) * 1000)
    if before != after:
        result["status"] = "mutated"
        result["after_snapshot"] = after
    if evidence_dir(root, task, base) != folder:
        raise ValueError("evidence directory changed during check")
    atomic_json(target, result)
    print(f"{name}: {result['status']}")
    return 0 if result["status"] == "passed" else 1


def verify(root, task, names, plan=None, base=None):
    current = snapshot(root)
    folder = evidence_dir(root, task, base)
    failures = []
    for name in names:
        try:
            target = folder / (name + ".json")
            if target.is_symlink() or not target.is_file():
                raise ValueError
            result = json.loads(target.read_text(encoding="utf-8"))
            if (not isinstance(result, dict) or result.get("name") != name
                    or result.get("snapshot") != current or result.get("status") != "passed"
                    or (base is not None and result.get("checkout_id") != checkout_id(root))
                    or (plan and result.get("command_id") != command_id(plan[name]))):
                raise ValueError
        except (OSError, ValueError):
            failures.append(name)
    if failures:
        print("verification failed: " + ", ".join(failures), file=sys.stderr)
        return 1
    print("verified snapshot " + current + ": " + ", ".join(names))
    if base is not None:
        print("evidence directory: " + str(folder.parent))
    return 0


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate plan key: {key}")
        result[key] = value
    return result


def read_plan(path):
    if not path.is_file():
        raise ValueError("verification plan must be a regular file")
    plan = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    return validate_plan(plan)


def validate_plan(plan):
    if (not isinstance(plan, dict) or not plan
            or any(not isinstance(name, str) or not NAME_RE.fullmatch(name) or not isinstance(cmd, list)
                   or not cmd or not all(isinstance(arg, str) and "\0" not in arg for arg in cmd)
                   or not cmd[0] for name, cmd in plan.items())):
        raise ValueError("plan must map check names to nonempty command arrays")
    for command in plan.values():
        for arg in command:
            arg.encode("utf-8")
    return plan


def require_clean_commit(root, commit):
    if git(root, "rev-parse", "--is-inside-work-tree").strip() != b"true":
        raise ValueError("run requires a Git worktree")
    if git(root, "rev-parse", "--verify", "HEAD").decode().strip() != commit:
        raise ValueError("HEAD must match the full expected commit ID")
    entries = git(root, "ls-files", "-v", "-z").split(b"\0")
    if any(entry[:1] == b"S" or entry[:1].islower() for entry in entries):
        raise ValueError("run requires a full checkout without hidden index flags")
    if git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all"):
        raise ValueError("run requires a clean checkout")


def run_plan(root, task, commit, plan, timeout, base):
    require_clean_commit(root, commit)
    initial = snapshot(root)
    folder = evidence_dir(root, task, base)
    try:
        folder.mkdir(parents=True, exist_ok=False)
    except FileExistsError as error:
        raise ValueError("run requires a fresh task directory") from error
    failures = []
    records = {}
    for name, command in plan.items():
        if record(root, task, name, timeout, command, base):
            failures.append(name)
        records[name] = (folder / (name + ".json")).read_bytes()
    require_clean_commit(root, commit)
    if snapshot(root) != initial:
        raise ValueError("candidate snapshot changed during verification")
    for name, original in records.items():
        target = folder / (name + ".json")
        if target.is_symlink() or not target.is_file() or target.read_bytes() != original:
            failures.append(name)
    if failures:
        print("verification failed: " + ", ".join(dict.fromkeys(failures)), file=sys.stderr)
        return 1
    verdict = verify(root, task, list(plan), plan, base)
    if verdict == 0:
        print("verified commit " + commit)
    return verdict


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--evidence-dir", type=Path, default=os.environ.get("PSTACK_EVIDENCE_DIR") or None,
                        help="absolute external evidence directory (or PSTACK_EVIDENCE_DIR)")
    subs = parser.add_subparsers(dest="action", required=True)
    rec = subs.add_parser("record")
    rec.add_argument("--check", required=True)
    rec.add_argument("--timeout", type=float, default=300)
    rec.add_argument("task")
    rec.add_argument("command", nargs=argparse.REMAINDER)
    ver = subs.add_parser("verify")
    ver.add_argument("task")
    expected = ver.add_mutually_exclusive_group(required=True)
    expected.add_argument("--check", action="append")
    expected.add_argument("--plan", type=Path, help="trusted JSON map of check names to argument arrays")
    run = subs.add_parser("run", help="execute a trusted plan on an exact clean candidate")
    run.add_argument("task")
    run.add_argument("--commit", required=True, help="full expected Git commit ID")
    run.add_argument("--plan", type=Path, required=True)
    run.add_argument("--timeout", type=float, default=300)
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    if git(root, "rev-parse", "--show-prefix").strip():
        parser.error("run from the repository root")
    if not NAME_RE.fullmatch(args.task):
        parser.error("unsafe task or check name")
    if args.action == "record":
        command = args.command[1:] if args.command[:1] == ["--"] else args.command
        if not NAME_RE.fullmatch(args.check):
            parser.error("unsafe check name")
        if not command or not math.isfinite(args.timeout) or args.timeout <= 0:
            parser.error("record requires a command and positive timeout")
        return record(root, args.task, args.check, args.timeout, command, args.evidence_dir)
    if args.plan:
        try:
            plan_path = args.plan
            if args.action == "run":
                if args.evidence_dir is None:
                    raise ValueError("run requires an external evidence directory")
                if not math.isfinite(args.timeout) or args.timeout <= 0:
                    raise ValueError("run requires a positive timeout")
                if not plan_path.is_absolute():
                    raise ValueError("run requires an absolute external plan path")
                original_plan_path = Path(os.path.abspath(plan_path))
                plan_path = plan_path.resolve()
                if (plan_path == root or root in plan_path.parents or root in original_plan_path.parents
                        or root in Path(__file__).resolve().parents
                        or root in Path(os.path.abspath(__file__)).parents):
                    raise ValueError("run requires a runner and plan outside the candidate checkout")
            plan = read_plan(plan_path)
        except (OSError, ValueError) as error:
            parser.error(f"cannot read verification plan: {error}")
        if args.action == "run":
            return run_plan(root, args.task, args.commit, plan, args.timeout, args.evidence_dir)
        return verify(root, args.task, list(plan), plan, args.evidence_dir)
    if any(not NAME_RE.fullmatch(n) for n in args.check) or len(set(args.check)) != len(args.check):
        parser.error("check names must be safe and unique")
    return verify(root, args.task, args.check, base=args.evidence_dir)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (subprocess.CalledProcessError, OSError) as exc:
        print("check gate: unable to inspect Git repository", exc, file=sys.stderr)
        sys.exit(2)
    except (ValueError, RuntimeError) as exc:
        print("check gate:", exc, file=sys.stderr)
        sys.exit(2)
