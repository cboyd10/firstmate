"""scripts/run_tests: the parallel runner the pre-commit hook uses. It must
find exactly the tests unittest discovery finds, and fail when a test fails."""

import subprocess
import sys
import unittest

import support

SCRIPT = support.REPO / "scripts" / "run_tests"
runner = support.load_script(SCRIPT)  # an absolute path overrides the skills/ root


class RunTestsTest(unittest.TestCase):
    def test_finds_what_discover_finds(self):
        tests = support.REPO / "tests"
        found = unittest.TestLoader().discover(str(tests), top_level_dir=str(tests))
        self.assertEqual(sorted(runner.collect([])), sorted(runner.ids(found)))

    def test_a_package_name_runs_its_folder(self):
        self.assertTrue(runner.collect(["dev"]))
        self.assertTrue(all(t.startswith("dev.") for t in runner.collect(["dev"])))

    def test_a_failing_test_fails_the_run(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "no_such_test_module"], capture_output=True, text=True,
                                timeout=60)
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAILED", result.stdout)


if __name__ == "__main__":
    unittest.main()
