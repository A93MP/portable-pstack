import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ci import github_project as project
from ci.github_pilot import Candidate, parse_pr
from ci.pilot_verify import container_command
from ci.project_profile import parse_profile
from ci import project_verify
from ci.project_verify import external_profile


class GitHubProjectTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name) / "job"
        self.profile = parse_profile({"version": 1, "repository": "owner/other", "branch": "integration",
                                      "bootstrap": "a" * 40, "controller": "c" * 40, "app_id": 42,
                                      "image": "sha256:" + "b" * 64, "allowed_files": ["src/app.py"],
                                      "checks": {"test": ["python3", "tests/product.py"]}})
        self.pr = Candidate(7, "d" * 40, "e" * 40)
        self.changed = Candidate(7, "d" * 40, "f" * 40)

    def test_target_binding(self):
        payload = {"number": 7, "state": "open", "base": {"ref": self.profile.branch, "sha": self.pr.base,
                                                              "repo": {"full_name": self.profile.repository}},
                   "head": {"sha": self.pr.head}}
        self.assertEqual(parse_pr(payload, 7, self.profile.repository, self.profile.branch), self.pr)
        for repository, branch in (("owner/unrelated", self.profile.branch), (self.profile.repository, "main")):
            with self.assertRaises(ValueError):
                parse_pr(payload, 7, repository, branch)

    def simulate(self, result, reads, publishing=True):
        with patch.object(project, "trusted_commit", return_value=self.profile.controller), \
             patch.object(project, "installation_token", return_value="app token") as mint, \
             patch.object(project, "check_installation") as installation, \
             patch.object(project, "read_pr", side_effect=reads) as read, \
             patch.object(project, "fetch_candidate") as fetch, \
             patch.object(project, "verify_project_checkout", return_value=result) as verify, \
             patch.object(project, "publish") as publisher:
            try:
                code = project.verify_project_pr(self.profile, self.pr.number, self.work, publishing,
                                                 Path("/owner/app.pem") if publishing else None)
            except ValueError:
                code = 2
            if publishing:
                mint.assert_called_once_with(self.profile.repository, self.profile.app_id, Path("/owner/app.pem"), project.ROOT)
                installation.assert_called_once_with("app token", self.profile.repository)
            else:
                mint.assert_not_called()
                installation.assert_not_called()
            self.assertEqual(read.call_args.args[2:], (self.profile.repository, self.profile.branch))
            fetch.assert_called_once_with(self.pr, self.profile.bootstrap, self.work / "candidate",
                                          self.profile.repository, self.profile.branch, self.profile.allowed_files)
            verify.assert_called_once_with(self.profile, self.work / "candidate", self.pr.base, self.pr.head,
                                           self.work / "verification")
            for call in publisher.call_args_list:
                self.assertEqual(call.args[0], self.pr)
                self.assertEqual(call.args[3:], ("app token", self.profile.repository, self.profile.context))
            return code, [call.args[1] for call in publisher.call_args_list]

    def test_success_is_bound_to_profile_and_current_head(self):
        self.assertEqual(self.simulate(0, [self.pr, self.pr]), (0, ["pending", "success"]))

    def test_failing_check_never_publishes_success(self):
        self.assertEqual(self.simulate(1, [self.pr]), (1, ["pending", "failure"]))

    def test_changed_pr_never_publishes_success(self):
        self.assertEqual(self.simulate(0, [self.pr, self.changed]), (2, ["pending", "failure"]))

    def test_verification_only_does_not_publish_or_mint_token(self):
        self.assertEqual(self.simulate(0, [self.pr, self.pr], publishing=False), (0, []))

    def test_wrong_controller_and_missing_key_fail_before_publishing(self):
        with patch.object(project, "trusted_commit", return_value="f" * 40), patch.object(project, "publish") as publish:
            with self.assertRaises(ValueError):
                project.verify_project_pr(self.profile, 7, self.work, True, Path("/owner/app.pem"))
            publish.assert_not_called()
        with patch.dict(os.environ, {"PSTACK_PUBLISH_TOKEN": "unapproved token"}), \
             patch.object(project, "trusted_commit", return_value=self.profile.controller), \
             patch.object(project, "read_pr") as read:
            with self.assertRaises(ValueError):
                project.verify_project_pr(self.profile, 7, self.work, True)
            read.assert_not_called()

    def test_project_container_has_readonly_candidate_and_no_policy_mount(self):
        args = container_command(self.work, self.profile.image, "test", ["python3", "-V"], read_only=True)
        self.assertIn(f"type=bind,source={self.work},target=/candidate,readonly", args)
        self.assertIn("--entrypoint=python3", args)
        self.assertIn("--network=none", args)
        self.assertIn("--read-only", args)
        self.assertNotIn("/policy", " ".join(args))
        self.assertNotIn("GH_TOKEN", " ".join(args))
        self.assertEqual(args[-2:], [self.profile.image, "-V"])

    def test_candidate_cannot_supply_trusted_profile(self):
        candidate = self.work / "candidate"
        candidate.mkdir(parents=True)
        file = candidate / "profile.json"
        file.write_text("{}")
        with self.assertRaises(ValueError):
            external_profile(file, candidate)
        with self.assertRaises(ValueError):
            external_profile(Path("relative.json"), candidate)

    def test_ignored_files_prevent_mounting_candidate(self):
        candidate = self.work / "candidate"
        with patch.object(project_verify, "validate_pilot_base"), patch.object(project_verify, "validate_candidate"), \
             patch.object(project_verify, "git", return_value=b".env\0"), \
             patch.object(project_verify, "run_isolated_checks") as run:
            with self.assertRaises(ValueError):
                project_verify.verify_project_checkout(self.profile, candidate, self.pr.base, self.pr.head, self.work)
            run.assert_not_called()
