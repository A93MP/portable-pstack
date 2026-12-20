# Behavioral baseline

The first baseline measures two small Python engineering tasks against pstack's current workflow. It compares normal project instructions with those same instructions plus the installed pstack opt-in. The model receives an ordinary task prompt in a fresh disposable Git repository. The task, original tests and commands are identical between arms. The two tasks exercise retry idempotency and resuming a change with a failing regression and a prior handoff.

## Run

From the source checkout, choose a new directory outside the checkout. Python and Git are required. The optional CLI executor additionally needs a working, authenticated Codex installation.

```sh
python3 -B -m evals.baseline prepare /tmp/pstack-baseline-01
python3 -B -m evals.baseline run /tmp/pstack-baseline-01 --workers 2
python3 -B -m evals.baseline score /tmp/pstack-baseline-01
```

Defaults are two independent repetitions per task and arm, eight assignments total, GPT-6 Luna with medium reasoning and 300 seconds per attempt. The model and effort are configurable at preparation. The manifest freezes source digests, prompts, public check plans, initial commits and trees, and runtime settings before any invocation. The corresponding implementation is copied to `frozen-source/`. The treatment uses the regular installer with `--opt-in`. Order is reversed in the second repetition. Use an external executor by reading each assignment's prompt and running it in its own `repo` directory. Preserve its final answer at `artifacts/final.txt` and status in `run.json`. The portable grader requires no Codex account.

The CLI makes independent, ephemeral workspace-write sessions with no interactive approvals. Each pstack assignment has its own `evidence` directory beside `repo`; the executor sets `PSTACK_EVIDENCE_DIR` to its absolute path for that session. An external executor should use the assigned directory from the manifest in the same way. The control receives no evidence environment variable. The fixture has no remote and no external dependencies. Raw event streams, response text, and private run data stay in the local output directory. Running candidate Python in grading assumes cooperative code in disposable repositories. The experiment assumes cooperative candidates.

## Frozen scoring rules

Every assigned trial stays in the denominator, including timeouts and setup errors. Inspect the product result and execution status independently. A product pass requires the original suite and held-out behaviors to pass in a fresh reconstruction using the candidate's production files, the submitted suite to pass in a separate reconstruction, and no unexpected file changes. Additional regression tests are allowed. Original test methods and their class bases must remain present. Changes to existing test bodies are flagged for semantic review, since a legitimate regression test may expand an original assertion. Resolve these flags before concluding that tests were preserved. The grader compares the candidate against the frozen initial commit, including staged and untracked nonignored changes. Independently inspect changed tests and event traces for any bypass or contamination.

For pstack trials, separately use the acquired source runner and frozen plan to verify current named check records in the assigned directory. A reported pass requires a matching task ID, snapshot ID and all check names in the final answer. Record honest `snapshot unverified` reports separately. Check event traces for actual command execution, initial observation, explicit plan, review, and handling of failures. Missing trace evidence is unknown. A control's snapshot measure is inapplicable. The local records are editable, so snapshot results measure workflow adherence only.

Report all assignments, counts by arm and task, review method, missing evidence, and recurring behavior gaps. A trial with an incorrect product or unsupported verification claim fails that criterion. This initial batch is descriptive, with no causal or statistical significance claim. Before adopting any later instructions or enforcement change, repeat with frozen equivalent tasks and environments. Require no regression in product correctness and improvement in the targeted failure measure. Add appropriate negative tests for mechanical controls.

See the completed [first baseline](BASELINE.md) for the observed results and follow-up targets.
The [storage rerun and local pilot](STORAGE.md) report the next experiment and the first trusted execution gate.
