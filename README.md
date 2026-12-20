# pstack for Codex

A portable adaptation of Lauren Tan’s MIT-licensed pstack. One skill routes to [22 playbooks](pstack/skills/pstack/SKILL.md#route-by-the-question) and [the 60 original skill names](pstack/skills/pstack/index.md). The workflow defines success up front, checks observable behavior, reviews the diff and records which tests passed on the final checkout.

## Enable it in one repository

Run from this directory with Python 3.9+ and Git. Substitute your project path.

```sh
python3 install.py --opt-in /path/to/repository
```

This copies the skill into `.agents/skills/pstack/` and appends [the workflow](AGENTS.snippet.md) to the root `AGENTS.md`. Review the changes and start a fresh Codex session in that project. Omit `--opt-in` for manual use only. Repeating the same install is safe. If the installed copy differs, the installer stops so you can review local customizations. For removal, remove the installed copy and only the pstack section from the instructions.

With `--plan /trusted/checks.json`, the installer also copies a validated author check plan into `.pstack/checks.json`. Review and commit that configuration with the project. Independent verification uses the owner's external copy.

Try a task in a disposable branch first.

```text
$pstack Fix the duplicate order after a retry. Show the failing case first.
$pstack interrogate the current branch. Report only reproducible findings.
$pstack Resume the migration from the last handoff and verify the next phase.
```

For a manual plugin installation instead of a repository copy, run the following from this directory. Keep this local marketplace available. Choose one installation method per project to avoid duplicate skills.

```sh
codex plugin marketplace add "$PWD"
codex plugin add pstack@pstack-local
```

For other agents, point the project’s instruction file at [SKILL.md](pstack/skills/pstack/SKILL.md) and keep its sibling files together. The Markdown and Python work independently of the Codex manifest. Only the Codex adapter was tested.

## Set delivery boundaries

With explicit permission for the repository, the workflow commits the task changes, verifies the final commit, pushes a task branch and opens or updates the PR. Otherwise it leaves the work local. Merge, deploy and destructive operations require separate authority. Repository opt-in alone grants no publication rights.

A project owner can add a scoped rule like the following to their trusted instructions after replacing the example names.

> For implementation tasks in acme/store, you may commit task-owned changes, push branches under agent/ to acme/store and open or update PRs targeting develop. Require the unit suite, checkout smoke test and independent review. Leave merging to maintainers.

## Check the evidence

Run from the target Git root. For example, on a Python project with unittest discovery:

```sh
gate=.agents/skills/pstack/scripts/check.py
python3 "$gate" record --check suite --timeout 300 order-17 -- python3 -m unittest discover
python3 "$gate" record --check diff order-17 -- git diff --check HEAD
python3 "$gate" verify order-17 --check suite --check diff
```

A successful verification prints a snapshot ID. Use a new task ID for each run. Run checks sequentially in a checkout with one writer. The latest result per name lives under the Git directory in `pstack/<task>/`. Output streams to the terminal. The record stores status, timing, a command digest and snapshot IDs. Keep credentials out of arguments and logs.

When Git metadata is read-only, use a fresh, writable directory outside the checkout for the entire task:

```sh
evidence=$(python3 -c 'import tempfile; print(tempfile.mkdtemp(prefix="pstack-"))')
python3 "$gate" --evidence-dir "$evidence" record --check suite order-17 -- python3 -m unittest discover
python3 "$gate" --evidence-dir "$evidence" record --check diff order-17 -- git diff --check HEAD
python3 "$gate" --evidence-dir "$evidence" verify order-17 --check suite --check diff
```

The host can set `PSTACK_EVIDENCE_DIR` to the same absolute directory for all invocations. The explicit `--evidence-dir` option overrides it and goes before `record` or `verify`. Records live at `<directory>/<task>/<check>.json` and are bound to the canonical checkout path as well as the snapshot. Moving the checkout or changing the evidence location requires recording and verifying again. Retain the directory path with the task handoff. A temporary directory's lifetime depends on the environment.

For stronger coverage, put a plan in a trusted location before work starts. Compare against a copy the implementing agent cannot edit. The plan maps each required name to its exact argument list.

```json
{
  "suite": ["python3", "-m", "unittest", "discover"],
  "diff": ["git", "diff", "--check", "HEAD"]
}
```

Use `python3 "$gate" verify order-17 --plan /trusted/checks.json` after recording, with the same evidence location selected above. This rejects missing checks and substituted commands. Named verification alone checks only the names supplied. Pick a diff range against the intended base when reviewing committed changes.

## Execute a trusted plan independently

An independent CI job can use `run` to execute every command itself against a clean candidate checkout. The job supplies the full expected commit ID, an external copy of the runner and trusted plan, an external evidence directory, and a fresh task ID.

```sh
python3 /trusted/pstack/check.py --evidence-dir /job/evidence run job-42 \
  --commit "$EXPECTED_HEAD" --plan /trusted/checks.json
```

The runner validates the complete plan before starting checks. It requires the exact HEAD, a clean full checkout, and a previously unused task directory. It runs each check sequentially, retains the result of each execution, and verifies that the final snapshot and all plan records match. A failed check, mutation, altered evidence, missing result, or stale candidate produces a nonzero exit. `--timeout` sets the timeout per command. A successful run prints the verified snapshot and commit ID.

The independent job must control the checkout, plan, verifier, subprocess permissions and final required CI status. Tests must exercise meaningful behavior and report failures, including skipped or empty required suites. The host must isolate candidate code, protect the trusted plan and runner from its writes, and withhold publication credentials from the checking process. Configure branch protection and review policies through the repository host. The local `run` command supplies the aggregate check result for that boundary.

See the [repository-specific GitHub pilot](ci/PILOT.md) for a narrow first enforcement experiment with a separate status-publishing App and a protected disposable branch.

For other repositories, follow the [reusable project profile setup](ci/PROJECTS.md) to generate owner-controlled checks and protection settings and run the generic independent verifier.

**Trust boundary.** The runner compares HEAD, staged entries, tracked and nonignored untracked file contents, modes and symlink targets before and after each command. A changed snapshot invalidates results. It reads all those files on each pass, so large checkouts cost more. It needs a Git baseline and writable evidence directory. Populated submodules and special files are unsupported. Ignored build products, environment changes, external services and transient changes between snapshots remain outside coverage.

Local records are editable. A model can skip instructions, and a passing test can miss a defect. For consequential changes, require independently controlled CI on the PR head, protect the target branch and run the actual user flow. Treat the local handoff as evidence to check. The skill does not install hooks, enforce branch protection or run a background service.

## Validate this package

```sh
python3 -B -m unittest discover -s tests -v
python3 -B tests/codex_smoke.py
```

The smoke test uses a temporary Codex home, installs the local plugin, and queries Codex skill discovery in a disposable Git repository. It requires the Codex CLI. No model request or PR is needed.

## What carried over

The [skill index](pstack/skills/pstack/index.md) maps the source to condensed instructions. The 24 principles live in one reference. Setup uses host capabilities and project checks. Audit uses a local decision trail. Upstream model presets, vendor-specific agents, transcript crawlers, media generators, watchers and hosted automations are outside this port.

A light review of neighboring plugins informed the workflow. Agent Compatibility checks whether startup instructions actually work. Orchestrate isolates worker ownership. Thermos separates correctness review from code quality. Ralph Loop makes the stopping condition explicit. Cursor Team Kit exercises real interfaces. These ideas are integrated into pstack without installing those plugins.

Adapted from `plugins-main/plugins-main/pstack`. See [the MIT license](pstack/LICENSE).
