import contextlib
import datetime
import io
import pathlib
import tempfile
import textwrap
import os
import unittest
from unittest import mock

import support
from fakes.gh import FakeGh

MAP = textwrap.dedent("""\
    <!-- Audience: human. The one file to open to see where this effort stands. -->
    # 009 · holds

    **Destination:** holds.

    **Status:** OPEN · **Home repo:** app · **Epic:** PROJ-1
    **Connector:** plan-jira-issues · **Started:** 2026-11-01 · **Updated:** 2026-11-01
    **Code checked:** abc123

    ## Ready to paste

    Nothing yet.

    ## Planning rules

    None.

    ## Requirements

    - R1 · Admins see holds → #1, #2
    - R2 · Admins release holds, a long requirement that wraps onto
      the next line → #3-#4, Q1
    - R3 · Holds email → out of scope (D3)

    ## Coverage

    Gap check: 2026-11-01, through R3 and #5

    ## Issues

    ### Holds

    | # | Title | Kind | State | Key | Blocked by | Waits on | Rests on | Size |
    |---|---|---|---|---|---|---|---|---|
    | 1 | Set up the project | setup | RELEASED | PROJ-2 | — | — | D1 | 3h |
    | 2 | Show holds | vertical | CANDIDATE | | #1 | — | D1 | |
    | 3 | Release a hold | vertical | CANDIDATE | PROJ-4 (reserved) | #2 | Q1 | D2 | |
    | 4 | Release many holds | vertical | CANDIDATE | | #3 | — | D2 | |

    ### Other

    | # | Title | Kind | State | Key | Blocked by | Waits on | Rests on | Size |
    |---|---|---|---|---|---|---|---|---|
    | 5 | Fix the date format | fix | CANDIDATE | | — | — | — | |

    ## Open questions

    | Q | Question | Answered by | Blocks | Asked | Interim |
    |---|---|---|---|---|---|
    | Q1 | Can a hold be released twice? | planner | #3 | | |

    ## Unknowns

    None.

    ## Decisions

    - 2026-11-01 · D1 · Holds live in one table
    """)

DECISIONS = textwrap.dedent("""\
    <!-- Audience: human. Append-only. -->
    # decisions

    ## D1 · Holds live in one table · 2026-11-01

    **Decided:** one table.

    ## D2 · Release is permanent · 2026-11-01

    **Decided:** no undo.
    **Superseded by:** D3

    ## D3 · No email · 2026-11-02

    **Decided:** no email.
    """)

ISSUE = textwrap.dedent("""\
    <!-- Audience: team. DRAFT or READY; deleted on release. -->
    # Show holds

    **Issue Type:** User Story

    ## Description

    Admins see holds.

    ## Attachments

    * hold-list-mockup.png: the list
    * hold-list-mockup.html: its source

    ## Review

    Breakdown: One issue.
    Cold read: pass, 0 questions, 0 assumptions, sonnet
    """)


class EffortMapTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = pathlib.Path(self.tmp.name) / "009-holds"
        (self.dir / "issues").mkdir(parents=True)
        (self.dir / "attachments").mkdir()
        (self.dir / "MAP.md").write_text(MAP)
        (self.dir / "DECISIONS.md").write_text(DECISIONS)
        self.em = support.load_script("shared/planning-loop/scripts/effort_map")
        # release runs the Jira connector's descriptions command: an empty cache, never the real one
        env = mock.patch.dict(os.environ, {"FIRSTMATE_JIRA_CACHE_DIR": str(pathlib.Path(self.tmp.name) / "cache"),
                                           "FIRSTMATE_JIRA_BASE_URL": "https://jira.test"})
        env.start()
        self.addCleanup(env.stop)

    def run_map(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = self.em.main(["effort_map", str(self.dir), *args])
        return code, out.getvalue()

    def map_text(self):
        return (self.dir / "MAP.md").read_text()

    def row_line(self, num):
        return next(line for line in self.map_text().splitlines() if line.startswith(f"| {num} |"))

    def write_issue(self, num, name="show-holds", text=ISSUE):
        path = self.dir / "issues" / f"{num}-{name}.md"
        path.write_text(text)
        return path

    def set_row(self, num, state):
        text = self.map_text()
        line = self.row_line(num)
        cells = [c.strip() for c in line.strip("|").split("|")]
        cells[3] = state
        (self.dir / "MAP.md").write_text(text.replace(line, "| " + " | ".join(cells) + " |"))


class Check(EffortMapTest):
    def test_clean_map(self):
        code, out = self.run_map("check")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0], "Map OK")

    def test_bad_targets(self):
        text = self.map_text().replace("→ #1, #2", "→ #1, #9, parity audit").replace("(D3)", "(D8)")
        (self.dir / "MAP.md").write_text(text)
        code, out = self.run_map("check")
        self.assertEqual(code, 1)
        self.assertIn("R1 → #9: not on the map: #9", out)
        self.assertIn('R1 → "parity audit": not an issue', out)
        self.assertIn("R3 → out of scope (D8): D8 isn't in DECISIONS.md.", out)

    def test_q_blocks_must_match_waits_on(self):
        (self.dir / "MAP.md").write_text(self.map_text().replace("| planner | #3 |", "| planner | #3, #4 |"))
        _, out = self.run_map("check")
        self.assertIn("Q1 Blocks #3, #4, but the issues waiting on it are #3.", out)

    def test_file_presence_and_review(self):
        self.write_issue(2)
        _, out = self.run_map("check")
        self.assertIn("#2 is CANDIDATE but has a file: issues/2-show-holds.md.", out)
        self.write_issue(3)
        self.assertNotIn("#3 is CANDIDATE but has a file", self.run_map("check")[1])
        self.set_row(2, "READY")
        _, out = self.run_map("check")
        self.assertIn("#2 is READY but issues/2-show-holds.md still has ## Review.", out)
        self.assertIn("Ready to paste lists none, but the READY issues are #2.", out)
        self.set_row(4, "DRAFT")
        self.assertIn("#4 is DRAFT but has 0 files", self.run_map("check")[1])

    def test_missing_decisions_duplicates_and_session(self):
        text = self.map_text().replace("| — | D1 | |", "| — | D7 | |", 1).replace("| 5 |", "| 4 |")
        (self.dir / "MAP.md").write_text(text)
        (self.dir / "SESSION.md").write_text("x\n" * 41)
        _, out = self.run_map("check")
        self.assertIn("#2 Rests on D7, which isn't in DECISIONS.md.", out)
        self.assertIn("#4 is used more than once.", out)
        self.assertIn("SESSION.md is 41 lines, over 40.", out)

    def test_deferred_future_ideas(self):
        scope = ("\n## Out of scope\n\n"
                 "- **Bulk export** (future idea, deferred PROJ-9): later. Trigger: Q1.\n"
                 "- **Audit log** (future idea): later. Trigger: asked for.\n")
        base = self.map_text()
        (self.dir / "MAP.md").write_text(base + scope)
        code, out = self.run_map("check")
        self.assertEqual(out.splitlines()[0], "Map OK")
        bad = scope.replace("deferred PROJ-9", "deferred nine") + \
            "- **Holds report** (future idea, deferred PROJ-4): later. Trigger: Q1.\n"
        (self.dir / "MAP.md").write_text(base + bad)
        _, out = self.run_map("check")
        self.assertIn("Out of scope: deferred 'nine' isn't a Jira id (like SEC-12).", out)
        self.assertIn("Out of scope: PROJ-4 is on more than one line of the map.", out)


