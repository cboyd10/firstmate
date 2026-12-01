"""review_bundle: an archive written before review-loop reads in the neutral
PR BUNDLE shape by alias, with nothing rewritten on disk (spec R7); a
thread's messages walk in reading order; and the check on what a
connector's fetch printed names every problem against CONTRACT.md."""

import copy
import json
import pathlib
import tempfile
import unittest

import support

rb = support.load_script("shared/review-loop/scripts/review_bundle.py")

OLD_PR = {
    "project": "FAC", "repo": "roombook", "id": 412, "url": "https://bb.test/pr/412", "title": "FAC-101 Holds",
    "jira_keys": ["FAC-101"], "description": "d", "author": {"name": "pat", "display": "Pat"}, "state": "OPEN",
    "draft": False, "from_branch": "feature/FAC-101", "to_branch": "develop", "head_commit": "h1",
    "updated": 5, "comment_count": 2, "open_task_count": 1, "reviewers": [],
    "build": {"state": "SUCCESSFUL"}, "merge": {"state": "ok", "can_merge": True},
    "clone": None, "diff_truncated": False, "files": [],
    "threads": [{"id": 10, "kind": "task", "state": "RESOLVED", "severity": "BLOCKER", "file": "src/A.java",
                 "line": 12, "line_type": "REMOVED", "file_type": "FROM", "orphaned": True,
                 "author": "Sam", "author_name": "sam", "created": "2026-01-01T09:00", "text": "why?",
                 "replies": [{"id": 11, "author": "Pat", "author_name": "pat", "created": "2026-01-01T10:00",
                              "text": "fixed", "replies": []}]},
                {"id": 12, "kind": "comment", "state": "OPEN", "severity": "NORMAL", "file": None, "line": None,
                 "author": None, "author_name": None, "created": None, "text": "general", "replies": []}],
}


def new_thread(**over):
    return {"id": "1", "state": "open", "kind": "general", "file": None, "line": None, "side": "new",
            "orphaned": False, "task": False,
            "messages": [{"id": "1", "author": {"name": "sam", "display": "Sam"}, "at": None, "text": "x",
                          "replies": [{"id": "2", "author": {"name": "pat", "display": "Pat"}, "at": None,
                                       "text": "y", "replies": []}]}], **over}


def fetched(**pr_over):
    pr = {"id": 1, "url": "u", "title": "t", "repo": "r", "repo_path": "P/r",
          "author": {"name": "a", "display": "A"}, "branches": {"from": "f", "to": "t"}, "head_commit": "h",
          "issue_keys": [], "files": [{"path": "a", "hunks": [{"lines": [{"type": "ADDED", "old": None, "new": 1,
                                                                        "text": "x"}]}]}],
          "threads": [new_thread()]}
    pr.update(pr_over)
    return {"runner": "me", "pr": pr, "issue": []}


class OldArchive(unittest.TestCase):
    def test_pr_fields_move_to_their_neutral_names(self):
        pr = rb.pr_aliases(copy.deepcopy(OLD_PR))
        self.assertEqual(pr["issue_keys"], ["FAC-101"])
        self.assertEqual(pr["branches"], {"from": "feature/FAC-101", "to": "develop"})
        self.assertEqual(pr["repo_path"], "FAC/roombook")
        self.assertEqual((pr["repo"], pr["id"], pr["comment_count"]), ("roombook", 412, 2))
        for gone in ("jira_keys", "from_branch", "to_branch", "project", "build", "merge", "state"):
            self.assertNotIn(gone, pr)

    def test_fields_the_loop_doesnt_read_move_under_tracker(self):
        tracker = rb.pr_aliases(copy.deepcopy(OLD_PR))["tracker"]
        self.assertEqual(tracker, {"project": "FAC", "state": "OPEN", "open_task_count": 1,
                                   "build": {"state": "SUCCESSFUL"}, "merge": {"state": "ok", "can_merge": True}})

    def test_old_threads_become_threads(self):
        task, general = rb.pr_aliases(copy.deepcopy(OLD_PR))["threads"]
        self.assertEqual({k: v for k, v in task.items() if k != "messages"}, {
            "id": "10", "state": "resolved", "kind": "inline", "file": "src/A.java", "line": 12, "side": "old",
            "orphaned": True, "task": True})
        self.assertEqual(task["messages"], [{
            "id": "10", "author": {"name": "sam", "display": "Sam"}, "at": "2026-01-01T09:00", "text": "why?",
            "replies": [{"id": "11", "author": {"name": "pat", "display": "Pat"}, "at": "2026-01-01T10:00",
                         "text": "fixed", "replies": []}]}])
        self.assertEqual((general["kind"], general["side"], general["task"], general["state"]),
                         ("general", "new", False, "open"))
        self.assertEqual(general["messages"][0]["author"], {"name": "", "display": "Unknown"})
        self.assertEqual(rb.thread_problems(task), [])
        self.assertEqual(rb.thread_problems(general), [])

    def test_bundle_jira_is_issue_and_source_goes(self):
        old = {"source": "bitbucket", "jira_base_url": "https://jira.test", "runner": "me",
               "jira": [{"key": "FAC-100"}], "pr": copy.deepcopy(OLD_PR)}
        new = rb.bundle_aliases(old)
        self.assertEqual(new["issue"], [{"key": "FAC-100"}])
        for gone in ("jira", "source", "jira_base_url"):
            self.assertNotIn(gone, new)
        self.assertIn("branches", new["pr"])
        self.assertIsNone(rb.bundle_aliases(None))

    def test_a_neutral_bundle_is_left_as_it_is(self):
        new = fetched()
        self.assertEqual(rb.bundle_aliases(copy.deepcopy(new)), new)

    def test_load_reads_through_the_aliases_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = pathlib.Path(tmp)
            raw = json.dumps({"source": "bitbucket", "jira": [], "pr": OLD_PR})
            (folder / "bundle.json").write_text(raw)
            self.assertEqual(rb.load(folder)["pr"]["issue_keys"], ["FAC-101"])
            self.assertEqual((folder / "bundle.json").read_text(), raw)
            self.assertIsNone(rb.load(folder / "missing"))

    def test_review_criterion_jira_is_subtask(self):
        review = {"criteria": [{"id": "TR-1", "jira": "FAC-102"}, {"id": "AC-1", "quote": "q"},
                               {"id": "TR-2", "jira": "FAC-103", "subtask": "FAC-104"}]}
        out = rb.review_aliases(review)
        self.assertEqual(out["criteria"][0], {"id": "TR-1", "subtask": "FAC-102"})
        self.assertEqual(out["criteria"][1], {"id": "AC-1", "quote": "q"})
        self.assertEqual(out["criteria"][2]["subtask"], "FAC-104")
        self.assertIsNone(rb.review_aliases(None))
        self.assertEqual(rb.review_aliases({"criteria": "bad"}), {"criteria": "bad"})


