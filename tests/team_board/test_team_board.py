"""team_board: the weekday clock, tests on its own, where each issue lands on
the board, parents out of step, the fetch (lead filter, missing parents,
chunking, exits 3 and 4), the rendered page, and main's outputs. Timestamps
are written in this machine's time zone, so the tests hold in any zone."""

import contextlib
import datetime
import io
import json
import os
import pathlib
import tempfile
import unittest
from unittest import mock

import support
from fakes.jira import FakeJira, unreachable

import firstmate_http

tb = support.load_script("work/team-board/scripts/team_board")

NOW = datetime.datetime(2026, 11, 30, 12, 0)  # a Monday
TYPES = ["Story", "Technical Story", "Improvement", "Bug", "Technical task", "Defect"]
LIMITS = {"In Progress": 24, "In Review": 24, "Ready For Testing": 24, "In Testing": 24}
PARAMS = {"limits": {k: float(v) for k, v in LIMITS.items()}, "extra_jql": "", "worked_types": TYPES}
SOLO = "*Criteria met:*\n* Should list audit entries newest first\n\n*Merge check:* run it"
OLD = "Build the parser."


def at(text):
    """A naive local datetime from 'YYYY-MM-DD HH:MM'."""
    return datetime.datetime.strptime(text, "%Y-%m-%d %H:%M")


def ts(text):
    """The Jira timestamp for a local 'YYYY-MM-DD HH:MM'."""
    return at(text).astimezone().strftime("%Y-%m-%dT%H:%M:%S.000%z")


def moved(when, old, new):
    return (ts(when), old, new)


def issue(status="In Progress", created="2026-11-02 09:00", history=(), type="Technical task",
          description="", parent=None):
    return {"key": "X-1", "fields": {
        "status": {"name": status}, "created": ts(created), "description": description,
        "issuetype": {"name": type, "subtask": parent is not None}, "parent": {"key": parent} if parent else None},
        "changelog": {"histories": [{"created": w, "items": [{"field": "status", "fromString": o, "toString": n}]}
                                    for w, o, n in history]}}


class Clock(unittest.TestCase):
    def test_weekday_day_is_24(self):
        self.assertEqual(tb.working_hours(at("2026-11-23 09:00"), at("2026-11-24 09:00")), 24)

    def test_friday_to_monday_skips_the_weekend(self):
        self.assertEqual(tb.working_hours(at("2026-11-27 15:00"), at("2026-11-30 15:00")), 24)

    def test_weekend_only_is_zero(self):
        self.assertEqual(tb.working_hours(at("2026-11-28 10:00"), at("2026-11-29 20:00")), 0)

    def test_saturday_to_monday_counts_monday_only(self):
        self.assertEqual(tb.working_hours(at("2026-11-28 10:00"), at("2026-11-30 10:00")), 10)

    def test_entered_at_is_the_latest_entry(self):
        i = issue(history=[moved("2026-11-20 09:00", "Ready For Development", "In Progress"),
                           moved("2026-11-23 09:00", "In Progress", "In Review"),
                           moved("2026-11-24 09:00", "In Review", "In Progress")])
        self.assertEqual(tb.entered_at(i, "In Progress"), at("2026-11-24 09:00"))

    def test_entered_at_falls_back_to_created(self):
        self.assertEqual(tb.entered_at(issue(created="2026-11-25 08:30"), "In Progress"), at("2026-11-25 08:30"))


class Durations(unittest.TestCase):
    def test_hours_up_to_24(self):
        self.assertEqual([tb.duration_text(h) for h in (0, 5.5, 23.94, 24)], ["0 h", "5.5 h", "23.9 h", "24 h"])

    def test_days_and_hours_past_24(self):
        self.assertEqual([tb.duration_text(h) for h in (24.4, 29, 47.6, 48, 77.2)],
                         ["1d", "1d 5h", "2d", "2d", "3d 5h"])

    def test_days_over_round_up(self):
        self.assertEqual([tb.days_over(h) for h in (0, 0.01, 24, 24.01, 48, 48.01)], [0, 1, 1, 2, 2, 3])

    def test_amber_up_to_two_days_over_red_after(self):
        got = [tb.clock(24 + over, 24)["severity"] for over in (0, 0.5, 47.9, 48, 48.01, 100)]
        self.assertEqual(got, [None, "late", "late", "late", "over", "over"])

    def test_days_text(self):
        self.assertEqual([tb.days_text(n) for n in (1, 3)], ["+1 day", "+3 days"])

    def test_short_name_drops_trailing_parenthetical(self):
        self.assertEqual(tb.short_name("Boyd, Christopher P (IT Application Development)"), "Boyd, Christopher P")
        self.assertEqual(tb.short_name("Pat (Ops) Lee"), "Pat (Ops) Lee")
        self.assertIsNone(tb.short_name(None))


