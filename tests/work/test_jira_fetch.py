"""jira_fetch against FakeJira: records, the cache, full and delta syncs, the
CSV import, and the CLI's argument rules."""

import contextlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest import mock

import support
import firstmate_http
from fakes.jira import FakeJira, EPIC_LINK_FIELD

jf = firstmate_http.load_jira_fetch()
SCRIPT = support.SHARED_SCRIPTS / "jira_fetch"
DAY = 24 * 3600


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cache_dir = pathlib.Path(self.tmp.name) / "cache"
        env = mock.patch.dict(os.environ, {"FIRSTMATE_JIRA_TOKEN": "t",
                                           "FIRSTMATE_JIRA_BASE_URL": "https://jira.test",
                                           "FIRSTMATE_JIRA_CACHE_DIR": str(self.cache_dir)})
        env.start()
        self.addCleanup(env.stop)
        self.stderr = io.StringIO()
        quiet = mock.patch("sys.stderr", self.stderr)
        quiet.start()
        self.addCleanup(quiet.stop)
        self.clock = 1_000_000_000.0
        clock = mock.patch.object(jf.time, "time", lambda: self.clock)
        clock.start()
        self.addCleanup(clock.stop)
        self.jira = FakeJira()

    def fetch(self, *keys, epic=None, **kw):
        return jf.fetch(list(keys), epic, self.jira, **kw)

    def keys(self, records):
        return [r["key"] for r in records]

    def sub_keys(self, record, group):
        return [s["key"] for s in record["subtasks"][group]]


class RecordTest(Base):
    def test_parent_record_fields(self):
        self.jira.add("P-1", summary="Holds", epic="E-1", estimate_hours=1.5, attachments=["a.png"],
                      description="Intro text\nh3. Goal\nShow holds\n\nh3.  Notes \nnone")
        self.jira.issues["P-1"]["fields"]["issuelinks"] = [
            {"type": {"outward": "blocks", "inward": "is blocked by"}, "outwardIssue": {"key": "P-9"}},
            {"type": {"outward": "blocks", "inward": "is blocked by"}, "inwardIssue": {"key": "P-8"}}]
        [record] = self.fetch("p-1")
        self.assertEqual(record["key"], "P-1")
        self.assertEqual(record["type"], "User Story")
        self.assertEqual(record["epic"], "E-1")
        self.assertEqual(record["url"], "https://jira.test/browse/P-1")
        self.assertEqual(record["estimate_hours"], 1.5)
        self.assertEqual(record["attachments"], ["a.png"])
        self.assertEqual(record["via"], ["P-1"])
        self.assertEqual(record["sections"], {"_intro": "Intro text", "Goal": "Show holds", "Notes": "none"})
        self.assertEqual(record["links"], [{"type": "blocks", "key": "P-9"}, {"type": "is blocked by", "key": "P-8"}])
        for private in jf.PRIVATE:
            self.assertNotIn(private, record)

    def test_subtasks_grouped_by_type_and_sorted_by_key_number(self):
        self.jira.add("P-1")
        for key, kind in [("P-10", "Acceptance Criteria"), ("P-2", "Acceptance Criteria"),
                          ("P-3", "Technical Task"), ("P-4", "Defect"), ("P-5", "Sub-task")]:
            self.jira.add(key, type=kind, parent="P-1", estimate_hours=2, description=f"d {key}")
        [record] = self.fetch("P-1")
        self.assertEqual(self.sub_keys(record, "acceptance_criteria"), ["P-2", "P-10"])
        self.assertEqual(self.sub_keys(record, "technical_tasks"), ["P-3"])
        self.assertEqual(self.sub_keys(record, "defects"), ["P-4"])
        self.assertEqual(self.sub_keys(record, "other"), ["P-5"])
        self.assertEqual(record["subtasks"]["defects"][0],
                         {"key": "P-4", "type": "Defect", "status": "Ready For Development",
                          "summary": "P-4", "estimate_hours": 2.0, "description": "d P-4"})

    def test_subtask_key_brings_in_its_parent_and_via_names_every_input(self):
        self.jira.add("P-1").add("P-2", type="Technical Task", parent="P-1").add("P-3")
        records = self.fetch("P-2", "P-1", "P-3")
        self.assertEqual(self.keys(records), ["P-1", "P-3"])
        self.assertEqual(records[0]["via"], ["P-2", "P-1"])

    def test_unknown_key_is_reported_on_stderr_and_skipped(self):
        self.jira.add("P-1")
        self.assertEqual(self.keys(self.fetch("P-1", "P-404")), ["P-1"])
        self.assertIn("Not found or not visible: P-404", self.stderr.getvalue())

    def test_search_pages_until_total(self):
        for n in range(1, 6):
            self.jira.add(f"P-{n}", epic="E-1")
        with mock.patch.object(jf, "PAGE_SIZE", 2):
            self.assertEqual(len(self.fetch(epic="E-1")), 5)
        self.assertEqual(sum('"Epic Link"' in s for s in self.jira.searches), 3)  # one request per page

    def test_keys_are_chunked_per_query(self):
        for n in range(1, 6):
            self.jira.add(f"P-{n}")
        with mock.patch.object(jf, "KEYS_PER_QUERY", 2):
            self.assertEqual(len(self.fetch(*[f"P-{n}" for n in range(1, 6)])), 5)
        self.assertEqual(sum(s.startswith("key in") for s in self.jira.searches), 3)

    def test_rejected_search_exits_with_jira_message(self):
        self.jira.fail = firstmate_http.HttpError(400, "u", "bad JQL")
        with self.assertRaises(SystemExit) as caught:
            self.fetch("P-1")
        self.assertIn("bad JQL", str(caught.exception))

    def test_other_http_errors_propagate(self):
        self.jira.fail = firstmate_http.HttpError(503, "u")
        with self.assertRaises(firstmate_http.HttpError):
            self.fetch("P-1")

    def test_updated_since_rounds_up_and_adds_overlap(self):
        self.assertEqual(jf.updated_since(61), 'updated >= "-7m"')
        self.assertEqual(jf.updated_since(0), 'updated >= "-5m"')


