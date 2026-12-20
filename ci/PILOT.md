# GitHub pilot

The pilot tests independent merge verification on the disposable `pstack-pilot` branch of the public `A93MP/portable-pstack` repository. The protected scope is deliberately narrow. Each candidate must descend from the current pilot base and modify only the existing nonexecutable `README.md`. A broken link is a real failing package test. Changes to tests, executable code, workflows, the verifier, policy, instructions, file modes, or added and deleted files are rejected before checkout or test execution. The pilot base must descend from the approved bootstrap and may differ only in README content.

## Trusted verification and publishing

The [pilot workflow](../.github/workflows/pstack-pilot.yml) is a read-only diagnostic dispatched manually from `develop` with a pilot PR number. It fetches the controller at the immutable approved bootstrap SHA `60c3603ade7773b8b9efeb9e38dfb3ab65d071e8` and checks the live PR's exact head and base. It uses `workflow_dispatch` because GitHub's [default public-repository event policy](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target) blocks `pull_request_target`. The controller checks candidate commit trees before checkout. It runs the package suite, Codex discovery smoke test and `git diff --check BASE HEAD` through the published pstack trusted executor. Every command uses a separate Docker container with a pinned tool image, no network, no host credential or Docker socket mounts, and a read-only mount of the trusted policy. The candidate checkout is a separate writable mount. The strict unittest harness rejects empty, skipped and expected-failure results. All three required check commands must succeed against the same candidate snapshot.

