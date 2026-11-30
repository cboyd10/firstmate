"""review-checks review_validate: the pickup round validators and routing outcome
 and the shared candidates merge."""

import copy
import json
import pathlib
import sys
import tempfile
import unittest

import support

sys.path.insert(0, str(support.SKILLS / "shared" / "review-checks" / "scripts"))
sys.path.insert(0, str(support.SKILLS / "work" / "jira-formats" / "scripts"))
import jira_review_scope as scope  # noqa: E402
import review_validate as rv  # noqa: E402

ISSUE = support.sample_issue()
CRITERIA = scope.extract_criteria(ISSUE, "FAC-413")
CORPUS = scope.issue_corpus(ISSUE)
ENTRIES = {"ALL-7": {}, "cat:correctness": {}}


def round1():
    statuses = {r["id"]: {"status": "met" if r["scope"] == "in" else r["scope"],
                          "code": [{"file": "src/HoldService.java", "line": 3}]} for r in CRITERIA["rows"]}
    return {"round": 1, "mode": "full", "tree": "t1",
            "issue_checks": {"what": {"pass": True, "quote": "Staff can place a hold on a room", "source": "FAC-412 · Summary"},
                             "why": {"pass": False, "gap": "no why"},
                             "criteria": {"pass": True, "quote": "Should expire a hold after 15 minutes", "source": "FAC-412 · Test criteria"}},
            "criteria": statuses,
            "findings": [{"id": "F1", "severity": "block", "status": "open", "title": "t", "triggers": [{"ref": "AC-1"}],
                          "locations": [{"file": "src/HoldService.java", "line": 3}], "body": "b"},
                         {"id": "F2", "severity": "question", "status": "open", "title": "t", "triggers": [{"ref": "cat:correctness"}],
                          "locations": [], "body": "b"}],
            "candidates": []}


def check_findings(f, round_no=1, tree="t1", previous=()):
    errs = rv.Errors()
    rv.validate_findings(f, errs, round_no=round_no, tree=tree, criteria=CRITERIA, previous_ids=previous,
                         corpus=CORPUS, entries=ENTRIES)
    return errs


class ValidateFindingsTest(unittest.TestCase):
    def test_a_good_round_one_passes(self):
        self.assertEqual(check_findings(round1()), [])

    def test_round_mode_and_tree_must_match_the_round(self):
        f = round1()
        f.update(round=2, mode="rereview", tree="other")
        errs = check_findings(f)
        self.assertIn("findings.json: round: this is round 1", errs)
        self.assertIn("findings.json: mode: round 1 is full (CHECKS.md §6)", errs)
        self.assertIn("findings.json: tree: copy the snapshot tree from the brief: t1", errs)

    def test_issue_checks_are_round_one_only_and_quotes_must_match(self):
        f = round1()
        f["issue_checks"]["what"]["quote"] = "Staff may hold rooms"
        self.assertIn("findings.json: issue_checks.what.quote: quote not found in the issue text: 'Staff may hold rooms'", check_findings(f))
        f = round1()
        f.update(round=2, mode="rereview")
        self.assertIn("findings.json: issue_checks: issue checks run in round 1 only", check_findings(f, round_no=2, previous=["F1", "F2"]))
        del f["issue_checks"]
        self.assertEqual(check_findings(f, round_no=2, previous=["F1", "F2"]), [])

    def test_criteria_rows_are_never_added_dropped_or_rescoped(self):
        f = round1()
        f["criteria"]["AC-9"] = {"status": "met"}
        del f["criteria"]["TR-1"]
        f["criteria"]["AC-2"]["status"] = "met"   # elsewhere in criteria.json
        errs = check_findings(f)
        self.assertIn("findings.json: criteria['AC-9']: not a row in criteria.json; never add or renumber a row", errs)
        self.assertIn("findings.json: criteria: no status for in-scope row TR-1", errs)
        self.assertIn("findings.json: criteria['AC-2'].status: criteria.json marks AC-2 elsewhere; keep it", errs)

    def test_not_met_needs_an_open_block_finding(self):
        f = round1()
        f["criteria"]["TC-1"]["status"] = "not_met"
        self.assertIn("findings.json: criteria['TC-1']: not_met needs an open block finding it triggers", check_findings(f))
        f["findings"][0]["triggers"].append({"ref": "TC-1"})
        self.assertEqual(check_findings(f), [])

    def test_findings_fields_triggers_and_no_comment_fields(self):
        f = round1()
        f["findings"][0]["triggers"] = [{"ref": "rule:made-up"}]
        f["findings"][1].update(status="fixed", suggested_comment="x")
        f["findings"].append(copy.deepcopy(f["findings"][0]))
        errs = check_findings(f)
        self.assertIn("findings.json: findings[0].triggers[0]: unknown ID 'rule:made-up': a criteria row, rule, or category", errs)
        self.assertIn("findings.json: findings[1]: a fixed finding needs fixed_reason citing the new code", errs)
        self.assertIn("findings.json: findings[1].suggested_comment: a pickup finding has no comment fields", errs)
        self.assertIn("findings.json: findings[2].id: F1 is used twice", errs)

    def test_ids_are_kept_across_rounds_and_new_ones_go_higher(self):
        f = round1()
        del f["issue_checks"]
        f.update(round=2, mode="rereview")
        f["findings"] = [f["findings"][1], dict(f["findings"][0], id="F3")]
        errs = check_findings(f, round_no=2, previous=["F1", "F2", "F4"])
        self.assertIn("findings.json: findings: F1 was in an earlier round; keep it (open or fixed)", errs)
        self.assertIn("findings.json: findings[F3]: new findings continue after F4", errs)

    def test_candidate_shape(self):
        f = round1()
        f["candidates"] = [{"id": "bad id", "kind": "rule", "text": "t"}]
        self.assertIn("findings.json: candidates[0].id: 'bad id' should look like rule:spring-boot:kebab-words", check_findings(f))


