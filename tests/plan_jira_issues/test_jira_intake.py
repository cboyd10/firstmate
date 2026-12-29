import io
import json
import os
import pathlib
import tempfile
import textwrap
import unittest
from unittest import mock

import support
import firstmate_http
from fakes.jira import FakeJira, unreachable

MAP = textwrap.dedent("""\
    # 009 · holds

    **Epic:** PROJ-1

    ## Issues

    ### Holds

    | # | Title | Kind | State | Key | Blocked by | Waits on | Rests on | Size |
    |---|---|---|---|---|---|---|---|---|
    | 1 | Set up the project | setup | RELEASED | PROJ-2 | — | — | D1 | 3h |
    | 2 | Show holds | vertical | RELEASED | PROJ-3 | #1 | — | D2 | 6h |
    | 3 | Release a hold | vertical | CANDIDATE | PROJ-4 (reserved) | #1 | — | D3 | |
    | 4 | Place a hold | vertical | CANDIDATE | | #1 | — | D4 | |

    ## Open questions
    """)

ISSUE_FILE = textwrap.dedent("""\
    # Show holds

    **Issue Type:** User Story

    **Original Estimate:** 12

    ## Description

    Students see holds.

    ## Sub-tasks

    ### 1. Endpoint returns holds

    **Original Estimate:** 6

    The endpoint.

    ### 2. Page lists holds

    **Original Estimate:** 6

    The page.

    ### 3. Page shows the empty state

    **Original Estimate:** 3

    Empty.
    """)


class IntakeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = pathlib.Path(self.tmp.name)
        self.effort = root / "009-holds"
        self.effort.mkdir()
        (self.effort / "MAP.md").write_text(MAP)
        env = mock.patch.dict(os.environ, {"FIRSTMATE_JIRA_TOKEN": "t",
                                           "FIRSTMATE_JIRA_BASE_URL": "https://jira.test",
                                           "FIRSTMATE_JIRA_CACHE_DIR": str(root / "cache")})
        env.start()
        self.addCleanup(env.stop)
        quiet = mock.patch("sys.stderr", io.StringIO())  # jira_fetch's "not found" notes
        quiet.start()
        self.addCleanup(quiet.stop)
        self.jira = FakeJira()
        patch = mock.patch.object(firstmate_http, "jira", lambda base_url=None: self.jira)
        patch.start()
        self.addCleanup(patch.stop)
        self.intake = support.load_script("work/plan-jira-issues/scripts/jira_intake")

    def add_holds(self, status="Resolved"):
        j = self.jira
        j.add("PROJ-2", "Technical Story", status, "Set up the project", epic="PROJ-1")
        j.add("PROJ-3", "User Story", status, "Show holds (renamed)", epic="PROJ-1")
        j.add("PROJ-4", "User Story", "In Planning", "Release a hold", epic="PROJ-1")
        return j

    def section(self, text, heading):
        part = text.split(f"## {heading}", 1)[1]
        return part.split("\n## ", 1)[0].strip()


class OnTheMap(IntakeTest):
    def test_matching_keys_fold_into_one_line(self):
        self.add_holds()
        out = self.intake.report(self.effort)
        self.assertEqual(self.section(out, "On the map"), "3 keyed issues match")

    def test_retitled_keyed_issue_still_matches(self):
        self.add_holds()
        self.assertNotIn("retitled", self.intake.report(self.effort))

    def test_missing_and_moved_keys_need_attention(self):
        self.add_holds()
        del self.jira.issues["PROJ-2"]
        self.jira.issues["PROJ-3"]["fields"]["customfield_10606"] = "PROJ-9"
        on_map = self.section(self.intake.report(self.effort), "On the map")
        self.assertIn("| 1 | PROJ-2 |", on_map)
        self.assertIn("not in Jira data", on_map)
        self.assertIn("epic PROJ-9 in Jira", on_map)
        self.assertTrue(on_map.endswith("1 keyed issues match"))

    def test_subtask_key_names_its_parent(self):
        self.add_holds()
        del self.jira.issues["PROJ-4"]
        self.jira.add("PROJ-9", status="In Progress", epic="PROJ-1")
        self.jira.add("PROJ-4", "Technical Task", "In Progress", "A task", parent="PROJ-9")
        on_map = self.section(self.intake.report(self.effort), "On the map")
        self.assertIn("| 3 | PROJ-4 |", on_map)
        self.assertIn("sub-task of PROJ-9 in Jira", on_map)

    def test_other_sections_unchanged(self):
        self.add_holds().add("PROJ-7", summary="Place a hold", epic="PROJ-1")
        self.jira.add("PROJ-8", summary="Something else", epic="PROJ-1")
        out = self.intake.report(self.effort)
        self.assertIn("| 4 | Place a hold | PROJ-7 |", self.section(out, "Exact title matches"))
        self.assertIn("| PROJ-8 |", self.section(out, "Under the epic"))

    def test_done_means_resolved_only(self):
        self.add_holds()
        self.jira.issues["PROJ-4"]["fields"]["status"]["name"] = "Resolved"
        self.assertIn("Every issue is in a done status", self.intake.report(self.effort))
        self.jira.issues["PROJ-4"]["fields"]["status"]["name"] = "Done"
        self.assertIn("Not every issue is done (1 of 3 open): PROJ-4",
                      self.intake.report(self.effort, refresh=True))

    def test_unreachable_falls_back_to_cache(self):
        self.add_holds()
        self.intake.report(self.effort)
        self.jira.fail = unreachable()
        out = self.intake.report(self.effort)
        self.assertIn("Jira couldn't be reached", out)
        self.assertEqual(self.section(out, "On the map"), "3 keyed issues match")