class NextRule(EffortMapTest):
    def next(self, *extra):
        return next(l for l in self.run_map("check", *extra)[1].splitlines() if l.startswith("Next: "))

    def test_write_picks_setup_then_most_blocking_then_lowest(self):
        # #2 (blocked by released #1) and #5 are writable; #2 blocks #3, so it wins.
        self.assertEqual(self.next(), "Next: WRITE #2")
        text = self.map_text().replace("| 5 | Fix the date format | fix |", "| 5 | Fix the date format | setup |")
        (self.dir / "MAP.md").write_text(text)
        self.assertEqual(self.next(), "Next: WRITE #5")

    def test_release_then_sign_off_with_set_aside(self):
        for n, name in ((2, "show-holds"), (5, "fix-date")):
            self.write_issue(n, name)
            self.set_row(n, "DRAFT")
        self.assertEqual(self.next(), "Next: SIGN OFF #2")
        self.assertEqual(self.next("--set-aside", "2"), "Next: SIGN OFF #5")
        self.assertEqual(self.next("--deferred", "2"), "Next: SIGN OFF #5")  # the old name still runs
        self.set_row(5, "READY")
        self.assertEqual(self.next(), "Next: RELEASE #5")

    def test_writing_offers_sign_off_then_grill_then_waits(self):
        # #2 is being written; #5 is writable and Q1 is the planner's, so GRILL beats WRITE #5.
        self.assertEqual(self.next("--writing", "2"), "Next: GRILL Q1")
        self.write_issue(5, "fix-date")
        self.set_row(5, "DRAFT")
        self.assertEqual(self.next("--writing", "2"), "Next: SIGN OFF #5")
        # #5 under rewrite is never offered for its own sign-off; draft #2 is.
        self.write_issue(2, "show-holds")
        self.set_row(2, "DRAFT")
        self.assertEqual(self.next("--writing", "5"), "Next: SIGN OFF #2")
        # A READY ticket other than #n is released while #n's writer runs (021 F18).
        self.set_row(5, "READY")
        self.assertEqual(self.next("--writing", "4"), "Next: RELEASE #5")
        self.assertEqual(self.next("--writing", "5"), "Next: SIGN OFF #2")  # never the one being written
        (self.dir / "issues" / "2-show-holds.md").unlink()
        self.set_row(2, "CANDIDATE")
        _, out = self.run_map("check", "--writing", "2")
        self.assertEqual([l for l in out.splitlines() if l.startswith("Next: ")], ["Next: RELEASE #5"])
        self.assertIn("Read: ~/.agents/skills/planning-loop/LOOP.md (2 · RELEASE)", out.splitlines())
        self.set_row(5, "CANDIDATE")
        (self.dir / "issues" / "5-fix-date.md").unlink()
        # No other draft, no planner question: wait, with no files to read.
        (self.dir / "MAP.md").write_text(self.map_text().replace("| planner | #3 |", "| customer group | #3 |"))
        _, out = self.run_map("check", "--writing", "2")
        self.assertIn("Next: WRITING #2 (wait for its report)", out.splitlines())
        self.assertNotIn("Read:", out)
        self.assertNotIn("RELEASE", out)
        self.assertNotIn("WRITE #", out)

    def test_writing_takes_set_aside_in_either_order(self):
        self.write_issue(5, "fix-date")
        self.set_row(5, "DRAFT")
        self.assertEqual(self.next("--writing", "2", "--set-aside", "5"), "Next: GRILL Q1")
        self.assertEqual(self.next("--set-aside", "#5", "--writing", "#2"), "Next: GRILL Q1")
        self.assertEqual(self.run_map("check", "--writing", "two")[0], 2)
        self.assertEqual(self.run_map("check", "--writing", "2", "--writing", "5")[0], 2)
        self.assertEqual(self.run_map("check", "--writing")[0], 2)
        # A DIAGNOSING map prints the same line with the flag as without it.
        (self.dir / "MAP.md").write_text(self.map_text().replace(
            "**Status:** OPEN · ", "**Status:** DIAGNOSING · **Diagnosed by:** debug-jira-issue · "))
        self.assertEqual(self.next(), "Next: DIAGNOSING (run /debug-jira-issue 009)")
        self.assertEqual(self.next("--writing", "2"), "Next: DIAGNOSING (run /debug-jira-issue 009)")

    def test_a_preliminary_map_goes_to_chart(self):
        """A map made outside CHART (021 F16): marked preliminary, or no approved Destination."""
        base = self.map_text()
        cases = {"Next: CHART (the map is preliminary)":
                 base.replace("**Destination:** holds.", "**Destination:** holds.\n\nPreliminary: sweeps and "
                              "breakdown have not run."),
                 "Next: CHART (no approved Destination)": base.replace("**Destination:** holds.",
                                                                        "**Destination:** none yet"),
                 "Next: CHART (no approved Destination) ": base.replace("**Destination:** holds.", "**Destination:**")}
        for want, text in cases.items():
            with self.subTest(want=want):
                (self.dir / "MAP.md").write_text(text)
                self.assertEqual(self.next(), want.strip())
                self.assertEqual(self.next("--writing", "2"), want.strip())
                self.assertEqual(self.next("--questions-only"), want.strip())
        (self.dir / "MAP.md").write_text(base.replace("Admins see holds", "Admins see preliminary holds"))
        self.assertEqual(self.next(), "Next: WRITE #2")  # only the header marks a map preliminary

    def next_two(self, *extra):
        """The line before `Next:` and the `Next:` line."""
        lines = self.run_map("check", *extra)[1].splitlines()
        at = next(i for i, l in enumerate(lines) if l.startswith("Next: "))
        return lines[at - 1], lines[at]

    def test_questions_only_skips_release_sign_off_and_write(self):
        # The fixture map: #2 and #5 writable, Q1 the planner's.
        self.assertEqual(self.next_two("--questions-only"),
                         ("Skipped: WRITE #2 (questions only)", "Next: GRILL Q1"))
        _, out = self.run_map("check", "--questions-only")
        reads = [l for l in out.splitlines() if l.startswith("Read: ")]
        self.assertEqual(reads[0], "Read: ~/.agents/skills/planning-loop/LOOP.md (5 · GRILL)")
        self.assertNotIn("WRITE.md", out)
        drafts = [self.write_issue(2, "show-holds"), self.write_issue(5, "fix-date")]
        self.set_row(2, "DRAFT")
        self.set_row(5, "DRAFT")
        self.assertEqual(self.next_two("--questions-only"),
                         ("Skipped: SIGN OFF #2 (questions only)", "Next: GRILL Q1"))
        self.set_row(5, "READY")
        self.assertEqual(self.next_two("--questions-only"),
                         ("Skipped: RELEASE #5 (questions only)", "Next: GRILL Q1"))
        for path in drafts:
            path.unlink()
        self.set_row(2, "RELEASED")
        self.set_row(5, "RELEASED")
        _, out = self.run_map("check", "--questions-only")
        self.assertIn("Next: GRILL Q1", out.splitlines())
        self.assertNotIn("Skipped:", out)
        # A DIAGNOSING map prints the same line with the flag as without it.
        (self.dir / "MAP.md").write_text(self.map_text().replace(
            "**Status:** OPEN · ", "**Status:** DIAGNOSING · **Diagnosed by:** debug-jira-issue · "))
        _, out = self.run_map("check", "--questions-only")
        self.assertIn("Next: DIAGNOSING (run /debug-jira-issue 009)", out.splitlines())
        self.assertEqual(self.next(), "Next: DIAGNOSING (run /debug-jira-issue 009)")
        self.assertNotIn("Skipped:", out)

    def test_questions_only_grill_puts_unlocking_question_first(self):
        text = self.map_text().replace(
            "| Q1 | Can a hold be released twice? | planner | #3 | | |\n",
            "| Q1 | Can a hold be released twice? | planner | #3 | | |\n"
            "| Q2 | Is the date format per user? | planner | #5 | | |\n")
        text = text.replace("| 5 | Fix the date format | fix | CANDIDATE | | — | — | — | |",
                            "| 5 | Fix the date format | fix | CANDIDATE | | — | Q2 | — | |")
        (self.dir / "MAP.md").write_text(text)
        # Answering Q2 makes #5 writable; answering Q1 leaves #3 blocked by #2.
        self.assertEqual(self.next("--questions-only"), "Next: GRILL Q2")
        self.assertEqual(self.next(), "Next: WRITE #2")
        (self.dir / "MAP.md").write_text(text.replace("| planner | #5 | | |", "| planner | #5 | | D1 |"))
        self.assertEqual(self.next("--questions-only"), "Next: GRILL Q1")

    def test_questions_only_takes_set_aside_in_either_order(self):
        self.write_issue(2, "show-holds")
        self.write_issue(5, "fix-date")
        self.set_row(2, "DRAFT")
        self.set_row(5, "DRAFT")
        for flags in (("--questions-only", "--set-aside", "2"), ("--set-aside", "#2", "--questions-only"),
                      ("--deferred", "2", "--questions-only")):
            self.assertEqual(self.next_two(*flags),
                             ("Skipped: SIGN OFF #5 (questions only)", "Next: GRILL Q1"), flags)
        self.assertEqual(self.run_map("check", "--questions-only", "yes")[0], 2)
        self.assertEqual(self.run_map("check", "--questions-only", "--questions-only")[0], 2)
        self.assertEqual(self.run_map("check", "--set-aside", "--questions-only")[0], 2)

    def test_grill_clarify_gap_waiting_planned(self):
        self.set_row(2, "RELEASED")
        self.set_row(5, "RELEASED")
        # #3 waits on Q1 (planner, no interim); #4 is blocked by #3.
        self.assertEqual(self.next(), "Next: GRILL Q1")
        text = self.map_text().replace("| planner | #3 |", "| customer group | #3 |")
        text = text.replace("## Unknowns\n\nNone.", "## Unknowns\n\n- U1 · what is a hold · waits on: nothing")
        (self.dir / "MAP.md").write_text(text)
        self.assertEqual(self.next(), "Next: CLARIFY U1")
        (self.dir / "MAP.md").write_text(text.replace("waits on: nothing", "waits on: Q1")
                                         .replace("through R3 and #5", "through R2 and #5"))
        self.assertEqual(self.next(), "Next: GAP CHECK (since R2 and #5)")
        (self.dir / "MAP.md").write_text(text.replace("waits on: nothing", "waits on: Q1"))
        self.assertEqual(self.next(), "Next: WAITING")

    def test_planned_and_close(self):
        text = self.map_text()
        for n in (2, 3, 4, 5):
            text = text.replace(self.row_line(n), self.row_line(n).replace("CANDIDATE", "RELEASED"))
        text = text.replace("| Q1 | Can a hold be released twice? | planner | #3 | | |\n", "")
        text = text.replace("| Q1 |", "")
        text = text.replace("| #2 | Q1 | D2 |", "| #2 | — | D2 |").replace(", Q1\n", "\n")
        (self.dir / "MAP.md").write_text(text)
        self.assertEqual(self.next(), "Next: PLANNED")
        (self.dir / "MAP.md").write_text(text.replace("**Status:** OPEN", "**Status:** PLANNED 2026-11-20"))
        self.assertEqual(self.next(), "Next: PLANNED; CLOSE when the work is done")


