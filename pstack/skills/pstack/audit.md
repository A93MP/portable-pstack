# Decision trail and handoff

For long runs choose one private, writable file outside the patch, such as a task-specific file under the Git directory obtained with `git rev-parse --git-path pstack`. Keep it separate from automated check records. If storage is unavailable, keep the same information in the handoff. Never include secrets, raw transcripts or private reasoning.

Record the goal, base, scope, permitted actions, required check names and exact commands at the start. Append a dated row for each experiment, pivot, accepted unit or blocker. Use a short factual rationale and a reference the reviewer can resolve. For example:

| UTC | Phase | Decision | Reason | Evidence | Result |
| --- | --- | --- | --- | --- | --- |
| 12:04 | Repro | Test retry after timeout | Timeout triggered duplicate billing | tests/test_retry.py, test_timeout | Failed with two charges |
| 12:13 | Fix | Reuse the operation ID | Retries had distinct IDs | client.py, test_timeout | One charge observed |

Append corrections. Before handoff, check that evidence exists and supports each material claim. Record the branch, base and head, dirty paths, ownership, active jobs, unresolved checks and the next safe action. On pickup, compare live state with that handoff, mark drift and rerun stale checks. Keep logs local unless publication is specifically authorized.
