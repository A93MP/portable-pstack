# Autopilot: stacked changes

Use the full autopilot workflow, with these changes:

1. Stop when every change is independently verified and its current revision passes required checks. Hand off the stack for review. After handoff, make no changes without renewed authorization.
2. Stack only when an upper change depends on a lower one. Rebase the stack root onto the shared base and each dependent change onto its parent when authorized. A changed lower revision requires updating the dependents.
3. Reuse an earlier verdict only when the patch is unchanged and the verified behavior still applies. Recheck new or altered behavior.
4. Report each change's dependency, revision, verdict, checks, and remaining work. Do not merge.
