"""pickup-jira-issue end to end on pickup-loop's scripts: intake, the gate
with base verify, pickup_check, review rounds, routing, waiting and resume,
claimed-done, feedback, sign-off, and the findings report, against a fake
Jira and real temp git repos. Moved from tests/pickup_issue (D16.2): the
expectations are kept except the intended changes (D4 stages, D10 base
verify, the extra round replaced by feedback)."""

import contextlib
import io
import json
import os
import pathlib
import subprocess
import sys
import unittest
from unittest import mock

import support
from fakes.jira import FakeJira, unreachable

import firstmate_http

LOOP = "shared/pickup-loop/scripts/"
NAMES = ["pickup_worktree", "pickup_approve", "pickup_check", "pickup_round", "pickup_status",
         "pickup_findings_report"]
# pickup-issue's frozen scripts import a module of the same name; load pickup-loop's own.
for _name in ("pickup_lib", "pickup_connector"):
    sys.modules.pop(_name, None)
MOD = {n: support.load_script(LOOP + n) for n in NAMES}
MOD["jira_pickup_start"] = support.load_script("work/pickup-jira-issue/scripts/jira_pickup_start")
pl = MOD["pickup_status"].pl
for _name in ("pickup_lib", "pickup_connector"):
    sys.modules.pop(_name, None)

PARENT_DESCRIPTION = """Staff need to hold a room while they confirm a booking.

h3. Blocked by
FAC-400: the rooms table

h3. Required behavior
* Staff can place a hold

h3. Technical requirements
* POST /holds returns 201 with the hold id; the hold detail page consumes this shape

h3. Implementation guide
*Read these first:* src/main/java/edu/fac/hold/HoldController.java

h3. Test criteria
* Should expire a hold after 15 minutes"""

TASK_1 = """*Criteria met:*
* Should show "Hold placed." after Save
* Test: Should expire a hold after 15 minutes

*Merge check:* POST /holds with curl returns 201."""

TASK_2 = """*Blocked by:* 1

*Criteria met:*
* Should list the hold on My holds

*Merge check:* the page shows a seeded hold."""


def fake_jira():
    j = FakeJira()
    j.add("FAC-400", status="Resolved", summary="Rooms table")
    j.add("FAC-412", summary="Staff can place a hold on a room", description=PARENT_DESCRIPTION, status="In Progress")
    j.add("FAC-413", type="Technical Task", parent="FAC-412", summary="Hold endpoint (back end)", description=TASK_1)
    j.add("FAC-414", type="Technical Task", parent="FAC-412", summary="My holds page (front end)", description=TASK_2)
    j.add("FAC-420", type="Acceptance Criteria", parent="FAC-412", summary='Should show "Hold placed." after Save')
    j.add("FAC-421", type="Acceptance Criteria", parent="FAC-412", summary="Should list the hold on My holds")
    j.add("FAC-422", type="Acceptance Criteria", parent="FAC-412", summary="Should still list bookings on My bookings")
    j.add("FAC-500", type="Technical Story", summary="Find out which queue library to use",
          description="h3. Required behavior\n* Compare the two")
    j.add("FAC-501", type="Acceptance Criteria", parent="FAC-500",
          summary="Should have the answer written on this issue, with the evidence")
    j.add("FAC-600", type="Bug", summary="Holds vanish", description="h3. Current behavior\n1. Place a hold\n2. It vanishes")
    j.add("FAC-601", type="Bug", summary="Fix vanishing holds",
          description="h3. Current behavior\n# Place a hold\n# It vanishes\n"
                      "*Root cause:* HoldService.java:42 deletes on refresh; the reproduction test fails there.")
    return j


