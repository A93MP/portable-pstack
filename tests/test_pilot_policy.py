import subprocess
import tempfile
import unittest
from pathlib import Path

from ci.pilot_policy import validate_candidate, validate_pilot_base


class PilotPolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        (self.repo / "README.md").write_text("base\n")
        self.git("add", "README.md")
        self.git("commit", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True).strip()

    def candidate(self, path="README.md", content="changed\n", mode=None):
        p = self.repo / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        if mode:
            p.chmod(mode)
        self.git("add", "-A")
        self.git("commit", "-qm", "candidate")
        return self.git("rev-parse", "HEAD")
    def rejects(self, base, head):
        with self.assertRaises(ValueError):
            validate_candidate(self.repo, base, head)

    def test_readme_change(self):
        head = self.candidate()
        validate_candidate(self.repo, self.base, head)

    def test_invalid_revisions(self):
        self.rejects("HEAD", self.base)
        self.rejects(self.base, "deadbeef")

    def test_stale_base(self):
        head = self.candidate()
        self.git("checkout", "-q", "--detach", self.base)
        alternate = self.candidate("README.md", "other\n")
        self.rejects(head, alternate)

    def test_dirty_and_forbidden_changes(self):
        head = self.candidate()
        (self.repo / "README.md").write_text("dirty")
        self.rejects(self.base, head)
        self.git("checkout", "-q", "--", "README.md")
        (self.repo / "untracked").write_text("untracked")
        self.rejects(self.base, head)
        (self.repo / "untracked").unlink()
        for path in ("src.py", "tests/test_x.py", ".github/workflows/ci.yml"):
            self.git("checkout", "-q", "--detach", self.base)
            bad = self.candidate(path)
            self.rejects(self.base, bad)

    def test_symlink_and_mode(self):
        self.git("checkout", "-q", "--detach", self.base)
        (self.repo / "README.md").unlink()
        (self.repo / "README.md").symlink_to("target")
        self.git("add", "-A")
        self.git("commit", "-qm", "link")
        self.rejects(self.base, self.git("rev-parse", "HEAD"))
        self.git("checkout", "-q", "--detach", self.base)
        self.rejects(self.base, self.candidate(mode=0o755))

    def test_delete_rename_and_empty(self):
        self.rejects(self.base, self.base)
        self.git("rm", "README.md")
        self.git("commit", "-qm", "delete")
        self.rejects(self.base, self.git("rev-parse", "HEAD"))
        self.git("checkout", "-q", "--detach", self.base)
        self.git("mv", "README.md", "MOVED.md")
        self.git("commit", "-qm", "rename")
        self.rejects(self.base, self.git("rev-parse", "HEAD"))

    def test_pilot_base_remains_on_trusted_policy(self):
        validate_pilot_base(self.repo, self.base, self.base)
        docs = self.candidate()
        validate_pilot_base(self.repo, self.base, docs)
        changed = self.candidate(".github/workflows/ci.yml")
        with self.assertRaises(ValueError):
            validate_pilot_base(self.repo, self.base, changed)

    def test_custom_multiple_paths_across_commits(self):
        (self.repo / "src.py").write_text("one\n")
        (self.repo / "docs.md").write_text("one\n")
        self.git("add", "src.py", "docs.md")
        self.git("commit", "-qm", "bootstrap allowed files")
        trusted = self.git("rev-parse", "HEAD")
        (self.repo / "src.py").write_text("two\n")
        self.git("add", "src.py")
        self.git("commit", "-qm", "first")
        (self.repo / "docs.md").write_text("two\n")
        head = self.candidate("docs.md", "three\n")
        allowed = ("README.md", "src.py", "docs.md")
        validate_candidate(self.repo, trusted, head, allowed)
        validate_pilot_base(self.repo, trusted, trusted, allowed)

    def test_custom_policy_rejects_forbidden_and_missing(self):
        head = self.candidate("src.py")
        with self.assertRaises(ValueError):
            validate_candidate(self.repo, self.base, head, ("README.md", "src.py"))
        with self.assertRaises(ValueError):
            validate_candidate(self.repo, self.base, head, ("README.md", "missing.py"))

    def test_custom_approved_code_and_noop_base(self):
        (self.repo / "src.py").write_text("base\n")
        self.git("add", "src.py")
        self.git("commit", "-qm", "add source")
        base = self.git("rev-parse", "HEAD")
        head = self.candidate("src.py", "approved\n")
        validate_candidate(self.repo, base, head, ["README.md", "src.py"])
        validate_pilot_base(self.repo, base, base, ["README.md", "src.py"])


if __name__ == "__main__":
    unittest.main()