The Actions workflow provides read-only CI feedback. The required status `pstack/verified` is published separately by an owner-controlled invocation from a clean approved checkout. The App credential lives outside the repository and Actions, and its installation is restricted to this repository with Commit statuses write and Pull requests read. A separate [GitHub App source](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches#require-status-checks-before-merging) is important because candidate workflows can use the GitHub Actions identity. Run the independent publisher on a controlled host with Docker, Python 3, Git, OpenSSL and gh. The private key remains on that host. For example, supply an App ID and key path through the command below:

```sh
python3 -B -m ci.github_pilot --pr "$PR_NUMBER" --work-dir "$NEW_EXTERNAL_JOB_DIR" \
  --publish --app-id "$APP_ID" --app-key "$APP_KEY_PATH"
```

The controller mints a short-lived repository-scoped token and verifies the installation scope. As an alternative, the owner can supply an existing scoped installation token using `PSTACK_PUBLISH_TOKEN`. The controller posts pending status against the exact head, runs the checks itself using a fresh checkout and plan, rereads the PR before success, and publishes success only when the base and head still match and all checks passed. Failures produce a failure status, and a cancelled run may leave pending status. Keep the approved controller, private key and publisher account under independent control. Candidate agents must lack credentials to alter them or administer the target repository.

## Bootstrap and real merge test

1. Review and merge the bootstrap CI PR into `develop`. Create `pstack-pilot` at the approved develop SHA. Only the pilot branch is subject to the temporary protection exercises. Dispatch the read-only workflow from the approved default branch using the desired PR number.
2. Open a test PR with the broken README link. Run the independent publisher. Require `pstack/verified` from the dedicated App's numeric ID, strict up-to-date status checks, pull requests, administrator enforcement, and no force pushes or deletions. Verify the saved configuration through the repository API. Use zero required approvals initially on this disposable branch to isolate the status gate. Confirm a direct update and the failing merge are blocked by the required status.
3. Fix the link in a new candidate revision. Confirm the old status cannot satisfy the new head; publish fresh success and test a direct push. Test a candidate that attempts a forbidden workflow with a lookalike status name. Record actual status, source App, head SHA and merge decisions.
4. Require one independent approval, dismiss stale approvals, and require approval of the last push. A separate eligible reviewer must approve a valid PR. Verify that a valid status alone leaves a PR and direct push blocked until that review arrives. Keep the pilot protection isolated from `develop` while evaluating it. The live pilot found that both classic protection and a PR ruleset with zero approvals accept a verified direct push associated with an open PR, so zero approvals are insufficient for the intended boundary.

The owner-controlled App publisher is separate from the candidate's workflow. The remote branch rule is the enforcement decision; a CI job or local record alone cannot prove that a merge is blocked. The pilot restricts README edits so trusted code and tests cannot be replaced by the candidate. A broader code-change pilot needs additional isolated product tests and protection for changes to verifier policy and test definitions.

## Resume from local preflight

Local Docker preflight completed on 2026-12-20 using image `sha256:b7808660d31093fea16edb532ff22954886bb308fd92f234fef633d1febe2f5e` and the pinned Codex CLI 0.177.3. The logs, disposable Git repositories and exact plans are in `/tmp/pstack-pilot-final-rn19qnqa/`.

| Candidate | Result |
| --- | --- |
| Broken README link | Exit 1; 51 package tests ran, one real link failure; smoke and diff passed. |
| Valid README edit | Exit 0; 51 package tests, smoke and diff passed. Verified snapshot `9a510f2b431bc0d11dea66769f810b3cc7be2906f347bbed9e873af8a2bb87c5`. |
| Policy tampering | Exit 2; rejected by the README-only scope before running the container checks. |

The dedicated App installation (App ID `6306010`) was checked successfully using a short-lived token scoped to `A93MP/portable-pstack` with statuses write and pull requests read. Its private key is in the parent directory of the source checkout, under the owner's control. Keep the key and installation tokens out of Git and Actions secrets. The App credential itself is not needed for the unprivileged workflow.

The owner authorized publishing the bootstrap CI in a PR targeting `develop` for review, then creating protected disposable pilot test PRs. The default branch remains outside the authorized protection-change scope. Use the independent publisher rather than reusing the Actions job identity.

## Live pilot evidence

Bootstrap [PR #1](https://github.com/A93MP/portable-pstack/pull/1) merged into `develop` at `60c3603ade7773b8b9efeb9e38dfb3ab65d071e8`. The disposable branch was created at that exact revision. The independent publisher ran from a separate approved checkout with App ID `6306010`. The branch's classic protection pins the required `pstack/verified` status to that App, requires strict up-to-date checks, enforces administrators, and disables forced updates and deletion. [Ruleset 30024250](https://github.com/A93MP/portable-pstack/rules/30024250) applies only to `refs/heads/pstack-pilot`, with no bypass actors. Its final configuration requires one approval, dismisses stale approvals and requires approval of the latest push by someone else.

| Test | Result |
| --- | --- |
| [PR #2](https://github.com/A93MP/portable-pstack/pull/2), broken link `f3a422b` | 51 tests with one link failure; smoke and diff passed. App status failure. Merge HTTP 405 and direct push GH006, both because the required check failed. |
| PR #2, repaired head `9df1209` before verifying | Merge HTTP 405, expected required check missing. |
| PR #2, repaired head `9df1209` after fresh verification | Verified snapshot `cfaae7e92be043d839a9878a0b6b3ee7e1e7866f8fdcc0fc6010d5a0e6f5dbce`; all checks passed. Direct push was accepted with zero required approvals and GitHub marked the associated PR merged. |
| [PR #3](https://github.com/A93MP/portable-pstack/pull/3), valid head `baae676` | Verified snapshot `bee490231184820099301515c3d7eea9bde7dd2fb9cda4882827c0676f60c2f4`; all checks passed. A direct push associated with an open PR was still accepted with an explicit PR ruleset and zero required approvals. |
| [PR #4](https://github.com/A93MP/portable-pstack/pull/4), lookalike status `16244d8` | GitHub Actions App `15368` emitted a successful check named `pstack/verified`. With no status from App `6306010`, merge returned HTTP 405: check was not set by the expected App. The trusted controller subsequently rejected the forbidden workflow change and published failure. PR closed. |
| [PR #5](https://github.com/A93MP/portable-pstack/pull/5), green head `a418456` | Verified snapshot `ca176e5bf0b2de3159a445c009ebd4fc538304a17ca56891b00191165f148c66`; all 51 tests, smoke and diff passed. Merge HTTP 405 and direct push GH013 because approval by another person was required. PR remains open awaiting that approval. |

The two zero-approval positive controls advanced only the disposable branch with verified valid README content. They establish that zero approvals do not mechanically enforce the desired PR-review boundary. The final review rule blocks both paths. The owner has no second eligible reviewer account, so a valid independently reviewed merge and stale-approval dismissal remain untested. Leave the review requirement active. No protection changes were made to `develop`.

The original hosted feedback workflow was triggered by all five PR events but failed at startup, with zero jobs or check runs. [Run 50582434088](https://github.com/A93MP/portable-pstack/actions/runs/50582434088) had no retrievable log and GitHub rejected a rerun. Actions is enabled, the workflow is active, and the repository's event policies API returned no custom policies; GitHub's documented default event policy is consistent with the observed denial. The manual-dispatch correction keeps that security default. [PR #6](https://github.com/A93MP/portable-pstack/pull/6) merged at `116f13a73a234071cc8645d12ba5884c3f08f859`. The manually dispatched [hosted run 50583321102](https://github.com/A93MP/portable-pstack/actions/runs/50583321102) succeeded: 51 package tests, Codex smoke and diff checks passed against PR #5's exact head `a41845622d9afa717ddebe6db5bcae4812af9e13` and the approved bootstrap controller. Its verified snapshot `ca176e5bf0b2de3159a445c009ebd4fc538304a17ca56891b00191165f148c66` matched the independent App run. The PR remained blocked by the required review after hosted CI succeeded. The independent publisher's actual status and merge decisions were exercised separately and remain valid.

Detailed local evidence is under `/tmp/pstack-remote-pilot-1elqdqhh/`, including the exact candidate check plans, record JSON, branch/ruleset readbacks, status JSON, merge/push rejection logs and `resume.json`. Do not copy the owner's private App key or token into evidence or the repository.
