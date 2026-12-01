"""bitbucket_open_prs against FakeBitbucket: the PR summary fields, inbox
paging, and the CLI's two output shapes."""

import contextlib
import io
import json
import sys
import unittest
from unittest import mock

import support
from fakes.bitbucket import FakeBitbucket

open_prs = support.load_script("work/review-bitbucket-pr/scripts/bitbucket_open_prs")


class SummarizeTest(unittest.TestCase):
    def setUp(self):
        self.bb = FakeBitbucket()

    def only(self, role="reviewer"):
        prs = open_prs.list_inbox(self.bb, role)
        self.assertEqual(len(prs), 1)
        return prs[0]

    def test_every_documented_field(self):
        self.bb.add_pr(title="FAC-100 FAC-7 Holds (FAC-100)", author="pat", head="abc", draft=True,
                       reviewers=[("sam", "APPROVED"), ("lee", "NEEDS_WORK")], comment_count=4,
                       open_task_count=1, updated=123)
        pr = self.only()
        self.assertEqual(pr, {
            "role": "reviewer", "repo": "roombook", "repo_path": "FAC/roombook", "id": 412,
            "url": self.bb.url(), "title": "FAC-100 FAC-7 Holds (FAC-100)",
            "issue_keys": ["FAC-100", "FAC-7"], "author": {"name": "pat", "display": "Pat"},
            "draft": True, "branches": {"from": "feature/FAC-100", "to": "develop"}, "head_commit": "abc",
            "updated": 123, "comment_count": 4,
            "reviewers": [{"name": "sam", "display": "Sam", "status": "APPROVED"},
                          {"name": "lee", "display": "Lee", "status": "NEEDS_WORK"}],
            "tracker": {"open_task_count": 1, "listing": {"approvals": 1, "needs_work": True, "open_tasks": 1}}})

    def test_no_key_and_missing_counts_and_links(self):
        key = self.bb.add_pr(title="Bump deps")
        del self.bb.prs[key]["links"]
        pr = self.only()
        self.assertEqual((pr["issue_keys"], pr["comment_count"], pr["tracker"]["open_task_count"], pr["url"]), ([], 0, 0, ""))

    def test_a_key_is_two_or_more_uppercase_chars_dash_digits(self):
        self.bb.add_pr(title="fac-100 UTF-8 X-1 AB-12")
        self.assertEqual(self.only()["issue_keys"], ["UTF-8", "AB-12"])

    def test_author_falls_back_to_slug(self):
        key = self.bb.add_pr()
        self.bb.prs[key]["author"]["user"] = {"slug": "pslug"}
        self.assertEqual(self.only()["author"], {"name": "pslug", "display": ""})


class InboxTest(unittest.TestCase):
    def test_role_is_sent_uppercase_and_only_that_inbox_is_listed(self):
        bb = FakeBitbucket()
        bb.add_pr(id=1, role="REVIEWER")
        bb.add_pr(id=2, role="AUTHOR")
        self.assertEqual([p["id"] for p in open_prs.list_inbox(bb, "author")], [2])
        self.assertEqual(bb.requests[0][1]["role"], "AUTHOR")

    def test_follows_pages(self):
        bb = FakeBitbucket(max_page=2)
        for n in range(1, 6):
            bb.add_pr(id=n)
        self.assertEqual([p["id"] for p in open_prs.list_inbox(bb, "reviewer")], [1, 2, 3, 4, 5])
        self.assertEqual(bb.calls, 3)


class CliTest(unittest.TestCase):
    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(open_prs.firstmate_http, "bitbucket", lambda: self.bb), \
                mock.patch.object(sys, "argv", ["bitbucket_open_prs", *args]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            open_prs.main()
        return json.loads(out.getvalue()), err.getvalue()

    def setUp(self):
        self.bb = FakeBitbucket(username="me")
        self.bb.add_pr(id=1, title="FAC-1 a")
        self.bb.add_pr(id=2, title="no key")
        self.bb.add_pr(id=3, role="AUTHOR")

    def test_default_is_reviewer_array_with_stderr_summary(self):
        prs, err = self.run_main()
        self.assertEqual([p["id"] for p in prs], [1, 2])
        self.assertIn("2 open PRs as reviewer; 1 with a Jira key; runner me; 1 bitbucket calls", err)

    def test_with_meta_wraps_with_runner_at_no_extra_call(self):
        result, _ = self.run_main("--role", "author", "--with-meta")
        self.assertEqual(result["runner"], "me")
        self.assertEqual([p["id"] for p in result["prs"]], [3])
        self.assertEqual(self.bb.calls, 1)

    def test_inbox_lists_both_roles_with_the_runner(self):
        result, err = self.run_main("--inbox")
        self.assertEqual((result["runner"], [(p["id"], p["role"]) for p in result["prs"]]),
                         ("me", [(1, "reviewer"), (2, "reviewer"), (3, "author")]))
        self.assertIn("3 open PRs as reviewer and author", err)


if __name__ == "__main__":
    unittest.main()
