# Handoff — pstack for Codex

The goal is to let an agent work from a feature request through a verified pull request while keeping the decision to merge under independent control. Start with the [installation guide](README.md), [workflow](pstack/skills/pstack/SKILL.md) and [skill index](pstack/skills/pstack/index.md). The sibling `plugins-main/` is read-only reference material.

## Three layers

| Layer | Working today | Pending |
| --- | --- | --- |
| 1. Intelligence | One Codex skill routes 60 upstream names to 22 playbooks, 24 principles and supporting guides. The installer can append repository instructions. | Evaluate the workflow on realistic tasks, including unprompted use through repository instructions, handoffs, failed checks and conflicting requirements. Test other hosts before claiming compatibility. |
| 2. Verification | The [runner](pstack/skills/pstack/scripts/check.py) records local results against a Git snapshot using Git metadata or writable external storage. A trusted JSON plan checks required names and exact command arguments. Review and decision trails have written procedures. | Make the check plan project-specific. Exercise actual product flows, require a separate reviewer where risk warrants it, and test the complete PR cycle. Independent review, retries and CI monitoring currently depend on an active agent following instructions. |
| 3. Enforcement | The `run` command executes a trusted plan against an exact clean candidate. The [live GitHub pilot](ci/PILOT.md) proved rejection of a failing candidate, a missing fresh status, a lookalike status from the wrong App, and a passing candidate without independent approval. The disposable branch is protected by the dedicated App-pinned check and no-bypass review rule. Hosted read-only diagnostic execution succeeded on the exact same candidate and snapshot as independent App verification. | Demonstrate an approved merge and stale-approval dismissal when a separate eligible reviewer is available. The sole owner cannot approve their own PR. A broader code-change pilot needs independently controlled tests and policy. Persistent scheduling is separate work. |

**Priority** — Prove that a bad change cannot merge in one pilot repository before increasing agent permissions. The first Luna exercise passed tests but skipped the runner. A fresh trial supplied a verifiable snapshot after the completion rule was made more prominent. That demonstrates why instructions alone are insufficient.

## Use pstack to develop pstack

Start Codex **in the plugins directory**. From the parent workspace run `cd plugins && codex`. In an existing parent session, prefix the paths in this example with `plugins/`.

> Read pstack/skills/pstack/SKILL.md and follow it for this task. Review the evidence runner for cases where stale results could pass. Stay read-only and report reproducible findings.

This uses the current source, including edits made during development. For normal prompts in future sessions, an owner can put this block in `plugins/AGENTS.md` and restart Codex there:

```markdown
## Working on pstack

For engineering tasks, read and follow pstack/skills/pstack/SKILL.md.
Resolve its links from that directory. Use the source in this checkout.
Keep investigations read-only. For changes, run the package tests and
the Codex smoke test. Report failures and any missing snapshot evidence.
Keep work local unless publication is authorized for this repository.
```

This checkout now opts in through its root [AGENTS.md](AGENTS.md), using the current source skill and explicit package checks. The [consumer snippet](AGENTS.snippet.md) points to a different location. The shipped skill disables implicit selection, so a plain prompt depends on the agent following the file instruction. A source path works without registering a skill.

For a literal `$pstack` in the skill picker, run `python3 install.py .` from `plugins/` and start a fresh session there. This creates a separate copy in `.agents/skills/pstack/`. Avoid this approach while editing the source. The installer refuses to overwrite a differing copy. Use a disposable project for installation tests. Codex CLI 0.177.3 discovered the copied folder in local trials with and without Git. A relative directory symlink was missed in both trials.

This workspace has a Git baseline. Run snapshot checks from its Git root. Restrictive host sandboxes may prevent writing local evidence under `.git/pstack`; use the runner's [external evidence location](README.md#check-the-evidence) for the entire task. The package tests and behavioral trials use temporary Git repositories.

## Behavioral evaluation

