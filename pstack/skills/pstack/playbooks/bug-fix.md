# Bug fix

1. Reproduce the reported failure on the affected surface and record the failing conditions. If direct reproduction is unavailable, state why and try a narrower trigger or diagnostic instrumentation.
2. List plausible causes. Test the split that rules out the most possibilities, using runtime evidence rather than assumptions. Confirm the surviving mechanism before changing behavior.
3. Make the smallest change that addresses the demonstrated cause. Revert changes whose hypothesis is disproved. If the fix crosses a meaningful boundary, settle the design before implementation.
4. Repeat the original reproduction on the same surface. A different surface or inconclusive result does not verify the fix. Add a focused regression check when practical.
5. Report symptom, cause, change, and failing-to-passing evidence. Separate verification from any requested release or merge step.
