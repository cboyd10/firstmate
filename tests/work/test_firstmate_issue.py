import textwrap
import unittest

import support  # noqa: F401  (puts the shared scripts on sys.path)
import firstmate_issue as ci

ISSUE = textwrap.dedent("""\
    <!-- Audience: team. DRAFT or READY; deleted on release. -->
    # Show holds on the detail page

    **Issue Type:** User Story

    **Original Estimate:** 12

    ## Description

    Students see their holds.

    h3. Required behavior
    * The page lists holds.

    h3. Test criteria
    * Should return holds newest first.
    * Should return an empty list for a student with no holds.

    h3. Manual testing setup
    1. Seed a hold.

    ## Acceptance Criteria

    * Should show each hold's title.
    * Should show "No holds." when there are none.

    ## Sub-tasks

    ### 1. Holds endpoint returns a student's holds

    **Original Estimate:** 6

    The endpoint.

    ### 2. Detail page lists holds

    **Original Estimate:** 6

    The page.

    ## Review

    Breakdown: One issue.

    ### Estimate
    * Task 1: Orient 0.5 + Implement 3 (new query) + Tests 1 + Verify 0.5 + Manual 0 = 5h, rounded 6h
    * Task 2: Orient 1h + Implement 2.5h (copy the list pattern) + Tests 0.5h + Verify 0.5h + Manual 0.5h = 5h, rounded 6h
    * Task 3: something unparsable

    ### Judgment evidence
    * J1: n/a: nothing
    """)


class MovedHelpers(unittest.TestCase):
    """The helpers moved from effort_jira_intake (now jira_intake) keep their behavior."""

    def test_file_sections(self):
        s = ci.file_sections(ISSUE)
        self.assertIn("# Show holds", s["_top"])
        self.assertEqual(list(s), ["_top", "Description", "Acceptance Criteria", "Sub-tasks", "Review"])

    def test_field_and_number(self):
        top = ci.file_sections(ISSUE)["_top"]
        self.assertEqual(ci.field(top, "Issue Type"), "User Story")
        self.assertEqual(ci.number(ci.field(top, "Original Estimate")), 12.0)
        self.assertIsNone(ci.field(top, "Missing"))
        self.assertIsNone(ci.number(None))

    def test_tasks(self):
        got = ci.tasks(ci.file_sections(ISSUE)["Sub-tasks"])
        self.assertEqual([(t, e) for t, e, _ in got],
                         [("Holds endpoint returns a student's holds", 6.0), ("Detail page lists holds", 6.0)])
        self.assertNotIn("Original Estimate", got[0][2])

    def test_intake_imports_the_shared_helpers(self):
        intake = support.load_script("work/plan-jira-issues/scripts/jira_intake")
        for name in ("file_sections", "field", "number", "bullets", "tasks"):
            self.assertIs(getattr(intake, name), getattr(ci, name))


class Criteria(unittest.TestCase):
    def test_both_lists(self):
        acceptance, test = ci.criteria(ci.file_sections(ISSUE))
        self.assertEqual(acceptance, ["Should show each hold's title.", 'Should show "No holds." when there are none.'])
        self.assertEqual(test, ["Should return holds newest first.",
                                "Should return an empty list for a student with no holds."])

    def test_missing_sections_give_empty_lists(self):
        self.assertEqual(ci.criteria(ci.file_sections("# T\n\n## Description\n\nText.\n")), ([], []))


class ReviewEstimates(unittest.TestCase):
    def test_parts_per_task(self):
        got = ci.review_estimates(ci.file_sections(ISSUE))
        self.assertEqual(len(got), 3)
        self.assertEqual(got[0], {"label": "Task 1", "task": 1, "orient": 0.5, "implement": 3.0,
                                  "reason": "new query", "tests": 1.0, "verify": 0.5, "manual": 0.0,
                                  "raw": 5.0, "rounded": 6.0, "line": got[0]["line"]})
        self.assertEqual(got[1]["reason"], "copy the list pattern")
        self.assertEqual(got[1]["orient"], 1.0)

    def test_unparsable_line_is_kept_without_parts(self):
        bad = ci.review_estimates(ci.file_sections(ISSUE))[2]
        self.assertEqual(bad["task"], 3)
        self.assertIsNone(bad["raw"])
        self.assertEqual(bad["line"], "Task 3: something unparsable")

    def test_parent_without_tasks(self):
        text = ("# T\n\n## Review\n\n### Estimate\n"
                "* Parent: Orient 0.5 + Implement 2 (small) + Tests 0.5 + Verify 0.5 + Manual 0.25 = 3.75h, rounded 6h\n")
        got = ci.review_estimates(ci.file_sections(text))
        self.assertEqual(got[0]["label"], "Parent")
        self.assertIsNone(got[0]["task"])
        self.assertEqual(got[0]["manual"], 0.25)

    def test_no_review(self):
        self.assertEqual(ci.review_estimates(ci.file_sections("# T\n")), [])


class Statuses(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(ci.IN_PLANNING, "In Planning")
        self.assertEqual(ci.READY, "Ready For Development")
        self.assertEqual(ci.STARTED, {"In Progress", "In Review", "Ready For Testing", "Resolved"})
        self.assertEqual(ci.DONE, {"Resolved"})


if __name__ == "__main__":
    unittest.main()