class DiagnosedBug(IntakeTest):
    """A map debug handed off: no epic, one reserved key for the reported Bug (spec R8, R9)."""

    BUG_MAP = textwrap.dedent("""\
        # 012 · wrong-hold-date

        **Status:** OPEN · **Home repo:** app · **Epic:** none

        ## Issues

        ### Other

        | # | Title | Kind | State | Key | Blocked by | Waits on | Rests on | Size |
        |---|---|---|---|---|---|---|---|---|
        | 1 | Fix the hold date | fix | CANDIDATE | PROJ-40 (reserved) | — | — | D1 | |
        """)

    def setUp(self):
        super().setUp()
        (self.effort / "MAP.md").write_text(self.BUG_MAP)
        self.jira.add("PROJ-40", "Bug", "Open", "Hold date is wrong", epic="PROJ-1",
                      description="h3. Current behavior\n# Place a hold\n# The date is a day early")

    def test_a_bug_under_an_epic_is_no_finding_on_a_no_epic_map(self):
        out = self.intake.report(self.effort)
        self.assertEqual(self.section(out, "On the map"), "1 keyed issues match")
        self.assertIn("## Under the epic (no epic on the map), not on the map\n\nNone.", out)

    def test_the_reserved_key_syncs_and_prints_its_description(self):
        self.intake.report(self.effort)
        self.jira.fail = unreachable()
        with mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            code = self.intake.main(["x", str(self.effort), "--description", "PROJ-40"])
        self.assertEqual((code, out.getvalue()),
                         (0, "h3. Current behavior\n# Place a hold\n# The date is a day early\n"))


class Status(IntakeTest):
    def status(self, *keys):
        return self.intake.status(self.effort, list(keys))

    def add_story(self, key, parent_status, *task_statuses):
        self.jira.add(key, status=parent_status, epic="PROJ-1")
        n = int(key.split("-")[1])
        for i, s in enumerate(task_statuses, 1):
            self.jira.add(f"PROJ-{n * 10 + i}", "Technical Task", s, f"Task {i}", parent=key)

    def test_verdicts(self):
        self.add_story("PROJ-2", "In Planning", "In Planning", "In Planning")
        self.add_story("PROJ-3", "Ready For Development", "Ready For Development")
        self.add_story("PROJ-4", "Ready For Development", "Ready For Development", "In Progress")
        self.add_story("PROJ-5", "In Planning", "Ready For Development")
        out = self.status("PROJ-2", "PROJ-3", "PROJ-4", "PROJ-5")
        self.assertIn("- PROJ-2: In Planning; tasks PROJ-21 In Planning, PROJ-22 In Planning; in planning", out)
        self.assertIn("- PROJ-3: Ready For Development; tasks PROJ-31 Ready For Development; unstarted", out)
        self.assertIn("PROJ-42 In Progress; STARTED", out)
        self.assertIn("- PROJ-5: In Planning; tasks PROJ-51 Ready For Development; unstarted", out)

    def test_no_tasks(self):
        self.add_story("PROJ-6", "Resolved")
        self.assertIn("- PROJ-6: Resolved; no technical tasks; STARTED", self.status("PROJ-6"))

    def test_unknown_status_counts_as_started(self):
        self.add_story("PROJ-7", "Blocked")
        self.assertIn('- PROJ-7: Blocked; no technical tasks; STARTED (unknown status "Blocked" counts as started)',
                      self.status("PROJ-7"))

    def test_missing_key(self):
        self.assertIn("- PROJ-99: not in Jira data", self.status("PROJ-99"))

    def test_one_sync_then_cache_fallback(self):
        self.add_story("PROJ-2", "In Planning")
        out = self.status("PROJ-2")
        self.assertIn("Synced from Jira", out)
        self.jira.fail = unreachable()
        out = self.status("PROJ-2")
        self.assertIn("Jira couldn't be reached", out)
        self.assertIn("- PROJ-2: In Planning; no technical tasks; in planning", out)

    def test_cli(self):
        self.add_story("PROJ-2", "In Planning")
        with mock.patch("sys.stdout") as out:
            code = self.intake.main(["x", str(self.effort), "--status", "proj-2"])
        self.assertEqual(code, 0)
        self.assertIn("PROJ-2: In Planning", "".join(c.args[0] for c in out.write.call_args_list))