class Gather(EffortMapTest):
    def test_gather(self):
        code, out = self.run_map("gather", "3")
        self.assertEqual(code, 0)
        self.assertIn("## #3 · Holds", out)
        self.assertIn("- R2 · Admins release holds, a long requirement that wraps onto the next line", out)
        self.assertIn("## D2 · Release is permanent", out)
        self.assertIn("(superseded by D3)", out)
        self.assertIn("- #2 · no key · Show holds · CANDIDATE", out)
        self.assertIn("| Q1 | Can a hold be released twice? |", out)


class StateChanges(EffortMapTest):
    def test_draft(self):
        code, out = self.run_map("draft", "2", "--size", "15h", "--rests-on", "D1,", "D2")
        self.assertEqual(code, 1)  # no file yet
        self.assertIn("Refused: #2 has no file", out)
        self.write_issue(2)
        code, out = self.run_map("draft", "2", "--size", "15h", "--rests-on", "D1,", "D2")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0], "#2 DRAFT, 15h, rests on D1, D2")
        self.assertEqual(self.row_line(2), "| 2 | Show holds | vertical | DRAFT | | #1 | — | D1, D2 | 15h |")
        self.assertIn(f"**Updated:** {datetime.date.today().isoformat()}", self.map_text())
        self.assertIn("  L", out)  # each changed line is printed

    def test_draft_re_records_a_revised_draft(self):
        """A SIGN OFF rewrite changes the size and decisions; re-recording beats a hand edit."""
        self.write_issue(2)
        self.run_map("draft", "2", "--size", "6h", "--rests-on", "D1")
        code, out = self.run_map("draft", "2", "--size", "15h", "--rests-on", "D1", "D2")
        self.assertEqual((code, out.splitlines()[0]), (0, "#2 DRAFT, 15h, rests on D1, D2"))
        self.assertEqual(self.row_line(2), "| 2 | Show holds | vertical | DRAFT | | #1 | — | D1, D2 | 15h |")

    def test_a_bare_rests_on_means_nothing(self):
        self.write_issue(2)
        code, out = self.run_map("draft", "2", "--size", "15h", "--rests-on")
        self.assertEqual((code, out.splitlines()[0]), (0, "#2 DRAFT, 15h, rests on nothing"))
        self.assertEqual(self.row_line(2), "| 2 | Show holds | vertical | DRAFT | | #1 | — | — | 15h |")

    def test_draft_refuses_wrong_state_and_unknown_decision(self):
        self.write_issue(1, "setup")
        self.assertIn("Refused: #1 is RELEASED, not CANDIDATE or DRAFT.", self.run_map("draft", "1", "--size", "3")[1])
        self.write_issue(2)
        before = self.map_text()
        self.assertIn("D9", self.run_map("draft", "2", "--size", "3", "--rests-on", "D9")[1])
        self.assertEqual(self.map_text(), before)

    def test_ready_then_release(self):
        path = self.write_issue(2)
        (self.dir / "attachments" / "hold-list-mockup.png").write_text("png")
        self.run_map("draft", "2", "--size", "6", "--rests-on", "D1")
        code, out = self.run_map("ready", "2")
        self.assertEqual(code, 0)
        self.assertNotIn("## Review", path.read_text())
        self.assertIn("- #2 Show holds (issues/2-show-holds.md)", self.map_text())
        self.assertNotIn("Nothing yet.", self.map_text())
        self.assertEqual(self.run_map("check")[1].splitlines()[0], "Map OK")

        self.assertIn("PROJ-2 is already on #1", self.run_map("release", "2", "PROJ-2")[1])
        code, out = self.run_map("release", "2", "proj-9")
        self.assertEqual(code, 0)
        self.assertIn("deleted attachments/hold-list-mockup.png", out)
        self.assertIn("warning: attachments/hold-list-mockup.html is listed but missing", out)
        self.assertIn("deleted issues/2-show-holds.md", out)
        self.assertIn("  warning: no fingerprint recorded (PROJ-9 isn't in Jira's descriptions); "
                      "the first drift starts it", out)  # the cache doesn't hold PROJ-9
        self.assertFalse(path.exists())
        self.assertIn("| 2 | Show holds | vertical | RELEASED | PROJ-9 |", self.map_text())
        self.assertIn("## Ready to paste\n\nNothing yet.\n", self.map_text())
        self.assertEqual(self.run_map("check")[1].splitlines()[0], "Map OK")

    def test_ready_orders_blockers_first(self):
        for n, name in ((5, "fix-date"), (2, "show-holds")):
            self.write_issue(n, name)
            self.run_map("draft", str(n), "--size", "3")
            self.run_map("ready", str(n))
        text = self.map_text()
        self.assertLess(text.index("- #2 Show holds"), text.index("- #5 Fix the date format"))
        self.write_issue(3, "release-a-hold")
        self.set_row(3, "DRAFT")
        self.run_map("ready", "3")
        lines = [l for l in self.map_text().splitlines() if l.startswith("- #")]
        self.assertEqual([l.split()[1] for l in lines], ["#2", "#3", "#5"])

    def test_release_reserved_key_must_match(self):
        self.write_issue(3, "release-a-hold")
        self.set_row(3, "READY")
        self.assertIn("reserves PROJ-4", self.run_map("release", "3", "PROJ-7")[1])
        self.assertEqual(self.run_map("release", "3", "PROJ-4")[0], 0)
        self.assertIn("| 3 | Release a hold | vertical | RELEASED | PROJ-4 |", self.map_text())

    def test_write_refuses_when_map_changed_underneath(self):
        self.write_issue(2)
        m = self.em.Map(self.dir)
        (self.dir / "MAP.md").write_text(self.map_text().replace("| 2 | Show holds |", "| 2 | Show all holds |"))
        with self.assertRaises(self.em.Refused):
            self.em.cmd_draft(m, 2, "3", [])
        self.assertIn("Show all holds", self.map_text())


