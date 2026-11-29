"""issue_sections: the one heading-section parser. Sections by heading only, both syntaxes, criteria numbered as a reader
sees them, and never an exception on a ticket missing sections."""

import pathlib
import unittest

import support

s = support.load_script("shared/issue-content/scripts/issue_sections.py")

MD = """# Title

Opening line.

## Required behavior

### Frame one

1. A part.

- Still works.

## Acceptance criteria

1. Should do one thing.
2. Should still do the old thing,
   across a wrapped line.
3. Should fail cleanly.

## Notes

```
## not a heading
```
"""

JIRA = """Opening in wiki markup.

h3. Acceptance criteria

* Should show the hold.
* Should still list rooms.

h3. Test criteria

* Should keep the audit row.
"""


class Sections(unittest.TestCase):
    def test_markdown_sections_keep_subsections_and_skip_fences(self):
        opening, pairs = s.sections(MD, "##")
        self.assertEqual(opening, "# Title\n\nOpening line.")
        self.assertEqual([h for h, _ in pairs], ["Required behavior", "Acceptance criteria", "Notes"])
        self.assertIn("### Frame one", s.section(pairs, "required behavior"))
        self.assertIn("## not a heading", s.section(pairs, "Notes"))
        self.assertEqual(s.subsections(s.section(pairs, "Required behavior"))["Frame one"],
                         "1. A part.\n\n- Still works.")

    def test_jira_syntax(self):
        opening, pairs = s.sections(JIRA, "h3.")
        self.assertEqual(opening, "Opening in wiki markup.")
        self.assertEqual(s.bullets(s.section(pairs, "Acceptance criteria")),
                         ["Should show the hold.", "Should still list rooms."])

    def test_lists(self):
        _, pairs = s.sections(MD, "##")
        self.assertEqual(s.numbered(s.section(pairs, "Acceptance criteria"))[1],
                         "Should still do the old thing, across a wrapped line.")
        self.assertEqual(s.bullets("- a\n* b\n  more\nnot an item\n- c"), ["a", "b more", "c"])

    def test_criteria_rows_by_visible_number(self):
        _, pairs = s.sections(MD, "##")
        self.assertEqual([i for i, _ in s.criteria_rows(pairs)], ["AC-1", "AC-2", "AC-3"])
        _, jira = s.sections(JIRA, "h3.")
        self.assertEqual([i for i, _ in s.criteria_rows(jira, separate_still=True)], ["AC-1", "SS-1", "TC-1"])

    def test_missing_sections_give_nothing(self):
        for text in ("", "Just a sentence.", "## Unknown\n\nx"):
            _, pairs = s.sections(text, "##")
            self.assertEqual(s.criteria_rows(pairs), [])
            self.assertEqual(s.section(pairs, "Test criteria"), "")
            self.assertEqual(s.table(s.section(pairs, "Verify")), [])

    def test_table(self):
        body = "| Name | Command |\n|---|---|\n| tests | `pytest -q \\| tee` |\n"
        self.assertEqual(s.headers(body), ["Name", "Command"])
        self.assertEqual(s.table(body), [{"Name": "tests", "Command": "`pytest -q | tee`"}])
        self.assertEqual(s.table("None."), [])


class Evidence(unittest.TestCase):
    def problems(self, block, wanted=(1, 2)):
        review = "Breakdown: one.\n\n### Judgment evidence\n" + block
        return s.evidence_problems(review, list(wanted), {"D1", "R1"}, {"FE-3"}, support.REPO,
                                   "The ticket says hello world.", keys={"SEC-12"})

    def test_good_evidence(self):
        self.assertEqual(self.problems("- J1: \"hello world\"\n- J2: n/a: no UI"), [])
        self.assertEqual(self.problems("- J1: D1, FE-3, SEC-12\n- J2: `tests/support.py`"), [])

    def test_bad_evidence(self):
        p = self.problems("- J1: \"goodbye\"\n- J1: D9\n- J3: n/a\n- not a line")
        self.assertIn("Judgment evidence: J1 quote isn't in the issue word for word: \"goodbye\"", p)
        self.assertIn("Judgment evidence: J1 cites D9, which isn't on the map or in DECISIONS.md.", p)
        self.assertIn("Judgment evidence: J1 appears 2 times.", p)
        self.assertIn("Judgment evidence: J2 is missing.", p)
        self.assertIn("Judgment evidence: J3 isn't in the judgment tables.", p)
        self.assertIn("Judgment evidence: J3 n/a needs a reason.", p)
        self.assertIn("Judgment evidence: line isn't `J{n}: evidence`: not a line", p)
        self.assertEqual(s.evidence_problems("Breakdown: x", [1], set(), set(), pathlib.Path("."), ""),
                         ["Judgment evidence: ## Review has no ### Judgment evidence."])


if __name__ == "__main__":
    unittest.main()