class TestsOnItsOwn(unittest.TestCase):
    def solo(self, description, type="Technical task"):
        return tb.tests_on_own(issue(description=description, type=type, parent="X-0"))

    def test_names_a_criterion(self):
        self.assertTrue(self.solo(SOLO))

    def test_none_yet(self):
        self.assertFalse(self.solo("*Criteria met:*\n* None yet\n\n*Merge check:* x"))

    def test_inline_none_yet(self):
        self.assertFalse(self.solo("*Criteria met:* none yet"))

    def test_test_criteria_only(self):
        self.assertFalse(self.solo("*Criteria met:*\n* Test: Should reject an empty file\n"))

    def test_test_criterion_beside_an_acceptance_criterion(self):
        self.assertTrue(self.solo("*Criteria met:*\n* Test: Should reject an empty file\n* Should show errors\n"))

    def test_old_format(self):
        self.assertFalse(self.solo(OLD))

    def test_defect(self):
        self.assertTrue(self.solo("", type="Defect"))


def board_jira():
    """The scenario every board test reads; see each test for what it checks."""
    j = FakeJira()
    j.lead("LDB", "me").lead("OTH", "someone-else")
    # A parent in progress: one task over in review, one in progress with an estimate.
    j.add("LDB-1", type="Story", status="In Progress", summary="Saved search filters")
    j.add("LDB-2", type="Technical Task", status="In Review", parent="LDB-1", summary="Save presets",
          assignee="Blake", history=[moved("2026-11-27 09:00", "In Progress", "In Review")])
    j.add("LDB-3", type="Technical Task", status="In Progress", parent="LDB-1", summary="Show presets",
          assignee="Avery", estimate_hours=6, history=[moved("2026-11-30 08:00", "Ready For Development", "In Progress")])
    j.add("LDB-4", type="Acceptance Criteria", status="Documented", parent="LDB-1", summary="Should save")
    # All tasks past review, parent still Ready For Development: lag plus an over handoff clock.
    j.add("LDB-10", type="Story", status="Ready For Development", summary="Audit history", assignee="Casey")
    j.add("LDB-11", type="Technical Task", status="Resolved", parent="LDB-10", description=OLD,
          history=[moved("2026-11-25 12:00", "In Review", "Ready For Testing"),
                   moved("2026-11-25 13:00", "Ready For Testing", "Resolved")])
    j.add("LDB-12", type="Technical Task", status="Ready For Testing", parent="LDB-10", description=OLD,
          summary="Parse rows", history=[moved("2026-11-26 10:00", "In Review", "Ready For Testing")])
    j.add("LDB-13", type="Technical Task", status="Ready For Testing", parent="LDB-10", description=SOLO,
          history=[moved("2026-11-26 12:00", "In Review", "Ready For Testing")])
    # A parent without tasks in testing, and a defect under it over in testing.
    j.add("LDB-20", type="Story", status="Ready For Testing", history=[moved("2026-11-30 06:00", "In Review", "Ready For Testing")])
    j.add("LDB-21", type="Defect", status="In Testing", parent="LDB-20",
          history=[moved("2026-11-27 09:00", "Ready For Testing", "In Testing")])
    # A status off the board.
    j.add("LDB-25", type="Story", status="Deployment ready")
    # A resolved parent with an open task: missing parent fetched, tasks added after it started.
    j.add("LDB-30", type="Story", status="Resolved", summary="Nightly extract")
    j.add("LDB-31", type="Technical Task", status="In Progress", parent="LDB-30", created=ts("2026-11-30 11:00"))
    # A started parent with a task still in planning: added, not lag.
    j.add("LDB-40", type="Story", status="In Progress")
    j.add("LDB-41", type="Technical Task", status="Resolved", parent="LDB-40")
    j.add("LDB-42", type="Technical Task", status="In Planning", parent="LDB-40")
    # A parent behind its only task, which is in progress.
    j.add("LDB-50", type="Improvement", status="Ready For Development")
    j.add("LDB-51", type="Technical Task", status="In Progress", parent="LDB-50", created=ts("2026-11-30 10:00"))
    # Never shown: another lead's project, and a type that isn't worked.
    j.add("OTH-1", type="Story", status="In Progress")
    j.add("LDB-80", type="Administration", status="In Progress")
    return j


