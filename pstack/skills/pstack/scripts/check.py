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


def evidence_dir(root, task):
    git_dir = Path(git(root, "rev-parse", "--git-dir").decode().strip())
    if not git_dir.is_absolute():
        git_dir = root / git_dir
    return git_dir / "pstack" / task


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temp, path)


def command_id(command):
    return hashlib.sha256(json.dumps(command).encode()).hexdigest()


def record(root, task, name, timeout, command):
    target = evidence_dir(root, task) / (name + ".json")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.unlink(missing_ok=True)
    before = snapshot(root)
    started = time.monotonic()
    result = {"name": name, "snapshot": before, "command_id": command_id(command), "started": int(time.time())}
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
    atomic_json(target, result)
    print(f"{name}: {result['status']}")
    return 0 if result["status"] == "passed" else 1


def verify(root, task, names, plan=None):
    current = snapshot(root)
    folder = evidence_dir(root, task)
    failures = []
    for name in names:
        try:
            result = json.loads((folder / (name + ".json")).read_text(encoding="utf-8"))
            if (not isinstance(result, dict) or result.get("name") != name
                    or result.get("snapshot") != current or result.get("status") != "passed"
                    or (plan and result.get("command_id") != command_id(plan[name]))):
                raise ValueError
        except (OSError, ValueError):
            failures.append(name)
    if failures:
        print("verification failed: " + ", ".join(failures), file=sys.stderr)
        return 1
    print("verified snapshot " + current + ": " + ", ".join(names))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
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
        return record(root, args.task, args.check, args.timeout, command)
    if args.plan:
        try:
            plan = json.loads(args.plan.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            parser.error(f"cannot read verification plan: {error}")
        if (not isinstance(plan, dict) or not plan
                or any(not NAME_RE.fullmatch(name) or not isinstance(cmd, list)
                       or not cmd or not all(isinstance(arg, str) for arg in cmd)
                       for name, cmd in plan.items())):
            parser.error("plan must map check names to nonempty command arrays")
        return verify(root, args.task, list(plan), plan)
    if any(not NAME_RE.fullmatch(n) for n in args.check) or len(set(args.check)) != len(args.check):
        parser.error("check names must be safe and unique")
    return verify(root, args.task, args.check)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (subprocess.CalledProcessError, OSError) as exc:
        print("check gate: unable to inspect Git repository", exc, file=sys.stderr)
        sys.exit(2)
