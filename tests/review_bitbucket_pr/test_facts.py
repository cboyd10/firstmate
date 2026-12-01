"""bitbucket_review_facts, the facts module review-bitbucket-pr names: the
index's grouping rules checked top to bottom for reviewer and author, its
chips, and the guide header's chips, issue line, and sub-task labels, read
from PR folders built from the sample PR."""

import json
import unittest

import support
from review_loop.test_render_index import CONNECTOR, Base, ri

facts = support.load_script("work/review-bitbucket-pr/scripts/bitbucket_review_facts.py")
FIXTURE = support.FIXTURES / "review-pr" / "FAC-roombook-412"


class GroupTest(Base):
    def test_reviewer_rules_top_to_bottom(self):
        cases = [
            ("blocking finding not dismissed", {}, "attention"),
            ("new commits", {"blocking": False, "changes": {"new_commits": True}}, "attention"),
            ("new message for you", {"blocking": False, "changes": {"new_messages_for_you": [5]}}, "attention"),
            ("everything green", {"blocking": False}, "ready"),
            ("ready beats unchanged", {"blocking": False, "route": "skip"}, "ready"),
            ("no approval", {"blocking": False, "listing": {"approvals": 0}}, "waiting"),
            ("needs work", {"blocking": False, "listing": {"needs_work": True}}, "waiting"),
            ("open task", {"blocking": False, "listing": {"open_tasks": 1}}, "waiting"),
            ("build running", {"blocking": False, "build": {"state": "INPROGRESS"}}, "waiting"),
            ("merge veto", {"blocking": False, "merge": {"state": "ok", "can_merge": False, "conflicted": False, "vetoes": ["2 approvals"]}}, "waiting"),
            ("merge unknown", {"blocking": False, "merge": {"state": "unknown"}}, "waiting"),
            ("review of an older commit", {"blocking": False, "state": {"reviewed_commit": "a1b2c3d"}}, "waiting"),
            ("nothing changed, not ready", {"blocking": False, "route": "skip", "listing": {"approvals": 0}}, "unchanged"),
        ]
        for n, (name, kw, expected) in enumerate(cases):
            with self.subTest(case=name):
                self.assertEqual(self.group(name=f"FAC-roombook-{n}", **kw), expected)

    def test_author_rules(self):
        author = {"role": "author"}
        cases = [
            # Blocking findings don't flag the author's own PR, but ready still needs none.
            ("blocking findings: waiting, not attention", {}, "waiting"),
            ("new commits alone don't flag", {"changes": {"new_commits": True}, "blocking": False}, "ready"),
            ("needs work", {"listing": {**author, "needs_work": True}}, "attention"),
            ("open task", {"listing": {**author, "open_tasks": 2}}, "attention"),
            ("failing build", {"build": {"state": "FAILED"}}, "attention"),
            ("conflicts", {"merge": {"state": "ok", "can_merge": False, "conflicted": True}}, "attention"),
        ]
        for n, (name, kw, expected) in enumerate(cases):
            kw.setdefault("listing", author)
            with self.subTest(case=name):
                self.assertEqual(self.group(name=f"FAC-roombook-{n}", **kw), expected)

    def test_status_text(self):
        self.assertEqual(ri.Pr(self.pr_folder(name="a-b-1"), CONNECTOR).status(), "1 thing in the way")
        self.assertEqual(ri.Pr(self.pr_folder(name="a-b-2", blocking=False), CONNECTOR).status(), "Nothing blocks approval")
        folder = self.pr_folder(name="a-b-3")
        (folder / "review.json").unlink()
        self.assertEqual(ri.Pr(folder, CONNECTOR).status(), "Not reviewed yet")

    def test_a_fetched_run_without_a_finish_is_a_failed_review(self):
        pr = ri.Pr(self.pr_folder(state={"updated": 1}), CONNECTOR)
        self.assertTrue(pr.failed())
        self.assertIn(("c-fail", "Review failed this run; retried next run"), pr.chips())



class IndexChipsTest(Base):
    def chips(self, **kw):
        return ri.Pr(self.pr_folder(**kw), CONNECTOR).chips()

    def test_reading_order(self):
        got = self.chips(changes={"new_commits": True, "new_messages_for_you": ["1"], "new_tasks": 1},
                         listing={"open_tasks": 2, "needs_work": True})
        self.assertEqual([c for _, c in got], [
            "New commits", "1 new message for you", "1 new task", "2 open tasks", "1 blocking finding",
            "1 question · raise in person", "1 dismissed", "Needs work", "Approved by 1",
            "Build passed", "Can merge", "4 files · +43 −0"])

    def test_build_and_merge_states(self):
        for n, (build, merge, want) in enumerate([
                ({"state": "FAILED", "since": "2026-11-24T10:00"}, None, ("c-fail", "Build failing since Tue Nov 24, 10:00 AM")),
                ({"state": "INPROGRESS"}, None, ("c-other", "Build running")),
                ({"state": "none"}, None, ("c-other", "No build")),
                ({"state": "odd"}, None, ("c-other", "Build unknown")),
                (None, {"state": "ok", "conflicted": True}, ("c-fail", "Conflicts with master")),
                (None, {"state": "ok", "can_merge": False}, ("c-other", "Can't merge yet"))]):
            with self.subTest(want=want):
                self.assertIn(want, self.chips(name=f"FAC-roombook-{n}", build=build, merge=merge))


class GuideFactsTest(unittest.TestCase):
    def bundle(self, **pr):
        bundle = ri.review_bundle.bundle_aliases(json.loads((FIXTURE / "bundle.json").read_text()))
        bundle["pr"]["tracker"].update(pr)
        return bundle

    def test_header_chips(self):
        self.assertEqual(facts.chips(self.bundle()), [
            ("met", "Build passed · 2 of 2"), ("met", "No conflicts · can merge"), ("other", "Approved by Marcus Ortiz · you haven't approved")])
        got = facts.chips(self.bundle(build={"state": "FAILED", "since": "2026-11-24T10:00"}, merge={"state": "ok", "vetoes": ["2 approvals"]},
                                      open_task_count=2))
        self.assertEqual(got[:3], [("block", "Build failing since Nov 24, 10:00"), ("nonblock", "Can't merge yet: 2 approvals"),
                                   ("nonblock", "2 open tasks")])
        self.assertEqual(facts.chips(self.bundle(build=None, merge=None))[:2],
                         [("other", "Build state unknown"), ("other", "Merge check unknown")])

    def test_issue_header_and_sub_tasks(self):
        bundle = self.bundle()
        line = facts.issue_header(bundle, lambda key: f"https://j/{key}")
        self.assertIn('Task <a href="https://j/FAC-318" class="jira">FAC-318</a> (', line)
        self.assertIn('<a href="https://j/FAC-301" class="jira">FAC-301</a>', line)
        self.assertEqual(facts.issue_header({**bundle, "issue": []}, str), "")
        self.assertEqual(facts.subtask_label(bundle, "FAC-318"), next(
            s["summary"] for g in bundle["issue"][0]["subtasks"].values() for s in g if s["key"] == "FAC-318"))
        self.assertIsNone(facts.subtask_label(bundle, "FAC-999"))


if __name__ == "__main__":
    unittest.main()
