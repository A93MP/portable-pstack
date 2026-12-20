import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


RUNNER = Path(__file__).parents[1] / "pstack/skills/pstack/scripts/check.py"


class TrustedRunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()
        self.external = Path(self.tmp.name) / "external"
        self.external.mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        (self.root / "tracked").write_text("base\n")
        self.git("add", "tracked")
        self.git("commit", "-qm", "base")
        self.head = self.git("rev-parse", "HEAD").stdout.strip()
        self.plan = self.external / "plan.json"
        self.write_plan({"one": [sys.executable, "-c", "pass"], "two": [sys.executable, "-c", "pass"]})

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def write_plan(self, value):
        self.plan.write_text(json.dumps(value))

    def run_gate(self, *args, task="task"):
        return subprocess.run([sys.executable, str(RUNNER), "--evidence-dir", str(self.external / "evidence"),
                               "run", task, "--commit", self.head, "--plan", str(self.plan), *args],
                              cwd=self.root, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def test_passes_and_refuses_reuse(self):
        result = self.run_gate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("verified snapshot", result.stdout)
        self.assertIn(self.head, result.stdout)
        evidence = self.external / "evidence/task"
        self.assertEqual({p.name for p in evidence.glob("*.json")}, {"one.json", "two.json"})
        repeated = self.run_gate()
        self.assertNotEqual(repeated.returncode, 0)
        self.assertNotIn("verified snapshot", repeated.stdout)

    def test_commit_and_dirty_checkout_are_rejected(self):
        self.assertNotEqual(self.run_gate("--commit", self.head[:8]).returncode, 0)
        wrong_commit = "0" * len(self.head)
        self.assertNotEqual(self.run_gate("--commit", wrong_commit).returncode, 0)
        (self.root / "tracked").write_text("staged change\n")
        self.assertNotEqual(self.run_gate().returncode, 0)
        self.git("add", "tracked")
        self.assertNotEqual(self.run_gate().returncode, 0)

    def test_untracked_checkout_is_rejected(self):
        (self.root / "untracked").write_text("x")
        self.assertNotEqual(self.run_gate().returncode, 0)

    def test_hidden_index_flags_are_rejected(self):
        self.git("update-index", "--assume-unchanged", "tracked")
        (self.root / "tracked").write_text("hidden change\n")
        self.assertEqual(self.git("status", "--porcelain").stdout, "")
        self.assertNotEqual(self.run_gate().returncode, 0)
        self.git("update-index", "--no-assume-unchanged", "tracked")
        (self.root / "tracked").write_text("base\n")
        self.git("update-index", "--skip-worktree", "tracked")
        (self.root / "tracked").write_text("hidden change\n")
        self.assertEqual(self.git("status", "--porcelain").stdout, "")
        self.assertNotEqual(self.run_gate().returncode, 0)

    def test_invalid_plans_fail_before_running_any_command(self):
        marker = self.external / "started"
        command = [sys.executable, "-c", f"open({str(marker)!r},'w').write('yes')"]
        self.plan.write_text('{"first":' + json.dumps(command) + ',"first":' + json.dumps(command) + '}')
        self.assertNotEqual(self.run_gate().returncode, 0)
        self.assertFalse(marker.exists())
        self.write_plan({"first": command, "last": [""]})
        self.assertNotEqual(self.run_gate().returncode, 0)
        self.assertFalse(marker.exists())
        self.write_plan({"first": command, "last": [sys.executable, "\0"]})
        self.assertNotEqual(self.run_gate().returncode, 0)
        self.assertFalse(marker.exists())
        self.write_plan({"first": command, "last": [sys.executable, "\ud800"]})
        self.assertNotEqual(self.run_gate().returncode, 0)
        self.assertFalse(marker.exists())

    def test_failure_does_not_skip_later_checks(self):
        marker = self.external / "later"
        self.write_plan({"bad": [sys.executable, "-c", "raise SystemExit(4)"],
                         "later": [sys.executable, "-c", f"open({str(marker)!r},'w').write('yes')"]})
        result = self.run_gate()
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("verified snapshot", result.stdout)
        self.assertTrue(marker.exists())

    def test_plan_loaded_before_checks_cannot_omit_later_command(self):
        rewrite = f"open({str(self.plan)!r},'w').write('{{}}')"
        self.write_plan({"rewrite": [sys.executable, "-c", rewrite],
                         "required": [sys.executable, "-c", "raise SystemExit(4)"]})
        result = self.run_gate()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("required: failed", result.stdout)
        self.assertNotIn("verified snapshot", result.stdout)

    def test_candidate_plan_symlink_is_rejected(self):
        candidate_plan = self.root / "candidate-plan.json"
        candidate_plan.write_bytes(self.plan.read_bytes())
        self.git("add", candidate_plan.name)
        self.git("commit", "-qm", "candidate plan")
        self.head = self.git("rev-parse", "HEAD").stdout.strip()
        link = self.external / "link.json"
        try:
            link.symlink_to(candidate_plan)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are unavailable")
        self.plan = link
        self.assertNotEqual(self.run_gate().returncode, 0)

    def test_mutation_then_restoration_still_fails(self):
        self.write_plan({"mutate": [sys.executable, "-c", "open('tracked','w').write('change\\n')"],
                         "restore": [sys.executable, "-c", "open('tracked','w').write('base\\n')"]})
        result = self.run_gate()
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("verified snapshot", result.stdout)
        self.assertEqual((self.root / "tracked").read_text(), "base\n")
        self.assertEqual(self.git("status", "--porcelain").stdout, "")

    def test_later_command_cannot_delete_or_replace_prior_evidence(self):
        for task, action in (("delete", "path.unlink()"),
                             ("replace", "data = json.loads(path.read_text()); data['duration_ms'] += 1; path.write_text(json.dumps(data))")):
            with self.subTest(task=task):
                path = self.external / "evidence" / task / "first.json"
                command = f"import json; from pathlib import Path; path = Path({str(path)!r}); {action}"
                self.write_plan({"first": [sys.executable, "-c", "pass"],
                                 "later": [sys.executable, "-c", command]})
                result = self.run_gate(task=task)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("verified snapshot", result.stdout)
                self.assertIn("later: passed", result.stdout)

