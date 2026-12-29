"""effort_map check's dispatch lines: after
`Next:`, the `Read:` lines name the machine file and section, then the
connector's slot files for that rule, and a `Bend:` line names each bend on
it. Every path printed exists, with its heading."""

import contextlib
import io
import pathlib
import re
import tempfile
import unittest
from unittest import mock

import support
from planning_loop.test_effort_map import DECISIONS, ISSUE, MAP

LOOP = "~/.agents/skills/planning-loop/"
JIRA = "~/.agents/skills/plan-jira-issues/"


class DispatchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = pathlib.Path(self.tmp.name) / "009-holds"
        (self.dir / "issues").mkdir(parents=True)
        (self.dir / "MAP.md").write_text(MAP)
        (self.dir / "DECISIONS.md").write_text(DECISIONS)
        self.em = support.load_script("shared/planning-loop/scripts/effort_map")

    def check(self, *extra):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.em.main(["effort_map", str(self.dir), "check", *extra])
        lines = out.getvalue().splitlines()
        nxt = next(i for i, line in enumerate(lines) if line.startswith("Next: "))
        return lines[nxt], lines[nxt + 1:]

    def edit_map(self, old, new):
        path = self.dir / "MAP.md"
        path.write_text(path.read_text().replace(old, new))

    def set_state(self, num, state):
        line = next(l for l in (self.dir / "MAP.md").read_text().splitlines() if l.startswith(f"| {num} |"))
        cells = line.split("|")
        cells[4] = f" {state} "
        self.edit_map(line, "|".join(cells))


class JiraReadLines(DispatchTest):
    def test_write(self):
        nxt, lines = self.check()
        self.assertEqual(nxt, "Next: WRITE #2")
        self.assertEqual(lines, [
            f"Read: {LOOP}LOOP.md (4 · WRITE), then {LOOP}WRITE.md",
            "Read: ~/.agents/skills/code-breakdown/BREAKDOWN.md; "
            f"{JIRA}PARAMETERS.md (Breakdown); {JIRA}WRITE.md; ~/.agents/skills/jira-formats/SKILL.md",
        ])

    def test_sign_off_and_release(self):
        (self.dir / "issues" / "2-show-holds.md").write_text(ISSUE)
        self.set_state(2, "DRAFT")
        self.assertEqual(self.check()[1], [f"Read: {LOOP}LOOP.md (3 · SIGN OFF)", f"Read: {JIRA}RELEASE.md"])
        self.set_state(2, "READY")
        self.edit_map("Nothing yet.", "- #2 Show holds (issues/2-show-holds.md)")
        nxt, lines = self.check()
        self.assertEqual(nxt, "Next: RELEASE #2")
        self.assertEqual(lines, [f"Read: {LOOP}LOOP.md (2 · RELEASE)", f"Read: {JIRA}RELEASE.md"])

    def test_grill_gap_check_waiting(self):
        # #2, #4, and #5 wait on Q1 too, so nothing can be written
        self.edit_map("| #1 | — | D1 | |", "| #1 | Q1 | D1 | |")
        self.edit_map("| #3 | — | D2 | |", "| #3 | Q1 | D2 | |")
        self.edit_map("| — | — | — | |", "| — | Q1 | — | |")
        self.edit_map("| planner | #3 |", "| planner | #2, #3, #4, #5 |")
        nxt, lines = self.check()
        self.assertEqual(nxt, "Next: GRILL Q1")
        self.assertEqual(lines, [f"Read: {LOOP}LOOP.md (5 · GRILL)",
                                 "Read: ~/.agents/skills/code-breakdown/BREAKDOWN.md (What GRILL asks); "
                                 f"{JIRA}PARAMETERS.md (Answerers, Investigations)"])
        self.edit_map("| planner |", "| customer group |")
        self.edit_map("through R3 and #5", "through R3 and #4")
        nxt, lines = self.check()
        self.assertEqual(nxt, "Next: GAP CHECK (since R3 and #4)")
        self.assertEqual(lines, [f"Read: {LOOP}LOOP.md (7 · GAP CHECK), then {LOOP}coverage-checklist.md",
                                 f"Read: {JIRA}coverage-checklist.md"])
        self.edit_map("through R3 and #4", "through R3 and #5")
        nxt, lines = self.check()
        self.assertEqual(nxt, "Next: WAITING")
        self.assertEqual(lines, [f"Read: {LOOP}LOOP.md (8 · WAITING)",
                                 f"Read: {JIRA}PARAMETERS.md (Answerers, Investigations)"])

    def test_planned_names_close_too(self):
        text = (self.dir / "MAP.md").read_text()
        text = re.sub(r"\| (CANDIDATE) \|", "| RELEASED |", text)
        text = re.sub(r"\| Q1 \|.*\n", "", text).replace("PROJ-4 (reserved)", "PROJ-4")
        (self.dir / "MAP.md").write_text(text.replace("**Status:** OPEN", "**Status:** PLANNED 2026-11-02"))
        nxt, lines = self.check()
        self.assertEqual(nxt, "Next: PLANNED; CLOSE when the work is done")
        self.assertEqual(lines, [f"Read: {LOOP}LOOP.md (9 · PLANNED, 10 · CLOSE)",
                                 f"Read: {JIRA}RELEASE.md (Done, Defer)"])

    def test_no_connector_prints_the_machine_line_only(self):
        self.edit_map("**Connector:** plan-jira-issues · ", "")
        self.assertEqual(self.check()[1], [f"Read: {LOOP}LOOP.md (4 · WRITE), then {LOOP}WRITE.md"])