class CacheTest(Base):
    def test_cache_file_per_server_and_cached_makes_no_calls(self):
        self.jira.add("P-1")
        self.fetch("P-1")
        self.assertTrue((self.cache_dir / "jira.test.json").is_file())
        calls = self.jira.calls
        self.assertEqual(self.keys(jf.fetch(["P-1"], cached=True)), ["P-1"])
        self.assertEqual(self.jira.calls, calls)

    def test_cached_miss_is_reported(self):
        self.assertEqual(jf.fetch(["P-1"], cached=True), [])
        self.assertIn("Not in the Jira cache: P-1", self.stderr.getvalue())
        self.assertEqual(jf.fetch(epic="E-1", cached=True), [])
        self.assertIn("E-1 is not in the Jira cache.", self.stderr.getvalue())

    def test_unreadable_or_old_version_cache_starts_over(self):
        self.cache_dir.mkdir()
        path = self.cache_dir / "jira.test.json"
        for text in ["{not json", json.dumps({"version": 0, "issues": {"P-1": {}}})]:
            path.write_text(text)
            self.assertEqual(jf.Cache("https://jira.test").issues, {})

    def test_save_leaves_no_temp_files(self):
        self.jira.add("P-1")
        self.fetch("P-1")
        self.assertEqual([p.name for p in self.cache_dir.iterdir()], ["jira.test.json"])

    def test_raw_description_for_parent_and_subtask_from_cache(self):
        self.jira.add("P-1", description="h3. Goal\nraw *text*").add("P-2", type="Defect", parent="P-1", description="sub")
        self.fetch("P-1")
        self.assertEqual(jf.raw_description("p-1"), "h3. Goal\nraw *text*")
        self.assertEqual(jf.raw_description("P-2"), "sub")
        self.assertIsNone(jf.raw_description("P-3"))


