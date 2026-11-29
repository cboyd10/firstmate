"""The Jira fixture ticket (tests/fixtures/tickets/jira-complete.md), which
the pickup machine reuses: it passes jira_lint, and issue_sections reads from
it every field pickup needs: the file's sections, the description's h3.
sections, the criteria merged from both, Blocked by, the
Implementation guide, and the technical tasks."""

import contextlib
import io
import tempfile
import unittest

import support
from planning_loop.test_effort_map import DECISIONS, MAP

issue_sections = support.load_script("shared/issue-content/scripts/issue_sections.py")
jira_lint = support.load_script("work/plan-jira-issues/scripts/jira_lint")
TEXT = support.JIRA_TICKET.read_text()
OPENING, FILE = issue_sections.sections(TEXT, "##")
INTRO, DESCRIPTION = issue_sections.sections(issue_sections.section(FILE, "Description"), "h3.")


class Fixture(unittest.TestCase):
    def test_passes_jira_lint(self):
        with tempfile.TemporaryDirectory() as tmp:
            effort = support.jira_effort(tmp, MAP, DECISIONS)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = jira_lint.main(["jira_lint", str(effort), "2"])
        self.assertEqual((code, out.getvalue().splitlines()[0]), (0, "Issue OK"), out.getvalue())

    def test_file_and_description_sections(self):
        self.assertEqual([h for h, _ in FILE], ["Description", "Acceptance Criteria", "Sub-tasks", "Attachments", "Review"])
        self.assertEqual([h for h, _ in DESCRIPTION],
                         ["Blocked by", "Current behavior", "Required behavior", "Technical requirements",
                          "Implementation guide", "Test criteria", "Manual testing setup"])
        self.assertTrue(INTRO.startswith("Admins see every open hold"))
        self.assertEqual(issue_sections.section(DESCRIPTION, "Blocked by"), "PROJ-2: the holds project and its empty page")

    def test_criteria_from_both_parts(self):
        rows = issue_sections.criteria_rows(DESCRIPTION + FILE)
        self.assertEqual([c for c, _ in rows], ["TR-1", "AC-1", "AC-2", "AC-3", "AC-4", "TC-1", "TC-2"])
        self.assertEqual(dict(rows)["AC-2"], 'Should show "No open holds." when there are none.')

    def test_guide_and_tasks(self):
        guide = issue_sections.section(DESCRIPTION, "Implementation guide")
        self.assertIn("{{holds-api/src/main/java/edu/example/holds/HoldService.java}}", guide)
        tasks = [h for h in issue_sections.subsections(issue_sections.section(FILE, "Sub-tasks")) if h]
        self.assertEqual(tasks, ["1. Holds endpoint returns open holds newest first", "2. Holds page lists open holds"])


if __name__ == "__main__":
    unittest.main()
