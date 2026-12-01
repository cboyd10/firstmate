"""diagnosis check and confirm on an effort effort_map create makes: the next
rule for each stage of LOOP.md's table, the files and command each rule
names, every format rule in DIAGNOSIS-FORMAT.md, the evidence gate, and
confirm's refusals. Uses the real plan-jira-issues and debug-jira-issue
connectors."""

import contextlib
import io
import pathlib
import shutil
import tempfile
import unittest

import support

diagnosis = support.load_script("shared/debug-loop/scripts/diagnosis")
effort_map = support.load_script("shared/planning-loop/scripts/effort_map")

STATEMENT = """Confirmed: {confirmed}
- S1: The export file has 1000 rows when the screen shows 1500
{more}- Expected: every row on the screen is in the file
- Seen: registrar staff, production, since the 2026-11-20 deploy
- Incident: {incident}
- Production: yes"""

REPRO_TEST = """Reproduction test:

    // src/test/java/edu/sec/export/ExportServiceTest.java
    @Test void exportsEveryRow() { assertEquals(1500, service.export(rows(1500)).size()); }"""


def doc(confirmed="yes", incident="no", more="", worktree="/wt/debug-001", sources="- Application server logs: not yet",
        repro="Status: not yet", ledger="", observations="", confirmation="", candidates="", outcome=""):
    parts = ["<!-- Audience: human + agent. The diagnosis: kept with the effort, never released. -->",
             "# Diagnosis · 001-export-drops-rows", "",
             f"**Base commit:** abc1234 (main) · **Worktree:** {worktree}", "",
             "## Problem statement", "", STATEMENT.format(confirmed=confirmed, incident=incident, more=more), "",
             "## Evidence sources", "", sources, "",
             "## Reproduction", "", repro, "",
             "## Ledger", "", ledger, "",
             "## Observations", "", observations, ""]
    if confirmation:
        parts += ["## Confirmation", "", confirmation, ""]
    if candidates:
        parts += ["## Monitoring candidates", "", candidates, ""]
    if outcome:
        parts += ["## Outcome", "", outcome, ""]
    return "\n".join(parts)


H1_KILLED = """### H1 · The query pages at 1000 and the service reads one page
State: killed
Falsifier: the SQL log shows a second page request
Check: ran ExportServiceTest with SQL logging
Result: two page requests in the log; paging works"""

H2_SURVIVED = """### H2 · The CSV writer stops at its buffer limit
State: survived
Falsifier: a 1500-row write produces 1500 lines
Check: CsvWriterTest with 1500 rows
Result: 1000 lines written; CsvWriter.java:88 caps the buffer at 1000
Explains: S1"""

CONFIRMED = """Confirmed by the user: 2026-11-30
Cause: CsvWriter caps its buffer at 1000 rows and drops the rest without an error
Evidence:
- src/main/java/edu/sec/export/CsvWriter.java:88: MAX_ROWS = 1000, then return
Confidence: demonstrated
""" + REPRO_TEST


