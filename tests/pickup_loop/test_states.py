"""pickup-loop's states beyond the run itself: waiting from the main
session, resume refusals (scope, a missing REVISION), REVISIONs linted with
the connector's revise lint, abandon, a record with no connector, the
no-record status, and planning-rule flags in the findings report. The Jira
connector is the vehicle (pickup_jira_issue/test_pickup_run.py's base)."""

import json
import unittest

from pickup_jira_issue.test_pickup_run import PickupBase, pl
from plan_jira_issues import test_jira_lint as jl

REVISION = jl.GOOD[:jl.GOOD.index("\n## Review")] + "\n"


class WaitingTest(PickupBase):
    def test_blocked_implementer_waits_and_resumes_to_implementing(self):
        self.start_and_approve()
        code, out, err = self.call("pickup_status", "FAC-413", "--wait", "blocked",
                                   "The guide names HoldService, which doesn't exist. Create it?")
        self.assertEqual(code, 0, err)
        self.assertIn("waiting (blocked) · resumes to implementing", out)
        body = json.loads((self.rec / "waiting.json").read_text())
        self.assertEqual((body["questions"][0]["source"], body["resume_to"]), ("implementer", "implementing"))
        self.assertEqual(self.call("pickup_status", "FAC-413", "--wait", "blocked", "again?")[0], 2)
        self.answer({"answer": "Yes, in the hold package", "kind": "choice"})
        code, out, err = self.call("pickup_status", "FAC-413", "--resume")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.state()["stage"], "implementing")
        self.assertIn("start a fresh implementer", out)
        waited = json.loads((self.rec / "waited.json").read_text())
        self.assertEqual(waited[0]["questions"][0]["answer"], "Yes, in the hold package")
        self.assertFalse((self.rec / "waiting.json").exists())

    def test_compact_and_script_reasons(self):
        self.start_and_approve()
        code, out, _ = self.call("pickup_status", "FAC-413", "--wait", "compact")
        self.assertEqual(code, 0)
        self.assertIn("Run /compact", json.loads((self.rec / "waiting.json").read_text())["questions"][0]["text"])
        self.assertEqual(self.call("pickup_status", "FAC-413", "--resume")[0], 2)
        self.answer({"answer": "go on", "kind": "choice"})
        self.assertEqual(self.call("pickup_status", "FAC-413", "--resume")[0], 0)
        code, _, err = self.call("pickup_status", "FAC-413", "--wait", "cap", "more?")
        self.assertEqual(code, 2)
        self.assertIn("scripts write the other reasons", err)

    def test_a_scope_answer_keeps_it_waiting(self):
        self.start_and_approve()
        self.call("pickup_status", "FAC-413", "--wait", "blocked", "This needs a new table. Add it here?")
        self.answer({"answer": "No, that's its own issue", "kind": "scope"})
        code, _, err = self.call("pickup_status", "FAC-413", "--resume")
        self.assertEqual(code, 2)
        self.assertIn("a scope answer keeps the pickup waiting", err)
        self.assertEqual(self.state()["stage"], "waiting")

    def test_a_revision_answer_needs_a_linted_revision(self):
        self.start_and_approve()
        self.call("pickup_status", "FAC-413", "--wait", "blocked", "The criteria contradict the guide. Which wins?")
        self.answer({"answer": "The criteria; revise the guide", "kind": "revision"})
        code, _, err = self.call("pickup_status", "FAC-413", "--resume")
        self.assertIn("needs a REVISION that passes its lint", err)
        bad = self.tmp / "bad.md"
        bad.write_text(REVISION.replace("{{holds.component.ts}}", "{placeholder}"))
        code, out, _ = self.call("pickup_status", "FAC-413", "--revision", str(bad))
        self.assertEqual(code, 1)
        self.assertIn("lint failed", out)
        good = self.tmp / "good.md"
        good.write_text(REVISION)
        code, out, err = self.call("pickup_status", "FAC-413", "--revision", str(good))
        self.assertEqual(code, 0, err)
        self.assertIn("Issue OK (standalone)", out)
        self.assertTrue((self.rec / "revision" / "issue.md").exists())
        self.assertIn("lint passed", (self.rec / "PICKUP.md").read_text())
        code, _, err = self.call("pickup_status", "FAC-413", "--resume")
        self.assertEqual(code, 0, err)


class EndsTest(PickupBase):
    def test_abandon_leaves_the_worktree_and_says_how_to_remove_it(self):
        self.start_and_approve()
        code, out, _ = self.call("pickup_status", "FAC-413", "--abandon", "the customer dropped it")
        self.assertEqual(code, 0)
        self.assertIn(f"git worktree remove {self.wt} && git branch -D FAC-413", out)
        self.assertTrue(self.wt.exists())
        state = self.state()
        self.assertEqual((state["stage"], state["abandoned"]["reason"]), ("abandoned", "the customer dropped it"))
        code, out, _ = self.call("pickup_status", "fac-413")   # lower case finds the record
        self.assertIn("FAC-413 abandoned (the customer dropped it)", out)

    def test_no_record_names_the_matching_connector(self):
        code, out, _ = self.call("pickup_status", "FAC-999")
        self.assertIn("stage: none", out)
        self.assertIn("next: intake, /pickup-jira-issue FAC-999 (~/.agents/skills/pickup-jira-issue/SKILL.md#Intake)", out)

    def test_a_record_with_no_connector_is_refused(self):
        self.assertEqual(self.call("jira_pickup_start", "FAC-413")[0], 0)
        state = self.state()
        del state["connector"]
        self.write("state.json", state)
        self.approach()
        code, _, err = self.call("pickup_approve", "FAC-413")
        self.assertEqual(code, 2)
        self.assertIn("names no connector", err)

    def test_findings_report_lists_planning_rule_flags(self):
        self.start_and_approve()
        state = self.state()
        flag = {"rule": "~/.agents/skills/plan-example/WRITE.md#Steps", "why": "the steps skipped the migration"}
        pl.wait(self.rec, state, "blocked", "implementing", [{"text": "q"}], "test", flag=flag)
        code, out, _ = self.call("pickup_findings_report")
        self.assertIn("planning-rule flags:", out)
        self.assertIn("facility-api-FAC-413 · blocked · ~/.agents/skills/plan-example/WRITE.md#Steps: the steps "
                      "skipped the migration", out)
        code, out, _ = self.call("pickup_status", "FAC-413")
        self.assertIn("planning rule: ~/.agents/skills/plan-example/WRITE.md#Steps", out)


if __name__ == "__main__":
    unittest.main()
