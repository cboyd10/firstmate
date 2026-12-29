import contextlib
import io
import pathlib
import re
import tempfile
import textwrap
import unittest

import support
from planning_loop.test_effort_map import DECISIONS, MAP

em = support.load_script("work/plan-jira-issues/scripts/jira_lint")
J_NUMBERS = em.judgment_numbers()


def evidence(overrides=None):
    lines = {n: f"J{n}: n/a: nothing applies, see the opening" for n in J_NUMBERS}
    lines[1] = 'J1: "Admins see every open hold on the holds page."'
    lines[10] = "J10: ALL-2, D1"
    lines[6] = "J6: holds-client/src/app/holds/holds.component.ts"
    lines.update(overrides or {})
    return "\n".join(f"* {lines[n]}" for n in J_NUMBERS if lines[n] is not None)


GOOD = textwrap.dedent("""\
    <!-- Audience: team. DRAFT or READY; deleted on release. -->
    # Show holds

    **Issue Type:** User Story

    **Original Estimate:** 12

    ## Description

    Admins see every open hold on the holds page. This is part of the holds feature.

    h3. Blocked by
    PROJ-2: the project the page lives in

    h3. Required behavior
    * The page lists open holds, newest first (see {{hold-list-mockup.png}}, source {{hold-list-mockup.html}}).
    * With no holds, the page says "No holds."

    h3. Implementation guide
    *Read these first:*
    * {{holds-client/src/app/holds/holds.component.ts}}
    * {{holds-api/src/main/java/HoldService.java}}

    Copy the list pattern in {{holds.component.ts}}.

    {code:javascript}
    // holds-client/src/app/holds/holds.component.ts
    holds$ = this.service.list();
    {code}

    {code:java}
    // holds-api/src/main/java/HoldService.java
    List<Hold> list() { return repo.findOpen(); }
    {code}

    h3. Test criteria
    * Should return open holds newest first.

    h3. Manual testing setup
    1. Seed two holds to see the "list" frame.
    2. Delete every hold to see the "empty" frame.

    ## Acceptance Criteria

    * Should list open holds newest first.
    * Should show "No holds." when there are none.

    ## Sub-tasks

    ### 1. Holds endpoint returns open holds

    **Original Estimate:** 6

    The endpoint the page reads.

    *Required behavior:*
    * The endpoint returns open holds.

    *Criteria met:*
    * Test: Should return open holds newest first.

    *Merge check:* call the endpoint and see the holds.

    ### 2. Holds page lists holds

    **Original Estimate:** 6

    The page.

    *Criteria met:*
    * Should list open holds newest first.
    * Should show "No holds." when there are none.

    *Merge check:* open the page.

    ## Attachments

    * hold-list-mockup.png: the list and empty frames
    * hold-list-mockup.html: its source

    ## Review

    Breakdown: One issue: one behavior, 12h.

    ### Estimate
    * Task 1: Orient 0.5 + Implement 3 (new query) + Tests 0.5 + Verify 0.5 + Manual 0 = 4.5h, rounded 6h
    * Task 2: Orient 1 + Implement 2.5 (copy the list) + Tests 0 + Verify 0.5 + Manual 0.5 = 4.5h, rounded 6h

    ### Judgment evidence
    """)


class LintTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        repo = pathlib.Path(self.tmp.name) / "repo"
        source = repo / "holds-client/src/app/holds/holds.component.ts"
        source.parent.mkdir(parents=True)
        source.write_text("x")
        self.dir = repo / ".claude" / "efforts" / "009-holds"
        (self.dir / "issues").mkdir(parents=True)
        (self.dir / "attachments").mkdir()
        (self.dir / "MAP.md").write_text(MAP)
        (self.dir / "DECISIONS.md").write_text(DECISIONS)
        (self.dir / "attachments" / "hold-list-mockup.png").write_text("png")
        (self.dir / "attachments" / "hold-list-mockup.html").write_text(
            '<section data-frame="list"></section><section data-frame="empty"></section>')

    def lint(self, text=None, evidence_text=None, kind=None):
        if kind:
            map_text = (self.dir / "MAP.md").read_text().replace("| 2 | Show holds | vertical |",
                                                                 f"| 2 | Show holds | {kind} |")
            (self.dir / "MAP.md").write_text(map_text)
        text = (text if text is not None else GOOD) + (evidence_text if evidence_text is not None else evidence())
        (self.dir / "issues" / "2-show-holds.md").write_text(text + "\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = em.main(["jira_lint", str(self.dir), "2"])
        return code, out.getvalue().splitlines()

    def assertFails(self, prefix, lines, fragment=""):
        hits = [l for l in lines if l.startswith(prefix) and fragment in l]
        self.assertTrue(hits, f"no {prefix} line containing {fragment!r} in:\n" + "\n".join(lines))


class Clean(LintTest):
    def test_good_issue(self):
        code, lines = self.lint()
        self.assertEqual(lines, ["Issue OK", "Judgment checks are yours (WRITE.md step 8)."], "\n".join(lines))
        self.assertEqual(code, 0)


class Mechanical(LintTest):
    def test_m1_order_unknown_and_na(self):
        text = GOOD.replace("h3. Test criteria", "h3. Extra\nN/A\n\nh3. Test criteria")
        text = text.replace("h3. Blocked by\nPROJ-2: the project the page lives in\n\n", "")
        text = text.replace("h3. Implementation guide", "h3. Manual testing setup\nN/A\n\nh3. Implementation guide", 1)
        _, lines = self.lint(text)
        self.assertFails("M1", lines, "Unknown description part: h3. Extra")
        self.assertFails("M1", lines, "out of order")
        self.assertFails("M1", lines, "h3. Manual testing setup says N/A")

    def test_m2_opening_length(self):
        _, lines = self.lint(GOOD.replace("This is part of the holds feature.", "One. Two. Three. Four. Five."))
        self.assertFails("M2", lines, "6 sentences")

    def test_m4_blocked_by(self):
        _, lines = self.lint(GOOD.replace("PROJ-2: the project", "PROJ-7: the project"))
        self.assertFails("M4", lines, "the map's blockers are PROJ-2")
        _, lines = self.lint(GOOD.replace("PROJ-2: the project the page lives in", "the project"))
        self.assertFails("M4", lines, "isn't `KEY: what it provides`")

    def test_m5_placeholders(self):
        text = GOOD.replace("newest first (see", "newest first {sort order} TBD, like #3, -not this-, (updated) (see")
        _, lines = self.lint(text)
        for fragment in ("{sort order}", "TBD", "issue number", "-not this-", "(updated)"):
            self.assertFails("M5", lines, fragment)

    def test_m5_effort_ids(self):
        for ref in ("R3", "D12.", "Q7", "F2", "effort 021", "Effort 021-plan-retro"):
            with self.subTest(ref=ref):
                _, lines = self.lint(GOOD.replace("newest first (see", f"newest first, per {ref} (see"))
                self.assertFails("M5", lines, f"effort id: ")
                self.assertTrue(any(ref.split("-")[0] in l for l in lines if l.startswith("M5")), lines)
        for text in ("ORA-00904", "a 3D chart", "UTF8", "R2-D2", "version D1.5", "d3 charts", "{{R3Service.java}}"):
            with self.subTest(text=text):
                _, lines = self.lint(GOOD.replace("newest first (see", f"newest first, {text} (see"))
                self.assertFalse([l for l in lines if l.startswith("M5 effort id")], lines)

    def test_m7_test_labels(self):
        _, lines = self.lint(GOOD.replace("* Should return open holds newest first.\n\nh3. Manual",
                                          "* Should return open holds newest first.\n* Unit: Should sort.\n\nh3. Manual"))
        self.assertFails("M7", lines, "label: Unit: Should sort.")

    def test_m8_assignment(self):
        _, lines = self.lint(GOOD.replace("* Test: Should return open holds newest first.",
                                          "* Should return open holds newest first."))
        self.assertFails("M8", lines, "without the `Test:` prefix")
        _, lines = self.lint(GOOD.replace('*Criteria met:*\n* Should list open holds newest first.\n',
                                          '*Criteria met:*\n'))
        self.assertFails("M8", lines, "assigned to 0 tasks, not 1: Should list open holds newest first.")

    def test_m9_merge_check_and_size(self):
        text = GOOD.replace("*Merge check:* open the page.\n", "").replace("**Original Estimate:** 6\n\nThe page.",
                                                                         "**Original Estimate:** 4\n\nThe page.")
        _, lines = self.lint(text)
        self.assertFails("M9", lines, "has no Merge check")
        self.assertFails("M9", lines, "not 3h or 6h")

    def test_m10_arithmetic(self):
        text = GOOD.replace("Manual 0 = 4.5h, rounded 6h", "Manual 0 = 5h, rounded 6h")
        text = text.replace("Implement 2.5 (copy the list)", "Implement 2.5")
        text = text.replace("**Original Estimate:** 12", "**Original Estimate:** 15")
        _, lines = self.lint(text)
        self.assertFails("M10", lines, "parts sum to 4.5h, not the raw 5h")
        self.assertFails("M10", lines, "no one-line reason")
        self.assertFails("M10", lines, "isn't the sum of its tasks (12h)")

    def test_m10_rounding_ties_up_and_cap(self):
        self.assertEqual(em.rounded(4.5), 6.0)
        self.assertEqual(em.rounded(4.25), 3.0)
        self.assertEqual(em.rounded(1), 3.0)
        _, lines = self.lint(GOOD.replace("= 4.5h, rounded 6h\n* Task 2", "= 4.5h, rounded 3h\n* Task 2"))
        self.assertFails("M10", lines, "rounds to 6h, not 3h")

    def test_m10_parent_without_tasks(self):
        text = GOOD.split("## Sub-tasks")[0] + "## Attachments" + GOOD.split("## Attachments")[1]
        text = text.replace("**Original Estimate:** 12", "**Original Estimate:** 6")
        text = text.replace("* Task 2: Orient 1 + Implement 2.5 (copy the list) + Tests 0 + Verify 0.5 + Manual 0.5 = 4.5h, rounded 6h\n", "")
        _, lines = self.lint(text)
        self.assertFalse([l for l in lines if l.startswith("M10")], "\n".join(lines))
        _, lines = self.lint(text.replace("**Original Estimate:** 6", "**Original Estimate:** 3"))
        self.assertFails("M10", lines, "isn't the rounded 6h")

    def test_m11_m18_m20_code(self):
        text = GOOD.replace("{code:javascript}", "{code:typescript}").replace(
            "// holds-api/src/main/java/HoldService.java", "// holds-client/src/app/holds/holds.component.ts")
        _, lines = self.lint(text)
        self.assertFails("M11", lines)
        self.assertFails("M20", lines, "has 2 code blocks")
        _, lines = self.lint(GOOD.replace("List<Hold> list()", "**bold** (*) List<Hold> list()").replace(
            "Copy the list pattern", "Copy the (*) pattern — here"))
        self.assertFails("M18", lines, "Non-ASCII")
        self.assertFails("M18", lines, "Emoticon text (*)")

    def test_m12_m13_m14_attachments(self):
        (self.dir / "attachments" / "hold-list-mockup.html").write_text(
            '<section data-frame="list"></section><section data-frame="loading"></section>')
        _, lines = self.lint(GOOD.replace("* hold-list-mockup.html: its source\n", "* hold-list-mockup.html: its source\n* notes.txt: notes\n"))
        self.assertFails("M13", lines, '"loading"')
        self.assertFails("M14", lines, "attachments/notes.txt is listed but doesn't exist")
        self.assertFails("M14", lines, "never names notes.txt")
        _, lines = self.lint(GOOD.replace("* hold-list-mockup.png: the list and empty frames\n", ""))
        self.assertFails("M12", lines, "has no hold-list-mockup.png listed")

    def test_m16_review_order(self):
        text = GOOD.replace("Breakdown: One issue: one behavior, 12h.\n\n### Estimate",
                            "### Unbacked choices\n* x\n\nBreakdown: late\n\n### Estimate")
        _, lines = self.lint(text, evidence() + "\n\n### Ungrilled required behavior\n* y")
        self.assertFails("M16", lines, "doesn't start with the Breakdown")
        self.assertFails("M16", lines, "out of order")

    def test_m17_investigation(self):
        _, lines = self.lint(kind="investigation")
        self.assertFails("M17", lines, "exactly one criterion")
        self.assertFails("M17", lines, "no test criteria and no technical tasks")
        self.assertFails("M9", lines, "a investigation has none")

    def test_m19_paths(self):
        _, lines = self.lint(GOOD.replace("Copy the list pattern in {{holds.component.ts}}",
                                          "Copy the list pattern in {{holds-client/src/app/holds/holds.component.ts}}"
                                          ", not {{a/HoldService.java}}"))
        self.assertFalse([l for l in lines if "M19" in l and "{{holds-client" in l])  # allowed in Read these first too
        self.assertFails("M19", lines, "a/HoldService.java")


    def test_m19_parent_folder_when_names_collide(self):
        text = GOOD.replace("* {{holds-api/src/main/java/HoldService.java}}",
                            "* {{holds-api/src/main/java/HoldService.java}}\n* {{audit-api/src/main/java/HoldService.java}}")
        text = text.replace("Copy the list pattern in {{holds.component.ts}}",
                            "Copy {{holds.component.ts}}; change {{java/HoldService.java}}")
        _, lines = self.lint(text)
        self.assertFalse([l for l in lines if l.startswith("M19")], "\n".join(lines))

class Evidence(LintTest):
    def test_missing_and_bad_citations(self):
        _, lines = self.lint(evidence_text=evidence({
            2: None,
            3: 'J3: "words that are not in the issue"',
            4: "J4: D99 and R42",
            5: "J5: NG-999",
            7: "J7: no/such/file.ts",
            8: "J8: nothing cited here",
            9: "J9: n/a:",
        }) + "\n* J99: \"Admins\"")
        self.assertFails("Judgment evidence", lines, "J2 is missing")
        self.assertFails("Judgment evidence", lines, "J3 quote isn't in the issue")
        self.assertFails("Judgment evidence", lines, "J4 cites D99")
        self.assertFails("Judgment evidence", lines, "J4 cites R42")
        self.assertFails("Judgment evidence", lines, "J5 cites NG-999")
        self.assertFails("Judgment evidence", lines, "J7 cites no/such/file.ts")
        self.assertFails("Judgment evidence", lines, "J8 cites nothing")
        self.assertFails("Judgment evidence", lines, "J9 n/a needs a reason")
        self.assertFails("Judgment evidence", lines, "J99 isn't in a judgment table")
        self.assertEqual(lines[-1], "Judgment checks are yours (WRITE.md step 8).")

    def test_no_evidence_block(self):
        _, lines = self.lint(GOOD.replace("### Judgment evidence\n", ""), "")
        self.assertFails("Judgment evidence", lines, "no ### Judgment evidence")


class Standalone(LintTest):
    """--file: a pickup's REVISION, linted with no effort; the checks that need the map are skipped."""

    def run_file(self, *swaps, review=False):
        text = GOOD + evidence() if review else GOOD[:GOOD.index("\n## Review")] + "\n"
        for old, new in swaps:
            self.assertIn(old, text)
            text = text.replace(old, new)
        path = pathlib.Path(self.tmp.name) / "revision.md"
        path.write_text(text)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = em.main(["jira_lint", "--file", str(path)])
        return code, out.getvalue().splitlines()

    def test_clean_revision_prints_standalone_ok(self):
        code, lines = self.run_file()
        self.assertEqual(lines, ["Issue OK (standalone)", "Judgment checks are yours (WRITE.md step 8)."], "\n".join(lines))
        self.assertEqual(code, 0)

    def test_map_and_kind_checks_are_skipped_file_checks_run(self):
        code, lines = self.run_file(("*Merge check:*", "*Merged:*"))
        self.assertFalse([l for l in lines if l.startswith("M9") and "Merge check" in l], lines)
        code, lines = self.run_file(("PROJ-2: the project", "PROJ-9: the project"))
        self.assertFalse([l for l in lines if l.startswith("M4")], lines)
        code, lines = self.run_file(("PROJ-2: the project", "the project"))
        self.assertFails("M4", lines, "isn't `KEY: what it provides`")
        code, lines = self.run_file(("{{holds.component.ts}}", "{placeholder}"))
        self.assertEqual(code, 1)
        self.assertFails("M5", lines, "Placeholder")

    def test_refuses_a_review_section_and_a_missing_file(self):
        code, lines = self.run_file(review=True)
        self.assertEqual(code, 1)
        self.assertIn("Refused: revision.md has a ## Review section", lines[0])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = em.main(["jira_lint", "--file", self.tmp.name + "/none.md"])
        self.assertEqual((code, out.getvalue().split(":")[0]), (1, "Refused"))


class EstimateTableDrift(unittest.TestCase):
    """effort_map's estimate arithmetic matches jira-formats' Estimates section."""

    def test_table_matches_code(self):
        text = em.JIRA_FORMATS.read_text(encoding="utf-8")
        section = text[text.index("## Estimates"):text.index("## Review (DRAFT only)")]
        parts = [p.lower() for p in re.findall(r"(?m)^\| (Orient|Implement|Tests|Verify|Manual check) \|", section)]
        self.assertEqual([p.split()[0] for p in parts], list(em.firstmate_issue.ESTIMATE_PARTS))
        self.assertIn("Round the raw sum to the nearest of 3 or 6; ties round up.", section)
        self.assertIn("A task over 6h raw splits.", section)
        self.assertIn("is at most 18h", section)
        self.assertIn("must be at least the raw\n  total", section)
        self.assertIn("Setup slices use Orient, Implement, and Manual check.", section)


if __name__ == "__main__":
    unittest.main()
