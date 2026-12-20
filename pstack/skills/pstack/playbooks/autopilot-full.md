# Autopilot: full

1. Confirm which queued items are in scope. Treat operator-owned or out-of-queue changes as held at merge-ready. A request to describe a plan is not authorization to merge.
2. Assign one accountable owner to each independent change. Keep work recoverable with a current branch, progress record, and pushed checkpoints when authorized. Owners build, verify, and maintain their own changes. Do not write to another owner's branch.
3. Work independently from the shared base unless a real dependency requires a stack. Keep each change small and run relevant checks on each published revision.
4. Have an independent reviewer verify the finished change at its stated revision, including the behavior a user exercises and the diff. Recheck after behavior changes. Minor revisions need focused verification. Block only on evidenced defects, failed gates, or incorrect shipped documentation.
5. Before merge, verify the current revision and checks, inspect intervening base changes for effects on the change, and rerun affected checks. Do not merge without the required operator authorization. Never bypass a forge-enforced approval.
6. Track owners, revisions, checks, verdicts, blockers, and merge state. Probe stalled work and replace an owner only when its work can be safely handed over. A hold is an instruction to stop writes and report status.
7. Report each change's state and evidence, what landed, outstanding decisions, and follow-ups.
