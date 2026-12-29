"""Claude Code substitutes a skill's arguments into its SKILL.md at load time:
`$ARGUMENTS`, `$ARGUMENTS[n]`, and `$n` (so `$0.00` loads as `021.00`). No
SKILL.md uses them, so no `$` is followed by a digit or ARGUMENTS."""

import re
import unittest

import support

SUBSTITUTED = re.compile(r"\$(\d|ARGUMENTS)")


class Arguments(unittest.TestCase):
    def test_no_skill_text_is_substituted(self):
        hits = []
        for path in sorted(support.SKILLS.glob("*/*/SKILL.md")):
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if SUBSTITUTED.search(line):
                    hits.append(f"{path.relative_to(support.SKILLS)}:{n}: {line.strip()}")
        self.assertEqual(hits, [], "a `$` digit or $ARGUMENTS is replaced by the skill's argument")

    def test_the_pattern(self):
        self.assertTrue(SUBSTITUTED.search("counted as $0."))
        self.assertTrue(SUBSTITUTED.search("written `$0.00`"))
        self.assertTrue(SUBSTITUTED.search("$ARGUMENTS[0]"))
        self.assertFalse(SUBSTITUTED.search('"$C/jira_intake" and $HOME'))


if __name__ == "__main__":
    unittest.main()
