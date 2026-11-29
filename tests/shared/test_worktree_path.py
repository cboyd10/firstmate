"""worktree-conventions worktree_path: the location rule (WORKTREE-LOCATION.md)
for sibling and bare layouts, reuse, and clashes."""

import subprocess
import unittest

import support

SCRIPT = support.SKILLS / "shared" / "worktree-conventions" / "scripts" / "worktree_path"
wp = support.load_script("shared/worktree-conventions/scripts/worktree_path")


class WorktreePathTest(support.GitRepoMixin, unittest.TestCase):
    def setUp(self):
        self.setup_tmp()

    def test_sibling_folder_for_a_normal_repo_from_any_worktree(self):
        repo = self.repo(self.tmp / "app")
        self.commit(repo, "a", "a")
        self.assertEqual(wp.locate("FAC-413", repo), (self.tmp / "app-worktrees" / "FAC-413", "new"))
        self.git(repo, "worktree", "add", "-q", "-b", "FAC-413", str(self.tmp / "app-worktrees" / "FAC-413"))
        inside = self.tmp / "app-worktrees" / "FAC-413"
        self.assertEqual(wp.locate("FAC-414", inside), (self.tmp / "app-worktrees" / "FAC-414", "new"))
        self.assertEqual(wp.locate("FAC-413", inside), (inside, "reuse"))

    def test_inside_the_bare_root_and_never_worktrees(self):
        src = self.repo(self.tmp / "src")
        self.commit(src, "a", "a")
        bare = self.tmp / "app"
        self.git(self.tmp, "clone", "-q", "--bare", str(src), str(bare))
        self.git(bare, "worktree", "add", "-q", str(bare / "main"), "main")
        self.assertEqual(wp.locate("FAC-413", bare / "main"), (bare / "FAC-413", "new"))
        with self.assertRaisesRegex(wp.Refused, "git keeps its own records"):
            wp.locate("worktrees", bare / "main")

    def test_clashes_are_refused(self):
        repo = self.repo(self.tmp / "app")
        self.commit(repo, "a", "a")
        other = self.tmp / "app-worktrees" / "FAC-413"
        self.git(repo, "worktree", "add", "-q", "-b", "other", str(other))
        with self.assertRaisesRegex(wp.Refused, "already a worktree on branch other"):
            wp.locate("FAC-413", repo)
        (self.tmp / "app-worktrees" / "FAC-414").mkdir()
        with self.assertRaisesRegex(wp.Refused, "never delete or overwrite"):
            wp.locate("FAC-414", repo)
        with self.assertRaises(wp.Refused):
            wp.locate("..", repo)

    def test_cli_prints_the_path_or_refuses(self):
        repo = self.repo(self.tmp / "app")
        self.commit(repo, "a", "a")
        done = subprocess.run([str(SCRIPT), "FAC-413"], cwd=repo, capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, str(self.tmp / "app-worktrees" / "FAC-413")))
        done = subprocess.run([str(SCRIPT), "FAC-413"], cwd=self.tmp, capture_output=True, text=True)
        self.assertEqual(done.returncode, 1)
        self.assertIn("not inside a git repo", done.stderr)


if __name__ == "__main__":
    unittest.main()