def check_routing(routing, round_no=1, attempts=None, findings=None):
    errs = rv.Errors()
    rv.validate_routing(routing, errs, findings=findings or round1(), round_no=round_no, fix_attempts=attempts or {})
    return errs


GOOD = {"F1": {"route": "fix", "cause": "deviation", "cause_note": "n"},
        "F2": {"route": "user", "rule": "3", "cause": "issue-gap", "cause_note": "n"}}


class ValidateRoutingTest(unittest.TestCase):
    def test_good_routing_passes_and_waits_for_the_lead(self):
        self.assertEqual(check_routing(GOOD), [])
        self.assertEqual(rv.routing_outcome(GOOD, round1(), 1), "needs-input")

    def test_every_open_finding_has_one_entry_with_a_cause(self):
        errs = check_routing({"F1": {"route": "fix", "cause_note": "n"}, "F9": {"route": "fix"}})
        self.assertIn("routing.json: no entry for open finding F2", errs)
        self.assertIn("routing.json: F1.cause: missing", errs)
        self.assertIn("routing.json: F9: not an open finding in findings.json", errs)

    def test_fix_is_refused_after_a_fix_attempt_and_in_round_three(self):
        self.assertIn("routing.json: F1.route: already had its fix attempt; route it to the user with rule stuck",
                      check_routing(GOOD, attempts={"F1": 1}))
        self.assertIn("routing.json: F1.route: round 3 makes no more fixes; route it to the user with rule cap",
                      check_routing(GOOD, round_no=3))

    def test_resolutions(self):
        r = copy.deepcopy(GOOD)
        r["F2"].update(resolution="accepted")
        errs = check_routing(r)
        self.assertIn("routing.json: F2: a resolution needs the user's answer", errs)
        self.assertIn("routing.json: F2.resolution_note: missing", errs)
        r["F2"].update(answer="keep it", resolution_note="follow-up FAC-440")
        self.assertEqual(check_routing(r), [])
        self.assertEqual(rv.routing_outcome(r, round1(), 1), "implementing")

    def test_review_error_only_from_the_lead(self):
        r = copy.deepcopy(GOOD)
        r["F1"]["cause"] = "review-error"
        self.assertIn("routing.json: F1.cause: only the user's answer, or a cited choice, sets review-error", check_routing(r))
        r = copy.deepcopy(GOOD)
        r["F2"].update(answer="wrong", resolution="review-error", resolution_note="n")
        self.assertIn("routing.json: F2.cause: review-error is the cause exactly when the resolution is review-error", check_routing(r))
        r["F2"]["cause"] = "review-error"
        self.assertEqual(check_routing(r), [])

    def test_choice_and_proceed_carry_the_choice_and_its_citation(self):
        r = copy.deepcopy(GOOD)
        r["F2"] = {"route": "choice", "rule": "3", "cause": "issue-gap", "cause_note": "n"}
        errs = check_routing(r)
        for missing in ("choice", "cite", "resolution"):
            self.assertIn(f"routing.json: F2.{missing}: missing", errs)
        r["F2"].update(choice="5-second toast", cite="src/toast.ts:12", resolution="accepted", resolution_note="matches")
        self.assertEqual(check_routing(r), [])
        r["F1"] = {"route": "proceed", "rule": "4", "cause": "issue-gap", "cause_note": "n", "choice": "c", "cite": "x"}
        errs = check_routing(r)
        self.assertIn("routing.json: F1.rule: proceed is rule 5's route (several noticeable fixes)", errs)
        self.assertIn("routing.json: F1.instruction: missing", errs)
        r["F1"].update(rule="5", instruction="use the list's toast")
        self.assertEqual(check_routing(r), [])
        self.assertEqual(rv.routing_outcome(r, round1(), 1), "implementing")
        self.assertIn("routing.json: F1.route: already had its fix attempt; route it to the user with rule stuck",
                      check_routing(r, attempts={"F1": 1}))

    def test_a_cited_choice_can_close_a_finding_as_review_error(self):
        r = {"F1": {"route": "choice", "rule": "2", "cause": "review-error", "cause_note": "n", "choice": "keep it",
                    "cite": "#41 · Required behavior", "resolution": "review-error", "resolution_note": "the issue says so"},
             "F2": {"route": "choice", "rule": "3", "cause": "issue-gap", "cause_note": "n", "choice": "c", "cite": "x",
                    "resolution": "fix", "instruction": "do c"}}
        self.assertEqual(check_routing(r), [])
        self.assertEqual(rv.routing_outcome(r, round1(), 1), "implementing")
        self.assertIn("routing.json: F2.route: round 3 makes no more fixes; route it to the user with rule cap",
                      check_routing(r, round_no=3))

    def test_outcomes(self):
        f = round1()
        closed = {"F1": {"route": "user", "rule": "2", "cause": "deviation", "cause_note": "n", "answer": "a",
                         "resolution": "accepted", "resolution_note": "n"},
                  "F2": {"route": "user", "rule": "3", "cause": "review-error", "cause_note": "n", "answer": "a",
                         "resolution": "review-error", "resolution_note": "n"}}
        self.assertEqual(rv.routing_outcome(closed, f, 1), "done")
        closed["F1"]["resolution"] = "fix"
        self.assertEqual(rv.routing_outcome(closed, f, 3), "stopped")
        for x in f["findings"]:
            x.update(status="fixed", fixed_reason="r")
        self.assertEqual(rv.routing_outcome({}, f, 2), "done")


class MergeCandidatesTest(unittest.TestCase):
    def test_merges_with_a_source_once(self):
        path = pathlib.Path(tempfile.mkdtemp()) / "candidates.json"
        cand = [{"id": "rule:spring-boot:x", "kind": "rule", "text": "t", "example": {"file": "a", "line": 1}}]
        self.assertEqual(rv.merge_candidates(path, cand, "pickup FAC-413"), 1)
        rv.merge_candidates(path, cand, "pickup FAC-413")
        rv.merge_candidates(path, cand, "FAC-roombook-412")
        entry = json.loads(path.read_text())["rule:spring-boot:x"]
        self.assertEqual((entry["prs"], entry["hits"]), (["pickup FAC-413", "FAC-roombook-412"], 2))
        self.assertEqual(rv.merge_candidates(path, [], "x"), 0)


if __name__ == "__main__":
    unittest.main()