class SyncTest(Base):
    def test_second_key_sync_is_a_delta(self):
        self.jira.add("P-1")
        self.fetch("P-1")
        self.jira.searches.clear()
        self.clock += 600
        self.fetch("P-1")
        self.assertTrue(self.jira.searches)
        self.assertTrue(all('updated >= "-15m"' in s for s in self.jira.searches), self.jira.searches)

    def test_delta_picks_up_changes_and_new_subtasks(self):
        self.jira.add("P-1", summary="old")
        self.fetch("P-1")
        self.jira.add("P-1", summary="new").add("P-2", type="Defect", parent="P-1")
        self.clock += 60
        [record] = self.fetch("P-1")
        self.assertEqual(record["summary"], "new")
        self.assertEqual(self.sub_keys(record, "defects"), ["P-2"])

    def test_subtask_moved_to_another_parent_leaves_the_old_one(self):
        self.jira.add("P-1").add("P-2").add("P-3", type="Defect", parent="P-1")
        self.fetch("P-1", "P-2")
        self.jira.add("P-3", type="Defect", parent="P-2")
        self.clock += 60
        one, two = self.fetch("P-1", "P-2")
        self.assertEqual(self.sub_keys(one, "defects"), [])
        self.assertEqual(self.sub_keys(two, "defects"), ["P-3"])

    def test_refresh_and_age_force_a_full_fetch(self):
        self.jira.add("P-1")
        self.fetch("P-1")
        for advance, refresh in [(60, True), (8 * DAY, False)]:
            self.jira.searches.clear()
            self.clock += advance
            self.fetch("P-1", refresh=refresh)
            self.assertFalse(any("updated" in s for s in self.jira.searches), self.jira.searches)

    def test_full_key_fetch_drops_subtasks_deleted_in_jira(self):
        self.jira.add("P-1").add("P-2", type="Defect", parent="P-1")
        self.fetch("P-1")
        del self.jira.issues["P-2"]
        [record] = self.fetch("P-1", refresh=True)
        self.assertEqual(self.sub_keys(record, "defects"), [])

    def test_full_key_fetch_drops_a_parent_deleted_in_jira(self):
        self.jira.add("P-1")
        self.fetch("P-1")
        del self.jira.issues["P-1"]
        self.assertEqual(self.fetch("P-1", refresh=True), [])

    def test_epic_first_sync_is_full_and_skips_subtasks_as_parents(self):
        self.jira.add("P-1", epic="E-1").add("P-2", epic="E-1").add("P-3", type="Defect", parent="P-1", epic="E-1")
        records = self.fetch(epic="e-1")
        self.assertEqual(self.keys(records), ["P-1", "P-2"])
        self.assertEqual(records[0]["via"], ["E-1"])
        self.assertEqual(self.sub_keys(records[0], "defects"), ["P-3"])

    def test_epic_delta_adds_arrivals_and_drops_issues_moved_out(self):
        self.jira.add("P-1", epic="E-1").add("P-2", epic="E-1")
        self.fetch(epic="E-1")
        self.jira.add("P-2", epic="E-2").add("P-3", epic="E-1")
        self.clock += 60
        self.jira.searches.clear()
        self.assertEqual(self.keys(self.fetch(epic="E-1")), ["P-1", "P-3"])
        self.assertTrue(any(s.startswith('"Epic Link" = E-1 AND updated') for s in self.jira.searches))

    def test_epic_full_fetch_drops_issues_deleted_in_jira(self):
        self.jira.add("P-1", epic="E-1").add("P-2", epic="E-1")
        self.fetch(epic="E-1")
        del self.jira.issues["P-2"]
        self.clock += 8 * DAY
        self.assertEqual(self.keys(self.fetch(epic="E-1")), ["P-1"])
        self.assertIsNone(jf.Cache("https://jira.test").parent_of("P-2"))


