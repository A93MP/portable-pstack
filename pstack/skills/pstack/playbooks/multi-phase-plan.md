# Multi-phase or multi-change plan

1. Skip a separate plan when a small, obvious change fits in one or two files.
2. Settle answerable design questions with a small experiment before planning. Ask only for product or preference decisions that evidence cannot resolve.
3. Write the plan as an ordered checklist. Show dependencies, independent work, base branches, and file ownership. Give each change its own outcome and evidence.
4. For each change, state its prerequisite, files, behavior, expected observation, and verification. Include focused tests, a live scenario with a pass condition, and a performance measure when relevant. Require human review before merging interaction changes.
5. Mark unknowns explicitly. A test pass alone does not establish live behavior or performance.
6. Return the plan location and stop. Execution requires an explicit go.
