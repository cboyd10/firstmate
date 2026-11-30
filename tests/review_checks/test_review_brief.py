"""review-checks review_brief: pre mode (criteria.json, pre-brief) and local mode
(snapshots, the local diff, the REVIEW BRIEF), with jira-formats' scope module
and the work rulesets as review-pr and pickup-issue pass them."""

import json
import os
import subprocess
import sys
import unittest
from unittest import mock

import support

sys.path.insert(0, str(support.SKILLS / "shared" / "review-checks" / "scripts"))
sys.path.insert(0, str(support.SKILLS / "work" / "jira-formats" / "scripts"))
import jira_review_scope as scope  # noqa: E402
import review_brief as rb  # noqa: E402
import review_rules  # noqa: E402

SCRIPT = support.SKILLS / "shared" / "review-checks" / "scripts" / "review_brief.py"
SCOPE = support.SKILLS / "work" / "jira-formats" / "scripts" / "jira_review_scope.py"
RULESETS = "shared-ruleset,team-ruleset"
RULES = review_rules.Rules(RULESETS.split(","))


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
                                 "--repo", str(repo), "--out", str(out), "--scope", str(SCOPE), "--rulesets", RULESETS], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("6 criteria rows · layers: spring-boot, oracle-sql", result.stdout)
        crit = json.loads((out / "criteria.json").read_text())
        self.assertEqual(crit["rows"][0]["id"], "TR-1")
        text = (out / "pre-brief.md").read_text()
        self.assertIn("# PRE-REVIEW BRIEF · FAC-413", text)
        self.assertIn("**AC-2** (FAC-412 · Acceptance criterion FAC-421 · elsewhere: delivered by FAC-414)", text)
        self.assertIn("### File: shared-ruleset/spring-boot.md", text)
        self.assertIn("### File: team-ruleset/all-layers.md", text)
        self.assertIn("### File: shared-ruleset/categories.md", text)
        self.assertNotIn("angular.md", text)
        self.assertIn("a temporary claim on a room", text)
        self.assertIn("← this pickup", text)
        self.assertNotIn("## Diff", text)

    def test_rebuild_from_given_criteria_and_layers_keeps_criteria_json(self):
        (self.tmp / "issue.json").write_text(json.dumps(support.sample_issue()))
        out = self.tmp / "rec"
        out.mkdir()
        crit = scope.extract_criteria(support.sample_issue(), "FAC-413")
        crit["rows"][4]["scope"], crit["rows"][4]["reason"] = "na", "not touched"
        (out / "criteria.json").write_text(json.dumps(crit))
        result = subprocess.run([sys.executable, str(SCRIPT), "--pre", "--issue", str(self.tmp / "issue.json"), "--key", "FAC-413",
                                 "--criteria", str(out / "criteria.json"), "--layers", "angular,testing", "--out", str(out),
                                 "--scope", str(SCOPE), "--rulesets", RULESETS],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        text = (out / "pre-brief.md").read_text()
        self.assertIn("### File: shared-ruleset/angular.md", text)
        self.assertIn("### File: team-ruleset/angular.md", text)
        self.assertNotIn("spring-boot.md", text)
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
        files = {f["path"]: f for f in rb.local_files(RULES, self.wt, self.base, tree)}
        self.assertEqual(set(files), {"src/Keep.java", "src/New.java", "src/Old.java", "package-lock.json"})
        self.assertEqual((files["src/New.java"]["change"], files["src/Old.java"]["change"]), ("ADD", "DELETE"))
        self.assertTrue(files["package-lock.json"]["generated"])
        added = [l for h in files["src/Keep.java"]["hunks"] for l in h["lines"] if l["type"] == "ADDED"]
        self.assertEqual([(l["new"], l["text"]) for l in added], [(3, "  int b;")])

    def test_brief_has_local_sections_and_the_diff(self):
        self.change_tree()
        tree = rb.snapshot_tree(self.wt)
        issue = support.sample_issue()
        crit = scope.extract_criteria(issue, "FAC-413")
        approach = {"summary": ["Adds the hold endpoint"], "paths": ["src/"], "layers": ["spring-boot"],
                    "test_seams": [{"seam": "POST /holds", "catches": "status and body", "misses": "the UI"}],
                    "no_tdd": [{"criteria": ["TC-2"], "reason": "manual", "check": "curl"}], "verify": [{"name": "t", "cmd": "true"}]}
        trace = {"choices": [{"choice": "UUID ids", "alternative": "sequence", "reason": "matches rooms", "cite": "FAC-412 · Technical requirements"}]}
        text = rb.local_brief(scope, RULES, self.wt, self.base, tree, issue, "FAC-413", crit, approach, trace, 1)
        for part in ("# REVIEW BRIEF · FAC-413 round 1", f"Snapshot tree: `{tree}`", "Mode: full", "Adds the hold endpoint",
                     "POST /holds · catches: status and body · misses: the UI", "TC-2 · manual · check: curl",
                     "UUID ids · instead of: sequence", "**TR-1**", "### File: shared-ruleset/spring-boot.md", "### src/New.java (ADD)",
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
                   "F2": {"route": "user", "rule": "3", "resolution": "accepted", "resolution_note": "follow-up FAC-440"}}
        rd = self.tmp / "rec" / "round-1"
        rd.mkdir(parents=True)
        (rd / "findings.json").write_text(json.dumps(findings))
        (rd / "routing.json").write_text(json.dumps(routing))
        approach = {"summary": [], "paths": ["src/"], "layers": [], "verify": []}
        text = rb.local_brief(scope, RULES, self.wt, self.base, tree2, support.sample_issue(), "FAC-413",
                              scope.extract_criteria(support.sample_issue(), "FAC-413"), approach, {}, 2, rb.previous_from([rd]), tree1)
        self.assertIn("Mode: rereview", text)
        self.assertIn("- F1 · block · open · src/New.java:1 · No test for expiry · routed fix", text)
        self.assertIn("routed user (rule 3) · user: accepted, follow-up FAC-440", text)
        self.assertIn("New findings start at F3.", text)
        self.assertIn(f"`git diff {tree1[:12]} {tree2[:12]}`", text)
        self.assertIn("+class New { int c; }", text)

    def test_a_gone_snapshot_falls_back_to_a_full_rereview(self):
        tree = rb.snapshot_tree(self.wt)
        text = rb.local_brief(scope, RULES, self.wt, self.base, tree, support.sample_issue(), "FAC-413",
                              scope.extract_criteria(support.sample_issue(), "FAC-413"),
                              {"summary": [], "paths": [], "layers": []}, {}, 2, [], "0" * 40)
        self.assertIn("do a full re-review that keeps the IDs", text)


if __name__ == "__main__":
    unittest.main()
