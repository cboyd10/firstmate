"""review-github-pr through review-loop end to end against the fake gh:
review_intake runs the connector's real inbox, fetch, and gone commands
(D5, D17: drafts, bots, no linked issue, routing, gone); then a review is
written, review_finish records it, and the guide and index carry GitHub's
links, facts, and groups."""

import contextlib
import functools
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import types
import unittest
from unittest import mock

import support
from fakes.gh import FakeGh

intake = support.load_script("shared/review-loop/scripts/review_intake")
finish = support.load_script("shared/review-loop/scripts/review_finish")
ri = support.load_script("shared/review-loop/scripts/render_index")
CONNECTOR = "review-github-pr"
DIFF = """diff --git a/src/filters.py b/src/filters.py
index 1111111..2222222 100644
--- a/src/filters.py
+++ b/src/filters.py
@@ -1,2 +1,3 @@
 def filters():
-    return []
+    bar = ["tag"]
+    return bar
"""
ISSUE_BODY = "## Required behavior\n\nThe filter bar shows tags.\n\n## Acceptance criteria\n\n- AC-1: The filter bar shows.\n"
URL = "https://github.com/ann/tools/pull/8"


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name)
        self.fake = FakeGh(self.tmp / "fake", user="lead")
        self.fake.add_repo("ann/tools").add_repo("lead/recipes")
        self.fake.add_issue("ann/tools", 3, "Show a filter bar", body=ISSUE_BODY, labels=["afk"])
        self.root = self.tmp / "fm" / "gh-pr-reviews"
        env = {k: v for k, v in os.environ.items() if not k.startswith(("FIRSTMATE_", "GIT_"))}
        env |= {"PATH": self.fake.env["PATH"], "FIRSTMATE_HOME": str(self.tmp / "fm"), "TZ": "UTC"}
        self.addCleanup(time.tzset)
        patch = mock.patch.dict(os.environ, env, clear=True)
        patch.start()
        self.addCleanup(patch.stop)
        time.tzset()

    def pr(self, number=8, **kw):
        fields = dict(head="issue-3", title="Filter bar", author="ann", review_requests=["lead"], diff=DIFF,
                      head_oid="aaa111", closing=["ann/tools#3"], checks=[{"name": "ci", "state": "pass"}],
                      body="Adds the filter bar. Closes #3.")
        self.fake.add_pr("ann/tools", number, **{**fields, **kw})

    def intake(self, *args):
        """review_intake in-process; the connector's commands run as real subprocesses, their stderr dropped."""
        out, err = io.StringIO(), io.StringIO()
        quiet = types.SimpleNamespace(run=functools.partial(subprocess.run, stderr=subprocess.DEVNULL), PIPE=subprocess.PIPE)
        with mock.patch.object(sys, "argv", ["review_intake", "--connector", CONNECTOR, *args]), \
                mock.patch.object(intake.review_connector, "subprocess", quiet), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            intake.main()
        return [line.split()[0] for line in out.getvalue().splitlines()], out.getvalue()

    def folder(self, number=8):
        return self.root / f"ann-tools-{number}"

    def load(self, name, number=8):
        return json.loads((self.folder(number) / name).read_text())


class IntakeTest(Base):
    def test_batch_skips_drafts_and_bots_lists_no_issue_prs_and_reviews_the_rest(self):
        self.pr()
        self.pr(9, head="wip", draft=True, closing=[])
        self.pr(10, head="deps", author="app/renovate", closing=[])
        self.pr(11, head="tidy", closing=[])
        routes, out = self.intake()
        self.assertEqual(routes, ["full", "skip", "skipped", "skipped"])
        self.assertIn("no linked issue", out)
        self.assertEqual([s["reason"] for s in json.loads((self.root / "last-run.json").read_text())["skipped"]], ["draft", "bot"])
        bundle = self.load("bundle.json")
        self.assertEqual((bundle["connector"], bundle["runner"], bundle["pr"]["issue_keys"]), (CONNECTOR, "lead", ["ann/tools#3"]))
        self.assertEqual(bundle["issue"][0]["linked"], "closing reference")
        brief = (self.folder() / "brief.md").read_text()
        for text in ("- Scope file: `~/.agents/skills/github-formats/REVIEW-SCOPE.md`",
                     "## Issue ann/tools#3 (OPEN, afk): Show a filter bar", "Linked by its closing reference.",
                     "Read `~/.agents/skills/review-github-pr/SKILL.md#Hygiene`", '2 +     bar = ["tag"]'):
            self.assertIn(text, brief)
        self.assertEqual(self.load("run.json", 11)["route"], "skip")
        self.assertFalse((self.folder(11) / "brief.md").exists())
        self.assertIn("No linked issue: Purpose and Coverage are omitted.",
                      intake.review_brief_pr.brief(intake.review_connector.Connector.named(CONNECTOR),
                                                   self.load("bundle.json", 11)["pr"], [], "reviewer", None, "diff only",
                                                   1, None, {}, None, None))

    def test_routing_on_head_and_comments_and_a_gone_lookup(self):
        self.pr()
        self.intake()
        state = {"reviewed_commit": "aaa111", "updated": self.load("bundle.json")["pr"]["updated"],
                 "comment_count": 0, "connector": CONNECTOR}
        (self.folder() / "state.json").write_text(json.dumps(state))
        self.assertEqual(self.intake()[0], ["skip"])
        self.fake.update_pr("ann/tools", 8, comments=[{"author": "ann", "body": "Ready again"}])
        self.assertEqual(self.intake()[0], ["comments"])
        self.assertTrue((self.folder() / "comments-brief.md").exists())
        self.fake.update_pr("ann/tools", 8, head_oid="bbb222")
        self.assertEqual(self.intake()[0], ["full"])
        self.assertTrue(self.load("run.json")["changes"]["new_commits"])
        self.fake.update_pr("ann/tools", 8, state="MERGED", closed_at="2026-11-30T16:00:00Z")
        self.intake()
        self.assertEqual(self.load("state.json")["gone"], {"state": "MERGED", "date": "2026-11-30T16:00"})

    def test_a_reviewed_pr_stays_in_the_inbox(self):
        self.pr(review_requests=[], reviews=[{"author": "lead", "state": "COMMENTED", "body": "One note"}])
        self.assertEqual(self.intake()[0], ["full"])

    def test_by_url_and_comments(self):
        self.pr(closing=[], head="tidy")
        self.assertEqual(self.intake(URL)[0], ["full"])
        self.assertIn("No linked issue", (self.folder() / "brief.md").read_text())
        self.assertEqual(self.intake("--comments", URL)[0], ["comments"])
        with self.assertRaises(SystemExit) as caught:
            self.intake("https://github.com/ann/tools/issues/8")
        self.assertIn("a GitHub PR URL looks like https://github.com/lead/recipes/pull/57", str(caught.exception))


