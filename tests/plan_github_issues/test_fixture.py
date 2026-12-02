"""The GitHub fixture ticket (tests/fixtures/tickets/github-complete.md),
which the pickup machine reuses: it passes gh_lint, and gh_tables reads from
it every field pickup's plan needs, Planned against and the Change column
included."""

import unittest

import support

gh_tables = support.load_script("personal/github-formats/scripts/gh_tables.py")
ISSUE = gh_tables.parse(support.GITHUB_TICKET.read_text())


class Fixture(unittest.TestCase):
    def test_header_and_autonomy(self):
        self.assertEqual((ISSUE.title, ISSUE.repo, ISSUE.autonomy),
                         ("Archive a recipe from the recipe list", "lead/recipes", "afk"))
        self.assertEqual(ISSUE.blocked_by(), ([("#12", "the recipe list's filter bar")], []))

    def test_criteria(self):
        self.assertEqual([c for c, _ in ISSUE.criteria], ["TR-1", "AC-1", "AC-2", "AC-3", "AC-4", "TC-1"])
        self.assertTrue(dict(ISSUE.criteria)["AC-4"].startswith("Should still"))

    def test_plan_tables(self):
        self.assertEqual(ISSUE.column("Read first", "Path#symbol")[0], "src/recipes/service.py#archive_shopping_items")
        self.assertTrue(ISSUE.column("Read first", "Why")[0].startswith("Pattern to copy:"))
        files = ISSUE.rows("Files to change")
        self.assertEqual([(gh_tables.plain(r["Path"]), r["Change"], r["Kind"]) for r in files][:2],
                         [("migrations/0007_archived_at.sql", "add", "prod"), ("src/recipes/service.py", "edit", "prod")])
        self.assertEqual(ISSUE.column("Test seams", "Test seam"), ["RecipeService.archive()", "GET /recipes", "RecipeList"])
        self.assertEqual(ISSUE.rows("No-TDD"), [])
        self.assertEqual(len(ISSUE.steps), 4)
        self.assertEqual([(gh_tables.plain(r["Command"]), r["Timeout min"]) for r in ISSUE.rows("Verify")][0],
                         ("pytest -q", "15"))
        self.assertEqual(ISSUE.planned_against, "a1b2c3d")

    def test_posted_body(self):
        body = ISSUE.posted_body()
        self.assertTrue(body.startswith("Cooks archive recipes"))
        self.assertTrue(body.rstrip().endswith("## Planned against\n\na1b2c3d"))
        self.assertEqual(ISSUE.labels, [])

    def test_a_labels_line_is_read_and_not_posted(self):
        issue = gh_tables.parse("# Share a recipe\n\n**Labels:** deferred\n\n## Idea\n\nShare it.\n")
        self.assertEqual(issue.labels, ["deferred"])
        self.assertEqual(issue.posted_body(), "## Idea\n\nShare it.\n")


if __name__ == "__main__":
    unittest.main()
