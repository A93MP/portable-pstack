"""Narrow candidate policy for the disposable GitHub pilot."""
from pathlib import Path
import re
import subprocess


def _git(repo: Path, *args: str) -> bytes:
    try:
        return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE)
    except (subprocess.CalledProcessError, OSError) as exc:
        raise ValueError(f"git command failed: {args[0]}") from exc


def validate_candidate_tree(repo: Path, base: str, head: str) -> None:
    """Accept only a README content change in the candidate commit tree."""
    for label, rev in (("base", base), ("head", head)):
        if not re.fullmatch(r"(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})", rev):
            raise ValueError(f"{label} must be a full object hash")
        actual = _git(repo, "rev-parse", "--verify", f"{rev}^{{commit}}").decode().strip()
        if actual.lower() != rev.lower():
            raise ValueError(f"{label} is not an actual commit ID")
    try:
        subprocess.check_call(["git", "-C", str(repo), "merge-base", "--is-ancestor", base, head], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except (subprocess.CalledProcessError, OSError) as exc:
        raise ValueError("base is not an ancestor of head") from exc
    raw = _git(repo, "diff", "--raw", "-z", "--no-renames", base, head, "--")
    entries = [part for part in raw.split(b"\0") if part]
    if len(entries) != 2 or entries[1] != b"README.md":
        raise ValueError("candidate must modify only README.md")
    fields = entries[0].decode("ascii", "strict").split()
    if len(fields) != 5 or fields[0] != ":100644" or fields[1] != "100644" or fields[4] != "M":
        raise ValueError("README.md must be modified as a regular nonexecutable file")


def validate_candidate(repo: Path, base: str, head: str) -> None:
    validate_candidate_tree(repo, base, head)
    current = _git(repo, "rev-parse", "HEAD").decode().strip()
    if current.lower() != head.lower():
        raise ValueError("HEAD does not match candidate head")
    if _git(repo, "status", "--porcelain=v1", "-z", "--untracked-files=all"):
        raise ValueError("candidate checkout is dirty")


def validate_pilot_base(repo: Path, trusted: str, base: str) -> None:
    """Keep the pilot's base on the approved bootstrap history and code."""
    try:
        subprocess.check_call(["git", "-C", str(repo), "merge-base", "--is-ancestor", trusted, base],
                              stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except (subprocess.CalledProcessError, OSError) as exc:
        raise ValueError("pilot base does not descend from the trusted bootstrap") from exc
    raw = _git(repo, "diff", "--raw", "-z", "--no-renames", trusted, base, "--", ".", ":(exclude)README.md")
    if raw:
        raise ValueError("pilot base diverged from the trusted bootstrap outside README.md")
    mode = _git(repo, "ls-tree", base, "--", "README.md").split(b" ", 1)[0]
    if mode != b"100644":
        raise ValueError("pilot base README.md must remain a regular nonexecutable file")
