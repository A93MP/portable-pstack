import json
import os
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

    def cli(self, *args, env=None):
        child_env = os.environ.copy()
        child_env.pop("PSTACK_EVIDENCE_DIR", None)
        if env:
            child_env.update(env)
        return subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root), *args], cwd=self.root,
                              env=child_env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def evidence_cli(self, base, *args, env=None):
        return self.cli("--evidence-dir", str(base), *args, env=env)

    def record(self, name="unit", *cmd):
        return self.cli("record", "--check", name, "task-1", "--", *(cmd or (sys.executable, "-c", "pass")))

    def test_pass_can_be_verified_against_same_snapshot(self):
        self.assertEqual(self.record().returncode, 0)
        verified = self.cli("verify", "task-1", "--check", "unit")
        self.assertEqual(verified.returncode, 0, verified.stderr)
        self.assertIn("verified snapshot", verified.stdout)

    def test_external_evidence_is_used_for_record_and_verify(self):
        with tempfile.TemporaryDirectory() as external:
            base = Path(external) / "evidence"
            self.assertEqual(self.evidence_cli(base, "record", "--check", "unit", "task-1", "--",
                                               sys.executable, "-c", "pass").returncode, 0)
            self.assertTrue((base / "task-1/unit.json").is_file())
            verified = self.evidence_cli(base, "verify", "task-1", "--check", "unit")
            self.assertEqual(verified.returncode, 0, verified.stderr)
            self.assertIn("evidence directory: " + str(base.resolve()), verified.stdout.splitlines())

    def test_external_evidence_rejects_candidate_directory_and_cli_overrides_environment(self):
        with tempfile.TemporaryDirectory() as external:
            env_base = Path(external) / "env"
            cli_base = Path(external) / "cli"
            result = self.evidence_cli(cli_base, "record", "--check", "unit", "task-1", "--",
                                       sys.executable, "-c", "pass",
                                       env={"PSTACK_EVIDENCE_DIR": str(env_base)})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((cli_base / "task-1/unit.json").exists())
            self.assertFalse(env_base.exists())

        with tempfile.TemporaryDirectory(dir=self.root) as inside:
            result = self.evidence_cli(Path(inside), "record", "--check", "unit", "task-1", "--",
                                       sys.executable, "-c", "pass")
            self.assertNotEqual(result.returncode, 0)

    def test_external_evidence_cannot_be_reused_from_another_checkout(self):
        with tempfile.TemporaryDirectory() as external, tempfile.TemporaryDirectory() as other:
            base = Path(external) / "evidence"
            self.assertEqual(self.evidence_cli(base, "record", "--check", "unit", "task-1", "--",
                                               sys.executable, "-c", "pass").returncode, 0)
            other_root = Path(other)
            subprocess.run(["git", "clone", "-q", str(self.root), str(other_root)], check=True)
            same = subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root), "--evidence-dir",
                                   str(base), "verify", "task-1", "--check", "unit"], cwd=self.root,
                                  text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(same.returncode, 0, same.stderr)
            clone_base = Path(external) / "clone-evidence"
            clone_record = subprocess.run([sys.executable, str(SCRIPT), "--root", str(other_root),
                                           "--evidence-dir", str(clone_base), "record", "--check", "unit",
                                           "task-1", "--", sys.executable, "-c", "pass"], cwd=other_root,
                                          text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(clone_record.returncode, 0, clone_record.stderr)
            original_data = json.loads((base / "task-1/unit.json").read_text())
            clone_data = json.loads((clone_base / "task-1/unit.json").read_text())
            self.assertEqual(original_data["snapshot"], clone_data["snapshot"])
            result = subprocess.run([sys.executable, str(SCRIPT), "--root", str(other_root),
                                     "--evidence-dir", str(base), "verify", "task-1", "--check", "unit"],
                                    cwd=other_root, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertNotEqual(result.returncode, 0)

    def test_environment_base_and_external_failures(self):
        with tempfile.TemporaryDirectory() as external:
            base = Path(external) / "env-base"
            env = {"PSTACK_EVIDENCE_DIR": str(base)}

            def invoke(*args):
                return self.cli(*args, env=env)

            self.assertEqual(invoke("record", "--check", "unit", "task-1", "--", sys.executable, "-c", "assert True").returncode, 0)
            self.assertTrue((base / "task-1/unit.json").exists())
            self.assertEqual(invoke("verify", "task-1", "--check", "unit").returncode, 0)
            wrong = Path(external) / "wrong"
            self.assertNotEqual(self.evidence_cli(wrong, "verify", "task-1", "--check", "unit").returncode, 0)
            self.assertNotEqual(invoke("record", "--check", "unit", "task-1", "--", sys.executable, "-c", "exit(1)").returncode, 0)
            self.assertNotEqual(invoke("verify", "task-1", "--check", "unit").returncode, 0)
            plan = self.root / "external-plan.json"
            plan.write_text(json.dumps({"unit": [sys.executable, "-c", "pass"]}))
            self.assertEqual(invoke("record", "--check", "unit", "task-1", "--", sys.executable, "-c", "assert True").returncode, 0)
            self.assertNotEqual(invoke("verify", "task-1", "--plan", str(plan)).returncode, 0)
            self.assertEqual(invoke("record", "--check", "unit", "task-1", "--", sys.executable, "-c", "pass").returncode, 0)
            self.assertEqual(invoke("verify", "task-1", "--plan", str(plan)).returncode, 0)
            (self.root / "tracked").write_text("stale\n")
            self.assertNotEqual(invoke("verify", "task-1", "--plan", str(plan)).returncode, 0)

    def test_external_evidence_symlinks_are_rejected_or_left_untouched(self):
        with tempfile.TemporaryDirectory() as external:
            base = Path(external) / "base"
            base.mkdir()
            links = []
            try:
                base_link = Path(external) / "base-link"
                base_link.symlink_to(self.root, target_is_directory=True)
                links.append(base_link)
                task_link = Path(external) / "task-link-base"
                task_link.mkdir()
                (task_link / "task-1").symlink_to(self.root, target_is_directory=True)
                links.append(task_link)
            except (OSError, NotImplementedError):
                self.skipTest("directory symlinks are unavailable")
            for candidate in links:
                self.assertNotEqual(self.evidence_cli(candidate, "record", "--check", "unit", "task-1", "--", sys.executable, "-c", "pass").returncode, 0)
            base_parent = self.root.parent
            self.assertNotEqual(self.evidence_cli(base_parent, "record", "--check", "unit", self.root.name, "--", sys.executable, "-c", "pass").returncode, 0)
            result = self.evidence_cli(base, "record", "--check", "unit", "task-1", "--", sys.executable, "-c", "pass")
            self.assertEqual(result.returncode, 0, result.stderr)
            target = base / "task-1/unit.json"
            valid_record = Path(external) / "valid.json"
            target.rename(valid_record)
            target.symlink_to(valid_record)
            self.assertNotEqual(self.evidence_cli(base, "verify", "task-1", "--check", "unit").returncode, 0)
            temp_target = Path(external) / "protected"
            temp_target.write_text("keep")
            (base / "task-1/unit.tmp").symlink_to(temp_target)
            result = self.evidence_cli(base, "record", "--check", "unit", "task-1", "--", sys.executable, "-c", "pass")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(temp_target.read_text(), "keep")
            self.assertFalse(target.is_symlink())
            self.assertTrue(valid_record.is_file())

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
