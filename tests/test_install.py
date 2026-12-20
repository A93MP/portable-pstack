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