class Descriptions(IntakeTest):
    """--descriptions: the released text for the code check and the fingerprint, sub-tasks as
    objects with their type, from the cache."""

    def test_cached_keyed_issues_with_structured_subtasks(self):
        self.add_holds()
        self.jira.add("PROJ-3", "User Story", "Resolved", "Show holds", epic="PROJ-1",
                      description="Intro\nh3. Required behavior\n* Lists holds")
        self.jira.add("PROJ-31", "Technical Task", "To Do", "Hold endpoint", parent="PROJ-3",
                      estimate_hours=6, description="Change api/src/HoldService.java")
        self.jira.add("PROJ-32", "Acceptance Criteria", "To Do", "Should list holds", parent="PROJ-3",
                      estimate_hours=1, description="")
        self.jira.add("PROJ-33", "Defect", "To Do", "List is empty", parent="PROJ-3", description="Broken.")
        self.intake.report(str(self.effort))  # fills the cache
        self.jira.fail = unreachable()  # --descriptions never calls Jira
        lines = [json.loads(line) for line in self.intake.descriptions(str(self.effort)).splitlines()]
        self.assertEqual([line["id"] for line in lines], ["PROJ-2", "PROJ-3"])  # PROJ-4 is reserved
        holds = lines[1]
        self.assertEqual((holds["title"], holds["text"]), ("Show holds", "Intro\nh3. Required behavior\n* Lists holds"))
        self.assertEqual(holds["subtasks"], [
            {"key": "PROJ-32", "type": "Acceptance Criteria", "summary": "Should list holds", "description": "",
             "estimate_hours": None},  # only a technical task's estimate is planning data
            {"key": "PROJ-31", "type": "Technical Task", "summary": "Hold endpoint",
             "description": "Change api/src/HoldService.java", "estimate_hours": 6.0}])
        self.assertEqual([s["key"] for s in holds["unplanned"]], ["PROJ-33"])  # defects: testing makes them

    def test_cli_prints_nothing_for_an_empty_cache(self):
        with mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            code = self.intake.main(["x", str(self.effort), "--descriptions"])
        self.assertEqual((code, out.getvalue()), (0, ""))