class PickupBase(support.GitRepoMixin, unittest.TestCase):
    def setUp(self):
        self.setup_tmp()
        env = {k: v for k, v in os.environ.items() if not k.startswith("FIRSTMATE_")}
        env |= {"FIRSTMATE_HOME": str(self.tmp / "fm"),
                "FIRSTMATE_JIRA_CACHE_DIR": str(self.tmp / "cache"), "FIRSTMATE_JIRA_TOKEN": "t",
                "FIRSTMATE_JIRA_BASE_URL": "https://jira.test"}
        for p in (mock.patch.dict(os.environ, env, clear=True), mock.patch.object(firstmate_http, "jira", lambda base_url=None: self.jira)):
            p.start()
            self.addCleanup(p.stop)
        self.jira = fake_jira()
        origin = self.repo(self.tmp / "origin-src")
        self.commit(origin, "src/main/java/edu/fac/hold/HoldController.java", "class HoldController {\n}\n")
        self.commit(origin, ".gitignore", "target/\n")
        self.git(self.tmp, "clone", "-q", "--bare", str(origin), str(self.tmp / "facility-api.git"))
        self.git(self.tmp, "clone", "-q", str(self.tmp / "facility-api.git"), str(self.tmp / "facility-api"))
        self.app = self.tmp / "facility-api"
        old = os.getcwd()
        os.chdir(self.app)
        self.addCleanup(os.chdir, old)
        self.rec = self.tmp / "fm" / "pickups" / "facility-api-FAC-413"
        self.wt = self.tmp / "facility-api-worktrees" / "FAC-413"

    def call(self, name, *args):
        """(exit code, stdout, stderr) from one script, in-process."""
        out, err = io.StringIO(), io.StringIO()
        code = 0
        with mock.patch("sys.argv", [name, *args]), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                pl.run_main(MOD[name].main)
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
                if isinstance(e.code, str):
                    err.write(e.code)
        return code, out.getvalue(), err.getvalue()

    def state(self):
        return json.loads((self.rec / "state.json").read_text())

    def write(self, name, data):
        path = self.rec / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))

    def approach(self, **kw):
        a = {"key": "FAC-413", "summary": ["Adds POST /holds"], "paths": ["src/"], "layers": ["spring-boot", "testing"],
             "test_seams": [{"seam": "POST /holds", "catches": "status and body", "misses": "the UI"}],
             "no_tdd": [{"criteria": ["TC-2"], "reason": "manual merge check", "check": "curl"}],
             "verify": [{"name": "tests", "cmd": "test -d src"}],
             "criteria_scope": {"SS-1": {"scope": "na", "reason": "bookings code untouched"}}}
        a.update(kw)
        self.write("approach.json", a)

    def start_and_approve(self):
        self.assertEqual(self.call("jira_pickup_start", "FAC-413")[0], 0)
        self.approach()
        code, out, err = self.call("pickup_approve", "FAC-413")
        self.assertEqual(code, 0, err)

    def implement(self):
        (self.wt / "src/Hold.java").write_text("class Hold {\n  int id;\n}\n")
        (self.wt / "src/HoldTest.java").write_text("class HoldTest {\n  void expires() {}\n  void saves() {}\n}\n")
        loc = lambda f, l: [{"file": f, "line": l}]
        self.write("trace.json", {
            "files": {"src/Hold.java": {"serves": ["AC-1", "TR-1"], "kind": "prod"},
                      "src/HoldTest.java": {"serves": ["TC-1", "AC-1"], "kind": "test"}},
            "criteria": {"TR-1": {"code": loc("src/Hold.java", 2), "tests": loc("src/HoldTest.java", 3)},
                         "TC-1": {"code": loc("src/Hold.java", 1), "tests": loc("src/HoldTest.java", 2)},
                         "AC-1": {"code": loc("src/Hold.java", 1), "tests": loc("src/HoldTest.java", 3)},
                         "TC-2": "no-tdd"},
            "choices": [{"choice": "int ids", "alternative": "UUID", "reason": "matches rooms", "cite": "src/Hold.java:2",
                         "adr_candidate": True}]})

    def answer(self, *answers):
        """Write answers into waiting.json in order: each a dict of answer fields."""
        body = json.loads((self.rec / "waiting.json").read_text())
        for q, a in zip(body["questions"], answers):
            q.update(a)
        self.write("waiting.json", body)

    def findings(self, n, items, **kw):
        crit = json.loads((self.rec / "criteria.json").read_text())
        statuses = {r["id"]: {"status": "met" if r["scope"] == "in" else r["scope"]} for r in crit["rows"]}
        f = {"round": n, "mode": "full" if n == 1 else "rereview", "tree": self.state()["snapshots"][str(n)],
             "criteria": statuses, "findings": items, "candidates": []}
        if n == 1:
            f["issue_checks"] = {"what": {"pass": True, "quote": "Staff can place a hold on a room", "source": "FAC-412 · Summary"},
                                 "why": {"pass": False, "gap": "the issue doesn't say why holds expire at 15 minutes"},
                                 "criteria": {"pass": True, "quote": "Should expire a hold after 15 minutes", "source": "FAC-412"}}
        f.update(kw)
        self.write(f"round-{n}/findings.json", f)