class DiagnosisBase(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        out = effort_map.cmd_create(self.tmp, "export-drops-rows", "plan-jira-issues", "debug-jira-issue",
                                    "sec-registrar", reserved="SEC-12", title="Export drops rows after 1000",
                                    kind="fix")
        self.effort = pathlib.Path(out[0])
        self.file = self.effort / "attachments" / "DIAGNOSIS.md"

    def write(self, **parts):
        self.file.write_text(doc(**parts), encoding="utf-8")

    def check(self):
        out, code = diagnosis.check(self.effort)
        return out, code

    def next_line(self, **parts):
        if parts:
            self.write(**parts)
        out, code = self.check()
        self.assertEqual(code, 0, out)
        return next(line for line in out if line.startswith("Next: "))[6:]

    def problems(self, **parts):
        self.write(**parts)
        out, code = self.check()
        self.assertEqual(code, 1, out)
        return out

    def assertProblem(self, text, **parts):
        out = self.problems(**parts)
        self.assertTrue(any(text in line for line in out), f"{text!r} not in {out}")


class NextRule(DiagnosisBase):
    def test_intake_before_the_file_exists(self):
        out, code = self.check()
        self.assertEqual(code, 0)
        self.assertEqual(out[0], "Next: INTAKE (write attachments/DIAGNOSIS.md)")
        self.assertIn("Read: ~/.agents/skills/debug-loop/LOOP.md (1 · INTAKE)", out)

    def test_state_reads_route_and_evidence(self):
        self.write(confirmed="no")
        out, code = self.check()
        self.assertEqual(out[:2], ["Diagnosis OK", "Next: STATE"])
        self.assertIn("Read: ~/.agents/skills/debug-loop/LOOP.md (4 · STATE)", out)
        self.assertIn("Read: ~/.agents/skills/debug-jira-issue/ROUTE.md; ~/.agents/skills/debug-jira-issue/EVIDENCE.md", out)

    def test_triage_comes_before_the_statement_is_confirmed(self):
        self.assertEqual(self.next_line(confirmed="no", incident="yes, triage open"), "TRIAGE")
        self.assertEqual(self.next_line(confirmed="no", incident="yes, stabilized 2026-11-30"), "STATE")

    def test_worktree_then_reproduce(self):
        self.assertEqual(self.next_line(worktree="none"), "WORKTREE")
        self.assertEqual(self.next_line(worktree="/wt/debug-001"), "REPRODUCE")
        waiting = "### O1 · for reproduction\nSource: the running app\nRequest: export 1500 rows\n" \
                  "Confirms: 1000 lines · Falsifies: 1500 lines\nAnswer: waiting"
        self.assertEqual(self.next_line(observations=waiting), "REPRODUCE (O1 waiting)")

    def test_hypothesize_test_and_confirm(self):
        self.assertEqual(self.next_line(repro="Status: reproduced\nExportServiceTest#exportsEveryRow"), "HYPOTHESIZE")
        under = H2_SURVIVED.replace("State: survived", "State: under test")
        self.assertEqual(self.next_line(repro="Status: reproduced", ledger=under),
                         "TEST H2 (The CSV writer stops at its buffer limit)")
        self.assertEqual(self.next_line(repro="Status: reproduced", ledger=H1_KILLED), "HYPOTHESIZE")
        self.assertEqual(self.next_line(repro="Status: reproduced", ledger=H1_KILLED + "\n\n" + H2_SURVIVED),
                         "CONFIRM")

    def test_several_symptoms_need_every_one_explained(self):
        more = "- S2: The export's last row is cut off mid-line\n"
        self.assertEqual(self.next_line(more=more, repro="Status: reproduced", ledger=H2_SURVIVED), "HYPOTHESIZE")
        h3 = H2_SURVIVED.replace("H2 · The CSV writer stops at its buffer limit", "H3 · The writer isn't flushed") \
            .replace("Explains: S1", "Explains: S2")
        self.assertEqual(self.next_line(more=more, repro="Status: reproduced", ledger=H2_SURVIVED + "\n\n" + h3),
                         "CONFIRM")
        self.assertEqual(self.next_line(more=more, repro="Status: reproduced",
                                        ledger=H2_SURVIVED.replace("Explains: S1", "Explains: all")), "CONFIRM")

    def test_a_rejected_hypothesis_goes_back_to_hypothesize(self):
        rejected = H2_SURVIVED.replace("State: survived", "State: rejected") \
            .replace("caps the buffer at 1000", "caps the buffer at 1000. Rejected by the user 2026-11-30: the cap is 5000 in prod")
        self.assertEqual(self.next_line(repro="Status: reproduced", ledger=rejected), "HYPOTHESIZE")

    def test_the_evidence_gate(self):
        parts = dict(repro="Status: impossible\nproduction data only", ledger=H2_SURVIVED)
        self.assertEqual(self.next_line(**parts),
                         "CONFIRM (evidence gate: ask or skip Application server logs first)")
        self.assertEqual(self.next_line(sources="- Application server logs: skipped: no logging in CsvWriter", **parts),
                         "CONFIRM")
        self.assertEqual(self.next_line(repro="Status: reproduced", ledger=H2_SURVIVED), "CONFIRM")

    def test_hand_off_runs_the_planning_status_on_the_reserved_key(self):
        self.write(repro="Status: reproduced", ledger=H2_SURVIVED, confirmation=CONFIRMED)
        out, code = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("Next: HAND OFF", out)
        self.assertIn("Read: ~/.agents/skills/planning-loop/MAP-FORMAT.md; ~/.agents/skills/debug-jira-issue/ROUTE.md", out)
        run = next(line for line in out if line.startswith("Run: "))
        self.assertEqual(run, f"Run: ~/.agents/skills/plan-jira-issues/scripts/jira_intake {self.effort} --status SEC-12")
        self.assertTrue(any("RELEASE.md (Status and reopen), if it's not started" in line for line in out))

    def test_no_run_line_without_a_reserved_key(self):
        map_md = self.effort / "MAP.md"
        map_md.write_text(map_md.read_text().replace("SEC-12 (reserved)", ""))
        self.write(repro="Status: reproduced", ledger=H2_SURVIVED, confirmation=CONFIRMED)
        self.assertFalse(any(line.startswith("Run: ") for line in self.check()[0]))

    def test_change_wanted_hands_off_and_closing_outcomes_close(self):
        self.assertEqual(self.next_line(outcome="not a bug, change wanted · 2026-11-30"), "HAND OFF")
        self.assertEqual(self.next_line(confirmed="no", outcome="not diagnosed · 2026-11-30\nWhat we ruled out..."),
                         "OUTCOME (not diagnosed)")
        self.assertEqual(self.next_line(outcome="Defect SEC-20 · 2026-11-30"), "OUTCOME (Defect SEC-20)")

    def test_after_the_map_leaves_diagnosing(self):
        self.write(outcome="not diagnosed · 2026-11-30")
        effort_map.cmd_status(effort_map.Map(self.effort), "CLOSED", "not diagnosed")
        self.assertRegex(self.next_line(), r"^none \(CLOSED \d{4}-\d{2}-\d{2} \(not diagnosed\); "
                                           r"`/debug-jira-issue 001` reopens it\)$")
        self.assertFalse(any(line.startswith("Read: ") for line in self.check()[0]))

    def test_handed_to_planning(self):
        map_md = self.effort / "MAP.md"
        map_md.write_text(map_md.read_text().replace("**Status:** DIAGNOSING", "**Status:** OPEN"))
        self.write(repro="Status: reproduced", ledger=H2_SURVIVED, confirmation=CONFIRMED)
        self.assertEqual(self.next_line(), "none (handed to planning: run /plan-jira-issues 001)")



class WaivedSlots(DiagnosisBase):
    """debug-github-issue waives stack, route, and evidence: no connector file to read, and HAND OFF
    runs plan-github-issues' status on the reserved issue number."""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        out = effort_map.cmd_create(self.tmp, "archive-drops-items", "plan-github-issues", "debug-github-issue",
                                    "recipes", reserved="#41", title="Archive drops the shopping items",
                                    kind="fix")
        self.effort = pathlib.Path(out[0])
        self.file = self.effort / "attachments" / "DIAGNOSIS.md"

    def test_state_reads_only_the_loop(self):
        self.write(confirmed="no")
        out, _ = self.check()
        self.assertEqual(out[:2], ["Diagnosis OK", "Next: STATE"])
        self.assertEqual([line for line in out if line.startswith("Read: ")],
                         ["Read: ~/.agents/skills/debug-loop/LOOP.md (4 · STATE)"])

    def test_hand_off_runs_the_github_status_on_the_reserved_number(self):
        self.write(repro="Status: reproduced", ledger=H2_SURVIVED, confirmation=CONFIRMED)
        out, code = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("Next: HAND OFF", out)
        run = next(line for line in out if line.startswith("Run: "))
        self.assertEqual(run, f"Run: ~/.agents/skills/plan-github-issues/scripts/gh_intake {self.effort} --status '#41'")  # quoted: # starts a shell comment
        self.assertTrue(any("plan-github-issues/RELEASE.md (Reopen)" in line for line in out), out)
        self.assertFalse(any("ROUTE.md" in line for line in out))

class Format(DiagnosisBase):
    def test_header_and_sections(self):
        self.file.write_text("# Diagnosis · 001-x\n\n## Problem statement\n\nConfirmed: no\n")
        out, code = self.check()
        self.assertEqual(code, 1)
        self.assertIn("The header needs **Base commit:** and **Worktree:**.", out)
        self.assertIn("No `## Ledger` section.", out)

    def test_statement(self):
        self.assertProblem("Incident is 'maybe'", incident="maybe")
        self.assertProblem("needs `Confirmed: yes` or `Confirmed: no`", confirmed="sort of")

    def test_sources(self):
        self.assertProblem("Evidence source 'Application server logs' is 'later'",
                           sources="- Application server logs: later")
        self.assertProblem("names O5, which isn't in Observations", sources="- Application server logs: asked (O5)")

    def test_reproduction(self):
        self.assertProblem("Reproduction Status is 'kind of'", repro="Status: kind of")

    def test_ledger(self):
        under = H2_SURVIVED.replace("State: survived", "State: under test")
        self.assertProblem("More than one hypothesis is under test",
                           ledger=under + "\n\n" + under.replace("H2 ·", "H3 ·"))
        self.assertProblem("H1 is killed but has no Result", ledger=H1_KILLED.replace("Result:", "Notes:"))
        self.assertProblem("H2 survived but has no Explains line", ledger=H2_SURVIVED.replace("Explains: S1", ""))
        self.assertProblem("H2 Explains names S4", ledger=H2_SURVIVED.replace("Explains: S1", "Explains: S4"))
        self.assertProblem("H2 has no Falsifier", ledger=under.replace("Falsifier:", "Guess:"))
        self.assertProblem("H2 State is 'maybe'", ledger=H2_SURVIVED.replace("State: survived", "State: maybe"))
        self.assertProblem("Rejected by the user {date}: {reason}",
                           ledger=H2_SURVIVED.replace("State: survived", "State: rejected"))
        self.assertProblem("Two hypotheses share a number", ledger=H1_KILLED + "\n\n" + H1_KILLED)

    def test_observations(self):
        one = "### O1 · for H1\nSource: Application server logs\nRequest: search for CsvWriter\n" \
              "Confirms: a WARN · Falsifies: nothing\nAnswer: waiting"
        self.assertProblem("O1 is for H1, which isn't in the Ledger", observations=one)
        two = one.replace("for H1", "for STATE") + "\n\n" + one.replace("O1 · for H1", "O2 · for triage")
        self.assertProblem("More than one observation is waiting", observations=two)
        self.assertProblem("O1 is 'for lunch'", observations=one.replace("for H1", "for lunch"))
        self.assertProblem("O1 needs an Answer", observations=one.replace("Answer: waiting", "").replace("for H1", "for STATE"))

    def test_confirmation(self):
        base = dict(repro="Status: reproduced", ledger=H2_SURVIVED)
        self.assertProblem("Reproduction isn't `reproduced`", confirmation=CONFIRMED,
                           repro="Status: impossible\nprod only", ledger=H2_SURVIVED)
        self.assertProblem("needs the reproduction test's code",
                           confirmation=CONFIRMED.replace(REPRO_TEST, "Reproduction test: later"), **base)
        self.assertEqual(self.next_line(confirmation=CONFIRMED.replace(REPRO_TEST, "Reproduction test: none (manual steps above)"),
                                        **base), "HAND OFF")
        self.assertProblem("needs the date", confirmation=CONFIRMED.replace("2026-11-30", "today"), **base)
        self.assertProblem("Evidence needs bullets citing file:line",
                           confirmation=CONFIRMED.replace("CsvWriter.java:88", "CsvWriter.java"), **base)
        evidence_only = CONFIRMED.replace("demonstrated", "evidence only, not reproduced") \
            .replace(REPRO_TEST, "Reproduction test: none")
        impossible = dict(repro="Status: impossible\nprod only", ledger=H2_SURVIVED)
        self.assertProblem("not yet: Application server logs", confirmation=evidence_only, **impossible)
        self.assertEqual(self.next_line(confirmation=evidence_only, sources="- Application server logs: skipped: none kept",
                                        **impossible), "HAND OFF")
        self.assertProblem("has `Reproduction test: none`", confirmation=CONFIRMED.replace("demonstrated", "evidence only, not reproduced"),
                           sources="- Application server logs: skipped: none kept", **impossible)

    def test_candidates_and_outcome(self):
        good = "- **An alert in the log search:** ERROR CsvWriter over 0 a day.\n  Why: recurrence risk. Kept: yes"
        self.assertEqual(self.next_line(candidates=good), "REPRODUCE")
        self.assertProblem("needs `**{panel or alert} in {tool}:**`", candidates=good.replace(" in the log search", ""))
        self.assertProblem("needs `Kept: yes | no | R line`", candidates=good.replace("Kept: yes", "Kept: maybe"))
        self.assertProblem("has no Why", candidates=good.replace("Why: recurrence risk.", ""))

    def test_a_route_outcome_needs_a_connector_with_a_route(self):
        map_md = self.effort / "MAP.md"
        map_md.write_text(map_md.read_text().replace("**Diagnosed by:** debug-jira-issue", "**Diagnosed by:** debug-gone"))
        self.assertProblem("Outcome 'Defect SEC-20' isn't one of LOOP.md's outcomes", outcome="Defect SEC-20 · 2026-11-30")


class Confirm(DiagnosisBase):
    def run_confirm(self):
        try:
            return 0, diagnosis.confirm(self.effort)
        except diagnosis.Refused as error:
            return 1, str(error)

    def test_refuses_without_the_file_or_the_confirmation(self):
        self.assertEqual(self.run_confirm(), (1, "No attachments/DIAGNOSIS.md yet."))
        self.write(repro="Status: reproduced", ledger=H2_SURVIVED)
        code, text = self.run_confirm()
        self.assertEqual(code, 1)
        self.assertIn("The Confirmation section isn't written yet", text)

    def test_refuses_with_problems(self):
        self.write(repro="Status: impossible\nprod only", ledger=H2_SURVIVED, confirmation=CONFIRMED)
        code, text = self.run_confirm()
        self.assertEqual(code, 1)
        self.assertIn("Reproduction isn't `reproduced`", text)

    def test_complete(self):
        self.write(repro="Status: reproduced", ledger=H2_SURVIVED, confirmation=CONFIRMED)
        self.assertEqual(self.run_confirm(), (0, ["Confirmation complete: demonstrated, confirmed by the user 2026-11-30.",
                                                  "Next: HAND OFF"]))


class Command(unittest.TestCase):
    def test_usage(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(diagnosis.main([]), 2)
        self.assertIn("Usage", out.getvalue())


if __name__ == "__main__":
    unittest.main()
