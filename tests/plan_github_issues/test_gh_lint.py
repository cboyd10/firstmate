"""gh_lint: the GitHub connector's mechanical checks G1-G15 (plan-github-issues
WRITE.md, Mechanical checks). The fixture
passes; each check fails a fixture changed to break it."""

import pathlib
import shutil
import subprocess
import tempfile
import unittest

import support

gh_lint = support.load_script("personal/plan-github-issues/scripts/gh_lint")
SCRIPT = support.SKILLS / "personal" / "plan-github-issues" / "scripts" / "gh_lint"
TICKET = support.GITHUB_TICKET.read_text()


class GhLintTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def problems(self, *swaps, state="CANDIDATE", origin="git@github.com:lead/recipes.git"):
        """gh_lint's problems for the fixture with each (old, new) swap applied."""
        text = TICKET
        for old, new in swaps:
            self.assertIn(old, text)
            text = text.replace(old, new)
        effort = support.github_effort(tempfile.mkdtemp(dir=self.tmp), state=state, origin=origin, ticket=text)
        m, c = gh_lint.gh_common.load(effort)
        return gh_lint.lint_problems(m, c, 2)

    def assertProblem(self, code, problems, fragment=""):
        hits = [p for p in problems[0] if p.startswith(code + " ") and fragment in p]
        self.assertTrue(hits, f"no {code} problem with {fragment!r} in {problems[0]}")