def finding(fid, sev="block", status="open", ref="AC-1", **kw):
    return {"id": fid, "severity": sev, "status": status, "title": f"{fid} title", "triggers": [{"ref": ref}],
            "locations": [{"file": "src/Hold.java", "line": 1}], "body": "b", **kw}


class IntakeTest(PickupBase):
    def test_task_intake_builds_the_record(self):
        code, out, err = self.call("jira_pickup_start", "FAC-413")
        self.assertEqual(code, 0, err)
        self.assertIn(f"record: {self.rec}", out)
        self.assertIn("FAC-413 · task FAC-413 of FAC-412 · Hold endpoint (back end)", out)
        self.assertIn("criteria: 6 rows, 5 in scope · layers from the guide: spring-boot", out)
        self.assertIn("blockers: FAC-400 Resolved", out)
        self.assertIn(f"worktree: {self.wt} · branch FAC-413 · base origin/main", out)
        self.assertIn("(dry run)", out)
        self.assertFalse(self.wt.exists())
        state = self.state()
        self.assertEqual((state["stage"], state["kind"], state["base"]["ref"]), ("approach", "task", "origin/main"))
        self.assertEqual(state["connector"], "pickup-jira-issue")
        for name in ("issue.json", "criteria.json", "pre-brief.md", "PICKUP.md"):
            self.assertTrue((self.rec / name).exists(), name)
        md = (self.rec / "PICKUP.md").read_text()
        self.assertIn("- **Scope:** task FAC-413 of FAC-412 · 6 criteria rows, 5 in scope", md)
        self.assertIn("## Orientation", md)
        code, _, err = self.call("jira_pickup_start", "FAC-413")
        self.assertEqual(code, 2)
        self.assertIn("already exists", err)

    def test_task_blocked_by_an_earlier_task_that_isnt_resolved(self):
        code, out, _ = self.call("jira_pickup_start", "FAC-414")
        self.assertEqual(code, 0)
        self.assertIn("NOT RESOLVED: FAC-413 (Ready For Development)", out)
        self.assertIn("ask whether to go on", out)
        rec = self.tmp / "fm" / "pickups" / "facility-api-FAC-414"
        state = json.loads((rec / "state.json").read_text())
        self.assertEqual((state["stage"], state["waiting"]["reason"], state["waiting"]["resume_to"]),
                         ("waiting", "blockers", "approach"))
        body = json.loads((rec / "waiting.json").read_text())
        self.assertIn("FAC-413 blocks FAC-414 and is Ready For Development", body["questions"][0]["text"])

    def test_parent_with_tasks_asks_which_task(self):
        code, out, _ = self.call("jira_pickup_start", "FAC-412")
        self.assertEqual(code, 0)
        self.assertIn("ask which task", out)
        self.assertIn("FAC-414 (Ready For Development): My holds page (front end)", out)
        self.assertFalse((self.tmp / "fm" / "pickups" / "facility-api-FAC-412").exists())

    def test_investigation_and_sub_tasks_are_refused(self):
        code, _, err = self.call("jira_pickup_start", "FAC-500")
        self.assertEqual(code, 2)
        self.assertIn("Investigation", err)
        code, _, err = self.call("jira_pickup_start", "FAC-420")
        self.assertEqual(code, 2)
        self.assertIn("Acceptance Criteria sub-task", err)

    def test_bug_without_a_root_cause_part_is_refused(self):
        code, _, err = self.call("jira_pickup_start", "FAC-600")
        self.assertEqual(code, 2)
        self.assertIn("diagnose first: FAC-600 is a Bug whose Current behavior has no Root cause part", err)
        self.assertIn("run /debug-jira-issue FAC-600", err)
        self.assertFalse((self.tmp / "fm" / "pickups" / "facility-api-FAC-600").exists())

    def test_bug_with_a_root_cause_part_goes_on_and_can_still_be_refused(self):
        code, out, _ = self.call("jira_pickup_start", "FAC-601")
        self.assertEqual(code, 0)
        self.assertIn("Bug: the Root cause part is there", out)
        self.assertIn("criteria: none (no planned criteria section)", out)
        code, out, _ = self.call("jira_pickup_start", "FAC-601", "--refuse", "diagnose first: only a guess")
        self.assertEqual(code, 0)
        rec = self.tmp / "fm" / "pickups" / "facility-api-FAC-601"
        state = json.loads((rec / "state.json").read_text())
        self.assertEqual((state["stage"], state["abandoned"]["cause"]), ("abandoned", "issue-gap"))
        self.assertIn("- Intake: diagnose first: only a guess (issue-gap)", (rec / "PICKUP.md").read_text())

    def test_jira_unreachable_exits_3_and_csv_import_works(self):
        self.jira.fail = unreachable()
        code, _, err = self.call("jira_pickup_start", "FAC-413")
        self.assertEqual(code, 3)
        self.assertIn("--csv PATH", err)
        csv_path = self.tmp / "export.csv"
        csv_path.write_text('Issue key,Issue id,Parent id,Issue Type,Status,Summary,Description\n'
                            'FAC-700,7,,User Story,Ready For Development,Holds report,"h3. Technical requirements\n* Uses the holds view"\n')
        code, out, err = self.call("jira_pickup_start", "FAC-700", "--csv", str(csv_path))
        self.assertEqual(code, 0, err)
        self.assertIn("criteria: 1 row, 1 in scope", out)

    def test_status_without_a_record(self):
        code, out, _ = self.call("pickup_status", "FAC-413")
        self.assertIn("stage: none", out)