class Connector(EffortMapTest):
    """The Connector line, ids against the connector's pattern, and Ready to release."""

    def drop_connector(self):
        (self.dir / "MAP.md").write_text(self.map_text().replace("**Connector:** plan-jira-issues · ", ""))

    def test_connect_writes_the_line_and_leaves_updated(self):
        self.drop_connector()
        code, out = self.run_map("connect", "plan-jira-issues")
        self.assertEqual(code, 0, out)
        self.assertIn("**Connector:** plan-jira-issues · **Started:** 2026-11-01 · **Updated:** 2026-11-01",
                      self.map_text())
        self.assertEqual(self.run_map("connect", "plan-jira-issues")[1].splitlines()[0],
                         "Connector is already plan-jira-issues; nothing written.")

    def test_connect_refuses_another_or_unknown_connector(self):
        self.assertIn("Refused: The map names connector plan-jira-issues, not plan-github-issues.",
                      self.run_map("connect", "plan-github-issues")[1])
        self.drop_connector()
        before = self.map_text()
        self.assertIn("no connector named 'plan-nothing'", self.run_map("connect", "plan-nothing")[1])
        self.assertEqual(self.map_text(), before)

    def test_missing_or_unknown_connector_is_a_check_problem(self):
        self.drop_connector()
        code, out = self.run_map("check")
        self.assertEqual(code, 1)
        self.assertIn("The map has no Connector line; run `effort_map", out)
        self.assertIn("Next: WRITE #2", out)  # no write_first kinds without a connector
        self.assertIn("Refused: The map has no Connector line", self.run_map("release", "2", "PROJ-9")[1])
        (self.dir / "MAP.md").write_text(self.map_text().replace("**Started:**", "**Connector:** plan-nothing · **Started:**"))
        self.assertIn("Connector plan-nothing: no connector named 'plan-nothing'", self.run_map("check")[1])

    def test_key_cells_must_match_the_id_pattern(self):
        (self.dir / "MAP.md").write_text(self.map_text().replace("| PROJ-2 |", "| proj two |"))
        self.assertIn("#1 Key 'proj two' isn't a Jira id (like SEC-12).", self.run_map("check")[1])

    def test_release_takes_lower_case_and_refuses_other_ids(self):
        self.write_issue(2)
        self.set_row(2, "READY")
        self.assertIn("Refused: #12 isn't a Jira id (like SEC-12).", self.run_map("release", "2", "#12")[1])
        code, out = self.run_map("release", "2", "proj-9")
        self.assertEqual(code, 0, out)
        self.assertIn("| 2 | Show holds | vertical | RELEASED | PROJ-9 |", self.map_text())

    def test_ready_to_release_on_a_new_map(self):
        (self.dir / "MAP.md").write_text(self.map_text().replace("## Ready to paste", "## Ready to release"))
        self.write_issue(2)
        self.run_map("draft", "2", "--size", "15h")
        self.run_map("ready", "2")
        self.assertIn("## Ready to release\n\n- #2 Show holds (issues/2-show-holds.md)", self.map_text())
        self.set_row(2, "DRAFT")
        self.assertIn("Ready to release lists #2, but the READY issues are none.", self.run_map("check")[1])

    def test_size_is_the_connector_text_as_given(self):
        self.write_issue(2)
        self.assertEqual(self.run_map("draft", "2", "--size", "15h")[1].splitlines()[0],
                         "#2 DRAFT, 15h, rests on nothing")
        self.set_row(2, "CANDIDATE")
        self.assertIn("--size needs", self.run_map("draft", "2", "--size", "a|b")[1])


