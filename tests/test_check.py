import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "pstack/skills/pstack/scripts/check.py"


class CheckGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        (self.root / "tracked").write_text("base\n")
        self.git("add", "tracked")
        self.git("commit", "-qm", "base")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, stdout=subprocess.PIPE)

    def cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root), *args],
                              cwd=self.root, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def record(self, name="unit", *cmd):
        return self.cli("record", "--check", name, "task-1", "--", *(cmd or (sys.executable, "-c", "pass")))

    def test_pass_can_be_verified_against_same_snapshot(self):
        self.assertEqual(self.record().returncode, 0)
        verified = self.cli("verify", "task-1", "--check", "unit")
        self.assertEqual(verified.returncode, 0, verified.stderr)
        self.assertIn("verified snapshot", verified.stdout)

    def test_changed_worktree_makes_evidence_stale(self):
        self.assertEqual(self.record().returncode, 0)
        (self.root / "tracked").write_text("changed\n")
        self.assertNotEqual(self.cli("verify", "task-1", "--check", "unit").returncode, 0)

    def test_check_mutation_is_rejected(self):
        result = self.record("mutator", sys.executable, "-c", "open('tracked','w').write('bad')")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("mutated", result.stdout)

    def test_failed_or_missing_check_cannot_verify(self):
        self.assertNotEqual(self.record("bad", sys.executable, "-c", "raise SystemExit(4)").returncode, 0)
        self.assertNotEqual(self.cli("verify", "task-1", "--check", "bad").returncode, 0)
        self.assertNotEqual(self.cli("verify", "task-1", "--check", "missing").returncode, 0)

    def test_timeout_and_missing_command_are_failures(self):
        timeout = self.cli("record", "--check", "slow", "--timeout", "0.01", "task-1", "--",
                           sys.executable, "-c", "import time; time.sleep(2)")
        missing = self.record("absent", "/definitely/not/a/command")
        self.assertNotEqual(timeout.returncode, 0)
        self.assertNotEqual(missing.returncode, 0)


    def test_candidate_includes_index_head_and_untracked_content(self):
        new = self.root / "file with spaces"
        new.write_text("before")
        for change in (lambda: new.write_text("after"), lambda: new.chmod(0o755),
                       lambda: self.git("add", "."), lambda: self.git("commit", "-qm", "next")):
            self.assertEqual(self.record().returncode, 0)
            change()
            self.assertNotEqual(self.cli("verify", "task-1", "--check", "unit").returncode, 0)

    def test_latest_failure_and_incomplete_set_block_verification(self):
        self.assertEqual(self.record().returncode, 0)
        args = ("verify", "task-1", "--check", "unit", "--check", "integration")
        self.assertNotEqual(self.cli(*args).returncode, 0)
        self.assertEqual(self.record("integration").returncode, 0)
        self.assertEqual(self.cli(*args).returncode, 0)
        self.assertNotEqual(self.record("unit", sys.executable, "-c", "exit(1)").returncode, 0)
        self.assertNotEqual(self.cli(*args).returncode, 0)

    def test_plan_rejects_substituted_command_and_missing_checks(self):
        plan = self.root / "plan.json"
        expected = [sys.executable, "-c", "assert 2 + 2 == 4"]
        plan.write_text(json.dumps({"unit": expected, "integration": expected}))
        verify = ("verify", "task-1", "--plan", str(plan))
        self.assertEqual(self.record("unit", *expected).returncode, 0)
        self.assertEqual(self.cli(*verify).returncode, 1)
        self.assertEqual(self.record("integration", *expected).returncode, 0)
        self.assertEqual(self.cli(*verify).returncode, 0)
        self.assertEqual(self.record("unit").returncode, 0)
        self.assertEqual(self.cli(*verify).returncode, 1)
        plan.write_text("{}")
        self.assertEqual(self.cli(*verify).returncode, 2)

    def test_output_is_visible_but_absent_from_record(self):
        proc = self.record("unit", sys.executable, "-c", "print('private example')")
        self.assertIn("private example", proc.stdout)
        record = self.root / ".git/pstack/task-1/unit.json"
        self.assertNotIn("private example", record.read_text())
        record.write_text("[]")
        self.assertEqual(self.cli("verify", "task-1", "--check", "unit").returncode, 1)

    def test_unsafe_names_and_empty_verification_are_rejected(self):
        self.assertEqual(self.record("../oops").returncode, 2)
        self.assertEqual(self.cli("verify", "../task", "--check", "unit").returncode, 2)
        self.assertEqual(self.cli("verify", "task-1").returncode, 2)


if __name__ == "__main__":
    unittest.main()
