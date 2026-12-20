## Working on pstack

For engineering tasks, read and follow
pstack/skills/pstack/SKILL.md.

Resolve all references relative to that file.

Use the current source implementation.
Run the package tests and Codex smoke test after changes:

- `python3 -B -m unittest discover -s tests -v`
- `python3 -B tests/codex_smoke.py`
- `git diff --check HEAD`

Use the source check runner for final snapshot verification as described in
the skill. Report verification evidence and remaining gaps.

Keep changes local unless publication is authorized.
