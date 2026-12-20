"""Run the approved README-only pilot checks in credential-free containers."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid

from ci.pilot_policy import validate_candidate


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "pstack/skills/pstack/scripts/check.py"
IMAGE_ID = re.compile(r"sha256:[0-9a-f]{64}")


def check_environment():
    env = os.environ.copy()
    for key in ("GH_TOKEN", "GITHUB_TOKEN", "PSTACK_PUBLISH_TOKEN", "PSTACK_EVIDENCE_DIR"):
        env.pop(key, None)
    return env


def build_image():
    image = subprocess.check_output(["docker", "build", "-q", "--platform", "linux/amd64", "-f", str(ROOT / "ci/pilot.Dockerfile"),
                                     str(ROOT / "ci")], env=check_environment(), text=True, timeout=600).strip()
    if not IMAGE_ID.fullmatch(image):
        raise ValueError("Docker did not return an immutable image ID")
    return image


def container_command(repo, image, name, command, read_only=False):
    args = ["docker", "run", "--rm", "--name", name, "--pull=never", "--network=none", "--read-only",
            "--cap-drop=ALL", "--security-opt=no-new-privileges", "--pids-limit=256", "--memory=2g", "--cpus=2",
            "--user", f"{os.getuid()}:{os.getgid()}", "--tmpfs", "/tmp:rw,exec,nosuid,nodev,mode=1777",
            "--env", "HOME=/tmp", "--env", "PYTHONDONTWRITEBYTECODE=1",
            "--workdir", "/candidate"]
    if read_only:
        # A code candidate must never rewrite the checkout or Git metadata used
        # by the host verifier. Do not mount the owner's policy directory.
        return [*args, "--mount", f"type=bind,source={repo},target=/candidate,readonly",
                f"--entrypoint={command[0]}", image, *command[1:]]
    return [*args, "--mount", f"type=bind,source={repo},target=/candidate",
            "--mount", f"type=bind,source={ROOT / 'ci'},target=/policy,readonly", image, *command]


def verify_checkout(repo, base, head, work, image):
    validate_candidate(repo, base, head)
    commands = {"suite": ["python3", "-B", "/policy/pilot_suite.py"],
                "smoke": ["python3", "-B", "tests/codex_smoke.py"],
                "diff": ["git", "diff", "--check", base, head]}
    return run_isolated_checks(repo, head, work, image, commands)


def run_isolated_checks(repo, head, work, image, commands, *, read_only=False, host_checks=None):
    repo = repo.resolve()
    work = work.resolve()
    if work == repo or repo in work.parents or work == ROOT or ROOT in work.parents:
        raise ValueError("pilot work directory must be outside both checkouts")
    if not IMAGE_ID.fullmatch(image):
        raise ValueError("pilot image must be an immutable Docker image ID")
    work.mkdir(parents=True, exist_ok=False)
    task = "pilot-" + uuid.uuid4().hex
    env = check_environment()
    if read_only:
        # Empty client configuration avoids automatic injection of proxy settings.
        docker_config = work / "docker-config"
        docker_config.mkdir(mode=0o700)
        (docker_config / "config.json").write_text("{}\n", encoding="utf-8")
        env["DOCKER_CONFIG"] = str(docker_config)
        metadata = json.loads(subprocess.check_output(["docker", "image", "inspect", image], env=env,
                                                      text=True, timeout=30))
        if (len(metadata) != 1 or metadata[0].get("Id") != image
                or metadata[0].get("Config", {}).get("Volumes")):
            raise ValueError("approved image must be present locally without declared writable volumes")
    names = {check: f"{task}-{check}" for check in commands}
    plan = {check: container_command(repo, image, names[check], command, read_only)
            for check, command in commands.items()}
    if host_checks:
        if plan.keys() & host_checks.keys():
            raise ValueError("host check name conflicts with project check")
        plan.update(host_checks)
    plan_path = work / "plan.json"
    plan_path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    evidence = work / "evidence"
    print(f"Pilot evidence: {work}", flush=True)
    try:
        return subprocess.run([sys.executable, "-B", str(RUNNER), "--root", str(repo),
                               "--evidence-dir", str(evidence), "run", task, "--commit", head,
                               "--plan", str(plan_path), "--timeout", "300"], env=env, check=False).returncode
    finally:
        # A timed-out Docker client can leave its container running. Remove only
        # the unique names allocated by this invocation.
        for name in names.values():
            subprocess.run(["docker", "rm", "-f", name], env=env, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, check=False, timeout=30)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--work-dir", required=True, type=Path)
    parser.add_argument("--image", required=True, help="trusted Docker image ID")
    args = parser.parse_args()
    return verify_checkout(args.candidate, args.base, args.head, args.work_dir, args.image)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"pilot verification failed: {error}", file=sys.stderr)
        sys.exit(2)