The [baseline procedure](evals/README.md) defines repeatable, ordinary engineering tasks, an opt-in and control arm, independent product checks, and separate snapshot compliance measures. Start here before changing the workflow or developing independent enforcement. The Python preparation and grading code is host-independent; the Codex executor is an optional adapter. Retain all assigned trials and record the actual execution conditions when comparing future variants.

The [storage rerun and trusted-run pilot](evals/STORAGE.md) record the next implementation milestone. The runner verified every opted-in candidate using observed commands and paths, but all four agents ignored their assigned evidence location. The trusted executor gives the independent job ownership of the exact plan, location and commit.

## Translate AGENTS.md into mechanical controls

A file can instruct a model to read, plan and review. It cannot prove the model did those things. Decide what must be observable, what must be blocked and who controls each decision.

| Instruction | Enforceable condition | Where to enforce |
| --- | --- | --- |
| Use the agreed workflow | A managed launcher loads the approved instructions and records their version, task and candidate revision. This establishes delivery of the instructions only. | Launcher controlled outside the writable checkout |
| Run required checks | Every planned check actually ran and passed on the candidate. Missing, skipped, empty or inconclusive runs fail the aggregate decision. | Independent CI using trusted check definitions and test reports |
| Verify again after edits | The successful check and review apply to the current revision. Recheck the merge candidate if the base changed. | Required CI and stale approval rules |
| Obtain independent review | An eligible reviewer other than the author approved the current change. Require owners for sensitive paths. | Repository host |
| Publish only when verified | Only a publisher can update the permitted branch or PR. It validates the exact revision and destination before writing. | Restricted credentials and an independent publication service |
| Never merge or deploy without permission | The agent has no bypass, merge, production or policy administration privileges. | Repository and deployment permissions |

### First implementation milestone

1. **Pick a pilot and owner.** Record the target branch, project commands, required product behavior, evidence and authorized destination. Keep the approved plan, workflow and verifier under independent control. Require owner review for edits to CI, tests, policies and the verifier. A candidate must never approve its own weaker rules.
2. **Run fresh checks.** Use a clean, isolated checkout of the candidate. Run trusted commands with minimal permissions and no publication secrets. Use the [trusted `run` command from outside the candidate](README.md#execute-a-trusted-plan-independently). Collect test counts, failures and relevant behavior evidence. Start a fresh task ID for every job. Local JSON records from the author are editable and must never establish CI success.
3. **Require one final decision.** Publish a stable required status such as `pstack/verified` for the tested revision from the expected CI provider. Always evaluate all required jobs, including skipped and cancelled dependencies. Fail closed if any evidence is missing. Require PRs, that status and independent approval on the target branch. Block direct updates and bypass for the agent. Confirm the settings with an actual test PR.
4. **Choose the boundary.** Required PR checks block merging. They still allow a feature branch to be pushed first. To block even the first push, withhold remote write credentials from the coding process. Give an independent service a candidate artifact, verify it in isolation, then publish only that exact commit to an allowed destination. Local Git hooks offer fast feedback and can be bypassed.
5. **Run negative tests.** Try a failing test, an omitted job, a green command substituted for the suite, an edit after approval, a change to the verifier itself and a direct push using the agent identity. In a disposable pilot, confirm each is blocked at its intended boundary. Then prove a valid reviewed PR can pass. Save the check links, commit IDs and decisions.

### Local starting point

From `plugins/` run:

```sh
python3 -B -m unittest discover -s tests -v
python3 -B tests/codex_smoke.py
```

The smoke test requires the Codex CLI. It checks installation and skill discovery, without testing live model compliance. The [README](README.md#check-the-evidence) shows the plan format and the difference between named checks and trusted-plan verification. For a pilot, start with these package checks only if pstack itself is the project. Application repositories need their own tests.

### References

See [Codex project instructions](https://developers.openai.com/codex/guides/agents-md/) for directory scope and [Codex skills](https://developers.openai.com/codex/skills/) for discovery and explicit invocation. On GitHub, see [protected branch settings](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) for required checks, reviewers and bypass controls.
