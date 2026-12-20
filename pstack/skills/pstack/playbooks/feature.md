# Feature

1. Trace the affected area and identify its existing contracts and dependencies.
2. Decide the target design before implementation. Define the data shape and ownership boundaries so work can be divided without conflicting edits.
3. Record a short work plan: blocking steps, independent work, shared state that must be serialized, and why the chosen split is safe. Keep inapplicable items with a reason.
4. Implement in small units. Review each diff against the design and verify it on the surface users will use. Check shared primitives across their consumers.
5. For competing viable designs, compare them against explicit criteria before choosing. Surface unresolved product choices that evidence cannot settle.
6. Keep commits ordered and independently understandable. Report what changed, design choices, verification, remaining decisions, and any handoff needed.
