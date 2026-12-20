"""Read a live pilot PR, verify its exact head, optionally publish via an independent App."""
import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from ci.github_app import installation_token
from ci.pilot_policy import validate_candidate, validate_candidate_tree, validate_pilot_base
from ci.pilot_verify import ROOT, build_image, verify_checkout


REPOSITORY = "A93MP/portable-pstack"
BRANCH = "pstack-pilot"
CONTEXT = "pstack/verified"
URL = f"https://github.com/{REPOSITORY}.git"
SHA = re.compile(r"[0-9a-f]{40}")


@dataclass(frozen=True)
class Candidate:
    number: int
    base: str
    head: str


def api(path, *args, token=None):
    env = os.environ.copy()
    env.pop("PSTACK_PUBLISH_TOKEN", None)
    if token is not None:
        env["GH_TOKEN"] = token
    result = subprocess.run(["gh", "api", path, *args], env=env, check=True, stdout=subprocess.PIPE,
                            text=True, timeout=60)
    return json.loads(result.stdout) if result.stdout else None


def parse_pr(data, number):
    try:
        base_ref = data["base"]
        head_ref = data["head"]
        valid = (data["number"] == number and data["state"] == "open"
                 and base_ref["ref"] == BRANCH and base_ref["repo"]["full_name"] == REPOSITORY)
        base, head = base_ref["sha"], head_ref["sha"]
    except (TypeError, KeyError) as error:
        raise ValueError("unexpected pull request response") from error
    if not valid:
        raise ValueError(f"PR must be open and target {REPOSITORY}:{BRANCH}")
    if not isinstance(base, str) or not isinstance(head, str) or not SHA.fullmatch(base) or not SHA.fullmatch(head):
        raise ValueError("pull request has invalid commit IDs")
    return Candidate(number, base, head)


def read_pr(number, token=None):
    return parse_pr(api(f"repos/{REPOSITORY}/pulls/{number}", token=token), number)


def check_installation(token):
    # This endpoint requires a GitHub App installation access token. The branch
    # protection independently pins the dedicated App's numeric integration ID.
    response = api("installation/repositories?per_page=100", token=token)
    if (not isinstance(response, dict) or response.get("total_count") != 1
            or [repo.get("full_name") for repo in response.get("repositories", [])] != [REPOSITORY]):
        raise ValueError("publisher App token must be scoped only to the pilot repository")


def publish(candidate, state, description, token):
    api(f"repos/{REPOSITORY}/statuses/{candidate.head}", "--method", "POST", "--silent",
        "-f", f"context={CONTEXT}", "-f", f"state={state}", "-f", f"description={description}", token=token)


def git(repo, *args):
    env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
    for key in ("GH_TOKEN", "GITHUB_TOKEN", "PSTACK_PUBLISH_TOKEN", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_CONFIG_COUNT"):
        env.pop(key, None)
    return subprocess.check_output(["git", "-C", str(repo), "-c", "credential.helper=", *args],
                                   env=env, text=True, timeout=120).strip()


def trusted_commit():
    if Path(git(ROOT, "rev-parse", "--show-toplevel")).resolve() != ROOT:
        raise ValueError("controller must run from a trusted repository checkout")
    if git(ROOT, "status", "--porcelain=v1", "--untracked-files=all"):
        raise ValueError("trusted controller checkout must be clean")
    commit = git(ROOT, "rev-parse", "--verify", "HEAD")
    if not SHA.fullmatch(commit):
        raise ValueError("invalid trusted commit ID")
    return commit


def fetch_candidate(candidate, trusted, repo):
    repo.mkdir()
    git(repo, "init", "-q", "--template=")
    git(repo, "config", "core.hooksPath", os.devnull)
    git(repo, "fetch", "--no-tags", "--no-recurse-submodules", URL,
        f"refs/heads/{BRANCH}:refs/remotes/pilot/base",
        f"refs/pull/{candidate.number}/head:refs/remotes/pilot/head",
        f"{trusted}:refs/remotes/pilot/trusted")
    if (git(repo, "rev-parse", "refs/remotes/pilot/base") != candidate.base
            or git(repo, "rev-parse", "refs/remotes/pilot/head") != candidate.head
            or git(repo, "rev-parse", "refs/remotes/pilot/trusted") != trusted):
        raise ValueError("pull request base or head changed during fetch")
    validate_pilot_base(repo, trusted, candidate.base)
    validate_candidate_tree(repo, candidate.base, candidate.head)
    git(repo, "checkout", "--detach", "-q", candidate.head)
    validate_candidate(repo, candidate.base, candidate.head)


def verify_pr(number, work, publish_requested=False, app_id=None, app_key=None, expected_base=None, expected_head=None):
    work = work.resolve()
    if work == ROOT or ROOT in work.parents:
        raise ValueError("work directory must be outside the trusted checkout")
    trusted = trusted_commit()
    token = os.environ.get("PSTACK_PUBLISH_TOKEN") if publish_requested else None
    if publish_requested:
        if app_id is not None or app_key is not None:
            if app_id is None or app_key is None:
                raise ValueError("provide both the App ID and key path")
            token = installation_token(REPOSITORY, app_id, app_key, ROOT)
        if not token:
            raise ValueError("publishing requires --app-id and --app-key or PSTACK_PUBLISH_TOKEN")
        check_installation(token)
    candidate = read_pr(number, token)
    if ((expected_base is not None and candidate.base != expected_base)
            or (expected_head is not None and candidate.head != expected_head)):
        raise ValueError("pull request no longer matches the triggering event")
    work.mkdir(parents=True, exist_ok=False)
    print(f"Pilot PR {number}, base {candidate.base}, head {candidate.head}, trusted controller {trusted}", flush=True)
    if publish_requested:
        publish(candidate, "pending", "Trusted pilot verification running", token)
    try:
        repo = work / "candidate"
        fetch_candidate(candidate, trusted, repo)
        image = build_image()
        verdict = verify_checkout(repo, candidate.base, candidate.head, work / "verification", image)
        if verdict == 0 and read_pr(number, token) != candidate:
            raise ValueError("pull request changed during verification")
    except (OSError, ValueError, subprocess.SubprocessError):
        if publish_requested:
            publish(candidate, "failure", "Trusted pilot verification failed", token)
        raise
    if publish_requested:
        publish(candidate, "success" if verdict == 0 else "failure",
                "Trusted pilot checks passed" if verdict == 0 else "Trusted pilot checks failed", token)
    return verdict


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--work-dir", required=True, type=Path)
    parser.add_argument("--publish", action="store_true", help="publish with the independent App token")
    parser.add_argument("--app-id", type=int, help="dedicated GitHub App ID")
    parser.add_argument("--app-key", type=Path, help="private key path outside the checkout")
    parser.add_argument("--expected-base", help="expected PR base SHA from the triggering event")
    parser.add_argument("--expected-head", help="expected PR head SHA from the triggering event")
    args = parser.parse_args()
    if args.pr < 1:
        parser.error("PR number must be positive")
    if (args.app_id or args.app_key) and not args.publish:
        parser.error("App options require --publish")
    return verify_pr(args.pr, args.work_dir, args.publish, args.app_id, args.app_key,
                     args.expected_base, args.expected_head)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"pilot verification failed: {error}", file=sys.stderr)
        sys.exit(2)
