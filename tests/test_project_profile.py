import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from ci.project_profile import create_profile, load_profile, parse_profile


class ProfileTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Profile Test")
        self.git("config", "user.email", "test@example.invalid")
        (self.repo / "src").mkdir()
        (self.repo / "src/app.py").write_text("pass\n")
        self.git("add", "src/app.py")
        self.git("commit", "-qm", "initial")
        self.git("remote", "add", "origin", "https://github.com/acme/demo.git")
        self.plan = self.root / "plan.json"
        self.plan.write_text('{"unit":["python3","-m","unittest"]}')
        self.output = self.root / "profile"

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], stderr=subprocess.PIPE, text=True).strip()

    def valid(self):
        return {"version": 1, "repository": "acme/demo", "branch": "main", "bootstrap": "a" * 40,
                "controller": "c" * 40, "app_id": 2, "image": "sha256:" + "b" * 64,
                "allowed_files": ["src/app.py"], "checks": {"unit": ["python3", "-m", "unittest"]}}

    def create(self, output=None, **changes):
        kwargs = self.valid()
        for name in ("version", "bootstrap", "checks"):
            del kwargs[name]
        kwargs["plan_path"] = self.plan
        kwargs.update(changes)
        return create_profile(self.repo, output or self.output, **kwargs)

    def test_valid_and_context_binds_all_policy_inputs(self):
        profile = parse_profile(self.valid())
        self.assertEqual(len(profile.context), 80)
        self.assertEqual(profile.context, parse_profile(self.valid()).context)
        for key, value in (("controller", "d" * 40), ("branch", "develop"), ("app_id", 3),
                           ("checks", {"unit": ["python3", "-m", "pytest"]}),
                           ("image", "sha256:" + "c" * 64), ("allowed_files", ["src/other.py"])):
            with self.subTest(key=key):
                self.assertNotEqual(profile.context, parse_profile({**self.valid(), key: value}).context)
        exported = profile.as_dict()
        exported["checks"]["unit"].append("wrong")
        self.assertEqual(profile.checks["unit"], ("python3", "-m", "unittest"))

    def test_invalid_profiles(self):
        for key, value in (("version", True), ("app_id", True), ("app_id", 0), ("branch", "refs/heads/main"),
                           ("branch", "main*"), ("repository", "acme/.."), ("repository", "acme/repo/subdir"),
                           ("image", "sha256:bad"), ("controller", "latest"), ("allowed_files", ["../x"]),
                           ("allowed_files", [".github/x"]), ("allowed_files", [".gitmodules"]),
                           ("allowed_files", ["src/*"]), ("allowed_files", ["a", "a"]),
                           ("checks", {"pstack-diff": ["true"]}), ("checks", {})):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                parse_profile({**self.valid(), key: value})

    def test_setup_writes_bound_policy_and_owner_review_settings(self):
        profile = self.create()
        self.assertEqual(profile.bootstrap, self.git("rev-parse", "HEAD"))
        self.assertEqual(load_profile(self.output / "profile.json").context, profile.context)
        self.assertEqual(json.loads((self.output / "checks.json").read_text()), json.loads(self.plan.read_text()))
        protection = json.loads((self.output / "branch-protection.json").read_text())
        self.assertEqual(protection["required_status_checks"], {"strict": True, "checks": [{"context": profile.context, "app_id": 2}]})
        self.assertTrue(protection["enforce_admins"])
        self.assertEqual(protection["required_pull_request_reviews"]["required_approving_review_count"], 1)
        ruleset = json.loads((self.output / "ruleset.json").read_text())
        self.assertEqual(ruleset["conditions"]["ref_name"]["include"], ["refs/heads/main"])
        self.assertEqual(ruleset["bypass_actors"], [])
        self.assertTrue(ruleset["rules"][0]["parameters"]["require_last_push_approval"])
        self.assertEqual(self.git("status", "--porcelain"), "")
        with self.assertRaises(ValueError):
            self.create()

    def test_setup_rejects_mismatched_target_and_unsafe_outputs(self):
        for changes in ({"branch": "develop"}, {"repository": "acme/other"}, {"allowed_files": ["missing.py"]},
                        {"allowed_files": ["src"]}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.create(**changes)
            self.assertFalse(self.output.exists())
        with self.assertRaises(ValueError):
            self.create(output=self.repo / "profile")
        (self.repo / "extra").write_text("untracked")
        with self.assertRaises(ValueError):
            self.create()
        self.assertFalse(self.output.exists())

    def test_duplicate_profile_field_and_plan_are_rejected(self):
        file = self.root / "bad.json"
        file.write_text('{"version":1,"version":1}')
        with self.assertRaises(ValueError):
            load_profile(file)
        self.plan.write_text('{"unit":["true"],"unit":["false"]}')
        with self.assertRaises(ValueError):
            self.create()
        self.assertFalse(self.output.exists())