class GateTest(PickupBase):
    def test_bad_approach_changes_nothing(self):
        self.call("jira_pickup_start", "FAC-413")
        self.approach(layers=["cobol"], test_seams=[{"seam": "x"}], verify=[], oc_rows=[{"quote": "q", "source": "s"}],
                      criteria_scope={"XX-1": {"scope": "na"}})
        code, _, err = self.call("pickup_approve", "FAC-413")
        self.assertEqual(code, 2)
        for msg in ("layers: 'cobol' is not a layer in shared-ruleset, team-ruleset", "test_seams[0].catches: missing",
                    "verify: at least one command", "oc_rows: only for an issue with no planned criteria",
                    "criteria_scope['XX-1']: not a criteria row"):
            self.assertIn(msg, err)
        self.assertEqual(self.state()["stage"], "approach")
        self.assertFalse(self.wt.exists())

    def test_go_creates_the_worktree_and_applies_scope(self):
        self.start_and_approve()
        state = self.state()
        self.assertEqual(state["stage"], "implementing")
        self.assertTrue((self.wt / "src/main/java/edu/fac/hold/HoldController.java").exists())
        self.assertEqual(self.git(self.wt, "branch", "--show-current"), "FAC-413")
        self.assertEqual(state["base"]["commit"], self.git(self.app, "rev-parse", "origin/main"))
        rows = {r["id"]: r for r in json.loads((self.rec / "criteria.json").read_text())["rows"]}
        self.assertEqual((rows["SS-1"]["scope"], rows["SS-1"]["reason"]), ("na", "bookings code untouched"))
        self.assertIn("### File: shared-ruleset/testing.md", (self.rec / "pre-brief.md").read_text())
        self.assertIn("- **Test seams:**\n  - POST /holds: catches status and body; misses the UI", (self.rec / "PICKUP.md").read_text())
        self.assertEqual(self.call("pickup_approve", "FAC-413")[0], 1)
        self.assertIn("base-1.log", str(list((self.rec / "checks").iterdir())))

    def test_red_base_waits_then_goes_on_by_choice(self):
        self.assertEqual(self.call("jira_pickup_start", "FAC-413")[0], 0)
        self.approach(verify=[{"name": "tests", "cmd": "test -f src/Hold.java"}])
        code, out, err = self.call("pickup_approve", "FAC-413")
        self.assertEqual(code, 0, err)
        self.assertIn("base red: tests: exit 1 · stage waiting", out)
        state = self.state()
        self.assertEqual((state["stage"], state["waiting"]["reason"]), ("waiting", "base-red"))
        self.assertTrue(self.wt.exists())
        self.assertIn("$ test -f src/Hold.java", (self.rec / "checks" / "base-1.log").read_text())
        code, _, err = self.call("pickup_status", "FAC-413", "--resume")
        self.assertEqual(code, 2)
        self.assertIn("Not answered yet: W1", err)
        self.answer({"answer": "Go on: the test file is what this change adds", "kind": "choice"})
        code, out, err = self.call("pickup_status", "FAC-413", "--resume")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.state()["stage"], "approach")
        code, out, err = self.call("pickup_approve", "FAC-413")
        self.assertEqual(code, 0, err)
        self.assertNotIn("base", out.split("\n")[-2])
        self.assertEqual(self.state()["stage"], "implementing")
        self.assertIn("Resumed to approach after: base-red.", (self.rec / "PICKUP.md").read_text())

    def test_worktree_dry_run_and_base(self):
        code, out, _ = self.call("pickup_worktree", "FAC-413", "--base", "main", "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn(f"{self.wt} · branch FAC-413 · base main", out)


class CheckTest(PickupBase):
    def test_failures_are_listed_and_counted_then_a_pass_builds_round_one(self):
        self.start_and_approve()
        code, _, err = self.call("pickup_check", "FAC-413")
        self.assertEqual(code, 1)
        self.assertIn("trace.json: missing", err)
        self.implement()
        (self.wt / "README.md").write_text("x")
        (self.wt / "target").mkdir()
        (self.wt / "target/x.class").write_text("bin")
        code, _, err = self.call("pickup_check", "FAC-413")
        self.assertEqual(code, 1)
        self.assertIn("trace.json files: README.md changed but isn't listed", err)
        self.assertIn("scope: README.md is outside the APPROACH's paths", err)
        self.assertNotIn("target/x.class", err)
        self.assertIn("verify commands not run", err)
        (self.wt / "README.md").unlink()
        self.assertEqual(self.state()["check_failures"], 2)
        code, out, err = self.call("pickup_check", "FAC-413")
        self.assertEqual(code, 0, err)
        self.assertIn("round 1 brief:", out)
        state = self.state()
        self.assertEqual((state["stage"], state["round"]), ("round-1", 1))
        self.assertEqual(self.git(self.wt, "status", "--porcelain"), "?? src/Hold.java\n?? src/HoldTest.java")
        brief = (self.rec / "round-1/brief.md").read_text()
        self.assertIn("### src/Hold.java (ADD)", brief)
        self.assertIn("int ids · instead of: UUID", brief)
        md = (self.rec / "PICKUP.md").read_text()
        self.assertIn("| `src/HoldTest.java` | test | TC-1, AC-1 |", md)
        self.assertIn("**ADR candidate.**", md)
        self.assertIn("- tests: pass", md)
        self.assertTrue(list((self.rec / "checks").glob("*-tests.log")))

    def test_trace_claims_are_checked(self):
        self.start_and_approve()
        self.implement()
        trace = json.loads((self.rec / "trace.json").read_text())
        trace["criteria"]["TR-1"]["tests"] = [{"file": "src/Hold.java", "line": 9}]
        trace["criteria"]["TC-1"] = "no-tdd"
        trace["files"]["src/Hold.java"]["serves"].append("ZZ-1")
        del trace["criteria"]["AC-1"]
        self.write("trace.json", trace)
        code, _, err = self.call("pickup_check", "FAC-413")
        self.assertEqual(code, 1)
        for msg in ("criteria['TR-1'].tests[0]: src/Hold.java has 3 lines, not line 9",
                    "criteria['TC-1']: \"no-tdd\" but no approach.json no_tdd line covers it",
                    "'ZZ-1' is not a criteria row or ruleset rule", "no entry for in-scope AC-1"):
            self.assertIn(msg, err)

    def test_only_a_should_still_row_may_cite_an_unchanged_test(self):
        self.assertEqual(self.call("jira_pickup_start", "FAC-413")[0], 0)
        self.approach(criteria_scope={})
        self.assertEqual(self.call("pickup_approve", "FAC-413")[0], 0)
        self.implement()
        existing = [{"file": "src/main/java/edu/fac/hold/HoldController.java", "line": 1}]
        trace = json.loads((self.rec / "trace.json").read_text())
        trace["criteria"]["SS-1"] = {"code": existing, "tests": existing}
        self.write("trace.json", trace)
        code, _, err = self.call("pickup_check", "FAC-413")
        self.assertEqual(code, 0, err)
        trace["criteria"]["AC-1"]["tests"] = existing
        self.write("trace.json", trace)
        code, _, err = self.call("pickup_check", "FAC-413")
        self.assertEqual(code, 1)
        self.assertIn("criteria['AC-1'].tests[0]: src/main/java/edu/fac/hold/HoldController.java isn't a kind: test file "
                      "in trace.json (only an SS row may cite an unchanged test)", err)

    def test_a_failing_or_hung_verify_command(self):
        self.start_and_approve()
        self.implement()
        approach = json.loads((self.rec / "approach.json").read_text())
        approach["verify"] = [{"name": "tests", "cmd": "echo boom; exit 3"}]
        self.write("approach.json", approach)
        code, _, err = self.call("pickup_check", "FAC-413")
        self.assertEqual(code, 1)
        self.assertIn("verify tests: exit 3", err)
        self.assertIn("boom", next((self.rec / "checks").glob("*-tests.log")).read_text())
        real = subprocess.run

        def hang(cmd, *a, **kw):
            if cmd[0] == "bash":
                raise subprocess.TimeoutExpired(cmd, kw["timeout"])
            return real(cmd, *a, **kw)
        with mock.patch.object(pl.subprocess, "run", side_effect=hang):
            code, _, err = self.call("pickup_check", "FAC-413")
        self.assertIn("timed out after 15 min; raise timeout_min if the suite is just slow", err)


class RoundsTest(PickupBase):
    def to_round_one(self):
        self.start_and_approve()
        self.implement()
        self.assertEqual(self.call("pickup_check", "FAC-413")[0], 0)

    def test_full_run_to_done_with_report_and_findings_report(self):
        self.to_round_one()
        self.findings(1, [finding("F1"), finding("F2", sev="question", ref="TC-1")],
                      candidates=[{"id": "rule:spring-boot:no-int-ids", "kind": "rule", "text": "t"}])
        code, out, err = self.call("pickup_round", "--check", "FAC-413")
        self.assertEqual(code, 0, err)
        self.assertIn("1/0/1 open (block/nonblock/question)", out)
        code, _, err = self.call("pickup_round", "FAC-413")
        self.assertIn("routing.json first", err)
        self.write("round-1/routing.json", {"F1": {"route": "fix", "cause": "rule-miss", "cause_note": "n", "instruction": "do x"},
                                            "F2": {"route": "user", "rule": "3", "cause": "issue-gap", "cause_note": "n2",
                                                   "question": "15 minutes?"}})
        code, out, err = self.call("pickup_round", "FAC-413")
        self.assertEqual(code, 0, err)
        self.assertIn("→ waiting", out)
        self.assertIn("1 candidate merged", out)
        self.assertEqual(self.call("pickup_round", "--check", "FAC-413")[0], 1)  # --check is for round-N only
        body = json.loads((self.rec / "waiting.json").read_text())
        self.assertEqual((body["reason"], body["resume_to"], body["questions"][0]["source"]), ("findings", "round-1", "F2"))
        self.assertEqual(body["questions"][0]["text"], "15 minutes?")
        self.answer({"answer": "Yes, keep it", "kind": "choice"})
        code, _, err = self.call("pickup_status", "FAC-413", "--resume")
        self.assertIn("W1: a finding's answer needs resolution", err)
        self.answer({"resolution": "accepted", "resolution_note": "follow-up FAC-440"})
        code, out, err = self.call("pickup_status", "FAC-413", "--resume")
        self.assertEqual(code, 0, err)
        self.assertIn("pickup_round FAC-413 copies the answers", out)
        code, out, err = self.call("pickup_round", "FAC-413")
        self.assertEqual(json.loads((self.rec / "round-1/routing.json").read_text())["F2"]["resolution"], "accepted")
        self.assertIn("→ implementing", out)
        self.assertIn("fix list: F1", out)
        self.assertEqual(self.state()["fix_attempts"], {"F1": 1})
        cands = json.loads((self.tmp / "fm" / "pr-reviews" / "candidates.json").read_text())
        self.assertEqual(cands["rule:spring-boot:no-int-ids"]["prs"], ["pickup FAC-413"])

        (self.wt / "src/Hold.java").write_text("class Hold {\n  long id;\n}\n")
        code, out, err = self.call("pickup_check", "FAC-413")
        self.assertEqual(code, 0, err)
        brief = (self.rec / "round-2/brief.md").read_text()
        self.assertIn("## Since last round", brief)
        self.assertIn("+  long id;", brief)
        self.assertIn("user: accepted, follow-up FAC-440", brief)
        self.findings(2, [finding("F1", status="fixed", fixed_reason="long ids at src/Hold.java:2"),
                          finding("F2", sev="question", ref="TC-1")])
        self.assertEqual(self.call("pickup_round", "--check", "FAC-413")[0], 0)
        code, out, err = self.call("pickup_round", "FAC-413")   # F2 was closed in round 1: no routing needed
        self.assertEqual(code, 0, err)
        self.assertIn("→ claimed-done", out)
        self.assertIn("SKILL.md#Finish", out)

        code, out, _ = self.call("pickup_status", "FAC-413")
        self.assertIn("FAC-413 claimed-done · worktree", out)
        self.assertIn("round 1: 2 found · 1 sent to fix · 1 to user (rule 3, accepted)", out)
        self.assertIn("round 2: clean", out)
        self.assertIn("pickup_check passed · last review clean · 0 check failures on the way", out)
        self.assertIn("1 ADR candidate · nothing committed", out)
        md = (self.rec / "PICKUP.md").read_text()
        self.assertIn("accepted in round 1", md)
        self.assertIn("- why: the issue doesn't say why holds expire at 15 minutes", md)

        code, out, _ = self.call("pickup_findings_report")
        self.assertIn("1 pickup · 0/1 first-round clean (0%)", out)
        self.assertIn("causes: issue-gap 2 · deviation 0 · rule-miss 1", out)
        self.assertIn("facility-api-FAC-413 r1 F2 · issue-gap · n2 · user rule 3, accepted", out)
        self.assertIn("facility-api-FAC-413 · why:", out)

        code, out, _ = self.call("pickup_status", "FAC-413", "--feedback", "Call the field holdId")
        self.assertIn("1 feedback item for round 3 · stage implementing", out)
        self.assertIn("fix list: U1", out)
        self.assertEqual(self.state()["cycle_start"], 2)
        items = json.loads((self.rec / "round-3/feedback.json").read_text())["items"]
        self.assertEqual((items[0]["id"], items[0]["source"]), ("U1", "user"))
        (self.wt / "src/Hold.java").write_text("class Hold {\n  long holdId;\n}\n")
        code, out, err = self.call("pickup_check", "FAC-413")
        self.assertEqual(code, 0, err)
        brief = (self.rec / "round-3/brief.md").read_text()
        self.assertIn("## Feedback since claimed-done", brief)
        self.assertIn("- U1 (user): Call the field holdId", brief)
        self.findings(3, [finding("F1", status="fixed", fixed_reason="long ids at src/Hold.java:2"),
                          finding("F2", sev="question", ref="TC-1"),
                          finding("F3", sev="nonblock", title="U1: holdId", source="user")])
        self.write("round-3/routing.json", {"F3": {"route": "fix", "cause": "deviation", "cause_note": "naming"}})
        code, out, err = self.call("pickup_round", "FAC-413")   # round 3 overall, round 1 of this cycle: fix allowed
        self.assertEqual(code, 0, err)
        self.assertIn("→ implementing", out)
        self.assertEqual(self.call("pickup_status", "FAC-413", "--signoff")[0], 1)  # only at claimed-done
        (self.wt / "src/Hold.java").write_text("class Hold {\n  long holdId;\n  // named by U1\n}\n")
        self.assertEqual(self.call("pickup_check", "FAC-413")[0], 0)
        self.findings(4, [finding("F1", status="fixed", fixed_reason="long ids at src/Hold.java:2"),
                          finding("F2", sev="question", ref="TC-1"),
                          finding("F3", sev="nonblock", status="fixed", title="U1: holdId", source="user",
                                  fixed_reason="holdId at src/Hold.java:2")])
        code, out, err = self.call("pickup_round", "FAC-413")
        self.assertIn("→ claimed-done", out, err)
        code, out, err = self.call("pickup_status", "FAC-413", "--signoff")
        self.assertEqual(code, 0, err)
        self.assertIn("FAC-413 signed off", out)
        self.assertIn("pickup-jira-issue/SKILL.md#Sign-off", out)
        code, out, _ = self.call("pickup_status", "FAC-413")
        self.assertIn("FAC-413 signed-off · worktree", out)
        self.assertIn("next: nothing; the pickup is done", out)
        self.assertEqual(self.call("pickup_status", "FAC-413", "--abandon", "late")[0], 2)

    def test_round_three_stops_at_the_cap(self):
        self.to_round_one()
        for n in (1, 2):
            self.findings(n, [finding("F1")])
            self.write(f"round-{n}/routing.json", {"F1": {"route": "fix" if n == 1 else "user", "rule": "stuck", "cause": "deviation",
                                                          "cause_note": "n", "answer": "fix it", "resolution": "fix"}})
            code, out, err = self.call("pickup_round", "FAC-413")
            self.assertIn("→ implementing", out, err)
            (self.wt / "src/Hold.java").write_text(f"class Hold {{\n  int id{n};\n}}\n")
            self.assertEqual(self.call("pickup_check", "FAC-413")[0], 0)
        self.findings(3, [finding("F1")])
        self.write("round-3/routing.json", {"F1": {"route": "fix", "cause": "deviation", "cause_note": "n"}})
        code, _, err = self.call("pickup_round", "FAC-413")
        self.assertIn("route it to the user with rule stuck", err)
        self.assertIn("round 3 makes no more fixes", err)
        self.write("round-3/routing.json", {"F1": {"route": "user", "rule": "cap", "cause": "deviation", "cause_note": "n",
                                                   "answer": "fix it", "resolution": "fix"}})
        code, out, _ = self.call("pickup_round", "FAC-413")
        self.assertIn("→ waiting", out)
        code, out, _ = self.call("pickup_status", "FAC-413")
        self.assertIn("FAC-413 waiting (cap, after round 3)", out)
        self.assertIn("W1 (cap): The round cap stopped the run with F1 still to fix", out)
        self.answer({"answer": "Yes, three more", "kind": "choice"})
        code, out, err = self.call("pickup_status", "FAC-413", "--resume")
        self.assertEqual(code, 0, err)
        state = self.state()
        self.assertEqual((state["stage"], state["cycle_start"]), ("implementing", 3))

    def test_findings_must_be_valid_and_keep_ids(self):
        self.to_round_one()
        self.findings(1, [finding("F1", ref="AC-9")], tree="wrong")
        code, _, err = self.call("pickup_round", "--check", "FAC-413")
        self.assertEqual(code, 2)
        self.assertIn("unknown ID 'AC-9'", err)
        self.assertIn("copy the snapshot tree from the brief", err)


if __name__ == "__main__":
    unittest.main()