class TicketNotes(DispatchTest):
    """MAP-FORMAT.md: a ticket's carried notes, attachments/notes/{n}.md, are read only
    when that ticket is the rule's target and the file exists."""
    def notes(self, num):
        path = self.dir / "attachments" / "notes" / f"{num}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("- a sign-off flag\n")
        return f"Read: {path}"

    def test_target_notes_are_read_last(self):
        line = self.notes(2)
        nxt, lines = self.check()
        self.assertEqual(nxt, "Next: WRITE #2")
        self.assertEqual(lines[-1], line)
        self.assertEqual(len(lines), 3)

    def test_no_notes_file_adds_nothing(self):
        self.notes(3)
        self.assertEqual(len(self.check()[1]), 2)

    def test_sign_off_target_notes_without_a_connector(self):
        line = self.notes(2)
        self.edit_map("**Connector:** plan-jira-issues · ", "")
        (self.dir / "issues" / "2-show-holds.md").write_text(ISSUE)
        self.set_state(2, "DRAFT")
        self.assertEqual(self.check()[1], [f"Read: {LOOP}LOOP.md (3 · SIGN OFF)", line])

    def test_a_question_or_gap_check_target_reads_no_notes(self):
        self.notes(2)
        self.assertEqual(self.em.ticket_targets("GAP CHECK (since R1 and #2)"), [])
        self.assertEqual(self.em.ticket_targets("GRILL Q2"), [])
        self.assertEqual(self.em.ticket_targets("RELEASE #2, #3"), [2, 3])


