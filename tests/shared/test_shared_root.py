"""worktree-conventions shared_root: WORKTREE-CONTEXT.md's resolve steps in
one command, and the local-copy catch."""

import subprocess
import unittest

import support

SCRIPT = support.SKILLS / "shared" / "worktree-conventions" / "scripts" / "shared_root"
sr = support.load_script("shared/worktree-conventions/scripts/shared_root")


class SharedRootTest(support.GitRepoMixin, unittest.TestCase):
    def setUp(self):
        self.setup_tmp()
        self.main = self.repo(self.tmp / "app")
        self.commit(self.main, "a", "a")
        self.feature = self.tmp / "app-worktrees" / "FAC-1"
        self.git(self.main, "worktree", "add", "-q", "-b", "FAC-1", str(self.feature))

    def ignore_claude(self):
        self.commit(self.feature, ".gitignore", ".claude/\n")

    def run_cli(self, cwd):
        done = subprocess.run([str(SCRIPT)], cwd=cwd, capture_output=True, text=True)
        return done.returncode, done.stdout.strip(), done.stderr

    def test_tracked_claude_stays_in_this_checkout(self):
        self.assertEqual(sr.resolve(self.feature), (self.feature, None))

    def test_ignored_claude_goes_to_the_main_worktree(self):
        self.ignore_claude()
        self.assertEqual(sr.resolve(self.feature), (self.main, None))
        self.assertEqual(self.run_cli(self.feature), (0, str(self.main), ""))

    def test_master_wins_over_main(self):
        self.ignore_claude()
        self.git(self.main, "branch", "master")
        master = self.tmp / "app-worktrees" / "master"
        self.git(self.main, "worktree", "add", "-q", str(master), "master")
        self.assertEqual(sr.resolve(self.feature)[0], master)

    def test_no_main_or_master_falls_back_to_this_checkout(self):
        self.ignore_claude()
        self.git(self.main, "checkout", "-q", "-b", "other")
        self.assertEqual(sr.resolve(self.feature), (self.feature, None))

    def test_a_local_efforts_copy_prints_both_and_fails(self):
        self.ignore_claude()
        (self.feature / ".claude" / "efforts").mkdir(parents=True)
        self.assertEqual(sr.resolve(self.feature), (self.main, self.feature))
        code, out, err = self.run_cli(self.feature)
        self.assertEqual((code, out), (1, f"shared: {self.main}\nlocal: {self.feature}"))
        self.assertIn("ask which copy", err)
        self.assertEqual(self.run_cli(self.main)[:2], (0, str(self.main)))

    def test_a_local_context_copy_also_fails_and_names_it(self):
        self.ignore_claude()
        (self.feature / ".claude" / "context").mkdir(parents=True)
        self.assertEqual(sr.resolve(self.feature), (self.main, self.feature))
        code, out, err = self.run_cli(self.feature)
        self.assertEqual((code, out), (1, f"shared: {self.main}\nlocal: {self.feature}"))
        self.assertIn(".claude/context/", err)
        self.assertNotIn(".claude/efforts/", err)

    def test_outside_a_repo_refuses(self):
        code, _, err = self.run_cli(self.tmp)
        self.assertEqual(code, 1)
        self.assertIn("not inside a git repo", err)


if __name__ == "__main__":
    unittest.main()
