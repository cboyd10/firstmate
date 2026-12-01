"""atlassian-client's bitbucket_threads: a PR's activities read as the
contract's THREADs (review-loop CONTRACT.md): anchors, tasks, nested replies,
string ids, which activities count, and the two counts."""

import unittest

import support  # noqa: F401
import bitbucket_threads as bt
from fakes.bitbucket import FakeBitbucket


class ThreadsTest(unittest.TestCase):
    def setUp(self):
        self.bb = FakeBitbucket()
        self.pr = self.bb.add_pr()

    def threads(self):
        return bt.threads(self.bb.activities[self.pr])

    def test_inline_thread_with_nested_replies(self):
        inner = self.bb.comment(12, "ok", author="sam", created=3_000)
        reply = self.bb.comment(11, "fixed", author="pat", created=2_000, replies=[inner])
        self.bb.add_thread(self.pr, self.bb.comment(10, "**why?**", created=1_000, replies=[reply]),
                           path="src/A.java", line=12, file_type="FROM", orphaned=True)
        [thread] = self.threads()
        message = thread["messages"][0]
        self.assertEqual({k: v for k, v in thread.items() if k != "messages"}, {
            "id": "10", "state": "open", "kind": "inline", "file": "src/A.java", "line": 12,
            "side": "old", "orphaned": True, "task": False})
        self.assertEqual(len(thread["messages"]), 1)
        self.assertEqual({k: v for k, v in message.items() if k not in ("at", "replies")},
                         {"id": "10", "author": {"name": "sam", "display": "Sam"}, "text": "**why?**"})
        self.assertRegex(message["at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d$")
        self.assertEqual([r["id"] for r in message["replies"]], ["11"])
        self.assertEqual(message["replies"][0]["replies"][0]["id"], "12")

    def test_general_thread_has_no_anchor_and_new_side(self):
        self.bb.add_thread(self.pr, self.bb.comment(1, "general"))
        [thread] = self.threads()
        self.assertEqual((thread["kind"], thread["file"], thread["line"], thread["side"], thread["orphaned"]),
                         ("general", None, None, "new", False))

    def test_blocker_is_a_task_and_missing_author_is_unknown(self):
        comment = self.bb.comment(1, "do it", severity="BLOCKER", state="RESOLVED")
        comment["author"] = None
        self.bb.add_thread(self.pr, comment)
        [thread] = self.threads()
        self.assertEqual((thread["task"], thread["state"], thread["messages"][0]["author"]),
                         (True, "resolved", {"name": "", "display": "Unknown"}))

    def test_only_added_comments_count_sorted_by_creation(self):
        self.bb.add_thread(self.pr, self.bb.comment(1, "late", created=3_000))
        self.bb.add_thread(self.pr, self.bb.comment(2, "edit", created=1_000), comment_action="EDITED")
        self.bb.add_thread(self.pr, self.bb.comment(3, "gone", created=1_000), comment_action="DELETED")
        self.bb.add_thread(self.pr, self.bb.comment(4, "approve"), action="APPROVED")
        self.bb.add_thread(self.pr, self.bb.comment(5, "early", created=2_000), comment_action=None)
        self.assertEqual([t["id"] for t in self.threads()], ["5", "1"])

    def test_counts(self):
        reply = self.bb.comment(2, "r", replies=[self.bb.comment(3, "rr")])
        self.bb.add_thread(self.pr, self.bb.comment(1, "c", replies=[reply]))
        self.bb.add_thread(self.pr, self.bb.comment(4, "task", severity="BLOCKER"))
        self.bb.add_thread(self.pr, self.bb.comment(5, "done", severity="BLOCKER", state="RESOLVED"))
        found = self.threads()
        self.assertEqual((bt.count(found), bt.open_tasks(found)), (5, 1))


if __name__ == "__main__":
    unittest.main()
