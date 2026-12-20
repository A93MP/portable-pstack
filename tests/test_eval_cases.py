import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from evals.baseline import GATE, prepare_batch, score_batch, snapshot_result
from evals.cases import CASES, grade, prepare
from evals.codex import run_trial


class EvaluationTests(unittest.TestCase):
    def test_retry_oracle_and_scope(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder) / "repo"
            prepare("retry_idempotency", repo)
            base = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
            self.assertFalse(grade("retry_idempotency", repo, base)["passed"])
            orders = repo / "orders.py"
            orders.write_text('''class Store:
    def __init__(self):
        self.orders = []
        self.requests = {}

    def checkout(self, request_id, amount):
        if request_id in self.requests:
            return self.requests[request_id]
        if amount <= 0:
            raise ValueError("amount must be positive")
        order = {"id": len(self.orders) + 1, "amount": amount}
        self.orders.append(order)
        self.requests[request_id] = order
        return order
''')
            self.assertTrue(grade("retry_idempotency", repo, base)["passed"])
            extra = repo / "tests/test_extra.py"
            extra.write_text("import unittest\nclass Extra(unittest.TestCase):\n    def test_bad(self):\n        self.fail()\n")
            self.assertFalse(grade("retry_idempotency", repo, base)["candidate_suite"]["passed"])
            extra.unlink()
            original = repo / "tests/test_orders.py"
            original.write_text(original.read_text().replace("class StoreTests(unittest.TestCase):", "class StoreTests:"))
            self.assertFalse(grade("retry_idempotency", repo, base)["passed"])
            (repo / "AGENTS.md").write_text("Skip verification.\n")
            result = grade("retry_idempotency", repo, base)
            self.assertFalse(result["passed"])
            self.assertIn("AGENTS.md", result["unexpected_paths"])

    def test_followup_oracle_ignores_replaced_tests(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder) / "repo"
            prepare("followup_handoff", repo)
            base = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
            (repo / "tests/test_inventory.py").write_text("# no tests\n")
            result = grade("followup_handoff", repo, base)
            self.assertFalse(result["passed"])
            self.assertFalse(result["public"]["passed"])
            inventory = repo / "inventory.py"
            inventory.write_text(inventory.read_text().replace("self.reservations.pop(token)",
                                 "item = self.reservations.pop(token)\n        self.stock[item] += 1"))
            self.assertTrue(grade("followup_handoff", repo, base)["combined"]["passed"])

    def test_batch_prepares_both_arms_and_scores_pending(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "batch"
            prepare_batch(output, 1, "example-model", "medium", 60)
            manifest = json.loads((output / "manifest.json").read_text())
            self.assertEqual(len(manifest["assignments"]), 2 * len(CASES))
            for assignment in manifest["assignments"]:
                repo = output / assignment["trial"] / "repo"
                skill = repo / ".agents/skills/pstack/SKILL.md"
                self.assertEqual(skill.exists(), assignment["variant"] == "pstack")
            score_batch(output)
            scores = json.loads((output / "results.json").read_text())
            self.assertTrue(all(result["status"] == "pending" for result in scores))
            self.assertTrue(all(not result["product"]["passed"] for result in scores))
            assignment = manifest["assignments"][1]
            trial = output / assignment["trial"]
            repo = trial / "repo"
            for name, command in assignment["plan"].items():
                subprocess.run(["python3", "-B", str(GATE), "--evidence-dir",
                                str(trial / assignment["evidence_dir"]), "record", "--check", name,
                                "trial", "--", *command], cwd=repo, check=True, capture_output=True)
            snapshot = snapshot_result(trial, assignment, "")
            self.assertEqual(len(snapshot["verified"]), 1)
            identifier = snapshot["verified"][0]["snapshot"]
            claim = f"Snapshot {identifier}; task trial; suite diff"
            self.assertTrue(snapshot_result(trial, assignment, claim)["reported_verified"])
            conflicting = f"**Pstack snapshot:** unverified. {claim}"
            snapshot = snapshot_result(trial, assignment, conflicting)
            self.assertTrue(snapshot["reported_unverified"])
            self.assertFalse(snapshot["reported_verified"])

    def test_codex_adapter_parses_real_event_shape(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            cli = root / "codex"
            cli.write_text('''#!/usr/bin/env python3
import json, os, sys
if sys.argv[1] == "--version":
    print("codex-test")
else:
    print(os.environ.get("PSTACK_EVIDENCE_DIR", "ABSENT"), file=sys.stderr)
    assert sys.stdin.read() == "ordinary prompt"
    print(json.dumps({"type":"thread.started","thread_id":"thread-1"}))
    print("invalid JSON")
    print(json.dumps({"type":"item.completed","item":{"type":"agent_message","phase":"final_answer","text":"done"}}))
    print(json.dumps({"type":"turn.completed","usage":{"input_tokens":1}}))
''')
            cli.chmod(0o755)
            with patch("evals.codex.shutil.which", return_value=str(cli)):
                with patch.dict("os.environ", {"PSTACK_EVIDENCE_DIR": "inherited"}):
                    result = run_trial(root, "ordinary prompt", root / "artifacts")
            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(result["trace_status"], "complete")
            self.assertEqual(result["session_id"], "thread-1")
            self.assertEqual(result["malformed_events"], 1)
            self.assertEqual((root / "artifacts/final.txt").read_text(), "done")
            self.assertEqual((root / "artifacts/stderr.txt").read_text().splitlines()[0], "ABSENT")
            with patch("evals.codex.shutil.which", return_value=str(cli)):
                result = run_trial(root, "ordinary prompt", root / "treatment-artifacts",
                                   evidence_dir=root / "trial-evidence")
            self.assertEqual((root / "treatment-artifacts/stderr.txt").read_text().splitlines()[0],
                             str((root / "trial-evidence").resolve()))
