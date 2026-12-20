# Verification and investigation

## benchmark-checklist

Name the decision and minimum meaningful effect before measuring. Fix workload, environment, warmup, and sampling. Compare baseline and change under equivalent conditions. Record repetitions, spread, and a bottleneck measured during the run. Confirm the benchmark exercised the intended path and did not measure cache hits, failures, skipped work, or setup. Stop when noise exceeds the effect.

## tdd

Use a failing-first regression test when requested or when the bug has an obvious, cheap test path. Identify intended behavior and the smallest reproduction. Add a focused test that fails for the right reason, make the smallest fix, then rerun it. If test setup is broad, brittle, slow, or unrelated to the bug, use the closest practical executable check instead. Do not weaken assertions to fit a wrong implementation. Report before and after evidence.

## create-verification-skill

Create a reusable procedure when a behavior needs repeatable proof. Define scope, preconditions, exact actions, expected observations, failure signals, cleanup, and report format. Make each check executable and independent of unstated local knowledge. Include a small example and clear pass, issue, or blocked results. Focus on observable behavior.

## maintain-verification-skill

Update verification procedures when behavior or tooling changes. Run against a known-good case and a case that should fail. Remove obsolete steps and preserve the distinction between evidence and assumptions. Success reports name the command or observation.

## create-formal-verification-skill

For properties across a state space, define the model, assumptions, invariants, transition relation, and proof or counterexample procedure. Separate environmental assumptions from properties under test. Include a minimal example and explain counterexamples. Do not claim proof beyond the model's scope.

## maintain-formal-verification-skill

Update formal models when implementation contracts or assumptions change. Check that the model still represents the intended system, rerun the proof, and inspect counterexamples instead of weakening properties to silence them. Record unmodeled behavior and proof scope.

## figure-it-out

Investigate an unfamiliar problem with direct evidence. Reproduce the behavior, inspect actual state and execution, and test hypotheses with observations that distinguish them. Narrow the search as evidence accumulates. Report established facts, uncertainties, and the next useful check.

## how

Explain behavior from the implementation. Trace a representative path from input to output and name important state changes and boundaries. Use a short sequence or diagram when it clarifies the flow. Separate observation from inference and match detail to the question.

## why

Explain rationale from recorded decisions. Read the changes and discussions that introduced the design, then inspect later changes if needed. Cite the record when available. Mark inferences and say what the record does not answer. Code alone does not establish why.

## blast-radius

Before a broad change, trace consumers, data, failure modes, and rollout or rollback paths. Identify the largest plausible impact and checks that bound it. Prefer a narrow rollout and reversible steps where available. A small diff does not imply low risk.
