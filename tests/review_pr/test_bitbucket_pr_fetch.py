"""bitbucket_pr_fetch against FakeBitbucket: metadata, comment threads,
changed files with hunks, build and merge facts ("unknown" on failure, never
guessed), the six-call budget, and the CLI."""

import contextlib
import io
import json
import sys
import unittest
from unittest import mock

import support
import firstmate_http
from fakes.bitbucket import FakeBitbucket, lines

fetch_mod = support.load_script("work/review-pr/scripts/bitbucket_pr_fetch")


class Base(unittest.TestCase):
    def setUp(self):
        self.bb = FakeBitbucket()
        self.pr = self.bb.add_pr(title="FAC-100 Holds FAC-100", description="Adds holds", head="h1",
                                 reviewers=[("sam", "APPROVED")], comment_count=9, open_task_count=2)

    def fetch(self):
        return fetch_mod.fetch(self.bb.url(), self.bb)


class MetadataTest(Base):
    def test_metadata_fields(self):
        result = self.fetch()
        expected = {"project": "FAC", "repo": "roombook", "id": 412, "url": self.bb.url(),
                    "title": "FAC-100 Holds FAC-100", "jira_keys": ["FAC-100"], "description": "Adds holds",
                    "author": {"name": "pat", "display": "Pat"}, "state": "OPEN", "draft": False,
                    "from_branch": "feature/FAC-100", "to_branch": "develop", "head_commit": "h1",
                    "updated": 1_700_000_000_000, "comment_count": 9, "open_task_count": 2,
                    "reviewers": [{"name": "sam", "display": "Sam", "status": "APPROVED"}],
                    "clone": None, "diff_truncated": False, "threads": [], "files": []}
        self.assertEqual({k: result[k] for k in expected}, expected)

    def test_unparseable_url_exits_before_any_call(self):
        with self.assertRaises(SystemExit) as caught:
            fetch_mod.fetch("https://bitbucket.test/projects/FAC/repos/roombook/browse", self.bb)
        self.assertIn("Cannot parse PR URL", str(caught.exception))
        self.assertEqual(self.bb.calls, 0)

    def test_six_calls_for_a_one_page_pr(self):
        self.bb.add_build("h1", "SUCCESSFUL")
        self.fetch()
        self.assertEqual(self.bb.calls, 6)

    def test_paging_adds_calls(self):
        self.bb.max_page = 1
        for n in range(3):
            self.bb.add_thread(self.pr, self.bb.comment(n, "x"))
        self.assertEqual(len(self.fetch()["threads"]), 3)
        self.assertEqual(self.bb.calls, 8)

    def test_counts_fall_back_to_the_threads_when_the_pr_omits_them(self):
        self.bb.prs[self.pr]["properties"] = {}
        reply = self.bb.comment(2, "r", replies=[self.bb.comment(3, "rr")])
        self.bb.add_thread(self.pr, self.bb.comment(1, "c", replies=[reply]))
        self.bb.add_thread(self.pr, self.bb.comment(4, "task", severity="BLOCKER"))
        self.bb.add_thread(self.pr, self.bb.comment(5, "done task", severity="BLOCKER", state="RESOLVED"))
        result = self.fetch()
        self.assertEqual((result["comment_count"], result["open_task_count"]), (5, 1))


