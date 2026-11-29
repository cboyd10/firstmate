"""effort_map's fingerprints: release records one,
drift names what changed at the target, fingerprint <n> refreshes one. A fake
connector's descriptions command reads a JSON-lines file the test writes, so
the target's saved text is whatever the test says it is."""

import contextlib
import datetime
import hashlib
import io
import json
import pathlib
import tempfile
import textwrap
import unittest
from unittest import mock

import support

DESCRIPTIONS = """#!/usr/bin/env python3
import pathlib, sys
folder = pathlib.Path(__file__).resolve().parents[1]
if (folder / "fail").exists():
    sys.exit("cache unreadable")
lines = folder / "descriptions.jsonl"
print(lines.read_text() if lines.exists() else "", end="")
"""
FAKE = {"contract": 1, "name": "plan-fake", "target": {"name": "Fake", "outside": True},
        "slots": {"ticket": {"value": {"name": "fake issue", "id_pattern": "PROJ-[0-9]+", "id_example": "PROJ-1",
                                       "map_heading": "Issues", "heading_syntax": "h3.", "write_first": [],
                                       "kinds": {"vertical": "issue"}}},
                  "fingerprint": {"run": "descriptions {effort}"}}}
MAP = textwrap.dedent("""\
    # 009 · holds

    **Status:** OPEN · **Home repo:** app
    **Connector:** plan-fake · **Started:** 2026-11-01 · **Updated:** 2026-11-01

    ## Ready to release

    - #3 Release a hold (issues/3-release.md)

    ## Issues

    | # | Title | Kind | State | Key | Blocked by | Waits on | Rests on | Size |
    |---|---|---|---|---|---|---|---|---|
    | 1 | Set up | vertical | RELEASED | PROJ-2 | — | — | — | 3h |
    | 2 | Show holds | vertical | RELEASED | PROJ-3 | — | — | — | 6h |
    | 3 | Release a hold | vertical | READY | | — | — | — | 6h |

    ## Out of scope

    None.

    ## Related repos

    - `app`: everything
    """)
SHOW = {"id": "PROJ-3", "title": "Show holds",
        "text": "Admins see holds.\nh3. Required behavior\n* Lists holds\nh3. Test criteria\n* Should list",
        "subtasks": [{"key": "PROJ-31", "type": "Technical Task", "summary": "Endpoint",
                      "description": "The endpoint.", "estimate_hours": 6},
                     {"key": "PROJ-32", "type": "Acceptance Criteria", "summary": "Should list holds",
                      "description": "", "estimate_hours": None}],
        "unplanned": [{"key": "PROJ-39", "type": "Defect", "summary": "Empty list", "description": "",
                       "estimate_hours": None}]}
SETUP = {"id": "PROJ-2", "title": "Set up", "text": "The project exists.", "subtasks": []}
RELEASE = {"id": "PROJ-7", "title": "Release a hold", "text": "Admins release a hold.", "subtasks": []}


class DriftTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = pathlib.Path(self.tmp.name)
        skills = support.fake_skills_root(root, FAKE, {"scripts/descriptions": DESCRIPTIONS},
                                          copy=("shared/planning-loop", "shared/issue-content"))
        self.connector = skills / "test" / "plan-fake"
        self.em = support.load_script("shared/planning-loop/scripts/effort_map")
        patch = mock.patch.object(self.em.connector, "SKILLS_ROOT", skills)
        patch.start()
        self.addCleanup(patch.stop)
        self.effort = root / "009-holds"
        (self.effort / "issues").mkdir(parents=True)
        (self.effort / "MAP.md").write_text(MAP)
        (self.effort / "issues" / "3-release.md").write_text("# Release a hold\n\n## Description\n\nx\n")
        self.target(SETUP, SHOW, RELEASE)

    def target(self, *records):
        (self.connector / "descriptions.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))

    def run_map(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = self.em.main(["effort_map", str(self.effort), *args])
        return code, out.getvalue()

    def map_text(self):
        return (self.effort / "MAP.md").read_text()

    def hashes(self, record):
        return " ".join(h for _, h in self.em.fingerprint_parts(record, "h3."))

    def start(self):
        """Fingerprints for #1 and #2, as an earlier drift would have started them."""
        self.assertEqual(self.run_map("drift")[0], 0)


class Parts(DriftTest):
    def test_parts_and_hashes(self):
        parts = self.em.fingerprint_parts(SHOW, "h3.")
        self.assertEqual([name for name, _ in parts],
                         ["Title", "Opening", "Required behavior", "Test criteria",
                          "Technical Task sub-tasks", "Acceptance Criteria sub-tasks"])  # no Defect: unplanned
        want = hashlib.sha256("Required behavior\n* Lists holds".encode()).hexdigest()[:4]
        self.assertEqual(dict(parts)["Required behavior"], want)  # first 4 hex of name + collapsed text

    def test_whitespace_and_status_never_count(self):
        moved = dict(SHOW, text=SHOW["text"].replace("* Lists holds", "*   Lists   holds  "))
        moved["subtasks"] = [dict(s, status="Done") for s in SHOW["subtasks"]]
        self.assertEqual(self.hashes(moved), self.hashes(SHOW))

    def test_a_reestimate_is_a_change(self):
        tasks = [dict(SHOW["subtasks"][0], estimate_hours=3), SHOW["subtasks"][1]]
        self.assertNotEqual(self.hashes(dict(SHOW, subtasks=tasks)), self.hashes(SHOW))


class Drift(DriftTest):
    def test_first_drift_starts_old_maps(self):
        code, out = self.run_map("drift")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "Drift: 0 changed, 0 unchanged, 2 started.",
            "PROJ-2 (#1): fingerprint started now; earlier edits not checked.",
            "PROJ-3 (#2): fingerprint started now; earlier edits not checked."])
        self.assertIn(f"## Released fingerprints\n\n- #1 · PROJ-2 · {self.hashes(SETUP)}\n"
                      f"- #2 · PROJ-3 · {self.hashes(SHOW)}\n\n## Related repos", self.map_text())
        self.assertIn("**Updated:** 2026-11-01", self.map_text())  # not a planning change
        self.assertEqual(self.run_map("drift")[1].splitlines(), ["Drift: 0 changed, 2 unchanged."])

    def test_names_what_changed(self):
        self.start()
        edited = dict(SHOW, title="Show every hold",
                      text=SHOW["text"].replace("* Should list", "* Should list in date order"),
                      subtasks=[dict(SHOW["subtasks"][0], description="The endpoint, paged."),
                                SHOW["subtasks"][1]],
                      unplanned=SHOW["unplanned"] + [{"key": "PROJ-40", "type": "Defect", "summary": "New",
                                                      "description": "", "estimate_hours": None}])
        self.target(SETUP, edited)
        code, out = self.run_map("drift")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "Drift: 1 changed, 1 unchanged.",
            "PROJ-3 (#2): Title, Test criteria, Technical Task sub-tasks changed."])
        before = self.map_text()
        self.run_map("drift")
        self.assertEqual(self.map_text(), before)  # drift never refreshes a changed one

    def test_a_removed_part_is_counted(self):
        self.start()
        self.target(SETUP, dict(SHOW, text="Admins see holds.\nh3. Required behavior\n* Lists holds"))
        self.assertIn("PROJ-3 (#2): 1 part removed.", self.run_map("drift")[1])

    def test_a_ticket_missing_from_the_output_isnt_checked(self):
        self.start()
        self.target(SETUP)
        self.assertIn("PROJ-3 (#2): not in Fake's descriptions, so not checked (run the intake first).",
                      self.run_map("drift")[1])

    def test_failed_command_refuses(self):
        (self.connector / "fail").write_text("")
        code, out = self.run_map("drift")
        self.assertEqual(code, 1)
        self.assertIn("Refused: The connector's descriptions command failed (cache unreadable).", out)

    def test_waived_fingerprint(self):
        data = json.loads((self.connector / "connector.json").read_text())
        data["slots"]["fingerprint"] = {"waive": "This target can't be read back."}
        (self.connector / "connector.json").write_text(json.dumps(data))
        self.assertEqual(self.run_map("drift"), (0, "plan-fake gives no released descriptions, so drift isn't checked.\n"))
        code, out = self.run_map("release", "3", "PROJ-7")
        self.assertEqual(code, 0, out)
        self.assertNotIn("fingerprint", out)
        self.assertNotIn("Released fingerprints", self.map_text())


class Record(DriftTest):
    def test_release_records_from_the_target(self):
        self.start()
        code, out = self.run_map("release", "3", "PROJ-7")
        self.assertEqual(code, 0, out)
        self.assertIn(f"  fingerprint PROJ-7: {self.hashes(RELEASE)}", out)
        self.assertIn(f"- #2 · PROJ-3 · {self.hashes(SHOW)}\n- #3 · PROJ-7 · {self.hashes(RELEASE)}\n",
                      self.map_text())
        self.assertIn(f"**Updated:** {datetime.date.today().isoformat()}", self.map_text())

    def test_release_makes_the_section_and_warns_when_the_target_lacks_it(self):
        code, out = self.run_map("release", "3", "PROJ-7")
        self.assertIn(f"## Out of scope\n\nNone.\n\n## Released fingerprints\n\n- #3 · PROJ-7 · {self.hashes(RELEASE)}\n\n"
                      "## Related repos", self.map_text())
        self.target(SETUP, SHOW)
        text = self.map_text().replace("| 3 | Release a hold | vertical | RELEASED | PROJ-7 |",
                                       "| 3 | Release a hold | vertical | READY | PROJ-7 (reserved) |")
        (self.effort / "MAP.md").write_text(text)
        (self.effort / "issues" / "3-release.md").write_text("# Release a hold\n")
        code, out = self.run_map("release", "3", "PROJ-7")
        self.assertEqual(code, 0, out)  # a release never fails for its fingerprint
        self.assertIn("  warning: no fingerprint recorded (PROJ-7 isn't in Fake's descriptions); "
                      "the first drift starts it", out)

    def test_fingerprint_refreshes_one(self):
        self.start()
        self.target(SETUP, dict(SHOW, title="Show every hold"))
        code, out = self.run_map("fingerprint", "2")
        self.assertEqual(code, 0, out)
        new = self.hashes(dict(SHOW, title="Show every hold"))
        self.assertEqual(out, f"#2 fingerprint PROJ-3: {new}\n")
        self.assertIn(f"- #2 · PROJ-3 · {new}\n", self.map_text())
        self.assertEqual(self.run_map("drift")[1].splitlines(), ["Drift: 0 changed, 2 unchanged."])

    def test_fingerprint_refuses(self):
        self.assertIn("Refused: #3 is READY, not RELEASED.", self.run_map("fingerprint", "3")[1])
        self.target(SETUP)
        self.assertIn("Refused: PROJ-3 isn't in Fake's descriptions; run the intake first.",
                      self.run_map("fingerprint", "2")[1])


if __name__ == "__main__":
    unittest.main()
