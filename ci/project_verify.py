"""Verify a candidate using an external owner-controlled project profile."""
import argparse
from pathlib import Path
import subprocess
import sys

from ci.pilot_policy import validate_candidate, validate_pilot_base
from ci.pilot_verify import ROOT, run_isolated_checks
from ci.project_profile import load_profile
from pstack.skills.pstack.scripts.check import git


def external_profile(path, *checkouts):
    path = Path(path)
    if not path.is_absolute():
        raise ValueError("profile must be an absolute path outside the checkouts")
    resolved = path.resolve()
    for checkout in checkouts:
        checkout = checkout.resolve()
        if resolved == checkout or checkout in resolved.parents or checkout in path.parents:
            raise ValueError("profile must be outside the checkouts and job directory")
    return load_profile(path)


def verify_project_checkout(profile, repo, base, head, work):
    validate_pilot_base(repo, profile.bootstrap, base, profile.allowed_files)
    validate_candidate(repo, base, head, profile.allowed_files)
    if git(repo, "ls-files", "--others", "--ignored", "--exclude-standard", "-z"):
        raise ValueError("project verification requires a fresh checkout without ignored files")
    host_checks = {"pstack-diff": ["git", "diff", "--check", "--no-ext-diff", "--no-textconv", base, head, "--"]}
    return run_isolated_checks(repo, head, work, profile.image, profile.checks,
                               read_only=True, host_checks=host_checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        profile = external_profile(args.profile, ROOT, args.candidate, args.work_dir)
        return verify_project_checkout(profile, args.candidate, args.base, args.head, args.work_dir)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"project verification failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
