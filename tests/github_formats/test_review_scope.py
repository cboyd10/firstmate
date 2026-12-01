"""github-formats gh_review_scope on tests/fixtures/tickets/github-complete.md:
criteria rows with the issue's visible IDs, the Should still row, layers,
the quote corpus, and the brief's Issue section (D11)."""

import sys
import unittest

import support

sys.path.insert(0, str(support.SKILLS / "personal" / "github-formats" / "scripts"))
import gh_review_scope as scope  # noqa: E402
import gh_tables  # noqa: E402
import review_validate  # noqa: E402  (on the path through gh_review_scope)

FIXTURE = support.REPO / "tests" / "fixtures" / "tickets" / "github-complete.md"


def issue(body=None):
    text = FIXTURE.read_text(encoding="utf-8")
    parsed = gh_tables.parse(text)
    return {"repo": "lead/recipes", "number": 41, "title": parsed.title, "url": "https://github.com/lead/recipes/issues/41",
            "state": "OPEN", "labels": ["afk"], "body": parsed.posted_body() if body is None else body}


class CriteriaTest(unittest.TestCase):
    def test_rows_keep_the_visible_numbers_and_should_still_keeps_its_ac_id(self):
        c = scope.extract_criteria(issue(), "issue-41")
        self.assertEqual((c["scope"], c["planned"]), ("issue #41", True))
        self.assertEqual([(r["id"], r["type"]) for r in c["rows"]],
                         [("TR-1", "TR"), ("AC-1", "AC"), ("AC-2", "AC"), ("AC-3", "AC"), ("AC-4", "SS"), ("TC-1", "TC")])
        self.assertTrue(all(r["scope"] == "in" for r in c["rows"]))
        self.assertEqual(c["rows"][4]["source"], "#41 · Acceptance criteria")
        self.assertTrue(c["rows"][4]["quote"].startswith("Should still delete a recipe"))

    def test_no_criteria_sections_means_unplanned(self):
        c = scope.extract_criteria(issue("## Autonomy\n\nafk\n"), "issue-41")
        self.assertEqual((c["planned"], c["rows"]), (False, []))
        self.assertFalse(scope.has_planned_criteria(issue("## Autonomy\n\nafk\n")))
        self.assertTrue(scope.has_planned_criteria(issue()))


class LayersTest(unittest.TestCase):
    def test_ruleset_layers_come_from_the_paths(self):
        self.assertEqual(scope.guide_layers(issue(), "issue-41"), ["oracle-sql", "testing"])

    def test_the_issue_layers_are_the_prod_rows_layer_column(self):
        self.assertEqual(scope.issue_layers(issue()), ["data", "back end", "front end"])


class CorpusTest(unittest.TestCase):
    def test_quotes_match_with_or_without_backticks(self):
        corpus = scope.issue_corpus(issue())
        for quote in ("Should list only archived recipes when the \"Archived\" filter is chosen.",
                      "GET /recipes takes archived=true to list archived recipes",
                      "`GET /recipes` takes `archived=true`",
                      "Archive a recipe from the recipe list"):
            with self.subTest(quote=quote):
                self.assertIn(review_validate.normalize(quote), corpus)
        self.assertNotIn(review_validate.normalize("Should archive every recipe"), corpus)


class IssueLinesTest(unittest.TestCase):
    def test_the_whole_body_with_the_binding_sections_named(self):
        text = "\n".join(scope.issue_lines(issue(), ["issue-41"]))
        self.assertIn("## Issue lead/recipes#41 (OPEN, afk): Archive a recipe from the recipe list", text)
        self.assertIn("Binding: Required behavior, Technical requirements, Acceptance criteria, Test criteria.", text)
        self.assertIn("## Files to change", text)
        self.assertNotIn("## Review", text)
        self.assertEqual(scope.summary(issue(), "issue-41"), "Archive a recipe from the recipe list")


if __name__ == "__main__":
    unittest.main()


class PullRequestTest(unittest.TestCase):
    """A pull request review hands the linked issues as a list (review-github-pr's bundle)."""

    def test_no_linked_issue_is_the_no_issue_section(self):
        lines = scope.issue_lines([], [], this="this PR")
        self.assertEqual(lines[0], "## Issue")
        self.assertIn("No linked issue: Purpose and Coverage are omitted.", lines[2])
        self.assertEqual(scope.issue_corpus([]), "")
        self.assertFalse(scope.has_planned_criteria([]))

    def test_a_linked_issue_says_how_it_is_linked(self):
        linked = {**issue(), "linked": "closing reference"}
        lines = scope.issue_lines([linked], ["lead/recipes#41"], this="this PR")
        self.assertTrue(lines[0].startswith("## Issue lead/recipes#41 (OPEN, afk): "))
        self.assertIn("The whole issue holds this PR. Linked by its closing reference. Binding:", lines[2])
        self.assertEqual(lines, scope.issue_lines(linked, ["lead/recipes#41"], this="this PR"))
        self.assertNotIn("Linked by", scope.issue_lines(issue(), ["issue-41"])[2])
