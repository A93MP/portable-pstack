"""Run independent verification for a profile's exact GitHub repository and PR."""
import argparse
from pathlib import Path
import subprocess
import sys

from ci.github_app import installation_token
from ci.github_pilot import check_installation, fetch_candidate, publish, read_pr, run_candidate, trusted_commit
from ci.pilot_verify import ROOT
from ci.project_verify import external_profile, verify_project_checkout


def verify_project_pr(profile, number, work, publish_requested=False, app_key=None,
                      expected_base=None, expected_head=None):
    work = work.resolve()
    if work == ROOT or ROOT in work.parents:
        raise ValueError("work directory must be outside the trusted controller")
    if trusted_commit() != profile.controller:
        raise ValueError("trusted controller does not match the approved profile revision")
    if app_key is not None and not publish_requested:
        raise ValueError("App key requires --publish")
    token = None
    if publish_requested:
        if app_key is None:
            raise ValueError("publishing requires the configured App's private key")
        token = installation_token(profile.repository, profile.app_id, app_key, ROOT)
        check_installation(token, profile.repository)

    def reread():
        return read_pr(number, token, profile.repository, profile.branch)

    candidate = reread()
    if ((expected_base is not None and candidate.base != expected_base)
            or (expected_head is not None and candidate.head != expected_head)):
        raise ValueError("pull request no longer matches the expected base and head")
    print(f"Project {profile.repository}, branch {profile.branch}, PR {number}, base {candidate.base}, "
          f"head {candidate.head}, policy {profile.context}, controller {profile.controller}", flush=True)

    def verify(job):
        repo = job / "candidate"
        fetch_candidate(candidate, profile.bootstrap, repo, profile.repository, profile.branch, profile.allowed_files)
        return verify_project_checkout(profile, repo, candidate.base, candidate.head, job / "verification")

    post_status = None
    if publish_requested:
        def post_status(state, description):
            publish(candidate, state, description, token, profile.repository, profile.context)
    return run_candidate(candidate, work, verify, reread, post_status)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--pr", type=int, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--publish", action="store_true", help="publish with the profile's dedicated GitHub App")
    parser.add_argument("--app-key", type=Path, help="owner-controlled App private key path")
    parser.add_argument("--expected-base")
    parser.add_argument("--expected-head")
    args = parser.parse_args()
    if args.pr < 1:
        parser.error("PR number must be positive")
    try:
        profile = external_profile(args.profile, ROOT, args.work_dir)
        return verify_project_pr(profile, args.pr, args.work_dir, args.publish, args.app_key,
                                 args.expected_base, args.expected_head)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"project verification failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
