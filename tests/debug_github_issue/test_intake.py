"""gh_debug_intake against the fake gh, in a temp checkout whose origin is on
GitHub: each id form, text, a started issue (open pull request, issue-N
branch), the issue type, a pull request's number and URL, another repo, an
unknown number, and gh not signed in. The output is debug-loop's intake JSON
(its CONTRACT.md)."""

import json
import subprocess
import unittest

import support
from fakes.gh import FakeGh

SCRIPT = support.SKILLS / "personal" / "debug-github-issue" / "scripts" / "gh_debug_intake"
REPO = "lead/recipes"
KEYS = {"kind", "id", "url", "type", "status", "started", "assignee", "title", "text", "comments",
        "attachments", "parent"}


class Intake(support.GitRepoMixin, unittest.TestCase):
    def setUp(self):
        self.setup_tmp()
        self.fake = FakeGh(self.tmp / "fake")
        self.fake.add_repo(REPO)
        self.fake.add_issue(REPO, 41, "Archive drops the shopping items", body="1. Archive a recipe\n2. Items vanish",
                            assignees=["ann"], issue_type="Bug",
                            comments=[{"author": "ann", "at": "2026-11-30T10:02:41Z", "body": "Seen twice."}])
        self.fake.add_issue(REPO, 42, "Filter forgets its value")
        self.fake.add_issue(REPO, 43, "Search is slow", prs=[{"number": 57, "state": "OPEN", "isDraft": True}])
        self.fake.add_issue(REPO, 44, "Tags sort wrong", branches=["issue-44"])
        self.fake.add_issue(REPO, 45, "Export is empty", branches=["spike-export"],
                            prs=[{"number": 50, "state": "MERGED", "isDraft": False}])
        self.fake.add_pr(REPO, 57, head="issue-43")
        self.app = self.repo(self.tmp / "recipes", origin=f"git@github.com:{REPO}.git")

    def run_intake(self, *args):
        result = subprocess.run([str(SCRIPT), *args], cwd=self.app, env=self.fake.env,
                                capture_output=True, text=True)
        return result.returncode, result.stdout, result.stderr

    def test_an_issue(self):
        code, out, _ = self.run_intake("#41")
        self.assertEqual(code, 0)
        got = json.loads(out)
        self.assertEqual(set(got), KEYS)
        self.assertEqual((got["kind"], got["id"], got["type"], got["status"]), ("issue", "#41", "Bug", "open"))
        self.assertFalse(got["started"])
        self.assertEqual(got["assignee"], "Ann")
        self.assertEqual(got["title"], "Archive drops the shopping items")
        self.assertEqual(got["text"], "1. Archive a recipe\n2. Items vanish")
        self.assertEqual(got["comments"], [{"author": "ann", "at": "2026-11-30T10:02", "text": "Seen twice."}])
        self.assertEqual((got["attachments"], got["parent"]), ([], None))
        self.assertEqual(got["url"], f"https://github.com/{REPO}/issues/41")

    def test_every_id_form_names_the_same_issue(self):
        for given in ("41", "#41", f"{REPO}#41", f"https://github.com/{REPO}/issues/41",
                      f"https://github.com/{REPO}/issues/41#issuecomment-1"):
            code, out, _ = self.run_intake(given)
            self.assertEqual((code, json.loads(out)["id"]), (0, "#41"), given)

    def test_text_is_not_an_id(self):
        for text in (["the", "archive", "drops", "items"], ["#41 is broken"]):
            code, out, _ = self.run_intake(*text)
            self.assertEqual((code, json.loads(out)), (0, {"kind": "text"}))
        self.assertEqual(self.fake.calls, [])

    def test_no_issue_type_is_issue_and_no_assignee_is_null(self):
        got = json.loads(self.run_intake("#42")[1])
        self.assertEqual((got["type"], got["assignee"], got["comments"]), ("issue", None, []))

    def test_an_open_pull_request_or_an_issue_branch_is_started(self):
        got = json.loads(self.run_intake("#43")[1])
        self.assertEqual((got["started"], got["status"]), (True, "open (pull request #57)"))
        got = json.loads(self.run_intake("#44")[1])
        self.assertEqual((got["started"], got["status"]), (True, "open (branch issue-44)"))

    def test_a_merged_pull_request_or_another_branch_is_not_started(self):
        got = json.loads(self.run_intake("#45")[1])
        self.assertEqual((got["started"], got["status"]), (False, "open"))

    def test_a_pull_request_is_not_an_issue(self):
        for given in ("#57", f"https://github.com/{REPO}/pull/57"):
            code, out, err = self.run_intake(given)
            self.assertEqual((code, out), (2, ""), given)
            self.assertIn("pull request", err)

    def test_an_unknown_number(self):
        code, out, err = self.run_intake("#99")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("#99", err)

    def test_another_repo_is_refused_before_github_is_asked(self):
        code, out, err = self.run_intake("ann/tools#3")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("run inside a checkout of ann/tools", err)
        self.assertEqual(self.fake.calls, [])

    def test_outside_a_github_checkout(self):
        other = self.repo(self.tmp / "plain")
        result = subprocess.run([str(SCRIPT), "#41"], cwd=other, env=self.fake.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("origin remote", result.stderr)

    def test_github_unreachable_asks_for_the_text(self):
        (self.fake.bin / "gh").write_text("#!/bin/sh\necho 'error connecting to api.github.com' >&2\nexit 1\n")
        code, out, err = self.run_intake("#41")
        self.assertEqual((code, out), (3, ""))
        self.assertIn("paste #41's text", err)

    def test_read_only(self):
        self.run_intake("#41")
        self.assertTrue(all(c[:2] == ["api", "graphql"] for c in self.fake.calls))
        self.assertNotIn("mutation", json.dumps(self.fake.calls))


if __name__ == "__main__":
    unittest.main()
