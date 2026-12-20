import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ci import github_pilot as pilot
from ci.github_app import installation_token
from ci.pilot_verify import container_command


class GitHubPilotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name) / "work"
        self.pr = pilot.Candidate(3, "a" * 40, "b" * 40)
        self.changed = pilot.Candidate(3, "a" * 40, "c" * 40)

    def data(self):
        return {"number": 3, "state": "open", "base": {"ref": pilot.BRANCH, "sha": self.pr.base,
                "repo": {"full_name": pilot.REPOSITORY}}, "head": {"sha": self.pr.head}}

    def test_pr_binding(self):
        self.assertEqual(pilot.parse_pr(self.data(), 3), self.pr)
        for updates in ({"number": 4}, {"state": "closed"}, {"head": {"sha": "main"}},
                        {"base": {"ref": "develop", "sha": self.pr.base, "repo": {"full_name": pilot.REPOSITORY}}}):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                pilot.parse_pr({**self.data(), **updates}, 3)

    def simulate(self, result, reads, publish=True):
        with patch.dict(os.environ, {"PSTACK_PUBLISH_TOKEN": "test token"}), \
             patch.object(pilot, "trusted_commit", return_value="d" * 40), \
             patch.object(pilot, "check_installation") as installation, \
             patch.object(pilot, "read_pr", side_effect=reads), \
             patch.object(pilot, "fetch_candidate"), patch.object(pilot, "build_image", return_value="image"), \
             patch.object(pilot, "verify_checkout", return_value=result), patch.object(pilot, "publish") as publisher:
            try:
                code = pilot.verify_pr(3, self.work, publish_requested=publish)
            except ValueError:
                code = 2
            states = [call.args[1] for call in publisher.call_args_list]
            self.assertEqual(installation.called, publish)
            return code, states

    def test_independent_publisher_only_succeeds_after_exact_fresh_pr(self):
        self.assertEqual(self.simulate(0, [self.pr, self.pr]), (0, ["pending", "success"]))

    def test_failed_checks_cannot_publish_success(self):
        self.assertEqual(self.simulate(1, [self.pr]), (1, ["pending", "failure"]))

    def test_changed_head_cannot_publish_success(self):
        self.assertEqual(self.simulate(0, [self.pr, self.changed]), (2, ["pending", "failure"]))

    def test_ci_verification_never_publishes(self):
        self.assertEqual(self.simulate(0, [self.pr, self.pr], publish=False), (0, []))

    def test_installation_must_have_only_target_repo(self):
        with patch.object(pilot, "api", return_value={"total_count": 2, "repositories": []}):
            with self.assertRaises(ValueError):
                pilot.check_installation("token")
        with patch.object(pilot, "api", return_value={"total_count": 1,
                                                      "repositories": [{"full_name": pilot.REPOSITORY}]}):
            pilot.check_installation("token")

    def test_event_head_mismatch_stops_before_execution(self):
        with patch.object(pilot, "trusted_commit", return_value="d" * 40), \
             patch.object(pilot, "read_pr", return_value=self.changed), \
             patch.object(pilot, "fetch_candidate") as fetch, patch.object(pilot, "publish") as publisher:
            with self.assertRaises(ValueError):
                pilot.verify_pr(3, self.work, expected_head=self.pr.head)
            fetch.assert_not_called()
            publisher.assert_not_called()

    def test_app_token_requests_only_pilot_repo_and_permissions(self):
        key = Path(self.tmp.name) / "key.pem"
        key.write_text("test placeholder")
        response = {"token": "test token", "permissions": {"statuses": "write", "pull_requests": "read"}}
        with patch("ci.github_app.app_jwt", return_value="placeholder jwt"), \
             patch("ci.github_app.request", side_effect=[{"id": 9}, response]) as request:
            self.assertEqual(installation_token(pilot.REPOSITORY, 123, key, pilot.ROOT), "test token")
            self.assertEqual(request.call_args.args[2], {"repositories": ["portable-pstack"],
                                                       "permissions": {"statuses": "write", "pull_requests": "read"}})

    def test_container_isolation_arguments(self):
        args = container_command(self.work, "sha256:" + "a" * 64, "unique", ["python3", "-V"])
        self.assertIn("--network=none", args)
        self.assertIn("--read-only", args)
        self.assertIn("--cap-drop=ALL", args)
        self.assertIn("--security-opt=no-new-privileges", args)
        self.assertNotIn("GH_TOKEN", " ".join(args))
        self.assertNotIn("/var/run/docker.sock", " ".join(args))
