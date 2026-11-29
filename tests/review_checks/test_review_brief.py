"""review-checks review_brief: pre mode (criteria rows, pre-brief) and local mode
(snapshots, the local diff, the REVIEW BRIEF)."""

import json
import os
import subprocess
import sys
import unittest
from unittest import mock

import support

sys.path.insert(0, str(support.SKILLS / "work" / "review-checks" / "scripts"))
import review_brief as rb  # noqa: E402

SCRIPT = support.SKILLS / "work" / "review-checks" / "scripts" / "review_brief.py"


def ids(criteria, scope=None):
    return [r["id"] for r in criteria["rows"] if scope is None or r["scope"] == scope]


class ExtractCriteriaTest(unittest.TestCase):
    def setUp(self):
        self.issue = support.sample_issue()

    def row(self, criteria, quote_start):
        return next(r for r in criteria["rows"] if r["quote"].startswith(quote_start))

    def test_task_keeps_its_criteria_and_marks_the_others_elsewhere(self):
        c = rb.extract_criteria(self.issue, "FAC-413")
        self.assertEqual(c["scope"], "task FAC-413 of FAC-412")
        self.assertTrue(c["planned"])
        self.assertEqual(ids(c), ["TR-1", "TC-1", "AC-1", "AC-2", "SS-1", "TC-2"])
        self.assertEqual(self.row(c, "Should list the hold")["scope"], "elsewhere")
        self.assertEqual(self.row(c, "Should list the hold")["reason"], "delivered by FAC-414")
        self.assertEqual(self.row(c, "Should show")["scope"], "in")
        self.assertEqual(self.row(c, "Should expire")["scope"], "in")
        merge = self.row(c, "POST /holds with curl")
        self.assertEqual((merge["id"], merge["source"], merge["scope"]), ("TC-2", "FAC-413 · Merge check", "in"))
        self.assertEqual(self.row(c, "Should still")["type"], "SS")

    def test_task_criterion_missing_from_the_parent_is_added_from_criteria_met(self):
        tasks = self.issue[0]["subtasks"]["technical_tasks"]
        tasks[0]["description"] = tasks[0]["description"].replace("*Merge check:*", "* Should log the hold\n\n*Merge check:*")
        c = rb.extract_criteria(self.issue, "FAC-413")
        added = self.row(c, "Should log the hold")
        self.assertEqual((added["type"], added["source"], added["scope"]), ("AC", "FAC-413 · Criteria met", "in"))

    def test_unassigned_criterion_is_elsewhere_with_a_reason(self):
        self.issue[0]["subtasks"]["acceptance_criteria"].append(
            {"key": "FAC-423", "type": "Acceptance Criteria", "status": "To Do", "summary": "Should email the requester", "description": ""})
        c = rb.extract_criteria(self.issue, "FAC-413")
        self.assertEqual(self.row(c, "Should email")["reason"], "in no task's Criteria met")

    def test_parent_without_tasks_is_held_to_everything(self):
        self.issue[0]["subtasks"]["technical_tasks"] = []
        c = rb.extract_criteria(self.issue, "FAC-412")
        self.assertEqual(c["kind"], "parent")
        self.assertEqual(ids(c, "in"), ["TR-1", "TC-1", "AC-1", "AC-2", "SS-1"])

    def test_bug_kind(self):
        self.issue[0]["type"] = "Bug"
        self.assertEqual(rb.extract_criteria(self.issue, "FAC-412")["kind"], "bug")

    def test_defect_is_held_to_the_criterion_it_names_and_the_technical_requirements(self):
        c = rb.extract_criteria(self.issue, "FAC-430")
        self.assertEqual(c["scope"], "defect FAC-430 of FAC-412")
        self.assertEqual([self.row(c, q)["scope"] for q in ("POST", "Should list the hold", "Should show", "Should still")],
                         ["in", "in", "na", "na"])

    def test_defect_naming_no_criterion_gets_its_own_row(self):
        self.issue[0]["subtasks"]["defects"][0]["description"] = "The page is blank."
        c = rb.extract_criteria(self.issue, "FAC-430")
        own = self.row(c, "Hold list is empty")
        self.assertEqual((own["type"], own["source"], own["scope"]), ("AC", "FAC-430 · Defect", "in"))

    def test_hand_written_issue_has_no_rows(self):
        self.issue[0]["sections"] = {"_intro": "Make holds work. It should be fast."}
        self.issue[0]["subtasks"] = {"acceptance_criteria": [], "technical_tasks": [], "defects": [], "other": []}
        c = rb.extract_criteria(self.issue, "FAC-412")
        self.assertEqual((c["planned"], c["rows"]), (False, []))

    def test_acceptance_criteria_section_when_there_are_no_sub_tasks(self):
        self.issue[0]["subtasks"] = {"acceptance_criteria": [], "technical_tasks": [], "defects": [], "other": []}
        self.issue[0]["sections"]["Acceptance Criteria"] = "* Should show the hold\n* Should still show bookings"
        c = rb.extract_criteria(self.issue, "FAC-412")
        self.assertEqual([(r["id"], r["source"]) for r in c["rows"] if r["type"] in ("AC", "SS")],
                         [("AC-1", "FAC-412 · Acceptance Criteria"), ("SS-1", "FAC-412 · Acceptance Criteria")])

    def test_unknown_key_is_refused(self):
        with self.assertRaises(ValueError):
            rb.extract_criteria(self.issue, "FAC-999")

    def test_every_quote_passes_the_validators_matcher(self):
        import review_validate
        corpus = review_validate.issue_corpus(self.issue)
        for key in ("FAC-413", "FAC-430"):
            for r in rb.extract_criteria(self.issue, key)["rows"]:
                self.assertIn(review_validate.normalize(r["quote"]), corpus, r)