class ThreadTest(Base):
    def test_thread_fields_with_anchor_and_nested_replies(self):
        reply = self.bb.comment(11, "fixed", author="pat", created=2_000)
        self.bb.add_thread(self.pr, self.bb.comment(10, "**why?**", created=1_000, replies=[reply]),
                           path="src/A.java", line=12, line_type="ADDED", file_type="TO", orphaned=True)
        [thread] = self.fetch()["threads"]
        self.assertEqual({k: v for k, v in thread.items() if k not in ("created", "replies")}, {
            "id": 10, "kind": "comment", "state": "OPEN", "severity": "NORMAL", "file": "src/A.java",
            "line": 12, "line_type": "ADDED", "file_type": "TO", "orphaned": True,
            "author": "Sam", "author_name": "sam", "text": "**why?**"})
        self.assertEqual(thread["replies"][0]["id"], 11)
        self.assertEqual(thread["replies"][0]["author_name"], "pat")
        self.assertEqual(thread["replies"][0]["replies"], [])
        self.assertRegex(thread["created"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d$")

    def test_pr_level_thread_has_no_anchor(self):
        self.bb.add_thread(self.pr, self.bb.comment(1, "general"))
        [thread] = self.fetch()["threads"]
        self.assertEqual((thread["file"], thread["line"], thread["orphaned"]), (None, None, False))

    def test_blocker_is_a_task_and_missing_author_is_unknown(self):
        comment = self.bb.comment(1, "do it", severity="BLOCKER", state="RESOLVED")
        comment["author"] = None
        self.bb.add_thread(self.pr, comment)
        [thread] = self.fetch()["threads"]
        self.assertEqual((thread["kind"], thread["state"], thread["author"]), ("task", "RESOLVED", "Unknown"))

    def test_only_added_comments_count_sorted_by_creation(self):
        self.bb.add_thread(self.pr, self.bb.comment(1, "late", created=3_000))
        self.bb.add_thread(self.pr, self.bb.comment(2, "edit", created=1_000), comment_action="EDITED")
        self.bb.add_thread(self.pr, self.bb.comment(3, "gone", created=1_000), comment_action="DELETED")
        self.bb.add_thread(self.pr, self.bb.comment(4, "approve"), action="APPROVED")
        self.bb.add_thread(self.pr, self.bb.comment(5, "early", created=2_000), comment_action=None)
        self.assertEqual([t["id"] for t in self.fetch()["threads"]], [5, 1])


class FileTest(Base):
    def test_hunk_lines_carry_type_and_both_line_numbers(self):
        self.bb.add_file(self.pr, "src/A.java", hunks=[(10, 10, lines(
            ("CONTEXT", 10, 10, "a"), ("REMOVED", 11, None, "b"), ("ADDED", None, 11, "c"),
            ("ADDED", None, 12, "d")))])
        [f] = self.fetch()["files"]
        self.assertEqual({k: f[k] for k in ("path", "old_path", "change", "binary", "truncated", "generated")},
                         {"path": "src/A.java", "old_path": None, "change": "MODIFY", "binary": False,
                          "truncated": False, "generated": False})
        [hunk] = f["hunks"]
        self.assertEqual((hunk["old_start"], hunk["old_span"], hunk["new_start"], hunk["new_span"]), (10, 2, 10, 3))
        self.assertEqual(hunk["lines"], [
            {"type": "CONTEXT", "old": 10, "new": 10, "text": "a"},
            {"type": "REMOVED", "old": 11, "new": None, "text": "b"},
            {"type": "ADDED", "old": None, "new": 11, "text": "c"},
            {"type": "ADDED", "old": None, "new": 12, "text": "d"}])

    def test_rename_delete_binary_and_truncation(self):
        self.bb.add_file(self.pr, "new/B.java", type="MOVE", src_path="old/B.java")
        self.bb.add_file(self.pr, "gone.sql", type="DELETE", hunks=[(1, 0, lines(("REMOVED", 1, None, "x")))])
        self.bb.add_file(self.pr, "logo.png", type="ADD", binary=True)
        self.bb.add_file(self.pr, "big.ts", truncated=True)
        self.bb.diffs[self.pr]["truncated"] = True
        result = self.fetch()
        files = {f["path"]: f for f in result["files"]}
        self.assertEqual(files["new/B.java"]["old_path"], "old/B.java")
        self.assertEqual(files["gone.sql"]["hunks"][0]["lines"][0]["text"], "x")
        self.assertTrue(files["logo.png"]["binary"])
        self.assertTrue(files["big.ts"]["truncated"])
        self.assertTrue(result["diff_truncated"])

    def test_file_order_follows_changes(self):
        for path in ("b", "a", "c"):
            self.bb.add_file(self.pr, path)
        self.assertEqual([f["path"] for f in self.fetch()["files"]], ["b", "a", "c"])


class BuildTest(Base):
    def build(self):
        return self.fetch()["build"]

    def test_no_builds_is_none(self):
        self.assertEqual(self.build(), {"state": "none", "since": None, "url": None})

    def test_any_failure_wins_and_reports_the_latest_failure(self):
        self.bb.add_build("h1", "SUCCESSFUL", added=9_000, url="ok")
        self.bb.add_build("h1", "FAILED", added=1_000, url="f1")
        self.bb.add_build("h1", "FAILED", added=2_000, url="f2")
        self.bb.add_build("h1", "INPROGRESS", added=3_000, url="p")
        self.assertEqual((self.build()["state"], self.build()["url"]), ("FAILED", "f2"))

    def test_in_progress_beats_success(self):
        self.bb.add_build("h1", "SUCCESSFUL", added=9_000)
        self.bb.add_build("h1", "INPROGRESS", added=1_000, url="p")
        self.assertEqual(self.build()["state"], "INPROGRESS")

    def test_all_green_reports_the_latest(self):
        self.bb.add_build("h1", "SUCCESSFUL", added=1_000, url="old")
        self.bb.add_build("h1", "SUCCESSFUL", added=2_000, url="new")
        build = self.build()
        self.assertEqual((build["state"], build["url"]), ("SUCCESSFUL", "new"))
        self.assertRegex(build["since"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d$")

    def test_endpoint_failure_is_unknown_with_the_status(self):
        self.bb.fail("rest/build-status/1.0/commits/h1", 500)
        self.assertEqual(self.build(), {"state": "unknown", "since": None, "url": None, "error": "HTTP 500"})

    def test_no_head_commit_is_unknown_without_a_call(self):
        self.bb.prs[self.pr]["fromRef"]["latestCommit"] = ""
        self.assertEqual(self.build()["state"], "unknown")
        self.assertFalse(any(p.startswith("rest/build-status") for p, _ in self.bb.requests))


class MergeTest(Base):
    def test_merge_facts_and_veto_messages(self):
        self.bb.merges[self.pr] = {"canMerge": False, "conflicted": True, "vetoes": [
            {"summaryMessage": "Needs 2 approvals", "detailedMessage": "long"}, {"detailedMessage": "only detail"}, {}]}
        self.assertEqual(self.fetch()["merge"], {"can_merge": False, "conflicted": True, "state": "ok",
                                                 "vetoes": ["Needs 2 approvals", "only detail", ""]})

    def test_endpoint_failure_is_unknown_never_guessed(self):
        self.bb.fail(self.bb.pr_path(self.pr, "merge"), 409)
        self.assertEqual(self.fetch()["merge"], {"can_merge": None, "conflicted": None, "vetoes": [],
                                                 "state": "unknown", "error": "HTTP 409"})


class CliTest(Base):
    def run_main(self, *args):
        made = []

        def client(kind, base_url=None):
            made.append((kind, base_url))
            return self.bb

        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(fetch_mod.firstmate_http, "Client", client), \
                mock.patch.object(sys, "argv", ["bitbucket_pr_fetch", *args]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            fetch_mod.main()
        return json.loads(out.getvalue()), err.getvalue(), made

    def test_prints_json_and_summary_and_uses_the_url_host(self):
        self.bb.add_file(self.pr, "a", hunks=[(1, 1, lines(("ADDED", None, 1, "x")))])
        result, err, made = self.run_main(self.bb.url())
        self.assertEqual(result["id"], 412)
        self.assertEqual(made, [("bitbucket", "https://bitbucket.test")])
        self.assertIn("FAC/roombook#412: 1 files, 1 hunks, 0 threads, build none, merge ok; 6 bitbucket calls", err)

    def test_wrong_argument_count_exits_with_usage(self):
        for argv in ([], ["a", "b"]):
            with self.subTest(argv=argv), mock.patch.object(sys, "argv", ["bitbucket_pr_fetch", *argv]):
                with self.assertRaises(SystemExit) as caught:
                    fetch_mod.main()
                self.assertEqual(str(caught.exception), "Usage: bitbucket_pr_fetch PR-URL")


if __name__ == "__main__":
    unittest.main()