def keys(items):
    return [e["key"] for e in items]


class Board(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.jira = board_jira()
        cls.board = tb.build(PARAMS, now=NOW, client=cls.jira)

    def test_needs_attention_most_over_first(self):
        got = [(e["key"], e["over_by"]) for e in self.board["attention"]]
        self.assertEqual(got, [("LDB-10", 24), ("LDB-13", 24), ("LDB-2", 3), ("LDB-21", 3)])

    def test_over_days(self):
        got = {e["key"]: e["over_days"] for e in self.board["attention"]}
        self.assertEqual(got, {"LDB-10": 1, "LDB-13": 1, "LDB-2": 1, "LDB-21": 1})

    def test_next_move(self):
        nxt = {e["key"]: e["next"] for e in self.board["attention"]}
        self.assertEqual(nxt["LDB-2"], "Reviewer finishes review")
        self.assertEqual(nxt["LDB-10"], "Developer moves the parent to Ready For Testing")
        self.assertEqual(nxt["LDB-21"], "Tester resolves or files a defect")

    def test_lanes(self):
        lanes = {s: keys(v) for s, v in self.board["lanes"].items()}
        self.assertEqual(lanes, {"In Progress": ["LDB-3", "LDB-51", "LDB-31"], "In Review": ["LDB-2"],
                                 "Ready For Testing": ["LDB-13", "LDB-20"], "In Testing": ["LDB-21"]})

    def test_hours_and_estimate(self):
        card = self.board["lanes"]["In Progress"][0]
        self.assertEqual((card["hours"], card["estimate_hours"], card["assignee"]), (4, 6, "Avery"))
        self.assertEqual(card["parent"], {"key": "LDB-1", "title": "Saved search filters"})

    def test_kinds(self):
        kinds = {e["key"]: e["kind"] for lane in self.board["lanes"].values() for e in lane}
        self.assertEqual(kinds["LDB-13"], "solo")
        self.assertEqual(kinds["LDB-21"], "solo")
        self.assertEqual(kinds["LDB-20"], "single")
        self.assertEqual(kinds["LDB-3"], "task")

    def test_waiting_other_and_counts(self):
        self.assertEqual(keys(self.board["waiting"]), ["LDB-12"])
        self.assertEqual(keys(self.board["other"]), ["LDB-25"])
        self.assertEqual(self.board["counts"], {"attention": 4, "out_of_step": 4, "in_flight": 7,
                                                "solo": 2, "reviewed": 3})

    def test_out_of_step(self):
        lag, added = self.board["out_of_step"]["lag"], self.board["out_of_step"]["added"]
        self.assertEqual([(r["key"], r["expected"]) for r in lag],
                         [("LDB-10", "Ready For Testing"), ("LDB-50", "In Progress")])
        self.assertEqual(lag[0]["hours"], 48)
        self.assertEqual([(r["key"], r["fix"]) for r in added],
                         [("LDB-30", "New issue for LDB-31"), ("LDB-40", "New issue for LDB-42")])

    def test_never_shown(self):
        b = self.board
        shown = set(keys(b["attention"] + b["other"] + b["waiting"]
                         + [e for lane in b["lanes"].values() for e in lane]))
        self.assertFalse(shown & {"OTH-1", "LDB-80", "LDB-4", "LDB-11", "LDB-41"}, shown)
        self.assertNotIn("OTH-1", json.dumps(b))

    def test_lead_filter_in_the_search(self):
        self.assertIn('(project in ("LDB")) AND issuetype in', self.jira.searches[0])

    def test_changelog_only_for_clocks(self):
        changelog_keys = set()
        for jql in self.jira.searches[2:]:
            changelog_keys.update(jql.split("(")[1].split(")")[0].split(","))
        self.assertEqual(changelog_keys, {"LDB-2", "LDB-3", "LDB-11", "LDB-12", "LDB-13", "LDB-20",
                                          "LDB-21", "LDB-31", "LDB-51"})

    def test_missing_parent_fetched(self):
        self.assertEqual(self.jira.searches[1], "key in (LDB-30) ORDER BY key")


class OnHold(unittest.TestCase):
    def test_hidden_like_in_planning(self):
        j = FakeJira().lead("LDB", "me")
        j.add("LDB-1", type="Story", status="On Hold")
        j.add("LDB-2", type="Story", status="In Progress")
        j.add("LDB-3", type="Technical Task", status="On Hold", parent="LDB-2")
        board = tb.build(PARAMS, now=NOW, client=j)
        shown = keys(board["attention"] + board["other"] + board["waiting"]
                     + [e for lane in board["lanes"].values() for e in lane])
        self.assertEqual([k for k in shown if k != "LDB-2"], [])
        self.assertNotIn("Other status ·", tb.render(board))

    def test_on_hold_task_is_not_added_after_start(self):
        j = FakeJira().lead("LDB", "me")
        j.add("LDB-1", type="Story", status="In Progress")
        j.add("LDB-2", type="Technical Task", status="In Progress", parent="LDB-1")
        j.add("LDB-3", type="Technical Task", status="On Hold", parent="LDB-1")
        step = tb.build(PARAMS, now=NOW, client=j)["out_of_step"]
        self.assertEqual((step["added"], step["lag"]), ([], []))

    def test_on_hold_task_ignored_for_the_parent_rule(self):
        j = FakeJira().lead("LDB", "me")
        j.add("LDB-1", type="Story", status="In Progress")
        j.add("LDB-2", type="Technical Task", status="In Review", parent="LDB-1")
        j.add("LDB-3", type="Technical Task", status="On Hold", parent="LDB-1")
        lag = tb.build(PARAMS, now=NOW, client=j)["out_of_step"]["lag"]
        self.assertEqual([(r["expected"], r["why"]) for r in lag], [("In Review", "every task is in review or later")])


class ParentInReview(unittest.TestCase):
    def lag(self, parent_status, *task_statuses):
        j = FakeJira().lead("LDB", "me")
        j.add("LDB-1", type="Story", status=parent_status)
        for n, status in enumerate(task_statuses, start=2):
            j.add(f"LDB-{n}", type="Technical Task", status=status, parent="LDB-1")
        return [(r["expected"], r["why"]) for r in tb.build(PARAMS, now=NOW, client=j)["out_of_step"]["lag"]]

    def test_last_task_in_review_expects_parent_in_review(self):
        self.assertEqual(self.lag("In Progress", "In Review", "Ready For Testing"),
                         [("In Review", "every task is in review or later")])

    def test_parent_in_review_is_in_step(self):
        self.assertEqual(self.lag("In Review", "In Review", "In Review"), [])

    def test_one_task_still_in_progress_expects_in_progress(self):
        self.assertEqual(self.lag("In Progress", "In Progress", "In Review"), [])

    def test_every_task_past_review_still_expects_ready_for_testing(self):
        self.assertEqual(self.lag("In Review", "Ready For Testing", "Resolved")[0][0], "Ready For Testing")


class Handoff(unittest.TestCase):
    def test_under_the_limit_is_not_attention(self):
        j = FakeJira().lead("LDB", "me")
        j.add("LDB-1", type="Story", status="In Review")
        j.add("LDB-2", type="Technical Task", status="Resolved", parent="LDB-1",
              history=[moved("2026-11-30 09:00", "In Review", "Resolved")])
        board = tb.build(PARAMS, now=NOW, client=j)
        self.assertEqual(board["attention"], [])
        self.assertEqual([(r["key"], r["hours"], r["over"]) for r in board["out_of_step"]["lag"]],
                         [("LDB-1", 3, False)])


class Fetch(unittest.TestCase):
    def test_no_led_project_exits_3(self):
        j = FakeJira().lead("LDB", "someone-else")
        with self.assertRaises(tb.Stop) as caught:
            tb.build(PARAMS, now=NOW, client=j)
        self.assertEqual(caught.exception.code, 3)
        self.assertIn("me leads no Jira project", str(caught.exception))

    def test_jira_unreachable_exits_4(self):
        j = FakeJira()
        j.fail = unreachable()
        with self.assertRaises(tb.Stop) as caught:
            tb.build(PARAMS, now=NOW, client=j)
        self.assertEqual(caught.exception.code, 4)

    def test_jira_error_message_is_shown(self):
        j = FakeJira().lead("LDB", "me")
        j.fail = firstmate_http.HttpError(400, "https://jira.test/rest/api/2/search",
                                          '{"errorMessages":["Error in JQL Query: bad"],"errors":{}}')
        with self.assertRaises(tb.Stop) as caught:
            tb.build(PARAMS, now=NOW, client=j)
        self.assertIn("Error in JQL Query: bad", str(caught.exception))

    def test_reserved_word_project_key_is_quoted(self):
        jql = tb.open_work_jql(["CF", "LDB"], PARAMS)
        self.assertTrue(jql.startswith('(project in ("CF", "LDB")) AND'), jql)

    def test_key_searches_are_chunked(self):
        j = board_jira()
        with mock.patch.object(tb, "KEYS_PER_QUERY", 2):
            board = tb.build(PARAMS, now=NOW, client=j)
        changelog_searches = [s for s in j.searches[2:]]
        self.assertEqual(len(changelog_searches), 5)  # nine keys, two per query
        self.assertEqual(board["counts"]["attention"], 4)

    def test_extra_clause(self):
        j = board_jira().lead("OTH", "me")
        tb.build({**PARAMS, "extra_jql": "AND project != OTH"}, now=NOW, client=j)
        self.assertTrue(j.searches[0].startswith('(project in ("LDB", "OTH") AND project != OTH) AND'))


class Parameters(unittest.TestCase):
    def write(self, text):
        folder = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(lambda: [p.unlink() for p in folder.iterdir()] and folder.rmdir())
        path = folder / "PARAMETERS.md"
        path.write_text(text)
        return path

    def test_reads_the_json_block(self):
        body = json.dumps({"limits": LIMITS, "extra_jql": "", "worked_types": TYPES})
        got = tb.read_parameters(self.write(f"# Parameters\n\n```json\n{body}\n```\n"))
        self.assertEqual(got, PARAMS)

    def test_missing_limit_exits_2(self):
        body = json.dumps({"limits": {"In Progress": 24}, "worked_types": TYPES})
        with self.assertRaises(tb.Stop) as caught:
            tb.read_parameters(self.write(f"```json\n{body}\n```\n"))
        self.assertEqual(caught.exception.code, 2)

    def test_missing_file_exits_2(self):
        with self.assertRaises(tb.Stop) as caught:
            tb.read_parameters("/nonexistent/PARAMETERS.md")
        self.assertEqual(caught.exception.code, 2)


class Render(unittest.TestCase):
    def page(self, jira):
        return tb.render(tb.build(PARAMS, now=NOW, client=jira))

    def test_keys_link_to_jira(self):
        page = self.page(board_jira())
        self.assertIn('<a class="key" href="https://jira.test/browse/LDB-2"', page)

    def test_titles_escaped_and_no_script(self):
        j = FakeJira().lead("LDB", "me")
        j.add("LDB-1", type="Story", status="In Review", summary='<script>alert("x")</script>')
        page = self.page(j)
        self.assertIn("&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;", page)
        self.assertNotIn("<script", page)

    def test_empty_lanes_and_no_other_lane(self):
        j = FakeJira().lead("LDB", "me")
        j.add("LDB-1", type="Story", status="In Review")
        page = self.page(j)
        self.assertIn("Nothing in in progress", page)
        self.assertNotIn("Other status ·", page)
        self.assertIn('<div class="board">', page)

    def test_other_lane_when_used(self):
        page = self.page(board_jira())
        self.assertIn("Other status · 1", page)
        self.assertIn('class="board with-other"', page)

    def test_header(self):
        page = self.page(board_jira())
        self.assertIn("As of Mon, Nov 30, 12:00 PM", page)
        self.assertIn("each status gets 24 h to move on", page)
        self.assertIn("Projects: LDB", page)
        self.assertIn("2/3</b><span>reviewed tasks test on their own", page)

    def test_overage_shown_in_days(self):
        page = self.page(board_jira())
        self.assertIn('<div class="over-by">+1 day<small>2d in status</small></div>', page)
        self.assertNotIn(" h<small>", page)

    def test_amber_rows_and_cards(self):
        page = self.page(board_jira())
        self.assertIn('<li class="late">', page)
        self.assertNotIn('<li class="over">', page)
        self.assertIn('class="card is-over late"', page)
        self.assertIn("Amber: up to 2 days over. Red: more than 2.", page)

    def test_red_past_two_days(self):
        j = FakeJira().lead("LDB", "me")
        j.add("LDB-1", type="Story", status="In Review", history=[moved("2026-11-02 09:00", "In Progress", "In Review")])
        page = self.page(j)
        self.assertIn('<li class="over">', page)
        self.assertIn('class="card is-over over"', page)

    def test_labels_explained(self):
        page = self.page(board_jira())
        self.assertIn("<summary>What the labels mean</summary>", page)
        for term in ("Tests on its own", "Waiting on parent", "Parents out of step", "Other status", "no estimate"):
            self.assertIn(f"<dt>{term}</dt>", page)
        self.assertIn('<span class="chip solo" title="', page)

    def test_names_shortened(self):
        j = FakeJira().lead("LDB", "me")
        j.add("LDB-1", type="Story", status="In Review", assignee="Boyd, Chris (IT Application Development)")
        page = self.page(j)
        self.assertIn(">Boyd, Chris</span>", page)
        self.assertNotIn("IT Application Development", page)

    def test_long_names_wrap(self):
        css = (pathlib.Path(tb.HERE) / "board.css").read_text()
        who = css[css.index(".who {"):]
        self.assertNotIn("nowrap", who[:who.index("}")])
        self.assertIn("minmax(0, 1fr)", css)

    def test_mixed_limits_listed(self):
        board = tb.build({**PARAMS, "limits": {**PARAMS["limits"], "In Review": 8.0}}, now=NOW, client=board_jira())
        self.assertIn("limits: In Progress 24 h, In Review 8 h", tb.render(board))


class Main(unittest.TestCase):
    def setUp(self):
        self.home = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, self.home, ignore_errors=True)
        params = self.home / "PARAMETERS.md"
        params.write_text("```json\n" + json.dumps({"limits": LIMITS, "extra_jql": "", "worked_types": TYPES}) + "\n```\n")
        self.params = str(params)
        env = {k: v for k, v in os.environ.items() if not k.startswith("FIRSTMATE_")}
        env |= {"FIRSTMATE_HOME": str(self.home), "FIRSTMATE_JIRA_TOKEN": "t",
                "FIRSTMATE_JIRA_BASE_URL": "https://jira.test"}
        self.jira = board_jira()
        for p in (mock.patch.dict(os.environ, env, clear=True),
                  mock.patch.object(firstmate_http, "jira", lambda base_url=None: self.jira)):
            p.start()
            self.addCleanup(p.stop)

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = tb.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_writes_the_page(self):
        code, out, _ = self.run_main("--parameters", self.params)
        page = self.home / "team-board" / "index.html"
        self.assertEqual(code, 0)
        self.assertTrue(page.is_file())
        self.assertIn(str(page), out)
        self.assertIn("parents out of step", out)

    def test_prints_the_top_five_attention_rows(self):
        for n, day in enumerate(("01", "02", "03", "04", "05", "06")):
            self.jira.add(f"LDB-9{n}", type="Technical Task", status="In Review", parent="LDB-1",
                          summary=f"Over {n}", history=[moved(f"2026-10-{day} 09:00", "In Progress", "In Review")])
        code, out, _ = self.run_main("--parameters", self.params)
        rows = [line.strip() for line in out.splitlines() if line.startswith("  ")]
        self.assertEqual(code, 0)
        self.assertEqual([r.split(" · ")[0] for r in rows], ["LDB-90", "LDB-91", "LDB-92", "LDB-93", "LDB-94"])
        self.assertRegex(rows[0], r"^LDB-90 · In Review · \d+d( \d+h)? of 24 h · \+\d+ days · Reviewer finishes review · Over 0$")

    def test_json_writes_nothing(self):
        code, out, _ = self.run_main("--json", "--parameters", self.params)
        self.assertEqual(code, 0)
        self.assertIn("attention", json.loads(out))
        self.assertFalse((self.home / "team-board").exists())

    def test_jira_down_writes_nothing(self):
        self.jira.fail = unreachable()
        code, _, err = self.run_main("--parameters", self.params)
        self.assertEqual(code, 4)
        self.assertIn("Nothing was written", err)
        self.assertFalse((self.home / "team-board").exists())

    def test_unknown_argument(self):
        self.assertEqual(self.run_main("--bogus")[0], 2)


if __name__ == "__main__":
    unittest.main()
