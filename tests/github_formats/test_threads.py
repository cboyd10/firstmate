"""github-formats gh_threads: a pull request's review threads, PR comments,
and review bodies as review-loop's THREADs (CONTRACT.md, THREAD), read
through the fake gh as review-github-pr and pickup-github-issue read them."""

import os
import pathlib
import sys
import tempfile
import time
import unittest
from unittest import mock

import support
from fakes.gh import FakeGh

sys.path.insert(0, str(support.SKILLS / "personal" / "github-formats" / "scripts"))
import gh_threads  # noqa: E402

REPO = "ann/tools"


def thread(tid, *comments, path="src/a.py", line=5, resolved=False, **kw):
    return {"id": tid, "path": path, "line": line, "isResolved": resolved,
            "comments": [dict(c) for c in comments], **kw}


def said(author, body, at, cid=None):
    return {"author": author, "body": body, "at": at, **({"id": cid} if cid else {})}


class ThreadsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.fake = FakeGh(pathlib.Path(tmp.name), user="lead")
        self.fake.add_repo(REPO)
        self.addCleanup(time.tzset)  # runs after the patch stops: back to the real zone
        patch = mock.patch.dict(os.environ, {"PATH": self.fake.env["PATH"], "TZ": "UTC"})
        patch.start()
        self.addCleanup(patch.stop)
        time.tzset()  # GitHub's UTC times read as local; UTC here so expected values are fixed

    def threads(self, **pr):
        self.fake.add_pr(REPO, 8, head="fix", author="ann", **pr)
        return gh_threads.fetch(REPO, 8)

    def test_a_review_thread_is_inline_with_replies_nested_under_its_first_comment(self):
        [t] = self.threads(threads=[thread("PRRT_1", said("lead", "Rename this", "2026-11-30T10:00:00Z", "C1"),
                                           said("ann", "Done", "2026-11-30T11:30:00Z", "C2"))])
        self.assertEqual({k: t[k] for k in ("id", "state", "kind", "file", "line", "side", "orphaned", "task")},
                         {"id": "PRRT_1", "state": "open", "kind": "inline", "file": "src/a.py", "line": 5, "side": "new",
                          "orphaned": False, "task": False})
        [first] = t["messages"]
        self.assertEqual((first["id"], first["author"], first["at"], first["text"]),
                         ("C1", {"name": "lead", "display": "Lead"}, "2026-11-30T10:00", "Rename this"))
        self.assertEqual([(r["id"], r["text"], r["replies"]) for r in first["replies"]], [("C2", "Done", [])])
        self.assertEqual(gh_threads.count([t]), 2)

    def test_resolved_outdated_and_left_side(self):
        [t] = self.threads(threads=[thread("PRRT_2", said("lead", "x", "2026-11-30T10:00:00Z"), resolved=True, line=None,
                                           isOutdated=True, originalLine=9, diffSide="LEFT")])
        self.assertEqual((t["state"], t["orphaned"], t["side"], t["line"]), ("resolved", True, "old", 9))
        self.assertEqual(gh_threads.unresolved([t]), 0)

    def test_pr_comments_and_review_bodies_are_general_threads_oldest_first(self):
        got = self.threads(
            threads=[thread("PRRT_3", said("lead", "inline", "2026-11-30T12:00:00Z"))],
            comments=[said("ann", "Ready for a look", "2026-11-30T09:00:00Z", "IC_1")],
            reviews=[{"author": "lead", "state": "COMMENTED", "body": "Two notes", "at": "2026-11-30T12:05:00Z", "id": "PRR_1"},
                     {"author": "lead", "state": "APPROVED", "body": "", "at": "2026-11-30T13:00:00Z"}])
        self.assertEqual([(t["id"], t["kind"], t["state"], t["file"]) for t in got],
                         [("IC_1", "general", "open", None), ("PRRT_3", "inline", "open", "src/a.py"),
                          ("PRR_1", "general", "open", None)])
        self.assertEqual(gh_threads.unresolved(got), 1)

    def test_a_bot_and_a_deleted_account(self):
        [t] = self.threads(comments=[said("app/dependabot", "Bumped", "2026-11-30T09:00:00Z")])
        self.assertEqual(t["messages"][0]["author"], {"name": "dependabot", "display": "dependabot"})
        self.assertEqual(gh_threads.person(None), {"name": "ghost", "display": "ghost"})

    def test_no_pull_request_node_is_no_threads(self):
        self.assertEqual(gh_threads.parse(None), [])
        self.assertIsNone(gh_threads.iso(None))
