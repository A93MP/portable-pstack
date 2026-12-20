# Visual parity

1. Capture a baseline before changing implementation. Include relevant states and, when comparing implementations, the target surface. Without a baseline, make no parity claim.
2. Keep the baseline and comparison method fixed. If the baseline itself appears wrong, pause and report the discrepancy rather than altering it to fit.
3. Migrate one component at a time. Complete shared primitives before their consumers.
4. Capture the same states on the same surface and compare images with a diff. Any unexplained nonzero diff fails parity; inspect the changed pixels and repeat after correction.
5. Report components, baseline location, each diff result, unresolved deltas, and remaining work.
