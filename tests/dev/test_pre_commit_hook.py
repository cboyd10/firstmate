"""The pre-commit hook and the suite's isolation from it: git
hands hooks GIT_DIR and GIT_INDEX_FILE, and on 2026-11-26 tests that build
temp repos wrote two commits into the real one through them. These tests
point those variables at a throwaway repo and check nothing lands there."""

import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

import support

HOOK = support.REPO / "scripts" / "hooks" / "pre-commit"


def git(cwd, *args, env=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env)


class IsolationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.sentinel = pathlib.Path(self.tmp.name) / "sentinel"
        self.sentinel.mkdir()
        git(self.sentinel, "init", "-q", "-b", "main")
        self.leak = {**os.environ, "GIT_DIR": str(self.sentinel / ".git"),
                     "GIT_INDEX_FILE": str(self.sentinel / ".git" / "index"),
                     "GIT_WORK_TREE": str(self.sentinel)}

    def assert_sentinel_untouched(self):
        self.assertNotEqual(git(self.sentinel, "rev-parse", "--verify", "-q", "HEAD").returncode, 0,
                            "a test committed into the repo named by GIT_DIR")
        self.assertEqual(git(self.sentinel, "for-each-ref").stdout, "")
        self.assertFalse((self.sentinel / ".git" / "index").exists())

    def test_git_tests_ignore_inherited_git_dir(self):
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "code_breakdown.test_effort_code_check.ResolveMainWorktreeTest",
             "code_breakdown.test_effort_code_check.CodeCheckTest.test_head_prints_origin_default_branch_hash"],
            cwd=support.REPO / "tests", capture_output=True, text=True, env=self.leak, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr[-1500:])
        self.assert_sentinel_untouched()


class HookTest(unittest.TestCase):
    def test_hook_unsets_local_git_env_before_running_tests(self):
        text = HOOK.read_text()
        self.assertTrue(os.access(HOOK, os.X_OK))
        self.assertLess(text.index("unset $(git rev-parse --local-env-vars)"), text.index("scripts/run_tests"))

    def test_hook_runs_only_for_code_paths(self):
        self.assertIn("^(skills|scripts|tests)/", HOOK.read_text())


if __name__ == "__main__":
    unittest.main()
