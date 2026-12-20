# GitHub pilot

The pilot tests independent merge verification on the disposable `pstack-pilot` branch of the public `A93MP/portable-pstack` repository. The protected scope is deliberately narrow. Each candidate must descend from the current pilot base and modify only the existing nonexecutable `README.md`. A broken link is a real failing package test. Changes to tests, executable code, workflows, the verifier, policy, instructions, file modes, or added and deleted files are rejected before checkout or test execution. The pilot base must descend from the approved bootstrap and may differ only in README content.

## Trusted verification and publishing

The [pilot workflow](../.github/workflows/pstack-pilot.yml) runs on `pull_request_target` for that branch. It fetches the trusted controller from the base repository at the event's trusted SHA, uses read-only repository permissions, and checks the exact PR head and base from the event. The controller checks candidate commit trees before checkout. It runs the package suite, Codex discovery smoke test and `git diff --check BASE HEAD` through the published pstack trusted executor. Every command uses a separate Docker container with a pinned tool image, no network, no host credential or Docker socket mounts, and a read-only mount of the trusted policy. The candidate checkout is a separate writable mount. The strict unittest harness rejects empty, skipped and expected-failure results. All three required check commands must succeed against the same candidate snapshot.

The Actions workflow provides read-only CI feedback. The required status `pstack/verified` is published separately by an owner-controlled invocation from a clean approved checkout. The App credential lives outside the repository and Actions, and its installation is restricted to this repository with Commit statuses write and Pull requests read. A separate [GitHub App source](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches#require-status-checks-before-merging) is important because candidate workflows can use the GitHub Actions identity. Run the independent publisher on a controlled host with Docker, Python 3, Git, OpenSSL and gh. The private key remains on that host. For example, supply an App ID and key path through the command below:

```sh
python3 -B -m ci.github_pilot --pr "$PR_NUMBER" --work-dir "$NEW_EXTERNAL_JOB_DIR" \
  --publish --app-id "$APP_ID" --app-key "$APP_KEY_PATH"
```

The controller mints a short-lived repository-scoped token and verifies the installation scope. As an alternative, the owner can supply an existing scoped installation token using `PSTACK_PUBLISH_TOKEN`. The controller posts pending status against the exact head, runs the checks itself using a fresh checkout and plan, rereads the PR before success, and publishes success only when the base and head still match and all checks passed. Failures produce a failure status, and a cancelled run may leave pending status. Keep the approved controller, private key and publisher account under independent control. Candidate agents must lack credentials to alter them or administer the target repository.

## Bootstrap and real merge test

1. Review and merge the bootstrap CI PR into `develop`. Create `pstack-pilot` at the approved develop SHA. Only the pilot branch is subject to the temporary protection exercises. The workflow is sourced from the default branch, so it must be approved there before the pilot can trigger it.
2. Open a test PR with the broken README link. Run the independent publisher. Require `pstack/verified` from the dedicated App's numeric ID, strict up-to-date status checks, pull requests, administrator enforcement, and no force pushes or deletions. Verify the saved configuration through the repository API. Use zero required approvals initially on this disposable branch to isolate the status gate. Confirm a direct update and the failing merge are blocked by the required status.
3. Fix the link in a new candidate revision. Confirm the old status cannot satisfy the new head; publish fresh success and demonstrate a merge into the disposable pilot branch. Create a candidate that attempts a forbidden workflow or policy edit and verify failure independently. Record actual status, source App, head SHA and merge decisions.
4. Raise the protection to one independent approval, dismiss stale approvals, and require approval of the last push. A separate eligible reviewer must approve a valid PR. Verify that a valid status alone leaves a PR blocked until that review arrives. Keep the pilot protection isolated from `develop` while evaluating it.

The owner-controlled App publisher is separate from the candidate's workflow. The remote branch rule is the enforcement decision; a CI job or local record alone cannot prove that a merge is blocked. The pilot restricts README edits so trusted code and tests cannot be replaced by the candidate. A broader code-change pilot needs additional isolated product tests and protection for changes to verifier policy and test definitions.

## Resume from local preflight

Local Docker preflight completed on 2026-12-20 using image `sha256:b7808660d31093fea16edb532ff22954886bb308fd92f234fef633d1febe2f5e` and the pinned Codex CLI 0.177.3. The logs, disposable Git repositories and exact plans are in `/tmp/pstack-pilot-final-rn19qnqa/`.

| Candidate | Result |
| --- | --- |
| Broken README link | Exit 1; 51 package tests ran, one real link failure; smoke and diff passed. |
| Valid README edit | Exit 0; 51 package tests, smoke and diff passed. Verified snapshot `9a510f2b431bc0d11dea66769f810b3cc7be2906f347bbed9e873af8a2bb87c5`. |
| Policy tampering | Exit 2; rejected by the README-only scope before running the container checks. |

The dedicated App installation (App ID `6306010`) was checked successfully using a short-lived token scoped to `A93MP/portable-pstack` with statuses write and pull requests read. Its private key is in the parent directory of the source checkout, under the owner's control. Keep the key and installation tokens out of Git and Actions secrets. The App credential itself is not needed for the unprivileged workflow.

The owner authorized publishing the bootstrap CI in a PR targeting `develop` for review, then creating protected disposable pilot test PRs. At the pause point no branch protection or remote branch was modified in this milestone. Publish the verified bootstrap candidate, wait for the owner to merge it, then create `pstack-pilot` at the merged develop SHA and follow the real merge test above. The default branch remains outside the authorized protection-change scope. Use the independent publisher rather than reusing the Actions job identity. A dedicated reviewer account is still needed to demonstrate independent approval; the initial status-only tests may proceed on the disposable branch as described above.
