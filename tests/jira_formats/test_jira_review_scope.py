"""jira-formats jira_review_scope: what a Jira issue record holds a reviewed change
to (criteria rows by key kind, planned sections, guide layers, the quote corpus)."""

import sys
import unittest

import support

sys.path.insert(0, str(support.SKILLS / "work" / "jira-formats" / "scripts"))
import jira_review_scope as scope  # noqa: E402
import review_validate  # noqa: E402  (on the path through jira_review_scope)


def ids(criteria, row_scope=None):
    return [r["id"] for r in criteria["rows"] if row_scope is None or r["scope"] == row_scope]


class ExtractCriteriaTest(unittest.TestCase):
    def setUp(self):
        self.issue = support.sample_issue()

    def row(self, criteria, quote_start):
        return next(r for r in criteria["rows"] if r["quote"].startswith(quote_start))

    def test_task_keeps_its_criteria_and_marks_the_others_elsewhere(self):
        c = scope.extract_criteria(self.issue, "FAC-413")
        self.assertEqual(c["scope"], "task FAC-413 of FAC-412")
        self.assertTrue(c["planned"])
        self.assertEqual(ids(c), ["TR-1", "TC-1", "AC-1", "AC-2", "SS-1", "TC-2"])
        self.assertEqual(self.row(c, "Should list the hold")["scope"], "elsewhere")
        self.assertEqual(self.row(c, "Should list the hold")["reason"], "delivered by FAC-414")
        self.assertEqual(self.row(c, "Should show")["scope"], "in")
        self.assertEqual(self.row(c, "Should expire")["scope"], "in")
        merge = self.row(c, "POST /holds with curl")
        self.assertEqual((merge["id"], merge["source"], merge["scope"]), ("TC-2", "FAC-413 · Merge check", "in"))
        self.assertEqual(self.row(c, "Should still")["type"], "SS")

    def test_task_criterion_missing_from_the_parent_is_added_from_criteria_met(self):
        tasks = self.issue[0]["subtasks"]["technical_tasks"]
        tasks[0]["description"] = tasks[0]["description"].replace("*Merge check:*", "* Should log the hold\n\n*Merge check:*")
        c = scope.extract_criteria(self.issue, "FAC-413")
        added = self.row(c, "Should log the hold")
        self.assertEqual((added["type"], added["source"], added["scope"]), ("AC", "FAC-413 · Criteria met", "in"))

    def test_unassigned_criterion_is_elsewhere_with_a_reason(self):
        self.issue[0]["subtasks"]["acceptance_criteria"].append(
            {"key": "FAC-423", "type": "Acceptance Criteria", "status": "To Do", "summary": "Should email the requester", "description": ""})
        c = scope.extract_criteria(self.issue, "FAC-413")
        self.assertEqual(self.row(c, "Should email")["reason"], "in no task's Criteria met")

    def test_parent_without_tasks_is_held_to_everything(self):
        self.issue[0]["subtasks"]["technical_tasks"] = []
        c = scope.extract_criteria(self.issue, "FAC-412")
        self.assertEqual(c["kind"], "parent")
        self.assertEqual(ids(c, "in"), ["TR-1", "TC-1", "AC-1", "AC-2", "SS-1"])

    def test_bug_kind(self):
        self.issue[0]["type"] = "Bug"
        self.assertEqual(scope.extract_criteria(self.issue, "FAC-412")["kind"], "bug")

    def test_defect_is_held_to_the_criterion_it_names_and_the_technical_requirements(self):
        c = scope.extract_criteria(self.issue, "FAC-430")
        self.assertEqual(c["scope"], "defect FAC-430 of FAC-412")
        self.assertEqual([self.row(c, q)["scope"] for q in ("POST", "Should list the hold", "Should show", "Should still")],
                         ["in", "in", "na", "na"])

    def test_defect_naming_no_criterion_gets_its_own_row(self):
        self.issue[0]["subtasks"]["defects"][0]["description"] = "The page is blank."
        c = scope.extract_criteria(self.issue, "FAC-430")
        own = self.row(c, "Hold list is empty")
        self.assertEqual((own["type"], own["source"], own["scope"]), ("AC", "FAC-430 · Defect", "in"))

    def test_hand_written_issue_has_no_rows(self):
        self.issue[0]["sections"] = {"_intro": "Make holds work. It should be fast."}
        self.issue[0]["subtasks"] = {"acceptance_criteria": [], "technical_tasks": [], "defects": [], "other": []}
        c = scope.extract_criteria(self.issue, "FAC-412")
        self.assertEqual((c["planned"], c["rows"]), (False, []))

    def test_acceptance_criteria_section_when_there_are_no_sub_tasks(self):
        self.issue[0]["subtasks"] = {"acceptance_criteria": [], "technical_tasks": [], "defects": [], "other": []}
        self.issue[0]["sections"]["Acceptance Criteria"] = "* Should show the hold\n* Should still show bookings"
        c = scope.extract_criteria(self.issue, "FAC-412")
        self.assertEqual([(r["id"], r["source"]) for r in c["rows"] if r["type"] in ("AC", "SS")],
                         [("AC-1", "FAC-412 · Acceptance Criteria"), ("SS-1", "FAC-412 · Acceptance Criteria")])

    def test_unknown_key_is_refused(self):
        with self.assertRaises(ValueError):
            scope.extract_criteria(self.issue, "FAC-999")

    def test_every_quote_passes_the_validators_matcher(self):
        corpus = scope.issue_corpus(self.issue)
        for key in ("FAC-413", "FAC-430"):
            for r in scope.extract_criteria(self.issue, key)["rows"]:
                self.assertIn(review_validate.normalize(r["quote"]), corpus, r)


class PlannedCriteriaTest(unittest.TestCase):
    def test_task_parts_in_jira_formats_layout_count_as_planned(self):
        issue = support.sample_issue()
        issue[0]["sections"] = {"_intro": "x"}
        issue[0]["subtasks"]["acceptance_criteria"] = []
        self.assertTrue(scope.has_planned_criteria(issue))


class GuideLayersTest(unittest.TestCase):
    def test_layers_from_implementation_guide_paths(self):
        self.assertEqual(scope.guide_layers(support.sample_issue(), "FAC-413"), ["spring-boot", "oracle-sql"])


class IssueLinesTest(unittest.TestCase):
    def test_no_issue_points_at_the_scope_file(self):
        self.assertIn("REVIEW-SCOPE.md, Scope", scope.issue_lines([], ["FAC-1"])[2])

    def test_the_reviewed_task_is_marked_and_shown_in_full(self):
        text = "\n".join(scope.issue_lines(support.sample_issue(), ["FAC-413"], this="this pickup"))
        self.assertIn("← this pickup", text)
        self.assertIn("## Issue FAC-412", text)

    def test_summary_is_the_parent_title(self):
        issue = support.sample_issue()
        self.assertEqual(scope.summary(issue, "FAC-413"), issue[0]["summary"])
        self.assertEqual(scope.summary(issue, "FAC-999"), "")


if __name__ == "__main__":
    unittest.main()
