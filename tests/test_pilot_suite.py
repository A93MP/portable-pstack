import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "ci" / "pilot_suite.py"


class PilotSuiteTests(unittest.TestCase):
    def run_candidate(self, test_source=None):
        with tempfile.TemporaryDirectory() as directory:
            candidate = Path(directory)
            tests = candidate / "tests"
            tests.mkdir()
            if test_source is not None:
                (tests / "test_candidate.py").write_text(test_source)
            env = dict(os.environ)
            env.pop("PYTHONPATH", None)
            return subprocess.run(
                [sys.executable, "-B", str(RUNNER)], cwd=candidate, env=env,
                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            )

    def test_accepts_passing_tests(self):
        result = self.run_candidate("import unittest\nclass T(unittest.TestCase):\n def test_ok(self): self.assertTrue(True)\n")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_rejects_failure_empty_skip_and_expected_failure(self):
        cases = [
            "import unittest\nclass T(unittest.TestCase):\n def test_bad(self): self.fail('bad')\n",
            None,
            "import unittest\nclass T(unittest.TestCase):\n @unittest.skip('skip')\n def test_skip(self): pass\n",
            "import unittest\nclass T(unittest.TestCase):\n @unittest.expectedFailure\n def test_expected(self): self.fail('expected')\n",
        ]
        for source in cases:
            with self.subTest(source=source):
                result = self.run_candidate(source)
                self.assertNotEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