class PathsExist(DispatchTest):
    def test_every_read_path_and_heading_exists(self):
        connector = self.em.connector
        c = connector.Connector.named("plan-jira-issues")
        for rule, (sections, machine, slots, _) in self.em.RULES.items():
            loop = (support.SKILLS / "shared" / "planning-loop" / "LOOP.md").read_text()
            for section in sections:
                self.assertRegex(loop, rf"(?m)^### {re.escape(section)}$", rule)
            for name in machine:
                self.assertTrue((support.SKILLS / "shared" / "planning-loop" / name).is_file(), name)
            for slot in slots:
                for path, heading in self.em.slot_refs(c, slot):
                    if path == "skill":
                        continue
                    real = c.resolve(path)
                    self.assertTrue(real.is_file(), f"{rule} {slot}: {path}")
                    if heading:
                        self.assertTrue(re.search(rf"(?m)^#+ {re.escape(heading)}\s*$", real.read_text()),
                                        f"{rule} {slot}: no heading {heading!r} in {path}")

    def test_each_rules_slots_are_read_there_by_the_contract(self):
        read_at = self.em.connector.contract()["read_at"]
        for rule, (_, _, slots, _) in self.em.RULES.items():
            for slot in slots:
                self.assertRegex(read_at[slot], rf"\b{rule}\b", f"{slot} isn't read at {rule} in CONTRACT.md")

    def test_every_default_and_hook_point_belongs_to_a_rule(self):
        c = self.em.connector.contract()
        owned = {b for (_, _, _, bends) in self.em.RULES.values() for b in bends}
        # CHART runs before any map exists and session-start before the first check: their
        # bends are named by the connector's SKILL.md, not by check.
        unprinted = {"chart.orient", "chart.sweeps", "session-start"}
        self.assertEqual(owned | unprinted, set(c["defaults"]) | set(c["points"]))
        self.assertFalse(owned & unprinted)


class BendLines(DispatchTest):
    def setUp(self):
        super().setUp()
        fake = {"contract": 1, "name": "plan-fake", "target": {"name": "Fake", "outside": True},
                "slots": {"ticket": {"value": {"name": "fake issue", "id_pattern": "PROJ-[0-9]+",
                                               "id_example": "PROJ-1", "map_heading": "Issues",
                                               "heading_syntax": "##", "write_first": ["setup"],
                                               "kinds": {"vertical": "issue", "setup": "issue"}}},
                          "write": {"file": "WRITE.md"}, "format": {"skill": "fake-formats"},
                          "release": {"file": "RELEASE.md"}, "lint": {"run": "lint {effort} {n}"}},
                "bends": [
                    {"kind": "hook", "point": "before-sign-off", "do": "RELEASE.md#Show the risk line first",
                     "reason": "A risky step is seen before the verdict."},
                    {"kind": "waive", "target": "write.front_end", "reason": "No front end."},
                    {"kind": "hook", "point": "after-release", "run": "mirror {effort}", "reason": "Labels."},
                ]}
        lint = "#!/bin/sh\necho \"linted $(basename \"$1\") #$2\"\nexit 3\n"
        root = support.fake_skills_root(self.tmp.name, fake, {"scripts/lint": lint})
        patch = mock.patch.object(self.em.connector, "SKILLS_ROOT", root)
        patch.start()
        self.addCleanup(patch.stop)
        self.edit_map("**Connector:** plan-jira-issues", "**Connector:** plan-fake")

    def test_bends_print_on_their_rule_only(self):
        nxt, lines = self.check()
        self.assertEqual(nxt, "Next: WRITE #2")
        self.assertEqual(lines, [
            f"Read: {LOOP}LOOP.md (4 · WRITE), then {LOOP}WRITE.md",
            "Read: ~/.agents/skills/plan-fake/WRITE.md; load the fake-formats skill",
            "Bend: waive write.front_end (No front end.)",
        ])
        (self.dir / "issues" / "2-show-holds.md").write_text(ISSUE)
        self.set_state(2, "DRAFT")
        self.assertEqual(self.check()[1][-1],
                         "Bend: hook before-sign-off: RELEASE.md#Show the risk line first "
                         "(A risky step is seen before the verdict.)")
        self.set_state(2, "READY")
        self.edit_map("Nothing yet.", "- #2 Show holds (issues/2-show-holds.md)")
        self.assertEqual(self.check()[1][-1], "Bend: hook after-release: mirror {effort} (Labels.)")

    def test_lint_runs_the_connector_command(self):
        (self.dir / "issues" / "2-show-holds.md").write_text(ISSUE)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = self.em.main(["effort_map", str(self.dir), "lint", "2"])
        self.assertEqual((code, out.getvalue()), (3, "linted 009-holds #2\n"))


if __name__ == "__main__":
    unittest.main()