class Clean(GhLintTest):
    def test_fixture_passes_with_its_size(self):
        self.assertEqual(self.problems(), ([], "r3 c4/3 t3 s4"))

    def test_cli_prints_issue_ok_and_the_footer(self):
        effort = support.github_effort(self.tmp)
        result = subprocess.run([str(SCRIPT), str(effort), "2"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout.splitlines(),
                         ["Issue OK · size r3 c4/3 t3 s4", "Judgment checks are yours (WRITE.md step 8)."])

    def test_cli_problems_exit_1_and_usage_exits_2(self):
        effort = support.github_effort(self.tmp, ticket=TICKET.replace("a1b2c3d", "main"))
        result = subprocess.run([str(SCRIPT), str(effort), "2"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("G11", result.stdout)
        self.assertEqual(subprocess.run([str(SCRIPT), str(effort)], capture_output=True).returncode, 2)

    def test_reads_limits_and_orders_from_the_rule_files(self):
        self.assertEqual(gh_lint.limits(), {"read_set": 12, "prod_files": 6, "layers": 3, "test_seams": 3,
                                            "steps": 6})
        order, required, review = gh_lint.formats()
        self.assertEqual(order[0], "Blocked by")
        self.assertEqual(order[-3:], ["Planned against", "Attachments", "Review"])
        self.assertEqual(required, ["Autonomy", "Required behavior", "Acceptance criteria", "Read first",
                                    "Files to change", "Test seams", "Steps", "Verify", "Planned against"])
        self.assertEqual(review[0], "Ungrilled required behavior")
        self.assertEqual(review[-1], "Judgment evidence")


class Checks(GhLintTest):
    def test_g1_title_repo_order_required_na_and_none(self):
        self.assertProblem("G1", self.problems(("**Repo:** lead/recipes", "Repo: recipes")), "Repo")
        p = self.problems(("## Out of scope\n", "## Notes\n\nx\n\n## Out of scope\n"))
        self.assertProblem("G1", p, "Unknown section: ## Notes")
        moved = self.problems(("## Autonomy\n\nafk\n\n", ""), ("## Planned against", "## Autonomy\n\nafk\n\n## Planned against"))
        self.assertProblem("G1", moved, "out of order")
        self.assertProblem("G1", self.problems(("## Steps\n", "## Stages\n")), "Required section missing: ## Steps")
        self.assertProblem("G1", self.problems(("- Renaming the service's `delete()`: a cleanup with no behavior "
                                                "change; not planned.", "N/A")), "says N/A")
        self.assertProblem("G1", self.problems(("- Renaming the service's `delete()`: a cleanup with no behavior "
                                                "change; not planned.", "None.")), "never")

    def test_g1_none_in_read_first_only_for_hitl(self):
        read_first = TICKET.split("## Read first\n")[1].split("## Files to change")[0]
        p = self.problems((read_first, "\nNone.\n\n"))
        self.assertProblem("G1", p, "## Read first says None.; that's allowed only in a hitl issue")

    def test_g2_opening_sentences(self):
        opening = TICKET.split("**Repo:** lead/recipes\n\n")[1].split("\n\n## Blocked by")[0]
        self.assertProblem("G2", self.problems((opening, "")), "0 sentences")
        self.assertProblem("G2", self.problems((opening, "One. Two. Three. Four. Five. Six.")), "6 sentences")

    def test_g3_blocked_by_matches_the_map(self):
        self.assertProblem("G3", self.problems(("- #12: the recipe list's filter bar", "- #13: the bar")),
                           "names lead/recipes#13; the map's blockers are lead/recipes#12")
        self.assertProblem("G3", self.problems(("- #12: the recipe list's filter bar", "Depends on #12")),
                           "isn't `- #n")

    def test_g3_a_blocker_in_the_home_repo_from_another_repo(self):
        p = self.problems(("**Repo:** lead/recipes", "**Repo:** lead/infra"))
        self.assertProblem("G3", p, "names lead/infra#12; the map's blockers are lead/recipes#12")
        swapped = self.problems(("**Repo:** lead/recipes", "**Repo:** lead/infra"),
                                ("- #12: the", "- lead/recipes#12: the"))
        self.assertFalse([x for x in swapped[0] if x.startswith("G3")], swapped[0])

    def test_g4_autonomy(self):
        self.assertProblem("G4", self.problems(("## Autonomy\n\nafk", "## Autonomy\n\nhitl")), "must be `afk`")
        hitl = ("## Autonomy\n\nafk", "## Autonomy\n\nhitl — **Cannot:** add the router rule — "
                                      "**Because:** the router is outside every repo")
        # A hitl issue lists the files the user changes, prod rows included.
        self.assertNotIn("G4 ", str(self.problems(hitl)))

    def test_g5_read_first(self):
        self.assertProblem("G5", self.problems(("| Pattern to copy: the soft", "| The soft")), "0 \"Pattern to copy:\"")
        rows = "".join(f"| `src/f{i}.py#f` | Why {i} |\n" for i in range(12))
        self.assertProblem("G5", self.problems(("| `web/src/RecipeList.tsx#RecipeList` |", rows + "| `web/src/RecipeList.tsx#RecipeList` |")),
                           "15 rows; the read-set limit is 12")
        self.assertProblem("G5", self.problems(("| Path#symbol | Why |", "| Path | Why |")), "columns are Path, Why")

    def test_g6_files_to_change(self):
        p = self.problems(("| `src/recipes/routes.py` | edit | prod |", "| `src/recipes/routes.py` | modify | code |"))
        self.assertProblem("G6", p, "Change must be add, edit, or delete")
        self.assertProblem("G6", p, "Kind must be prod, test, or doc")
        self.assertProblem("G6", self.problems(("| prod | back end | `archived=true`", "| prod | infra | `archived=true`")),
                           "4 layers")
        extra = "".join(f"| `src/x{i}.py` | add | prod | back end | x |\n" for i in range(3))
        self.assertProblem("G6", self.problems(("| `tests/test_archive.py` |", extra + "| `tests/test_archive.py` |")),
                           "7 prod rows; the production-file limit is 6")

    def test_g7_test_seams(self):
        self.assertProblem("G7", self.problems(("| the database |", "|  |")), "Misses is empty")
        extra = "| `Job` | AC-1 | a | b |\n"
        self.assertProblem("G7", self.problems(("| `RecipeList` | AC-1 |", extra + "| `RecipeList` | AC-1 |")),
                           "4 rows; the test-seam limit is 3")

    def test_g8_every_criterion_covered_and_every_name_real(self):
        p = self.problems(("| `RecipeList` | AC-1 |", "| `RecipeList` | AC-9 |"))
        self.assertProblem("G8", p, "AC-1 isn't in any")
        self.assertProblem("G8", p, "AC-9 is named in Criteria but the issue has no such criterion")
        covered = self.problems(("| `RecipeList` | AC-1 |", "| `RecipeList` | AC-2 |"),
                                ("## No-TDD\n\nNone.", "## No-TDD\n\n| Criteria | Reason | Check |\n|---|---|---|\n"
                                                       "| AC-1 | Toast timing | `npm test -- toast` exits 0 |"))
        self.assertFalse([x for x in covered[0] if x.startswith("G8")], covered[0])

    def test_g9_steps(self):
        self.assertProblem("G9", self.problems(("4. Add the menu", "- Add the menu")), "isn't a numbered step")
        more = "".join(f"{i}. Step {i}; `pytest -q` passes.\n" for i in range(5, 8))
        self.assertProblem("G9", self.problems(("\n\n## Verify", "\n" + more + "\n## Verify")),
                           "7 steps; the steps limit is 6")

    def test_g10_verify(self):
        self.assertProblem("G10", self.problems(("| `pytest -q` | 15 |", "| `pytest -q` | 15m |")), "whole number")
        verify = TICKET.split("## Verify\n")[1].split("## Out of scope")[0]
        self.assertProblem("G1", self.problems((verify, "\nNone.\n\n")), "## Verify says None.")

    def test_g11_planned_against(self):
        self.assertProblem("G11", self.problems(("a1b2c3d", "a1b2")), "7-40 character")

    def test_g12_placeholders_and_markers(self):
        p = self.problems(("The recipe list shows every recipe.", "The recipe list shows {count} recipes. TBD."))
        self.assertProblem("G12", p, "{count}")
        self.assertProblem("G12", p, "TBD")
        self.assertProblem("G12", self.problems(("only be deleted", "~~only~~ be deleted (updated)")), "~~only~~")
        self.assertProblem("G12", self.problems(("only be deleted", "only be deleted (updated)")), "(updated)")
        code = self.problems(("`GET /recipes` takes", "`GET /recipes/{id}` takes"))
        self.assertFalse([x for x in code[0] if x.startswith("G12")], code[0])

    def test_g13_numbered_lists(self):
        self.assertProblem("G13", self.problems(("1. Should keep a recipe's", "- Should keep a recipe's")),
                           "## Test criteria line isn't a numbered item")

    def test_g14_review(self):
        self.assertProblem("G14", self.problems(("Breakdown: One issue", "Note: One issue")), "Breakdown: line")
        self.assertProblem("G14", self.problems(("### Unbacked choices", "### Choices")), "Unknown Review part")
        moved = self.problems(("### Unbacked choices", "### Backed details x"), ("### Backed details\n", "### Unbacked choices\n"))
        self.assertProblem("G14", moved, "Unknown Review part: ### Backed details x")

    def test_judgment_evidence(self):
        p = self.problems(("- J27: n/a: afk\n", ""), ("- J1: \"Cooks archive", "- J1: \"Cats archive"))
        self.assertIn("Judgment evidence: J27 is missing.", p[0])
        self.assertTrue([x for x in p[0] if "J1 quote isn't in the issue" in x], p[0])
        self.assertIn("Judgment evidence: J9 isn't in a judgment table (CONTENT.md, UI-SPEC.md, WRITE.md).",
                      self.problems(("- J27: n/a: afk", "- J27: n/a: afk\n- J9: n/a: Jira only"))[0])

    def test_g15_attachments(self):
        p = self.problems(("- archive-mockup.png: the same, rendered\n", ""))
        self.assertProblem("G15", p, "archive-mockup.html has no archive-mockup.png listed")
        named = self.problems(("1. The filter bar has", "1. As archive-mockup.png shows, the filter bar has"))
        self.assertProblem("G15", named, "The posted sections name archive-mockup.png")
        self.assertProblem("G15", self.problems(("- archive-mockup.png: the same, rendered", "- the png")),
                           "isn't listed as")


class Standalone(GhLintTest):
    """--file: a pickup's REVISION, linted with no effort; the checks that need the map are skipped."""

    def run_file(self, *swaps, review=False):
        text = TICKET if review else TICKET[:TICKET.index("\n## Review")] + "\n"
        for old, new in swaps:
            self.assertIn(old, text)
            text = text.replace(old, new)
        path = pathlib.Path(self.tmp) / "revision.md"
        path.write_text(text)
        return subprocess.run([str(SCRIPT), "--file", str(path)], capture_output=True, text=True)

    def test_clean_revision_prints_standalone_ok(self):
        result = self.run_file()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout.splitlines(),
                         ["Issue OK (standalone) · size r3 c4/3 t3 s4", "Judgment checks are yours (WRITE.md step 8)."])

    def test_blockers_are_not_matched_against_a_map(self):
        self.assertEqual(self.run_file(("- #12: the", "- #13: the")).returncode, 0)
        result = self.run_file(("- #12: the recipe list's filter bar", "- the filter bar"))
        self.assertIn("G3 Blocked by line isn't", result.stdout)

    def test_file_checks_still_run(self):
        result = self.run_file(("a1b2c3d", "main"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("G11", result.stdout)

    def test_refuses_a_review_section_and_a_missing_file(self):
        result = self.run_file(review=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Refused: revision.md has a ## Review section", result.stdout)
        missing = subprocess.run([str(SCRIPT), "--file", self.tmp + "/none.md"], capture_output=True, text=True)
        self.assertEqual((missing.returncode, missing.stdout.split(":")[0]), (1, "Refused"))


if __name__ == "__main__":
    unittest.main()
