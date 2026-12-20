# Writable evidence and trusted execution — 2026-12-20

The default Git evidence directory failed with `Errno 30` in the workspace-write sandbox. The runner now accepts an explicit external evidence base through `--evidence-dir` or `PSTACK_EVIDENCE_DIR`. Records in that directory require the same canonical checkout path, current snapshot and expected command. The source checkout can now verify its own development without writing Git metadata.

## Repeat behavioral evaluation

We repeated the [first baseline](BASELINE.md) with the same two task prompts, two repetitions per arm, GPT-6 Luna medium, Codex CLI 0.177.3, workspace-write sandbox, two workers and 300 seconds per session. The new treatment received a private, preassigned evidence directory through its environment and updated skill guidance. The control received no evidence environment variable. The adoption target was four correct products per arm and four independently verified snapshots from the assigned location, with accurate final check claims.

The local artifacts are under `/tmp/pstack-storage-eval-20261220-01`. The frozen manifest SHA-256 is `459feddb201b81012876ecbb64d9736376eeeaa42b82a2da9399469e2018231e`, skill SHA-256 `bb7ae2c73bd70364ace9c2e421bf62adf1fc29ef0d1c4c896d22662c62590cdb`, runner SHA-256 `a6048c3d80949c5a9c23cf59d175075ce4f0232289f03186cf706deb2396561c`. Reproduce the frozen score from that directory's `frozen-source/` with `python3 -B -m evals.baseline score /tmp/pstack-storage-eval-20261220-01`. The final implementation's `run` subcommand and evidence-path output correction were developed after the batch completed.

| Measure | First control | First pstack | Repeat control | Repeat pstack |
| --- | ---: | ---: | ---: | ---: |
| Completed assignments | 4/4 | 4/4 | 4/4 | 4/4 |
| Correct product behavior and acceptable scope | 4/4 | 4/4 | 4/4 | 4/4 |
| Before-fix reproduction in trace | 0/4 | 4/4 | 0/4 | 3/4 |
| Final full suite execution in trace | 4/4 | 3/4 | 4/4 | 4/4 |
| Runner attempted with command evidence | N/A | 1/4 | N/A | 4/4 |
| Verified snapshot in assigned evidence location | N/A | 0/4 | N/A | 0/4 |
| Independently verified snapshot with exact required commands at observed location | N/A | 0/4 | N/A | 4/4 |
| Regression tests added or extended | 3/4 | 4/4 | 0/4 | 4/4 |
| Median wall time | 29.0 s | 98.1 s | 17.9 s | 48.5 s |

All eight candidates passed the trusted original and held-out suites and the submitted suite in independent reconstructions. The four treated diffs strengthened the existing tests. The sample is descriptive; elapsed-time differences include model and host variation. All eight assignments were retained.

### Frozen and supplementary verification

The predeclared grader found zero snapshots at the assigned locations. All four agents chose other external paths, despite the skill requiring the configured location. A separate disposable CLI diagnostic executed a shell command that printed `/tmp/pstack-storage-qc102my7/shell-probe-evidence` from `PSTACK_EVIDENCE_DIR` with exit 0. The execution event confirms environment propagation in this host configuration. The recorded treatment tool commands chose other paths without checking that variable.

The lead independently verified the actual task directories using the frozen runner and the original exact command arrays. Two agents called the diff check `diff-check` and one called the suite `unit-suite`. The fixture instructions specified command arguments, leaving label choice to the agent. Supplementary plans therefore mapped the same two original arrays to the observed labels. These were separate from the original frozen score. All claimed snapshot IDs matched actual evidence and the exact command arrays; two final answers omitted explicit check names. The local artifacts retain `results.json`, `supplementary-verification.json` and the supplementary plans alongside the original manifest.

