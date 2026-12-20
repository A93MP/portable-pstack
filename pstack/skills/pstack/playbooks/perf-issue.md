# Performance issue

1. Capture a baseline on the affected surface and workload. Check that the measurement is repeatable and representative before drawing conclusions.
2. Trace the relevant code to form a mechanism-based hypothesis. Consider, in order, eliminating unused work, avoiding repeated work, doing less, delaying it, moving it off the critical path, parallelizing safely, or reducing its cost. Stop once the target is met.
3. Make one evidence-based change at a time. Capture the same measure afterward and compare artifacts. If the result is noisy, inconclusive, or from the wrong surface, do not claim a win.
4. Keep a change only when the improvement exceeds measurement noise and behavior remains correct. Record the measurement with the review.
5. Report baseline, final value, delta, workload, and artifact locations.