class GuideTest(Base):
    def review(self):
        self.pr(threads=[{"id": "PRRT_1", "path": "src/filters.py", "line": 3, "isResolved": False,
                          "comments": [{"author": "lead", "body": "Name the list?"}]}])
        self.intake()
        folder = self.folder()
        (folder / "review.json").write_text(json.dumps({
            "purpose": [{"text": "Show tags in a filter bar.", "source": "ann/tools#3 · Required behavior"}],
            "issue_checks": {"what": {"pass": True, "source": "ann/tools#3 · Required behavior", "quote": "The filter bar shows tags."},
                             "why": {"pass": False, "gap": "The issue doesn't say why."},
                             "criteria": {"pass": True, "source": "ann/tools#3 · Acceptance criteria", "quote": "The filter bar shows."}},
            "criteria": [{"id": "AC-1", "type": "AC", "status": "met", "quote": "The filter bar shows.",
                          "source": "ann/tools#3 · Acceptance criteria", "code": [{"file": "src/filters.py", "line": 2}], "tests": []}],
            "files": {"src/filters.py": {"explain": "Returns the bar; see {ann/tools#3}.", "serves": ["AC-1"]}},
            "notes": [], "findings": [],
            "hygiene": [{"ok": True, "text": "Closes #3."}, {"ok": False, "text": "No how-to-test steps."}],
            "candidates": [], "commit": "aaa111", "mode": "full"}))
        (folder / "threads.json").write_text(json.dumps({"commit": "aaa111", "threads": {"PRRT_1": {
            "concerns": [], "label": "Open", "landed": "Still a bare name.", "card": "Name the list.", "verdict": "open"}}}))
        return folder

    def test_finish_records_it_and_the_guide_has_githubs_links_and_facts(self):
        folder = self.review()
        err = io.StringIO()
        with mock.patch.object(sys, "argv", ["review_finish", str(folder)]), contextlib.redirect_stderr(err), \
                contextlib.redirect_stdout(io.StringIO()):
            finish.main()
        state = self.load("state.json")
        self.assertEqual((state["connector"], state["reviewed_commit"]), (CONNECTOR, "aaa111"))
        page = (folder / "guide.html").read_text()
        sha = __import__("hashlib").sha256(b"src/filters.py").hexdigest()
        self.assertIn(f"{URL}/files#diff-{sha}", page)
        self.assertIn('class="issue" href="https://github.com/ann/tools/issues/3">ann/tools#3</a>.</p>', page)   # {ann/tools#3}
        self.assertRegex(page, r'Issue <a [^>]*href="https://github.com/ann/tools/issues/3" class="issue">ann/tools#3</a> Show a filter bar')
        for text in ("Checks passed", "No conflicts · can merge", "1 unresolved review thread", "Open in GitHub"):
            self.assertIn(text, page)
        self.assertNotIn("Bitbucket", page)
        self.assertNotIn("Jira", page)

    def test_the_index_groups_and_words(self):
        folder = self.review()
        with mock.patch.object(sys, "argv", ["review_finish", str(folder)]), contextlib.redirect_stderr(io.StringIO()), \
                contextlib.redirect_stdout(io.StringIO()):
            finish.main()
        self.pr(11, head="tidy", closing=[])
        self.intake()
        with mock.patch.object(sys, "argv", ["render_index", "--connector", CONNECTOR]), \
                contextlib.redirect_stdout(io.StringIO()):
            ri.main()
        page = (self.root / "index.html").read_text()
        self.assertIn("<title>GitHub PR reviews</title>", page)
        noissue = re.search(r'<section id="noissue"[^>]*>(.*?)</section>', page, re.S).group(1)
        self.assertIn("ann-tools-11/guide.html", noissue)
        self.assertNotIn("Bitbucket", page)