class Messages(unittest.TestCase):
    def test_reading_order_and_first(self):
        t = new_thread()
        t["messages"][0]["replies"][0]["replies"] = [{"id": "3", "author": {}, "text": "", "replies": []}]
        self.assertEqual([m["id"] for m in rb.messages(t)], ["1", "2", "3"])
        self.assertEqual(rb.first(t)["id"], "1")
        self.assertEqual(rb.first({}), {})

    def test_ids_compare_as_strings(self):
        self.assertEqual(rb.tid(9188), rb.tid("9188"))


class Problems(unittest.TestCase):
    def test_a_good_fetch_has_none(self):
        self.assertEqual(rb.problems(fetched()), [])

    def test_missing_pr_and_fields(self):
        self.assertEqual(rb.problems({"runner": "me"}), ["pr: missing"])
        self.assertEqual(rb.problems(None), ["pr: missing"])
        bundle = fetched()
        del bundle["pr"]["head_commit"], bundle["pr"]["branches"]
        self.assertEqual(rb.problems(bundle), ["pr.branches: missing", "pr.head_commit: missing"])

    def test_lists_must_be_lists(self):
        self.assertEqual(rb.problems(fetched(threads={"1": {}})), ["pr.threads: expected a list"])
        self.assertEqual(rb.problems(fetched(issue_keys="FAC-1")), ["pr.issue_keys: expected a list"])
        bundle = fetched()
        bundle["issue"] = {"key": "x"}
        self.assertEqual(rb.problems(bundle), ["issue: expected a list"])

    def test_line_types(self):
        bundle = fetched()
        bundle["pr"]["files"][0]["hunks"][0]["lines"][0]["type"] = "added"
        self.assertEqual(rb.problems(bundle),
                         ["pr.files[0].hunks[0].lines[0].type: 'added' is not one of ADDED, REMOVED, CONTEXT"])

    def test_thread_shape(self):
        bundle = fetched(threads=[new_thread(id=1, state="OPEN", kind="comment"),
                                  new_thread(kind="inline"), new_thread(side="left", messages=[]), "x"])
        self.assertEqual(rb.problems(bundle), [
            "pr.threads[0].id: expected a string",
            "pr.threads[0].state: 'OPEN' is not one of open, resolved",
            "pr.threads[0].kind: 'comment' is not one of inline, general",
            "pr.threads[1].file: an inline thread names its file",
            "pr.threads[2].side: 'left' is not old or new",
            "pr.threads[2].messages: a thread has at least one message",
            "pr.threads[3]: expected an object"])

    def test_message_ids_and_authors(self):
        t = new_thread()
        t["messages"][0]["replies"][0]["id"] = 2
        t["messages"][0]["author"] = "Sam"
        self.assertEqual(rb.thread_problems(t), ["messages: '1' needs a string id and an author object",
                                                 "messages: 2 needs a string id and an author object"])


if __name__ == "__main__":
    unittest.main()