class Verify(IntakeTest):
    def setUp(self):
        super().setUp()
        self.file = self.effort / "issues"
        self.file.mkdir()
        self.file = self.file / "2-show-holds.md"
        self.file.write_text(ISSUE_FILE)
        self.jira.add("PROJ-3", "User Story", "Ready For Development", "Show holds", epic="PROJ-1",
                      estimate_hours=12, description="Students see holds.")
        self.jira.add("PROJ-31", "Technical Task", "Ready For Development", "Endpoint returns holds",
                      parent="PROJ-3", estimate_hours=6, description="The endpoint.")
        self.jira.add("PROJ-32", "Technical Task", "Ready For Development", "Page lists holds",
                      parent="PROJ-3", estimate_hours=3, description="The page, old.")
        self.jira.add("PROJ-33", "Technical Task", "Ready For Development", "Old task",
                      parent="PROJ-3", estimate_hours=3, description="Gone.")

    def test_task_edits_creates_deletes(self):
        out, code = self.intake.verify("PROJ-3", self.file)
        self.assertEqual(code, 0)
        self.assertIn("- edit PROJ-32: estimate file 6h, Jira 3h; description differs", out)
        self.assertIn("- create: Page shows the empty state", out)
        self.assertIn("- delete PROJ-33: Old task", out)
        self.assertNotIn("PROJ-31", out)

    def test_parent_with_tasks_skips_the_parent_estimate(self):
        """A parent with technical tasks gets no estimate of its own in Jira."""
        self.jira.issues["PROJ-3"]["fields"]["timeoriginalestimate"] = None
        self.jira.issues["PROJ-32"]["fields"].update(timeoriginalestimate=6 * 3600, description="The page.")
        self.jira.issues["PROJ-33"]["fields"].update(summary="Page shows the empty state", description="Empty.")
        out, _ = self.intake.verify("PROJ-3", self.file)
        self.assertNotIn("Original estimate", out)
        self.assertIn("Matches", out)

    def test_parent_with_tasks_skips_a_different_parent_estimate(self):
        self.jira.issues["PROJ-3"]["fields"]["timeoriginalestimate"] = 18 * 3600
        out, _ = self.intake.verify("PROJ-3", self.file)
        self.assertNotIn("Original estimate", out)

    def test_parent_without_tasks_still_compares_the_estimate(self):
        self.file.write_text(ISSUE_FILE.split("## Sub-tasks")[0]
                             .replace("**Original Estimate:** 12", "**Original Estimate:** 6"))
        self.jira.issues["PROJ-3"]["fields"]["timeoriginalestimate"] = None
        out, _ = self.intake.verify("PROJ-3", self.file)
        self.assertIn("- Original estimate: file 6h, Jira none.", out)

    def test_statuses_must_be_ready(self):
        self.jira.issues["PROJ-3"]["fields"]["status"]["name"] = "In Planning"
        self.jira.issues["PROJ-31"]["fields"]["status"]["name"] = "In Planning"
        out, _ = self.intake.verify("PROJ-3", self.file)
        self.assertIn("- Status: PROJ-3 is In Planning, not Ready For Development.", out)
        self.assertIn("- Status: PROJ-31 is In Planning, not Ready For Development.", out)
        self.assertNotIn("PROJ-32 is", out)

    def test_clean_match(self):
        self.jira.issues["PROJ-32"]["fields"].update(timeoriginalestimate=6 * 3600, description="The page.")
        self.jira.issues["PROJ-33"]["fields"].update(summary="Page shows the empty state", description="Empty.")
        out, _ = self.intake.verify("PROJ-3", self.file)
        self.assertIn("Matches", out)

    def test_acceptance_criteria_parse_as_the_lint_does(self):
        """Top-level `- ` and `* ` bullets both count, as jira_lint reads them (issue_sections)."""
        self.file.write_text(ISSUE_FILE.replace("## Sub-tasks", "## Acceptance Criteria\n\n- Should show each hold.\n"
                                                "* Should show the empty state.\n\n## Sub-tasks"))
        out, _ = self.intake.verify("PROJ-3", self.file)
        self.assertIn('- Acceptance criterion missing in Jira: "Should show each hold.".', out)
        self.assertIn('- Acceptance criterion missing in Jira: "Should show the empty state.".', out)


if __name__ == "__main__":
    unittest.main()


class Csv(IntakeTest):
    """--csv with a split export: parents resolve across files; an orphan is reported."""
    HEAD = "Issue key,Issue id,Issue Type,Status,Summary,Parent id,Custom field (Epic Link),Description\n"

    def test_split_export_in_one_call(self):
        root = pathlib.Path(self.tmp.name)
        (root / "a.csv").write_text(self.HEAD + "PROJ-3,103,User Story,Resolved,Show holds,,PROJ-1,'-1 day\n")
        (root / "b.csv").write_text(self.HEAD + "PROJ-31,131,Technical Task,To Do,Endpoint,103,,x\n"
                                    "PROJ-99,199,Technical Task,To Do,Lost,777,,y\n")
        with mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            code = self.intake.main(["x", str(self.effort), "--csv", str(root / "a.csv"), str(root / "b.csv")])
        self.assertEqual(code, 0)
        self.assertIn("Filled the cache from a.csv, b.csv (1 parent issues).", out.getvalue())
        self.assertIn("Not imported, parent not in the export: PROJ-99 (pass every file of a split export "
                      "in one call).", out.getvalue())
        holds = json.loads(self.intake.descriptions(str(self.effort)).splitlines()[0])
        self.assertEqual((holds["id"], holds["text"]), ("PROJ-3", "-1 day"))  # Jira's formula guard removed
        self.assertEqual([s["key"] for s in holds["subtasks"]], ["PROJ-31"])


