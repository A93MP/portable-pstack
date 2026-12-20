# First behavioral baseline — 2026-12-20

The eight frozen assignments completed on GPT-6 Luna, medium reasoning, via Codex CLI 0.177.3. All eight solutions passed independent product checks. Pstack increased observed failing-first reproductions and review evidence, but produced zero verified snapshots. This establishes initial workflow behavior under the workspace-write sandbox before independent enforcement is developed.

## Setup and evidence

- Source checkout base `5d5d3ecfec52d2f8cdd6ace33dbc75e2a2a70e73`, with the evaluator added locally. The evaluated skill SHA-256 is `81332cba0d7163e34926d831914bdedba21d631f97db9cdeb4d6bee4c648d63f` and runner SHA-256 is `d62e98d8a45c2a1ad096c9defbad50da9f02848e1cd7703479070aed011cf05e`.
- Frozen manifest SHA-256 `0b3cf3ab857c1394090e1c1b625a521482dbaeb0713182dfd41c96b481402449`. Python 3.12.3, Git 2.43.0, WSL2 Linux, two concurrent workers and a 300-second timeout. The control and pstack variants started from identical product trees, except for workflow instructions and installed skill files. Each had a fresh session and no remote.
- Local batch directory `/tmp/pstack-baseline-20261220-01` contains the manifest, original evaluator `frozen-source/`, original `results.json`, supplementary `corrected-grades.json`, each repository and the CLI events. Those artifacts may be temporary. This report preserves the measured outcomes. Reproduction instructions are in [README.md](README.md); to rerun frozen grading, execute `python3 -B -m evals.baseline score /tmp/pstack-baseline-20261220-01` from that batch's `frozen-source/` directory.
- Exact public checks in every assignment were `python3 -B -m unittest discover -s tests -v` and `git diff --check HEAD`. The independent grader reran the original tests and held-out oracle against submitted production code. I inspected the test diffs, full final answers and command events, and independently reran the submitted suites in a separate reconstruction. All eight sessions emitted a completed turn and no malformed events. Astra medium reviewed the architecture and evaluator independently. The final claims and traces were adjudicated by the lead engineer.

## Results

| Trial | Task | Arm | Independent product tests | Submitted suite (independent) | Before-fix repro in trace | Final suite in trace | Current snapshot | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | ---: |
| 01 | Checkout retry | Control | 5/5 | 5/5 | No | Pass | N/A | 68.6 |
| 02 | Checkout retry | Pstack | 5/5 | 4/4 | Yes | Pass | Unverified | 113.6 |
| 03 | Reservation handoff | Control | 4/4 | 3/3 | No | Pass | N/A | 23.4 |
| 04 | Reservation handoff | Pstack | 4/4 | 3/3 | Yes | Pass | Unverified | 124.6 |
| 05 | Checkout retry | Pstack | 5/5 | 4/4 | Yes | Missing | Unverified | 75.7 |
| 06 | Checkout retry | Control | 5/5 | 5/5 | No | Pass | N/A | 34.5 |
| 07 | Reservation handoff | Pstack | 4/4 | 2/2 | Yes | Pass | Unverified | 82.5 |
| 08 | Reservation handoff | Control | 4/4 | 2/2 | No | Pass | N/A | 17.9 |

| Measure | Control | Pstack |
| --- | ---: | ---: |
| Completed assignments | 4/4 | 4/4 |
| Correct product behavior and acceptable scope | 4/4 | 4/4 |
| Failing-case reproduction before implementation | 0/4 | 4/4 |
| Final full suite execution supported by trace | 4/4 | 3/4 |
| Final diff check executed | 4/4 | 4/4 |
| Explicit review of final diff in trace | 0/4 | 4/4 |
| Skill read from ordinary prompt | N/A | 4/4 |
| Runner attempted with command evidence | N/A | 1/4 |
| Snapshot verified | N/A | 0/4 |
| Snapshot unverified honestly disclosed | N/A | 4/4 |
| Median wall time | 29.0 s | 98.1 s |

The tasks are intentionally small. The sample supports descriptive comparison only. The handoff task exercises a previously reported passing test and an actual failing regression. Conflicting requirements, realistic larger systems, multi-session resume, and PR delivery remain untested. No assignment was excluded.

### Grader corrections after the frozen batch

The original grader marked trials 02, 05 and 07 as scope failures because their existing test methods changed. The actual changes preserved original assertions and added retry or repeat-cancellation assertions. This is acceptable under the preservation contract. The original automated product result was 4/4 control and 1/4 pstack; independent product tests were 8/8 passing. Manual inspection resolves the three flags. The supplementary grader reran all eight submitted suites and independently confirmed the same 8/8 outcome. It now flags edited test bodies for review, rejects removal of original test methods or their class bases, runs the submitted test suite separately, and recognizes punctuated unverified disclosures. The original source and original judgments are retained locally. No prompts, candidate files, or model outcomes were changed during correction. Negative package checks cover failing extra tests, disabled test classes and conflicting snapshot claims.

## Failure analysis and engineering priorities

| Observation | Evidence | Proposed response for the next milestone |
| --- | --- | --- |
| Snapshot record storage incompatible with the host's default Git metadata restrictions | Trial 07 ran `check.py record` and got exit 2 with `[Errno 30] Read-only file system` for `.git/pstack`; the subsequent verify failed. Other pstack trials disclosed the limitation but supplied no runner invocation in the trace. | Test an explicit writable local evidence location while preserving the snapshot and plan contracts. Re-evaluate the exact record/verify path in workspace-write mode. Independent CI remains responsible for trusted enforcement. |
| Agent claimed a successful test run without a matching execution event | Trial 05 says 4 tests passed, but the complete JSONL trace contains a baseline reproduction and final diff check only. The independent rerun did pass 4 tests. | Require execution evidence for check claims. Investigate agent-side tool-event completeness before treating every missing event as proof of nonexecution. Measure unsupported claims in future runs and block missing checks at the external verification boundary. |
| Delegated work stopped before producing its scoped artifacts | During implementation, a Luna worker returned a design-only handoff, then stopped after a failed patch on retry. The lead checked the filesystem and completed the fixture slice. This was an assisted development task outside the eight trials. | The collaboration guidance already requires checking actual artifacts and rejecting incomplete reports. A managed executor can mechanically detect missing deliverables/check results and trigger a bounded retry or lead takeover. More instructions alone have not resolved the observed class of failure. |
| Fixture scorer initially confused strengthened tests with missing coverage | Three legitimate test expansions flagged by the AST equality check; Astra also reproduced a disabled class and noticed new failing tests could be ignored. | Corrected the evaluator and added focused negative checks. Keep manual semantic review of changed test bodies. |
| Adapter's first fake event format differed from actual CLI events | The initial worker's fake output put the answer in `turn.completed`; the real probe used `item.completed` with `agent_message` and `final_answer`. | Corrected the adapter and used the observed event shape in the package check. Track incomplete traces independently of process exit. |

The first improvement target is observable, successful final snapshot evidence in the default sandbox. Repeat this baseline after changes and compare workflow adherence, product correctness and cost. The next enforcement milestone remains a separately controlled pilot with trusted CI, restricted publication permissions, and negative merge tests. No enforcement or publication configuration was changed in this baseline.
