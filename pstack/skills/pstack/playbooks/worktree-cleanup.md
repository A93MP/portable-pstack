# Worktree and simulator cleanup

Cleanup can destroy local user data. Treat classifications as leads, not authorization.

1. Record disk usage and enumerate worktrees from the version control system. For each, inspect size, age, base, merge state, uncommitted and untracked files, review state, and recent use.
2. Confirm active and pinned sessions before removal. If use is uncertain, hold the candidate and investigate its owner and recent work.
3. Show tracked changes before any removal and get a decision. Name untracked files before removing scratch work. Do not delete work in use.
4. Remove only candidates confirmed as merged, clean, and unused. Re-list worktrees and measure disk usage afterward.
5. Treat simulators, runtimes, and caches the same way: identify the specific space they use and clear only items not marked to keep.
6. Report space before and after, items removed, and held candidates with the reason each was kept.
