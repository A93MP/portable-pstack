# Metric improvement loop

Use this for sustained improvement of one measurable result. For a single issue, use a focused fix workflow.

1. Reproduce the reported workload. Name the metric, better direction, target, minimum number of attempts, and stopping rule.
2. Build a repeatable measurement that distinguishes realistic workloads and reports errors and work completed. Check its sensitivity and noise, then freeze it. Record the baseline and a passing correctness gate.
3. Keep a decision log with each attempt's hypothesis, change, before and after measures, gate result, and keep or revert decision.
4. Try one mechanism at a time. Measure before and after with the frozen method and run the correctness gate. Keep only changes whose improvement exceeds noise without breaking behavior; revert the rest.
5. Continue past plateaus while worthwhile hypotheses remain. Stop when the target and minimum attempts are met, marginal work is no longer worthwhile, or a concrete blocker remains. Do not weaken the stopping rule.
6. Report baseline, final result, change per iteration, log location, and the next useful experiment.