class PlannedCriteriaTest(unittest.TestCase):
    def test_task_parts_in_jira_formats_layout_count_as_planned(self):
        import review_validate
        issue = support.sample_issue()
        issue[0]["sections"] = {"_intro": "x"}
        issue[0]["subtasks"]["acceptance_criteria"] = []
        self.assertTrue(review_validate.has_planned_criteria(issue))


class GuideLayersTest(unittest.TestCase):
    def test_layers_from_implementation_guide_paths(self):
        self.assertEqual(rb.guide_layers(support.sample_issue(), "FAC-413"), ["spring-boot", "oracle-sql"])

    def test_known_layers_are_the_ruleset_layer_files(self):
        self.assertIn("spring-boot", rb.known_layers())
        self.assertNotIn("categories", rb.known_layers())


class PreBriefTest(support.GitRepoMixin, unittest.TestCase):
    def setUp(self):
        self.setup_tmp()
        os.environ["FIRSTMATE_HOME"] = str(self.tmp / "fm")
        self.addCleanup(os.environ.pop, "FIRSTMATE_HOME", None)

    def test_cli_writes_criteria_and_brief_with_layer_rules_and_no_diff(self):
        repo = self.repo(self.tmp / "app")
        self.commit(repo, ".claude/context/GLOSSARY.md", "# Glossary\n\n**Hold**: a temporary claim on a room.\n")
        (self.tmp / "issue.json").write_text(json.dumps(support.sample_issue()))
        out = self.tmp / "rec"
        result = subprocess.run([sys.executable, str(SCRIPT), "--pre", "--issue", str(self.tmp / "issue.json"), "--key", "FAC-413",
                                 "--repo", str(repo), "--out", str(out)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("6 criteria rows · layers: spring-boot, oracle-sql", result.stdout)
        crit = json.loads((out / "criteria.json").read_text())
        self.assertEqual(crit["rows"][0]["id"], "TR-1")
        text = (out / "pre-brief.md").read_text()
        self.assertIn("# PRE-REVIEW BRIEF · FAC-413", text)
        self.assertIn("**AC-2** (FAC-412 · Acceptance criterion FAC-421 · elsewhere: delivered by FAC-414)", text)
        self.assertIn("### File: spring-boot.md", text)
        self.assertNotIn("### File: angular.md", text)
        self.assertIn("a temporary claim on a room", text)
        self.assertIn("← this pickup", text)
        self.assertNotIn("## Diff", text)

    def test_rebuild_from_given_criteria_and_layers_keeps_criteria_json(self):
        (self.tmp / "issue.json").write_text(json.dumps(support.sample_issue()))
        out = self.tmp / "rec"
        out.mkdir()
        crit = rb.extract_criteria(support.sample_issue(), "FAC-413")
        crit["rows"][4]["scope"], crit["rows"][4]["reason"] = "na", "not touched"
        (out / "criteria.json").write_text(json.dumps(crit))
        result = subprocess.run([sys.executable, str(SCRIPT), "--pre", "--issue", str(self.tmp / "issue.json"), "--key", "FAC-413",
                                 "--criteria", str(out / "criteria.json"), "--layers", "angular,testing", "--out", str(out)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        text = (out / "pre-brief.md").read_text()
        self.assertIn("### File: angular.md", text)
        self.assertNotIn("### File: spring-boot.md", text)
        self.assertIn("**SS-1** (FAC-412 · Acceptance criterion FAC-422 · na: not touched)", text)


class LocalModeTest(support.GitRepoMixin, unittest.TestCase):
    def setUp(self):
        self.setup_tmp()
        os.environ["FIRSTMATE_HOME"] = str(self.tmp / "fm")
        self.addCleanup(os.environ.pop, "FIRSTMATE_HOME", None)
        self.wt = self.repo(self.tmp / "wt")
        self.commit(self.wt, ".gitignore", "target/\n")
        self.commit(self.wt, "src/Old.java", "class Old {}\n")
        self.base = self.commit(self.wt, "src/Keep.java", "class Keep {\n  int a;\n}\n")

    def change_tree(self):
        (self.wt / "src/Keep.java").write_text("class Keep {\n  int a;\n  int b;\n}\n")
        (self.wt / "src/New.java").write_text("class New {}\n")       # untracked
        (self.wt / "src/Old.java").unlink()                            # deleted
        (self.wt / "target").mkdir()
        (self.wt / "target/out.class").write_text("bin")               # gitignored
        (self.wt / "package-lock.json").write_text("{}\n")             # generated

    def test_snapshot_includes_untracked_skips_ignored_and_leaves_the_index_alone(self):
        self.change_tree()
        before = self.git(self.wt, "status", "--porcelain")
        tree = rb.snapshot_tree(self.wt)
        self.assertEqual(self.git(self.wt, "status", "--porcelain"), before)
        self.assertEqual(self.git(self.wt, "stash", "list"), "")
        self.assertEqual(self.git(self.wt, "rev-parse", "HEAD"), self.base)
        files = {f["path"]: f for f in rb.local_files(self.wt, self.base, tree)}
        self.assertEqual(set(files), {"src/Keep.java", "src/New.java", "src/Old.java", "package-lock.json"})
        self.assertEqual((files["src/New.java"]["change"], files["src/Old.java"]["change"]), ("ADD", "DELETE"))
        self.assertTrue(files["package-lock.json"]["generated"])
        added = [l for h in files["src/Keep.java"]["hunks"] for l in h["lines"] if l["type"] == "ADDED"]
        self.assertEqual([(l["new"], l["text"]) for l in added], [(3, "  int b;")])

    def test_brief_has_local_sections_and_the_diff(self):
        self.change_tree()
        tree = rb.snapshot_tree(self.wt)
        issue = support.sample_issue()
        crit = rb.extract_criteria(issue, "FAC-413")
        approach = {"summary": ["Adds the hold endpoint"], "paths": ["src/"], "layers": ["spring-boot"],
                    "test_seams": [{"seam": "POST /holds", "catches": "status and body", "misses": "the UI"}],
                    "no_tdd": [{"criteria": ["TC-2"], "reason": "manual", "check": "curl"}], "verify": [{"name": "t", "cmd": "true"}]}
        trace = {"choices": [{"choice": "UUID ids", "alternative": "sequence", "reason": "matches rooms", "cite": "FAC-412 · Technical requirements"}]}
        text = rb.local_brief(self.wt, self.base, tree, issue, "FAC-413", crit, approach, trace, 1)
        for part in ("# REVIEW BRIEF · FAC-413 round 1", f"Snapshot tree: `{tree}`", "Mode: full", "Adds the hold endpoint",
                     "POST /holds · catches: status and body · misses: the UI", "TC-2 · manual · check: curl",
                     "UUID ids · instead of: sequence", "**TR-1**", "### File: spring-boot.md", "### src/New.java (ADD)",
                     "### src/Old.java (DELETE)", "Generated files, not shown", "←", "No glossary in this repo."):
            self.assertIn(part, text)
        self.assertNotIn("## Since last round", text)
        self.assertNotIn("Existing threads", text)

    def test_rereview_has_previous_rounds_and_a_since_diff(self):
        self.change_tree()
        tree1 = rb.snapshot_tree(self.wt)
        (self.wt / "src/New.java").write_text("class New { int c; }\n")
        tree2 = rb.snapshot_tree(self.wt)
        findings = {"findings": [{"id": "F1", "severity": "block", "status": "open", "title": "No test for expiry",
                                  "locations": [{"file": "src/New.java", "line": 1}]},
                                 {"id": "F2", "severity": "question", "status": "open", "title": "Which status?", "locations": []}]}
        routing = {"F1": {"route": "fix", "cause": "deviation"},
                   "F2": {"route": "lead", "rule": "3", "resolution": "accepted", "resolution_note": "follow-up FAC-440"}}
        rd = self.tmp / "rec" / "round-1"
        rd.mkdir(parents=True)
        (rd / "findings.json").write_text(json.dumps(findings))
        (rd / "routing.json").write_text(json.dumps(routing))
        approach = {"summary": [], "paths": ["src/"], "layers": [], "verify": []}
        text = rb.local_brief(self.wt, self.base, tree2, support.sample_issue(), "FAC-413",
                              rb.extract_criteria(support.sample_issue(), "FAC-413"), approach, {}, 2, rb.previous_from([rd]), tree1)
        self.assertIn("Mode: rereview", text)
        self.assertIn("- F1 · block · open · src/New.java:1 · No test for expiry · routed fix", text)
        self.assertIn("routed lead (rule 3) · lead: accepted, follow-up FAC-440", text)
        self.assertIn("New findings start at F3.", text)
        self.assertIn(f"`git diff {tree1[:12]} {tree2[:12]}`", text)
        self.assertIn("+class New { int c; }", text)

    def test_a_gone_snapshot_falls_back_to_a_full_rereview(self):
        tree = rb.snapshot_tree(self.wt)
        text = rb.local_brief(self.wt, self.base, tree, support.sample_issue(), "FAC-413",
                              rb.extract_criteria(support.sample_issue(), "FAC-413"),
                              {"summary": [], "paths": [], "layers": []}, {}, 2, [], "0" * 40)
        self.assertIn("do a full re-review that keeps the IDs", text)


if __name__ == "__main__":
    unittest.main()
