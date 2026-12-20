# Ship verified changes

1. Verify each review independently at a named revision. An independent reviewer should exercise the behavior as a user would and inspect the change. Passing automation alone is not a behavior verdict.
2. For dependent changes, land only the contiguous verified sequence from its base. An independent change may proceed separately after a fresh check against the intended base.
3. Confirm each verdict still applies to the current patch. A changed patch or behavior requires fresh verification; noise in generated output must be identified and explained.
4. Land one change at a time, bottom-up. Confirm the resulting state and target branch from the review record. A queued or auto-merge request is not a completed merge.
5. Update dependent changes only as needed after a base lands. Recheck their patch and required checks before landing. Avoid unrelated edits while merges are in progress.
6. Stop at the highest verified change. Report the verified sequence, revisions, reviewers, checks, what landed, and the next gap.