DEFERRED_FILE = textwrap.dedent("""\
    # Hold history export

    **Issue Type:** Improvement

    **Labels:** deferred

    **Status:** In Planning

    ## Description

    h3. Idea
    Export a student's hold history.
    h3. Origin
    standalone 2026-12-01
    """)


class Deferred(IntakeTest):
    """--deferred: the project's open deferred issues, project from PLANNING-RULES.md."""

    def setUp(self):
        super().setUp()
        self.root = pathlib.Path(self.tmp.name) / "repo"
        self.rules(self.root, "- Jira project: PROJ. (2026-12-01)\n")
        self.shared_root(0, f"{self.root}\n")

    def rules(self, root, text):
        context = root / ".claude" / "context"
        context.mkdir(parents=True, exist_ok=True)
        (context / "PLANNING-RULES.md").write_text("# Planning rules\n\n" + text)

    def shared_root(self, code, stdout):
        import subprocess
        patch = mock.patch.object(self.intake.subprocess, "run",
                                  lambda *a, **k: subprocess.CompletedProcess(a, code, stdout, ""))
        patch.start()
        self.addCleanup(patch.stop)

    def run_cli(self):
        with mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            code = self.intake.main(["x", "--deferred"])
        return code, out.getvalue()

    def test_lists_open_labeled_issues_in_the_project(self):
        j = self.jira
        j.add("PROJ-7", "Improvement", "In Planning", "Hold history export", labels=["deferred"],
              description="h3. Idea\nExport.\nh3. Origin\neffort 009-holds\n2026-12-01")
        j.add("PROJ-8", "User Story", "In Planning", "No origin", labels=["deferred", "ux"])
        j.add("PROJ-9", "User Story", "In Planning", "Unlabeled")
        j.add("PROJ-10", "User Story", "Resolved", "Done one", labels=["deferred"])
        j.add("OTHER-1", "User Story", "In Planning", "Other project", labels=["deferred"])
        self.assertEqual(self.run_cli(), (0, "PROJ-7 · Hold history export · effort 009-holds 2026-12-01\n"
                                             "PROJ-8 · No origin · ?\n"))

    def test_none_prints_nothing(self):
        self.assertEqual(self.run_cli(), (0, ""))

    def test_unreachable_exits_3(self):
        self.jira.fail = unreachable()
        code, out = self.run_cli()
        self.assertEqual(code, 3)
        self.assertIn("Jira couldn't be reached", out)

    def test_no_token_exits_3(self):
        with mock.patch.dict(os.environ, {"FIRSTMATE_JIRA_TOKEN": ""}):
            self.assertEqual(self.run_cli()[0], 3)
        self.assertEqual(self.jira.calls, 0)

    def test_no_project_line_exits_4(self):
        self.rules(self.root, "- Some other rule. (2026-12-01)\n")
        code, out = self.run_cli()
        self.assertEqual(code, 4)
        self.assertIn('No "Jira project:" line in', out)
        self.assertIn(str(self.root / ".claude" / "context" / "PLANNING-RULES.md"), out)

    def test_two_copies_read_local_first(self):
        local = pathlib.Path(self.tmp.name) / "local"
        self.rules(local, "- Jira project: LOC. (2026-12-01)\n")
        self.shared_root(1, f"shared: {self.root}\nlocal: {local}\n")
        self.jira.add("LOC-1", "User Story", "In Planning", "Local one", labels=["deferred"])
        self.jira.add("PROJ-1", "User Story", "In Planning", "Shared one", labels=["deferred"])
        self.assertEqual(self.run_cli(), (0, "LOC-1 · Local one · ?\n"))

    def test_two_copies_fall_back_to_shared(self):
        local = pathlib.Path(self.tmp.name) / "local"
        self.shared_root(1, f"shared: {self.root}\nlocal: {local}\n")
        self.jira.add("PROJ-1", "User Story", "In Planning", "Shared one", labels=["deferred"])
        self.assertEqual(self.run_cli(), (0, "PROJ-1 · Shared one · ?\n"))


