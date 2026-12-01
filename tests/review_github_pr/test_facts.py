"""gh_review_facts, the facts module review-github-pr names: the index's
grouping rules checked top to bottom for reviewer and author (D5, D6), its
chips, and the guide header's chips and issue line, read from small PR
folders."""

import json
import pathlib
import tempfile
import unittest

import support

ri = support.load_script("shared/review-loop/scripts/render_index")
facts = support.load_script("personal/review-github-pr/scripts/gh_review_facts.py")
CONNECTOR = ri.review_connector.Connector.named("review-github-pr")
HEAD = "aaa111"
READY = {"checks": "SUCCESS", "merge_state": "CLEAN", "review_decision": None, "unresolved": 0, "approvals": 0,
         "changes_requested": False}
BLOCK = {"id": "F1", "severity": "block", "status": "open", "title": "x", "triggers": [], "locations": []}


def bundle(listing=None, keys=("ann/tools#3",), draft=False, reviewers=(), runner="lead"):
    return {"connector": "review-github-pr", "runner": runner,
            "issue": [{"repo": "ann/tools", "number": 3, "title": "Show a filter bar"}] if keys else [],
            "pr": {"id": 8, "url": "https://github.com/ann/tools/pull/8", "repo": "tools", "repo_path": "ann/tools",
                   "title": "Filter bar", "author": {"name": "ann", "display": "Ann"}, "draft": draft,
                   "branches": {"from": "issue-3", "to": "main"}, "head_commit": HEAD, "updated": "u1",
                   "issue_keys": list(keys), "reviewers": list(reviewers), "files": [], "threads": [],
                   "tracker": {"state": "OPEN", "listing": {**READY, **(listing or {})}}}}


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name) / "gh-pr-reviews"
        self.n = 0

    def pr(self, role="reviewer", listing=None, changes=None, route="full", reviewed=True, blocking=False, keys=("ann/tools#3",),
           draft=False):
        self.n += 1
        folder = self.root / f"ann-tools-{self.n}"
        folder.mkdir(parents=True)
        b = bundle(listing, keys, draft)
        (folder / "bundle.json").write_text(json.dumps(b))
        (folder / "state.json").write_text(json.dumps({"reviewed_commit": HEAD if reviewed else None, "updated": "u1",
                                                       "connector": "review-github-pr"}))
        if reviewed:
            (folder / "review.json").write_text(json.dumps({"findings": [BLOCK] if blocking else [], "criteria": []}))
        (folder / "run.json").write_text(json.dumps({
            "at": "2026-11-30T10:00", "route": route,
            "changes": {"new_commits": False, "new_messages_for_you": [], "new_tasks": 0, **(changes or {})},
            "listing": {"role": role, **READY, **(listing or {}), "updated": "u1"}}))
        return ri.Pr(folder, CONNECTOR)


class GroupTest(Base):
    def test_reviewer_rules_top_to_bottom(self):
        cases = [
            ("blocking finding", {"blocking": True}, "attention"),
            ("new commits", {"changes": {"new_commits": True}}, "attention"),
            ("new message for you", {"changes": {"new_messages_for_you": ["C1"]}}, "attention"),
            ("no linked issue", {"keys": (), "route": "skip", "reviewed": False}, "noissue"),
            ("everything green", {}, "ready"),
            ("no checks reported is green", {"listing": {"checks": "none"}}, "ready"),
            ("ready beats unchanged", {"route": "skip"}, "ready"),
            ("checks running", {"listing": {"checks": "PENDING"}}, "waiting"),
            ("checks failing", {"listing": {"checks": "FAILURE"}}, "waiting"),
            ("behind", {"listing": {"merge_state": "BEHIND"}}, "waiting"),
            ("changes requested", {"listing": {"review_decision": "CHANGES_REQUESTED"}}, "waiting"),
            ("review required", {"listing": {"review_decision": "REVIEW_REQUIRED"}}, "waiting"),
            ("unresolved thread", {"listing": {"unresolved": 1}}, "waiting"),
            ("draft", {"draft": True}, "waiting"),
            ("not reviewed", {"reviewed": False}, "waiting"),
            ("nothing changed, not ready", {"route": "skip", "listing": {"unresolved": 1}}, "unchanged"),
        ]
        for name, kw, expected in cases:
            with self.subTest(case=name):
                self.assertEqual(self.pr(**kw).group(), expected)

    def test_author_rules(self):
        cases = [
            ("blocking findings don't flag your own PR", {"blocking": True}, "waiting"),
            ("changes requested", {"listing": {"changes_requested": True}}, "attention"),
            ("unresolved thread", {"listing": {"unresolved": 2}}, "attention"),
            ("checks failing", {"listing": {"checks": "ERROR"}}, "attention"),
            ("conflicts", {"listing": {"merge_state": "DIRTY"}}, "attention"),
            ("ready", {}, "ready"),
        ]
        for name, kw, expected in cases:
            with self.subTest(case=name):
                self.assertEqual(self.pr(role="author", **kw).group(), expected)

    def test_groups_and_rules_line_up(self):
        self.assertEqual([g["id"] for g in facts.GROUPS], ["attention", "ready", "waiting", "noissue"])
        self.assertEqual([t for t, _ in facts.RULE_ROWS],
                         ["Needs your attention", "No linked issue", "Ready to merge", "No change", "Waiting"])


class ChipsTest(Base):
    def test_index_chips_in_reading_order(self):
        pr = self.pr(listing={"unresolved": 2, "changes_requested": True, "approvals": 1, "checks": "FAILURE",
                              "merge_state": "DIRTY"})
        self.assertEqual(facts.index_chips(pr), [("c-nb", "2 unresolved threads"), ("c-block", "Changes requested"),
                                                 ("c-met", "Approved by 1"), ("c-fail", "Checks failing"),
                                                 ("c-fail", "Conflicts with main")])
        self.assertEqual(facts.index_chips(self.pr(listing={"checks": "none", "merge_state": "UNKNOWN"})), [("c-other", "No checks")])
        self.assertEqual(facts.index_issue(self.pr()), "issue ann/tools#3")
        self.assertEqual(facts.index_issue(self.pr(keys=())), "")

    def test_guide_chips(self):
        people = [{"name": "bo", "display": "Bo", "status": "CHANGES_REQUESTED"},
                  {"name": "lead", "display": "Lead", "status": "APPROVED"}]
        b = bundle({"unresolved": 1, "merge_state": "BEHIND"}, reviewers=people)
        self.assertEqual(facts.chips(b), [("met", "Checks passed"), ("nonblock", "Behind main"),
                                          ("block", "Changes requested by Bo"), ("nonblock", "1 unresolved review thread"),
                                          ("other", "Approved by Lead · you approved")])
        b = bundle({"checks": "PENDING", "merge_state": "BLOCKED", "review_decision": "REVIEW_REQUIRED"})
        self.assertEqual(facts.chips(b), [("other", "Checks running"), ("nonblock", "Can't merge yet: branch protection"),
                                          ("nonblock", "Review required"), ("other", "No approvals yet")])

    def test_issue_header_and_no_subtasks(self):
        url = CONNECTOR.issue_url
        self.assertEqual(facts.issue_header(bundle(), url),
                         '<span>Issue <a href="https://github.com/ann/tools/issues/3" class="issue">ann/tools#3</a> Show a filter bar</span>')
        self.assertEqual(facts.issue_header(bundle(keys=()), url), "")
        self.assertIsNone(facts.subtask_label(bundle(), "ann/tools#3"))
