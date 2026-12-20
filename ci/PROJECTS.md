# Reuse independent verification in another repository

Pstack's owner-managed project profile describes a GitHub repository, target branch, approved target bootstrap commit, approved pstack controller commit, dedicated App ID, immutable locally prepared Docker image, exact editable existing files, and named check commands. The profile lives outside both checkouts. Its derived required status context incorporates the complete policy, so a change to the checks, scope, App, controller or image requires a new context and an updated branch rule.

## Prepare a project

Choose meaningful, offline-capable checks against the actual product. The example uses a Python script that asserts application behavior; the command arrays must report errors and empty or inconclusive results as failures. Keep test definitions, instructions and policy outside the permitted editable files. Prepare a credential-free Docker tool image with the required dependencies and obtain its immutable ID using `docker image inspect --format '{{.Id}}' IMAGE`. Each check starts in a separate container with a read-only candidate checkout, disabled network, dropped capabilities, temporary writable `/tmp`, and no owner credential or policy mount. The owner must use fresh disposable credential-free checkouts and an image containing no secrets. Generic verification rejects ignored files, declared image volumes and mutable image tags. The independent job controls the exact commands and execution environment.

From the trusted pstack checkout, save the required project commands in a JSON plan.

```json
{
  "product": ["python3", "-B", "tests/product.py"]
}
```

Install pstack and the advisory author plan into the target repository before approving its baseline.

```sh
python3 install.py /path/to/target --opt-in --plan /trusted/checks.json
```

Review and commit the installation, protected tests and other necessary files on the target branch. From a clean approved target checkout, generate the external policy bundle. Substitute the actual GitHub repository, branch, App ID, image ID, permitted files and approved full pstack controller commit ID.

```sh
python3 -B -m ci.project_profile create /path/to/target /trusted/target-policy \
  --repository owner/project --branch develop \
  --controller "$APPROVED_PSTACK_COMMIT" --app-id "$APP_ID" \
  --image "$IMAGE_ID" --allow-file src/application.py --plan /trusted/checks.json
```

This produces `profile.json`, `checks.json`, `branch-protection.json` and `ruleset.json` in a new directory outside the checkouts. The profile supports existing regular nonexecutable files only, with repeated `--allow-file` entries. Additions, deletions, renames, mode or symlink changes and unlisted paths fail closed. Git controls, workflow files, `.pstack`, `.agents` and `AGENTS.md` are excluded from the editable scope. Changes to trusted code, tests or policy require a separately approved new bootstrap and profile. Scope is checked both between the approved bootstrap and current base, and between base and candidate head.

The repository copy of the check plan is for authors. The independent job uses the original external profile. Generated branch protections and rulesets are local, reviewable API payloads; the generator does not contact GitHub or modify an existing repository's rules. The payloads require the dedicated App-pinned strict status, one independent approval, approval after the latest push, stale dismissal, and no ruleset bypass. Review existing settings and apply the payloads only to the intended repository and target; seed and verify the App status before enabling it as a required context. The accepted format comes from the live pilot.

## Execute independently

For local preflight of a committed candidate in a fresh disposable checkout:

```sh
python3 -B -m ci.project_verify --profile /trusted/target-policy/profile.json \
  --candidate /path/to/disposable-candidate --base "$BASE_SHA" \
  --head "$HEAD_SHA" --work-dir /tmp/new-job-directory
```

The independent executor adds its own `pstack-diff` check of the actual base-to-head diff. Local preflight exercises the profile and exact candidate without publishing a status. The profile's approved controller commit is enforced by the GitHub publishing path.

For a live public GitHub PR, run the generic controller from the clean pstack checkout at the profile's approved controller commit. The profile binds the repository and branch; the live PR's base and head must match and descend from the approved bootstrap. To verify without publishing, omit `--publish` and `--app-key`. For the independently controlled publisher:

```sh
python3 -B -m ci.github_project --profile /trusted/target-policy/profile.json \
  --pr "$PR_NUMBER" --work-dir /tmp/new-publisher-job \
  --publish --app-key "$APP_KEY_PATH"
```

The controller mints an installation token for the exact configured App and checks its repository scope. Its key is outside the controller and candidate, and the token is not passed into the checks. The host posts pending, executes the trusted plan and rereads the PR before posting success to the exact head and policy context. Failure, cancellation or changed PR state cannot produce a new successful verdict. The repository host must independently enforce the required status source and review rules. This setup targets public GitHub repositories with an independently controlled publisher; the core Python snapshot runner remains vendor-independent.

## Local integration evidence

On 2026-12-20 two independent disposable Git repositories were installed with `--opt-in --plan`, committed and configured using the same profile generator. They used different repository names, branches, App IDs, check commands and allowlists. Both were verified with the approved immutable Docker image `sha256:b7808660d31093fea16edb532ff22954886bb308fd92f234fef633d1febe2f5e`.

| Fixture | Independent result |
| --- | --- |
| Documentation repository, valid README change | Exit 0; `links` and `pstack-diff` passed. Snapshot `9687ff5ab9f5db98ffac172d199d509608e37aea3e5adcb2021bddb9b25775c9`. |
| Documentation repository, bad README change | Exit 1; protected link check failed. |
| Calculator repository, correct application fix | Exit 0; `product` and `pstack-diff` passed. Snapshot `df4fb9465ae85e7b62fe97fe23305ca0e42290322cff7eeb05379d046416e98e`. The protected product script asserted actual subprocess output and confirmed the candidate source could not be written. |
| Calculator repository, wrong application output | Exit 1; protected product check failed. |
| Calculator repository, application exits successfully without required output | Exit 1; protected product check failed. |
| Calculator checkout containing an ignored `.env` fixture | Exit 2 before creating a container plan. |

Local run artifacts are under `/tmp/pstack-project-profile-agffhbjy`, including `cases.json`, `results.json`, exact profiles, generated protection payloads and check records. Unit tests cover wrong repository/branch/controller, stale or forbidden changes, immutable context, missing or invalid policy, publisher scope, failed and changed candidates. GPT-6.3 Astra independently reviewed the architecture and implementation. As with the narrow pilot, the trusted plan and tests must establish meaningful product correctness; the execution mechanism cannot establish that an arbitrary command's zero exit corresponds to a meaningful test.

## Resume point

The reusable profile generator and generic verifier are implemented and preflighted. No new remote repository or protection settings have been modified. The existing `pstack-pilot` remains protected and PR #5 remains an independent-approval test. The next milestone is exercising the generic profile and generated protection settings on an approved second repository, then improving the project setup automation for existing rules and expanding the allowed change scope. Retain the distinct controller, App and review ownership when granting publication permission. Mechanical delegated-agent completion and persistent CI supervision remain separate work.
