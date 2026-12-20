"""Git tree policy for approved modifications to existing regular files."""
from pathlib import Path
import re
import subprocess


def _git(repo: Path, *args: str) -> bytes:
    try:
        return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE)
    except (subprocess.CalledProcessError, OSError) as exc:
        raise ValueError(f"git command failed: {args[0]}") from exc


def validate_allowed_files(allowed_files):
    if not isinstance(allowed_files, (tuple, list)) or not allowed_files:
        raise ValueError("allowed_files must be a nonempty array")
    protected = {".git", ".github", ".pstack", ".agents", ".gitignore", ".gitattributes", ".gitmodules", "agents.md"}
    for path in allowed_files:
        if (not isinstance(path, str) or not path or any(c in path for c in "\\:*?[]")
                or any(ord(c) < 32 or ord(c) == 127 for c in path)
                or any(part in ("", ".", "..") for part in path.split("/"))):
            raise ValueError("allowed_files must contain canonical repository-relative paths")
        path.encode("utf-8")
        if any(part.casefold() in protected for part in path.split("/")):
            raise ValueError(f"protected file cannot be allowed: {path}")
    if len(set(allowed_files)) != len(allowed_files):
        raise ValueError("allowed_files must be unique")
    return tuple(sorted(allowed_files))


def require_commit(repo, rev):
    if not isinstance(rev, str) or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", rev):
        raise ValueError("expected a full commit ID")
    if _git(repo, "rev-parse", "--verify", f"{rev}^{{commit}}").decode().strip() != rev:
        raise ValueError("expected an actual commit ID")


def require_regular_blob(repo, rev, path):
    raw = _git(repo, "--literal-pathspecs", "ls-tree", "-z", rev, "--", path)
    if not raw or raw.count(b"\0") != 1 or b"\t" not in raw:
        raise ValueError(f"{rev} is missing allowed file {path}")
    metadata, name = raw[:-1].split(b"\t", 1)
    if metadata.split()[:2] != [b"100644", b"blob"] or name != path.encode("utf-8"):
        raise ValueError(f"allowed file must be a regular nonexecutable blob: {path}")


def validate_tree_changes(repo, base, head, allowed_files, allow_empty):
    allowed_files = validate_allowed_files(allowed_files)
    require_commit(repo, base)
    require_commit(repo, head)
    try:
        subprocess.check_call(["git", "-C", str(repo), "merge-base", "--is-ancestor", base, head],
                              stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except (subprocess.CalledProcessError, OSError) as exc:
        raise ValueError("base is not an ancestor of head") from exc
    raw = _git(repo, "diff", "--raw", "-z", "--no-renames", base, head, "--")
    entries = raw.split(b"\0")[:-1]
    if len(entries) % 2 or (not entries and not allow_empty):
        raise ValueError("candidate must modify allowed files")
    approved = {path.encode("utf-8") for path in allowed_files}
    for metadata, path in zip(entries[::2], entries[1::2]):
        fields = metadata.split()
        if (path not in approved or len(fields) != 5 or fields[0] != b":100644"
                or fields[1] != b"100644" or fields[4] != b"M"):
            raise ValueError(f"forbidden or nonregular change: {path.decode('utf-8', 'replace')}")
    for path in allowed_files:
        require_regular_blob(repo, base, path)
        require_regular_blob(repo, head, path)


def validate_candidate_tree(repo: Path, base: str, head: str, allowed_files=("README.md",)) -> None:
    validate_tree_changes(repo, base, head, allowed_files, allow_empty=False)


def validate_candidate(repo: Path, base: str, head: str, allowed_files=("README.md",)) -> None:
    validate_candidate_tree(repo, base, head, allowed_files)
    if _git(repo, "rev-parse", "HEAD").decode().strip() != head:
        raise ValueError("HEAD does not match candidate head")
    if _git(repo, "status", "--porcelain=v1", "-z", "--untracked-files=all"):
        raise ValueError("candidate checkout is dirty")


def validate_pilot_base(repo: Path, trusted: str, base: str, allowed_files=("README.md",)) -> None:
    """Keep the base on the approved bootstrap history and allowed file scope."""
    validate_tree_changes(repo, trusted, base, allowed_files, allow_empty=True)
