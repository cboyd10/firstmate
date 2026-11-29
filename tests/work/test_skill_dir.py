"""firstmate_http.skill_dir: finds a skill or library by name under the skills
root, whatever its bucket."""

import unittest

import support  # noqa: F401  (puts the shared scripts on sys.path)
import firstmate_http


class SkillDirTest(unittest.TestCase):
    def test_finds_library_and_skill(self):
        self.assertEqual(firstmate_http.skill_dir("team-ruleset"), support.SKILLS / "work" / "team-ruleset")
        self.assertTrue((firstmate_http.skill_dir("jira-formats") / "SKILL.md").is_file())
        self.assertTrue((firstmate_http.skill_dir("worktree-conventions") / "WORKTREE-CONTEXT.md").is_file())

    def test_ruleset_dir_is_the_library(self):
        self.assertTrue((firstmate_http.RULESET_DIR / "README.md").is_file())

    def test_missing_name_raises(self):
        with self.assertRaises(RuntimeError):
            firstmate_http.skill_dir("no-such-skill")


if __name__ == "__main__":
    unittest.main()
