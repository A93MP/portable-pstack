"""Run the candidate's Python tests with strict unittest outcome checks."""
import sys
import unittest
from pathlib import Path


def main() -> int:
    candidate = Path.cwd().resolve()
    sys.path.insert(0, str(candidate))
    suite = unittest.defaultTestLoader.discover("tests")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if result.testsRun < 1:
        print("pilot suite rejected: no tests ran", file=sys.stderr)
        return 2
    if result.skipped:
        print(f"pilot suite rejected: {len(result.skipped)} skipped", file=sys.stderr)
    if result.expectedFailures:
        print(f"pilot suite rejected: {len(result.expectedFailures)} expected failures", file=sys.stderr)
    if result.unexpectedSuccesses:
        print(f"pilot suite rejected: {len(result.unexpectedSuccesses)} unexpected successes", file=sys.stderr)
    return 0 if result.wasSuccessful() and not (result.skipped or result.expectedFailures or result.unexpectedSuccesses) else 1


if __name__ == "__main__":
    raise SystemExit(main())
