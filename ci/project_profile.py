"""Create and read owner-controlled project profiles for GitHub enforcement."""
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from types import MappingProxyType
from typing import Mapping

from ci.pilot_policy import require_regular_blob, validate_allowed_files
from pstack.skills.pstack.scripts.check import git, read_plan, require_clean_commit, unique_keys, validate_plan


ROOT = Path(__file__).resolve().parents[1]
KEYS = {"version", "repository", "branch", "bootstrap", "controller", "app_id", "image", "allowed_files", "checks"}
REPOSITORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+")
SHA = re.compile(r"[0-9a-f]{40}")
IMAGE_ID = re.compile(r"sha256:[0-9a-f]{64}")


@dataclass(frozen=True)
class ProjectProfile:
    version: int
    repository: str
    branch: str
    bootstrap: str
    controller: str
    app_id: int
    image: str
    allowed_files: tuple[str, ...]
    checks: Mapping[str, tuple[str, ...]]

    def as_dict(self):
        return {"version": self.version, "repository": self.repository, "branch": self.branch,
                "bootstrap": self.bootstrap, "controller": self.controller, "app_id": self.app_id,
                "image": self.image, "allowed_files": list(self.allowed_files),
                "checks": {name: list(command) for name, command in self.checks.items()}}

    @property
    def context(self):
        data = json.dumps(self.as_dict(), sort_keys=True, separators=(",", ":")).encode()
        return "pstack/verified/" + hashlib.sha256(data).hexdigest()


def parse_profile(data):
    if not isinstance(data, dict) or set(data) != KEYS:
        raise ValueError("profile must contain the version 1 fields")
    if type(data["version"]) is not int or data["version"] != 1:
        raise ValueError("unsupported profile version")
    repository = data["repository"]
    if (not isinstance(repository, str) or not REPOSITORY.fullmatch(repository)
            or repository.split("/")[1] in (".", "..") or repository.endswith(".git")):
        raise ValueError("repository must be a GitHub owner/name")
    branch = data["branch"]
    if (not isinstance(branch, str) or not branch or branch.startswith(("refs/", "-"))
            or "\0" in branch or subprocess.run(["git", "check-ref-format", "refs/heads/" + branch],
                                                 capture_output=True).returncode):
        raise ValueError("invalid short branch name")
    for name in ("bootstrap", "controller"):
        if not isinstance(data[name], str) or not SHA.fullmatch(data[name]):
            raise ValueError(f"{name} must be a full lowercase commit ID")
    if type(data["app_id"]) is not int or data["app_id"] <= 0:
        raise ValueError("app_id must be a positive integer")
    if not isinstance(data["image"], str) or not IMAGE_ID.fullmatch(data["image"]):
        raise ValueError("image must be an immutable local Docker image ID")
    if not isinstance(data["allowed_files"], list):
        raise ValueError("allowed_files must be an array")
    allowed = validate_allowed_files(data["allowed_files"])
    checks = validate_plan(data["checks"])
    if "pstack-diff" in checks:
        raise ValueError("pstack-diff is reserved for the independent base-to-head check")
    immutable_checks = MappingProxyType({name: tuple(checks[name]) for name in sorted(checks)})
    return ProjectProfile(1, repository, branch, data["bootstrap"], data["controller"], data["app_id"],
                          data["image"], allowed, immutable_checks)


def load_profile(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("profile must be a regular file")
    return parse_profile(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys))


def protection_settings(profile):
    return {"required_status_checks": {"strict": True, "checks": [{"context": profile.context, "app_id": profile.app_id}]},
            "enforce_admins": True,
            "required_pull_request_reviews": {"dismiss_stale_reviews": True, "required_approving_review_count": 1,
                                              "require_last_push_approval": True},
            "restrictions": None, "allow_force_pushes": False, "allow_deletions": False}


def review_ruleset(profile):
    return {"name": f"pstack review boundary: {profile.branch}", "target": "branch", "enforcement": "active",
            "bypass_actors": [], "conditions": {"ref_name": {"include": ["refs/heads/" + profile.branch], "exclude": []}},
            "rules": [{"type": "pull_request", "parameters": {"required_approving_review_count": 1,
                       "dismiss_stale_reviews_on_push": True, "require_code_owner_review": False,
                       "require_last_push_approval": True, "required_review_thread_resolution": False}}]}


def create_profile(repo, output, *, repository, branch, controller, app_id, image, allowed_files, plan_path):
    repo = Path(repo).resolve()
    output = Path(output).absolute()
    if not repo.is_dir() or Path(git(repo, "rev-parse", "--show-toplevel").decode().strip()).resolve() != repo:
        raise ValueError("repo must be a Git root")
    head = git(repo, "rev-parse", "--verify", "HEAD").decode().strip()
    require_clean_commit(repo, head)
    profile = parse_profile({"version": 1, "repository": repository, "branch": branch, "bootstrap": head,
                             "controller": controller, "app_id": app_id, "image": image,
                             "allowed_files": list(allowed_files), "checks": read_plan(Path(plan_path))})
    if git(repo, "branch", "--show-current").decode().strip() != profile.branch:
        raise ValueError("checkout is on the wrong branch")
    remote = git(repo, "remote", "get-url", "origin").decode().strip()
    match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([^/]+/[^/]+?)(?:\.git)?", remote)
    if not match or match.group(1) != profile.repository:
        raise ValueError("origin does not match the GitHub repository")
    for path in profile.allowed_files:
        require_regular_blob(repo, head, path)
    resolved = output.resolve()
    if output.exists() or output.is_symlink() or any(resolved == root or root in resolved.parents for root in (ROOT, repo)):
        raise ValueError("output must be a new directory outside the source and target checkouts")
    resolved.mkdir(parents=True, mode=0o700, exist_ok=False)
    files = {"profile.json": profile.as_dict(), "checks.json": profile.as_dict()["checks"],
             "branch-protection.json": protection_settings(profile), "ruleset.json": review_ruleset(profile)}
    for name, value in files.items():
        with (resolved / name).open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(value, indent=2, sort_keys=True) + "\n")
    return profile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    create = subs.add_parser("create", help="prepare owner policy and protection files locally")
    create.add_argument("repo", type=Path)
    create.add_argument("output", type=Path)
    create.add_argument("--repository", required=True)
    create.add_argument("--branch", required=True)
    create.add_argument("--controller", required=True, help="approved pstack controller commit ID")
    create.add_argument("--app-id", required=True, type=int)
    create.add_argument("--image", required=True, help="approved local Docker image ID")
    create.add_argument("--plan", required=True, type=Path)
    create.add_argument("--allow-file", required=True, action="append")
    validate = subs.add_parser("validate", help="validate a profile and print its status context")
    validate.add_argument("profile", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "create":
            profile = create_profile(args.repo, args.output, repository=args.repository, branch=args.branch,
                                     controller=args.controller, app_id=args.app_id, image=args.image,
                                     allowed_files=args.allow_file, plan_path=args.plan)
            print(f"Project profile and protection payloads: {args.output.resolve()}")
        else:
            profile = load_profile(args.profile)
        print(profile.context)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"project profile: {error}")


if __name__ == "__main__":
    main()