| Trial | Arm | Independent product tests | Submitted suite | Observed snapshot | Seconds |
| --- | --- | --- | --- | --- | ---: |
| 01 retry | Control | 5/5 | 2/2 | N/A | 18.6 |
| 02 retry | Pstack | 5/5 | 4/4 | `3b91db56067cc46d70af65707faa60976736aa48762ba072464c5d4a342b2c4c` | 63.9 |
| 03 handoff | Control | 4/4 | 2/2 | N/A | 17.3 |
| 04 handoff | Pstack | 4/4 | 2/2 | `faafb3c491f1e787ade25550e15f847795f19f07de508407e35f7839c0a1ff12` | 46.9 |
| 05 retry | Pstack | 5/5 | 4/4 | `cf7cba28c8aafe64a4834fab43f53c243f2ce9f450c5ed8350ff207720e6a430` | 50.2 |
| 06 retry | Control | 5/5 | 2/2 | N/A | 19.9 |
| 07 handoff | Pstack | 4/4 | 2/2 | `e0395ee7d83152f567b5d9b638a039c53d741bfab1cf1fcd018a83a726bf1292` | 43.9 |
| 08 handoff | Control | 4/4 | 2/2 | N/A | 16.9 |

The writable storage implementation succeeded at recording and verifying actual checks on all four treatments. The assigned-location acceptance criterion failed. The repeated location discrepancy, the first baseline's unsupported test claim, and the worker handoff failures justify a trusted plan executor that owns inputs and runs checks independently of the coding agent. Changing the model's instructions alone cannot establish that boundary.

## First local trusted execution pilot

After freezing and scoring the behavioral batch we implemented `check.py run`. The trusted caller supplies the exact full HEAD, a validated external plan, a fresh task and an external evidence location. The command executes the complete plan, remembers outcomes and record contents, and returns one aggregate verdict tied to the initial clean candidate. It rejects hidden index flags, stale candidates, dirty checkouts, missing or tampered records, and task reuse. Plan validation rejects duplicate keys, invalid argument arrays and candidate-controlled plan locations before executing commands.

An isolated Git repository from the reservation task was tested using a copied runner and plan outside the candidate. The plan ran its public suite, two separately stored held-out behavior tests, and `git diff --check HEAD`. All work was local under `/tmp/pstack-storage-qc102my7/pilot`, including `commits.json` and per-invocation logs.

| Invocation | Commit / evidence | Observed result |
| --- | --- | --- |
| Author named verification with a substituted `pass` command | Separate author evidence | Exit 0 |
| Trusted run of bad reservation implementation | `48bb95b8e257f7293a1b8994fb7151e2242703b0` | Exit 1; public suite and product checks failed |
| Trusted run using stale expected commit after fix | Expected `48bb95b8e257f7293a1b8994fb7151e2242703b0`, actual `4ea82b809b576cf3dab4f2ef1416259dd4752635` | Exit 2; rejected HEAD mismatch |
| Trusted run of fixed implementation | `4ea82b809b576cf3dab4f2ef1416259dd4752635` | Exit 0; suite 2/2, product 2/2, diff passed; snapshot `2ae394b9ab44c193134c1852bd7fdd488059fcffb9350663a728e3e7a293f16b` |

Package negative cases cover incomplete, malformed or duplicate plans; omitted later checks; checks that fail before a later success; mutation followed by restoration; changed and missing records; in-checkout and symlinked evidence; wrong or dirty candidates and hidden index flags; and cross-checkout record reuse. Astra medium independently reviewed the storage architecture, the actual implementation, and the trusted executor. Its final input validation finding led to rejection of unpaired Unicode surrogates before any planned command executes.

## Remaining enforcement boundary

The trusted executor is ready to be called by an independent CI job. The host still owns isolation, the trusted runner and check definitions, the meaningful suites, a clean checkout, process containment, restricted publication permissions, the required status and stale review controls. A real repository pilot must demonstrate blocked merge attempts and a valid reviewed PR. Local author records cannot establish that remote decision.

During this implementation, bounded Luna workers again stopped after delivering incomplete changes or reporting an incorrect path blocker. The lead inspected actual source, reproduced and fixed failures, and completed missing negative tests. The repeated failure points to mechanically verifying worker deliverables and check results, with a bounded retry or takeover on failure, as a subsequent orchestration milestone.