class NoEffort(IntakeTest):
    """`-` for the effort folder: only --description, --status, and --verify take it."""

    def test_status_with_no_effort_and_the_deferred_mark(self):
        self.jira.add("PROJ-7", "Improvement", "In Planning", "Idea", labels=["deferred"])
        self.jira.add("PROJ-8", "User Story", "In Planning", "Reserved")
        with mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            code = self.intake.main(["x", "-", "--status", "PROJ-7", "PROJ-8"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertTrue(text.startswith("# Status\n"))
        self.assertIn("- PROJ-7: In Planning; no technical tasks; in planning; deferred\n", text)
        self.assertIn("- PROJ-8: In Planning; no technical tasks; in planning\n", text)

    def test_deferred_mark_with_an_effort(self):
        self.jira.add("PROJ-7", "Improvement", "In Planning", "Idea", labels=["deferred"])
        self.assertIn("in planning; deferred", self.intake.status(self.effort, ["PROJ-7"]))

    def test_the_report_needs_an_effort(self):
        for args in (["-"], ["-", "--descriptions"], ["-", "--refresh"]):
            with self.subTest(args=args), mock.patch("sys.stdout", new_callable=io.StringIO):
                self.assertEqual(self.intake.main(["x", *args]), 2)


class VerifyDeferred(IntakeTest):
    """--verify on a deferred issue file: jira-formats' Deferred issue."""

    def setUp(self):
        super().setUp()
        self.file = pathlib.Path(self.tmp.name) / "hold-history-export.md"
        self.file.write_text(DEFERRED_FILE)
        self.jira.add("PROJ-7", "Improvement", "In Planning", "Hold history export", labels=["deferred"],
                      description="h3. Idea\nExport a student's hold history.\nh3. Origin\nstandalone 2026-12-01")

    def verify(self):
        out, code = self.intake.verify("PROJ-7", self.file)
        self.assertEqual(code, 0)
        return out

    def test_clean_match(self):
        self.assertIn("Matches", self.verify())

    def test_each_difference(self):
        fields = self.jira.issues["PROJ-7"]["fields"]
        fields.update(status={"name": "Ready For Development"}, labels=[], timeoriginalestimate=3 * 3600,
                      customfield_10606="PROJ-1")
        self.jira.add("PROJ-71", "Technical Task", "In Planning", "A task", parent="PROJ-7")
        out = self.verify()
        self.assertIn("- Status: PROJ-7 is Ready For Development, not In Planning.", out)
        self.assertIn("- Label `deferred` not set.", out)
        self.assertIn("- Epic: PROJ-1 in Jira; a deferred issue is outside any epic.", out)
        self.assertIn("- Original estimate: 3h in Jira; a deferred issue has none.", out)
        self.assertIn("- Sub-task PROJ-71 (Technical Task): a deferred issue has none.", out)
        self.assertNotIn("delete PROJ-71", out)  # no task edit lines for a deferred file

    def test_description_differs(self):
        self.jira.issues["PROJ-7"]["fields"]["description"] = "h3. Idea\nSomething else."
        self.assertIn("Description differs", self.verify())

    def test_an_adopted_rewrite_with_the_label_still_set(self):
        self.jira.add("PROJ-3", "User Story", "Ready For Development", "Show holds", epic="PROJ-1",
                      estimate_hours=12, description="Students see holds.", labels=["deferred"])
        rewrite = pathlib.Path(self.tmp.name) / "show-holds.md"
        rewrite.write_text(ISSUE_FILE.split("## Sub-tasks")[0].replace("**Original Estimate:** 12\n\n", ""))
        out, _ = self.intake.verify("PROJ-3", rewrite)
        self.assertIn("- Label `deferred` still set.", out)


class FetchLabels(IntakeTest):
    """jira_fetch caches labels, from the API and from a CSV, and drops a version-1 cache."""

    def test_api_and_csv_labels(self):
        fetch = self.intake.jira_fetch
        self.jira.add("PROJ-7", labels=["deferred", "ux"])
        self.assertEqual(fetch.fetch(["PROJ-7"], client=self.jira)[0]["labels"], ["deferred", "ux"])
        csv = pathlib.Path(self.tmp.name) / "e.csv"
        csv.write_text("Issue key,Issue id,Issue Type,Status,Summary,Labels,Labels\n"
                       "PROJ-8,108,User Story,In Planning,Idea,deferred,ux\n")
        fetch.import_csv(csv)
        self.assertEqual(fetch.fetch(["PROJ-8"], cached=True)[0]["labels"], ["deferred", "ux"])

    def test_old_cache_version_is_discarded(self):
        fetch = self.intake.jira_fetch
        cache = fetch.Cache("https://jira.test")
        cache.path.parent.mkdir(parents=True, exist_ok=True)
        cache.path.write_text(json.dumps({"version": 1, "issues": {"PROJ-1": {}}, "subtask_parent": {}, "epics": {}}))
        self.assertEqual(fetch.Cache("https://jira.test").issues, {})
