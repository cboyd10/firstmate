"""Rule IDs are one space across the three rulesets: a `### {PREFIX}-{n}` heading appears in only one rule file."""

import re
import unittest

import support

RULESETS = ("shared/shared-ruleset", "work/team-ruleset", "personal/personal-ruleset")


def rule_ids():
    """[(id, path)] for every rule heading in every ruleset's rule files."""
    out = []
    for folder in RULESETS:
        for path in sorted((support.SKILLS / folder).glob("*.md")):
            if path.name in ("SKILL.md", "README.md"):
                continue
            for rule in re.findall(r"(?m)^### ([A-Z]+-\d+)\b", path.read_text(encoding="utf-8")):
                out.append((rule, path.relative_to(support.SKILLS)))
    return out


class RulesetIds(unittest.TestCase):
    def test_every_ruleset_exists(self):
        for folder in RULESETS:
            self.assertTrue((support.SKILLS / folder / "README.md").exists(), folder)

    def test_no_id_is_used_twice(self):
        seen = {}
        for rule, path in rule_ids():
            with self.subTest(rule=rule):
                self.assertNotIn(rule, seen, f"{rule} is in {seen.get(rule)} and {path}")
            seen[rule] = path


if __name__ == "__main__":
    unittest.main()
