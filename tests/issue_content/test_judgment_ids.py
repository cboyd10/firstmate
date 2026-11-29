"""Judgment check IDs are one space across every file with a judgment table
: no J number is defined twice, so `J{n}:` evidence names
one check."""

import re
import unittest

import support


def judgment_tables():
    """{path: [J numbers]} for every skill file with a `## Judgment checks` table."""
    out = {}
    for path in sorted(support.SKILLS.glob("*/*/*.md")):
        text = path.read_text(encoding="utf-8")
        if "\n## Judgment checks" not in text:
            continue
        body = text[text.index("\n## Judgment checks"):]
        body = re.split(r"(?m)^## (?!Judgment checks)", body[1:], 1)[0]
        out[path] = [int(n) for n in re.findall(r"(?m)^\| J(\d+) \|", body)]
    return out


class JudgmentIds(unittest.TestCase):
    def test_no_number_is_defined_twice(self):
        seen = {}
        for path, numbers in judgment_tables().items():
            for n in numbers:
                with self.subTest(check=f"J{n}"):
                    self.assertNotIn(n, seen, f"J{n} is in {seen.get(n)} and {path}")
                seen[n] = path.relative_to(support.SKILLS)

    def test_the_tables_are_found(self):
        homes = {str(p.relative_to(support.SKILLS)) for p in judgment_tables()}
        self.assertLessEqual({"shared/issue-content/CONTENT.md", "shared/issue-content/UI-SPEC.md",
                              "work/plan-jira-issues/WRITE.md", "personal/plan-github-issues/WRITE.md"}, homes)


if __name__ == "__main__":
    unittest.main()
