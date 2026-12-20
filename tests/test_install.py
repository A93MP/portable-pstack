import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InstallTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.repo = Path(work.name)
        self.instructions = self.repo / "AGENTS.md"
        self.skill = self.repo / ".agents/skills/pstack/SKILL.md"

    def install(self, *args):
        return subprocess.run([sys.executable, ROOT / "install.py", self.repo, *args],
                              capture_output=True, text=True)

    def test_manual_then_opt_in_preserves_existing_rules(self):
        self.instructions.write_bytes(b"Project rules")
        self.assertEqual(self.install().returncode, 0)
        self.assertTrue(self.skill.is_file())
        self.assertEqual(self.instructions.read_bytes(), b"Project rules")
        for _ in range(2):
            self.assertEqual(self.install("--opt-in").returncode, 0)
        rules = self.instructions.read_text()
        self.assertTrue(rules.startswith("Project rules\n"))
        self.assertEqual(rules.count("## pstack workflow"), 1)

    def test_local_changes_survive(self):
        self.assertEqual(self.install().returncode, 0)
        self.skill.write_text("custom")
        self.assertNotEqual(self.install("--opt-in").returncode, 0)
        self.assertEqual(self.skill.read_text(), "custom")
        self.assertFalse(self.instructions.exists())

    def test_owner_plan_install_is_idempotent(self):
        plan = self.repo / "owner-plan.json"
        plan.write_text(json.dumps({"suite": ["python3", "-m", "unittest", "discover"]}))
        local = self.repo / ".pstack/checks.json"
        for _ in range(2):
            result = self.install("--opt-in", "--plan", str(plan))
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(local.read_text()), json.loads(plan.read_text()))
        self.assertEqual(self.instructions.read_text().count("## pstack workflow"), 1)
        local.write_text('{"suite":["python3","-c","pass"]}')
        self.assertNotEqual(self.install("--opt-in", "--plan", str(plan)).returncode, 0)
        self.assertEqual(local.read_text(), '{"suite":["python3","-c","pass"]}')

    def test_invalid_plan_does_not_install_skill_or_instructions(self):
        plan = self.repo / "bad-plan.json"
        plan.write_text('{"suite":[],"suite":["false"]}')
        self.assertNotEqual(self.install("--opt-in", "--plan", str(plan)).returncode, 0)
        self.assertFalse(self.skill.exists())
        self.assertFalse(self.instructions.exists())
        self.assertFalse((self.repo / ".pstack").exists())

    def test_plan_symlink_is_rejected(self):
        plan = self.repo / "owner-plan.json"
        plan.write_text('{"suite":["python3","-m","unittest"]}')
        with tempfile.TemporaryDirectory() as external:
            try:
                (self.repo / ".pstack").symlink_to(external, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("symlink creation unavailable")
            self.assertNotEqual(self.install("--opt-in", "--plan", str(plan)).returncode, 0)
            self.assertFalse((Path(external) / "checks.json").exists())
            self.assertFalse(self.skill.exists())