class LintDispatch(EffortMapTest):
    """`effort_map lint` runs the connector's lint and passes its output and exit code through."""

    def test_passes_jira_lint_through(self):
        self.write_issue(2)
        code, out = self.run_map("lint", "2")
        lint = support.load_script("work/plan-jira-issues/scripts/jira_lint")
        direct = io.StringIO()
        with contextlib.redirect_stdout(direct):
            direct_code = lint.main(["jira_lint", str(self.dir), "2"])
        self.assertEqual((code, out), (direct_code, direct.getvalue()))
        self.assertEqual(code, 1)
        self.assertIn("Judgment checks are yours (WRITE.md step 8).", out)

    def test_refuses_a_ticket_not_on_the_map(self):
        self.assertIn("Refused: #9 isn't on the map.", self.run_map("lint", "9")[1])


class GitHubConnector(unittest.TestCase):
    """A connector that fills `cold_read`, and GitHub ids that read like map numbers."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.em = support.load_script("shared/planning-loop/scripts/effort_map")
        # release runs gh_intake --descriptions: a fake gh, never the real one
        self.fake = FakeGh(pathlib.Path(self.tmp.name) / "gh")
        self.fake.add_repo("lead/recipes")
        self.fake.add_issue("lead/recipes", 12, "Add the filter bar")
        self.fake.add_issue("lead/recipes", 41, "Archive a recipe from the recipe list",
                            body="Cooks archive a recipe.\n\n## Required behavior\n\n- Archive hides it.\n")
        env = mock.patch.dict(os.environ, {"PATH": self.fake.env["PATH"]})
        env.start()
        self.addCleanup(env.stop)

    def run_map(self, effort, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = self.em.main(["effort_map", str(effort), *args])
        return code, out.getvalue()

    def test_draft_needs_the_cold_read_line(self):
        text = support.GITHUB_TICKET.read_text()
        start = text.index("Cold read:")
        effort = support.github_effort(self.tmp.name, ticket=text[:start] + text[text.index("\n", start) + 1:])
        code, out = self.run_map(effort, "draft", "2", "--size", "r3 c4/3 t3 s4", "--rests-on", "D1")
        self.assertEqual(code, 1)
        self.assertIn("#2 has no Cold read: line in ## Review; run the cold read first (WRITE.md step 9).", out)
        failed = text.replace(text[start:text.index("\n", start)],
                              "Cold read: failed, 1 question, 0 assumptions, sonnet\n- Failed: Question (Opening): who?")
        (effort / "issues" / "2-archive.md").write_text(failed)
        code, out = self.run_map(effort, "draft", "2", "--size", "r3 c4/3 t3 s4", "--rests-on", "D1")
        self.assertEqual(code, 1)
        self.assertIn("#2 has 1 cold-read failure(s) with no Fixed: line under them", out)
        (effort / "issues" / "2-archive.md").write_text(failed.replace("who?", "who?\n  - Fixed: owners."))
        code, out = self.run_map(effort, "draft", "2", "--size", "r3 c4/3 t3 s4", "--rests-on", "D1")
        self.assertEqual(code, 0, out)

    def test_release_deletes_the_cold_read_files(self):
        effort = support.github_effort(self.tmp.name, state="READY")
        (effort / "cold-read").mkdir()
        for name in ("2-ticket.md", "2-r1.json", "2-r2.json", "12-r1.json"):
            (effort / "cold-read" / name).write_text("{}")
        code, out = self.run_map(effort, "release", "2", "#41")
        self.assertEqual(code, 0, out)
        self.assertIn("  deleted cold-read/2-r1.json", out)
        self.assertEqual(sorted(p.name for p in (effort / "cold-read").iterdir()), ["12-r1.json"])
        self.assertIn("| RELEASED | #41 | #1 |", (effort / "MAP.md").read_text())
        hashes = [h for _, h in self.em.fingerprint_parts(
            {"title": "Archive a recipe from the recipe list",
             "text": "Cooks archive a recipe.\n\n## Required behavior\n\n- Archive hides it.\n"}, "##")]
        self.assertIn(f"  fingerprint #41: {' '.join(hashes)}", out)  # from GitHub's saved body
        self.assertIn(f"## Released fingerprints\n\n- #2 · #41 · {' '.join(hashes)}", (effort / "MAP.md").read_text())

    def test_a_github_id_in_blocked_by_is_a_map_number(self):
        effort = support.github_effort(self.tmp.name)
        text = (effort / "MAP.md").read_text().replace(
            "| 1 | Add the filter bar | vertical | RELEASED | #12 |",
            "| 1 | Add the filter bar | vertical | RELEASED | #2 |\n"
            "| 3 | Proxy route | setup | RELEASED | lead/infra#7 | — | — | D1 | r1 c1/1 t1 s1 |")
        old = "| 2 | Archive a recipe from the recipe list | vertical | CANDIDATE |  | #1 |"
        self.assertIn(old, text)
        text = text.replace(old, "| 2 | Archive a recipe from the recipe list | vertical | CANDIDATE |  | #1, lead/infra#7 |")
        (effort / "MAP.md").write_text(text)
        m = self.em.Map(effort)
        self.assertEqual(m.row(2).blockers(m.by_key), [1, 3])
        self.assertEqual(m.row(1).key, "#2")
        (effort / "issues" / "2-archive.md").unlink()  # a CANDIDATE has no file yet
        code, out = self.run_map(effort, "check")
        self.assertEqual(code, 0, out)

    def test_release_takes_github_ids(self):
        effort = support.github_effort(self.tmp.name, state="READY")
        self.assertIn("isn't a GitHub id (like #41)", self.run_map(effort, "release", "2", "41")[1])
        code, out = self.run_map(effort, "release", "2", "lead/infra#7")
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()


class Diagnosing(unittest.TestCase):
    """create and status, the creating skill's commands, and a DIAGNOSING map in check."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.efforts = pathlib.Path(self.tmp.name) / "efforts"
        self.em = support.load_script("shared/planning-loop/scripts/effort_map")
        env = mock.patch.dict(os.environ, {"FIRSTMATE_JIRA_CACHE_DIR": str(pathlib.Path(self.tmp.name) / "cache"),
                                           "FIRSTMATE_JIRA_BASE_URL": "https://jira.test"})
        env.start()
        self.addCleanup(env.stop)

    def run_em(self, folder, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = self.em.main(["effort_map", str(folder), *args])
        return code, out.getvalue()

    def create(self, name="wrong-hold-date", *extra, connector="plan-jira-issues"):
        return self.run_em(self.efforts, "create", name, "--connector", connector,
                           "--diagnosed-by", "debug-jira-issue", "--home", "app", *extra)

    def reserved(self):
        code, out = self.create("wrong-hold-date", "--reserved", "proj-4", "--title", "Fix the hold date",
                                "--kind", "fix")
        self.assertEqual(code, 0, out)
        return self.efforts / "001-wrong-hold-date"

    def map_text(self, folder):
        return (folder / "MAP.md").read_text()

    def edit_map(self, folder, old, new):
        text = self.map_text(folder)
        self.assertIn(old, text)
        (folder / "MAP.md").write_text(text.replace(old, new, 1))

    def handed_off(self, folder):
        """The map as HAND OFF leaves it, before `status OPEN`."""
        self.edit_map(folder, "**Destination:** none yet", "**Destination:** Holds show the date they were placed.")
        self.edit_map(folder, "## Requirements\n\nNone.", "## Requirements\n\n- R1 · Holds show their placed date → #1")
        self.edit_map(folder, "**Updated:**", "**Updated:** 2026-11-01\n**Code checked:** abc1234 ·")

    def test_create_numbers_and_skeleton(self):
        (self.efforts / "004-older-effort").mkdir(parents=True)
        code, out = self.create()
        self.assertEqual(code, 0, out)
        folder = self.efforts / "005-wrong-hold-date"
        self.assertEqual(out.splitlines()[0], str(folder))
        self.assertEqual(sorted(p.name for p in folder.iterdir()),
                         ["DECISIONS.md", "MAP.md", "SESSION.md", "attachments"])
        text = self.map_text(folder)
        today = datetime.date.today().isoformat()
        self.assertIn("**Status:** DIAGNOSING · **Home repo:** app · **Epic:** none\n", text)
        self.assertIn(f"**Connector:** plan-jira-issues · **Diagnosed by:** debug-jira-issue · "
                      f"**Started:** {today} · **Updated:** {today}", text)
        self.assertIn("## Ready to release\n\nNothing yet.", text)
        self.assertIn("## Issues\n\nNone.", text)
        self.assertTrue((folder / "DECISIONS.md").read_text().startswith("<!-- Audience: human. Append-only"))

    def test_create_with_a_reserved_id(self):
        folder = self.reserved()
        self.assertIn("### Other\n\n| # | Title | Kind | State | Key | Blocked by | Waits on | Rests on | Size |\n"
                      "|---|---|---|---|---|---|---|---|---|\n"
                      "| 1 | Fix the hold date | fix | CANDIDATE | PROJ-4 (reserved) | — | — | — | |",
                      self.map_text(folder))
        self.assertEqual(self.run_em(folder, "check")[0], 0)

    def test_create_uses_the_connectors_container_label(self):
        self.create(connector="plan-github-issues")
        self.assertIn("**Status:** DIAGNOSING · **Home repo:** app · **Milestone:** none\n",
                      self.map_text(self.efforts / "001-wrong-hold-date"))

    def test_create_refusals(self):
        self.assertIn("isn't two to four kebab-case words", self.create("holds")[1])
        self.assertIn("no connector named 'plan-nothing'", self.create(connector="plan-nothing")[1])
        self.assertIn("isn't a Jira id", self.create("wrong-hold-date", "--reserved", "#4", "--title", "t",
                                                     "--kind", "fix")[1])
        self.assertIn("isn't one of plan-jira-issues's kinds",
                      self.create("wrong-hold-date", "--reserved", "PROJ-4", "--title", "t", "--kind", "bug")[1])
        self.assertEqual(self.create("wrong-hold-date", "--reserved", "PROJ-4")[0], 2)
        self.assertFalse(self.efforts.exists() and any(self.efforts.iterdir()))

    def test_check_names_the_debug_connector(self):
        folder = self.reserved()
        code, out = self.run_em(folder, "check")
        self.assertEqual(out, "Map OK\nNext: DIAGNOSING (run /debug-jira-issue 001)\n")
        self.edit_map(folder, "**Diagnosed by:** debug-jira-issue · ", "")
        code, out = self.run_em(folder, "check")
        self.assertEqual(code, 1)
        self.assertIn("The map is DIAGNOSING but has no Diagnosed by line.", out)

    def test_create_takes_any_skill_as_diagnosed_by(self):
        code, out = self.run_em(self.efforts, "create", "wrong-hold-date", "--connector", "plan-jira-issues",
                                "--diagnosed-by", "notes-review", "--home", "app",
                                "--reserved", "proj-4", "--title", "Fix the hold date", "--kind", "fix")
        self.assertEqual(code, 0, out)
        folder = self.efforts / "001-wrong-hold-date"
        self.assertIn("**Diagnosed by:** notes-review · ", self.map_text(folder))
        code, out = self.run_em(folder, "check")
        self.assertEqual(out, "Map OK\nNext: DIAGNOSING (run /notes-review 001)\n")

    def test_open_needs_chart_work(self):
        folder = self.reserved()
        code, out = self.run_em(folder, "status", "OPEN")
        self.assertEqual(code, 1)
        self.assertIn("it needs a Destination, an R line, a Code checked hash.", out)
        self.handed_off(folder)
        code, out = self.run_em(folder, "status", "OPEN")
        self.assertEqual(code, 0, out)
        self.assertIn("**Status:** OPEN · **Home repo:** app", self.map_text(folder))
        self.assertIn("**Diagnosed by:** debug-jira-issue", self.map_text(folder))
        self.assertIn("Next: WRITE #1", self.run_em(folder, "check")[1])

    def test_close_and_reopen(self):
        folder = self.reserved()
        self.assertIn("needs --reason", self.run_em(folder, "status", "CLOSED")[1])
        code, out = self.run_em(folder, "status", "CLOSED", "--reason", "not diagnosed")
        self.assertEqual(code, 0, out)
        today = datetime.date.today().isoformat()
        self.assertIn(f"**Status:** CLOSED {today} (not diagnosed) · **Home repo:**", self.map_text(folder))
        self.assertEqual(self.run_em(folder, "status", "DIAGNOSING")[0], 0)
        self.assertIn("**Status:** DIAGNOSING ·", self.map_text(folder))
        self.run_em(folder, "status", "CLOSED", "--reason", "not a bug")
        self.assertIn("Refused: status moves only", self.run_em(folder, "status", "DIAGNOSING")[1])

    def test_planning_statuses_are_refused(self):
        folder = self.reserved()
        self.handed_off(folder)
        self.run_em(folder, "status", "OPEN")
        for args in (["CLOSED", "--reason", "done"], ["DIAGNOSING"], ["OPEN"]):
            self.assertIn("Planning's own status changes are hand edits", self.run_em(folder, "status", *args)[1])
        self.assertIn("--reason goes only with CLOSED", self.run_em(folder, "status", "OPEN", "--reason", "x")[1])

    def test_a_created_reserved_row_releases_under_its_key(self):
        folder = self.reserved()
        self.handed_off(folder)
        self.run_em(folder, "status", "OPEN")
        (folder / "issues").mkdir()
        (folder / "issues" / "1-fix-the-hold-date.md").write_text("# Fix the hold date\n")
        self.edit_map(folder, "| CANDIDATE |", "| READY |")
        self.edit_map(folder, "## Ready to release\n\nNothing yet.",
                      "## Ready to release\n\n- #1 Fix the hold date (issues/1-fix-the-hold-date.md)")
        self.assertIn("reserves PROJ-4", self.run_em(folder, "release", "1", "PROJ-9")[1])
        code, out = self.run_em(folder, "release", "1", "PROJ-4")
        self.assertEqual(code, 0, out)
        self.assertIn("| 1 | Fix the hold date | fix | RELEASED | PROJ-4 |", self.map_text(folder))