class ImportCsvTest(Base):
    CSV = textwrap.dedent("""\
        Issue key,Issue id,Issue Type,Status,Summary,Parent id,Custom field (Epic Link),Original Estimate,Description,Attachment,Attachment
        P-1,101,User Story,Open,Holds,,E-1,7200,"Intro
        h3. Goal
        Show holds",2026-01-01;pat;a.png;https://x/a.png,2026-01-01;pat;b.txt;https://x/b.txt
        P-2,102,Acceptance Criteria,Open,Shows holds,101,,3600,AC text,,
        P-3,103,Bug,Done,Other,,,,,,
        """)

    def setUp(self):
        super().setUp()
        self.csv = pathlib.Path(self.tmp.name) / "export.csv"
        self.csv.write_text("﻿" + self.CSV, encoding="utf-8")

    def test_import_fills_cache_with_parents_subtasks_and_epics(self):
        self.assertEqual(jf.import_csv(self.csv), 2)
        records = jf.fetch(epic="E-1", cached=True)
        self.assertEqual(self.keys(records), ["P-1"])
        p1 = records[0]
        self.assertEqual(p1["estimate_hours"], 2.0)
        self.assertEqual(p1["attachments"], ["a.png", "b.txt"])
        self.assertEqual(p1["sections"], {"_intro": "Intro", "Goal": "Show holds"})
        self.assertEqual(self.sub_keys(p1, "acceptance_criteria"), ["P-2"])
        self.assertEqual(self.keys(jf.fetch(["P-3"], cached=True)), ["P-3"])

    def test_split_export_resolves_parents_across_files(self):
        # Jira caps an export's rows, so a sub-task's parent may sit in an earlier file.
        second = pathlib.Path(self.tmp.name) / "export-2.csv"
        second.write_text("Issue key,Issue id,Issue Type,Status,Summary,Parent id\n"
                          "P-4,104,Technical Task,Open,Endpoint,101\n")
        orphans = []
        self.assertEqual(jf.import_csv([self.csv, second], unresolved=orphans), 2)
        self.assertEqual(orphans, [])
        self.assertEqual(self.sub_keys(jf.fetch(["P-1"], cached=True)[0], "technical_tasks"), ["P-4"])
        self.assertEqual(jf.fetch(["P-4"], cached=True)[0]["key"], "P-1")  # a sub-task, never a parent

    def test_unresolved_parent_is_reported_never_imported_as_a_parent(self):
        second = pathlib.Path(self.tmp.name) / "export-2.csv"
        second.write_text("Issue key,Issue id,Issue Type,Status,Summary,Parent id\n"
                          "P-9,109,Technical Task,Open,Lost,999\n")
        orphans = []
        self.assertEqual(jf.import_csv(second, unresolved=orphans), 0)
        self.assertEqual(orphans, ["P-9"])
        self.assertIsNone(jf.Cache("https://jira.test").parent_of("P-9"))
        self.assertEqual(jf.unresolved_line(orphans), "Not imported, parent not in the export: P-9 "
                                                      "(pass every file of a split export in one call).")

    def test_formula_guard_quote_is_removed(self):
        guarded = pathlib.Path(self.tmp.name) / "guard.csv"
        guarded.write_text("Issue key,Issue Type,Status,Summary,Description\n"
                           "P-5,Story,Open,'=SUM is text,'-1 day\nP-6,Story,Open,'plain,'@x\n")
        jf.import_csv(guarded)
        five, six = jf.fetch(["P-5", "P-6"], cached=True)
        self.assertEqual((five["summary"], jf.raw_description("P-5")), ("=SUM is text", "-1 day"))
        self.assertEqual((six["summary"], jf.raw_description("P-6")), ("'plain", "@x"))  # only before - + = @

    def test_imported_records_are_never_synced_so_next_sync_is_full(self):
        jf.import_csv(self.csv)
        self.jira.add("P-1", epic="E-1")
        self.fetch(epic="E-1")
        self.assertFalse(any("updated" in s for s in self.jira.searches), self.jira.searches)


class CliTest(Base):
    def run_cli(self, *args, env=None):
        full = {k: v for k, v in os.environ.items() if not k.startswith("FIRSTMATE_")}
        full.update({"FIRSTMATE_JIRA_CACHE_DIR": str(self.cache_dir),
                     "FIRSTMATE_JIRA_BASE_URL": "http://127.0.0.1:9"}, **(env or {}))
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                              env=full, timeout=20)

    def test_keys_and_epic_together_or_neither_is_an_error(self):
        for args in [(), ("P-1", "--epic", "E-1")]:
            self.assertEqual(self.run_cli(*args).returncode, 2)

    def test_cached_with_refresh_is_an_error(self):
        result = self.run_cli("P-1", "--cached", "--refresh")
        self.assertEqual(result.returncode, 2)
        self.assertIn("don't mix", result.stderr)

    def test_cached_needs_no_token_and_prints_json(self):
        self.jira.add("P-1")
        jf.fetch(["P-1"], client=self.jira)
        result = self.run_cli("P-1", "--cached", env={"FIRSTMATE_JIRA_BASE_URL": "https://jira.test"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([r["key"] for r in json.loads(result.stdout)], ["P-1"])
        self.assertIn("1 parent issues, 0 sub-tasks; from the cache, no calls.", result.stderr)

    def test_import_csv_takes_every_file_and_reports_orphans(self):
        a = pathlib.Path(self.tmp.name) / "a.csv"
        b = pathlib.Path(self.tmp.name) / "b.csv"
        a.write_text("Issue key,Issue id,Issue Type,Summary,Parent id\nP-1,1,Story,x,\n")
        b.write_text("Issue key,Issue id,Issue Type,Summary,Parent id\nP-2,2,Technical Task,y,1\n"
                     "P-3,3,Technical Task,z,9\n")
        result = self.run_cli("--import-csv", str(a), str(b))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"Imported 1 parent issues from {a}, {b}", result.stderr)
        self.assertIn("Not imported, parent not in the export: P-3", result.stderr)

    def test_import_csv_needs_no_token(self):
        path = pathlib.Path(self.tmp.name) / "e.csv"
        path.write_text("Issue key,Issue Type,Summary\nP-1,Story,x\n")
        result = self.run_cli("--import-csv", str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Imported 1 parent issues", result.stderr)

    def test_sync_without_token_exits_naming_it(self):
        result = self.run_cli("P-1")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("FIRSTMATE_JIRA_TOKEN is not set", result.stderr)


if __name__ == "__main__":
    unittest.main()
