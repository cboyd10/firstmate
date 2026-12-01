"""review-github-pr's gh_open_prs and gh_pr_fetch against the fake gh: the
inbox's three searches (D5, D17), bots, linked issues, the listing facts,
the diff parsed into the bundle's FILEs, the too-large fallback, the
linked issue records, the gone lookup, and both scripts run as the
connector's slots run them."""

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

import support
from fakes.gh import FakeGh

SCRIPTS = support.SKILLS / "personal" / "review-github-pr" / "scripts"
open_prs = support.load_script("personal/review-github-pr/scripts/gh_open_prs")
fetch_mod = support.load_script("personal/review-github-pr/scripts/gh_pr_fetch")
sys.path.insert(0, str(support.SKILLS / "shared" / "review-loop" / "scripts"))
import review_bundle  # noqa: E402

DIFF = """diff --git a/src/a.py b/src/a.py
index 1111111..2222222 100644
--- a/src/a.py
+++ b/src/a.py
@@ -1,4 +1,5 @@
 import os
-x = 1
+x = 2
+y = 3

 def f():
@@ -20 +21 @@ def g():
-    return 1
+    return 2
\\ No newline at end of file
diff --git a/docs/new file.md b/docs/new file.md
new file mode 100644
index 0000000..3333333
--- /dev/null
+++ b/docs/new file.md
@@ -0,0 +1,2 @@
+# New
+-- not a header
diff --git a/old.txt b/old.txt
deleted file mode 100644
index 4444444..0000000
--- a/old.txt
+++ /dev/null
@@ -1 +0,0 @@
-gone
diff --git a/lib/before.py b/lib/after.py
similarity index 90%
rename from lib/before.py
rename to lib/after.py
index 5555555..6666666 100644
--- a/lib/before.py
+++ b/lib/after.py
@@ -3 +3 @@
-a
+b
diff --git a/logo.png b/logo.png
new file mode 100644
index 0000000..7777777
Binary files /dev/null and b/logo.png differ
"""
ISSUE_BODY = "## Required behavior\n\nFilters work.\n\n## Acceptance criteria\n\n- AC-1: The filter bar shows.\n"


class GhBase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.fake = FakeGh(pathlib.Path(tmp.name), user="lead")
        self.fake.add_repo("lead/recipes").add_repo("ann/tools")
        self.fake.add_issue("lead/recipes", 41, "Add the filter bar", body=ISSUE_BODY, labels=["afk"])
        self.addCleanup(time.tzset)
        patch = mock.patch.dict(os.environ, {"PATH": self.fake.env["PATH"], "TZ": "UTC"})
        patch.start()
        self.addCleanup(patch.stop)
        time.tzset()

    def run_script(self, name, *args):
        return subprocess.run([str(SCRIPTS / name), *args], capture_output=True, text=True, env=os.environ.copy())


class InboxTest(GhBase):
    def test_requested_reviewed_and_authored_with_reviewers_first(self):
        self.fake.add_pr("ann/tools", 8, head="fix", author="ann", review_requests=["lead"], updated="2026-11-30T08:00:00Z")
        self.fake.add_pr("ann/tools", 9, head="more", author="ann", reviews=[{"author": "lead", "state": "APPROVED"}])
        self.fake.add_pr("lead/recipes", 57, head="issue-41", reviews=[{"author": "lead", "state": "COMMENTED"}])
        self.fake.add_pr("ann/tools", 10, head="other", author="ann")               # nothing to do with the runner
        self.fake.add_pr("ann/tools", 11, head="old", author="ann", review_requests=["lead"], state="MERGED")
        prs = open_prs.inbox("lead")
        self.assertEqual([(p["role"], p["repo_path"], p["id"]) for p in prs],
                         [("reviewer", "ann/tools", 8), ("reviewer", "ann/tools", 9), ("author", "lead/recipes", 57)])
        searches = [next(a for a in c if a.startswith("q=")) for c in self.fake.calls if c[:2] == ["api", "graphql"]]
        self.assertEqual(searches, ["q=is:pr is:open archived:false review-requested:lead",
                                    "q=is:pr is:open archived:false reviewed-by:lead -author:lead",
                                    "q=is:pr is:open archived:false author:lead"])

    def test_an_item_has_the_contract_fields(self):
        self.fake.add_pr("ann/tools", 8, head="issue-3", base="main", title="Fix it", author="ann", review_requests=["lead"],
                         head_oid="abc123", updated="2026-11-30T08:00:00Z", checks=[{"name": "ci", "state": "pass"}],
                         review_decision="REVIEW_REQUIRED", reviews=[{"author": "bo", "state": "CHANGES_REQUESTED"}],
                         threads=[{"id": "T1", "path": "a", "line": 1, "isResolved": False, "comments": [{"author": "bo", "body": "x"}]},
                                  {"id": "T2", "path": "a", "line": 2, "isResolved": True, "comments": [{"author": "bo", "body": "y"}]}],
                         comments=[{"author": "ann", "body": "ping"}])
        [item] = open_prs.inbox("lead")
        self.assertEqual({k: v for k, v in item.items() if k not in ("reviewers", "tracker")}, {
            "role": "reviewer", "url": "https://github.com/ann/tools/pull/8", "repo": "tools", "repo_path": "ann/tools",
            "id": 8, "title": "Fix it", "issue_keys": ["ann/tools#3"], "author": {"name": "ann", "display": "Ann"},
            "bot": False, "draft": False, "branches": {"from": "issue-3", "to": "main"}, "head_commit": "abc123",
            "updated": "2026-11-30T08:00:00Z", "comment_count": 3})
        self.assertEqual(item["reviewers"], [{"name": "lead", "display": "Lead", "status": "REQUESTED"},
                                             {"name": "bo", "display": "Bo", "status": "CHANGES_REQUESTED"}])
        self.assertEqual(item["tracker"], {"state": "OPEN", "listing": {
            "checks": "SUCCESS", "merge_state": "CLEAN", "review_decision": "REVIEW_REQUIRED", "unresolved": 1,
            "approvals": 0, "changes_requested": True}})

    def test_bots_and_linked_issues(self):
        self.fake.add_pr("ann/tools", 8, head="deps", author="app/dependabot", review_requests=["lead"])
        self.fake.add_pr("ann/tools", 9, head="issue-12-extra", author="ann", review_requests=["lead"],
                         closing=["lead/recipes#41", "lead/recipes#41"])
        self.fake.add_pr("ann/tools", 10, head="issue-12-extra", author="ann", review_requests=["lead"])
        bot, closing, none = open_prs.inbox("lead")
        self.assertEqual((bot["bot"], bot["author"]["name"]), (True, "dependabot"))
        self.assertEqual(closing["issue_keys"], ["lead/recipes#41"])
        self.assertEqual(none["issue_keys"], [])
        self.assertTrue(open_prs.lib.is_bot({"login": "renovate[bot]"}))

    def test_the_script_prints_the_inbox_and_stops_when_not_signed_in(self):
        self.fake.add_pr("ann/tools", 8, head="fix", author="ann", review_requests=["lead"])
        done = self.run_script("gh_open_prs", "--inbox")
        self.assertEqual(done.returncode, 0, done.stderr)
        out = json.loads(done.stdout)
        self.assertEqual((out["runner"], [p["id"] for p in out["prs"]]), ("lead", [8]))
        self.assertIn("1 open PRs as reviewer and author; 0 with a linked issue; runner lead.", done.stderr)
        self.fake.update(lambda s: s.update(signed_in=False))
        done = self.run_script("gh_open_prs", "--inbox")
        self.assertEqual(done.returncode, 1)
        self.assertIn("gh auth login", done.stderr)
        self.assertEqual(self.run_script("gh_open_prs").returncode, 1)


class DiffTest(unittest.TestCase):
    def test_files_hunks_and_line_numbers(self):
        a, new, old, moved, png = fetch_mod.diff_files(DIFF)
        self.assertEqual([(f["path"], f["old_path"], f["change"], f["binary"]) for f in (a, new, old, moved, png)],
                         [("src/a.py", None, "MODIFY", False), ("docs/new file.md", None, "ADD", False),
                          ("old.txt", None, "DELETE", False), ("lib/after.py", "lib/before.py", "MOVE", False),
                          ("logo.png", None, "ADD", True)])
        first, second = a["hunks"]
        self.assertEqual((first["old_start"], first["old_span"], first["new_start"], first["new_span"]), (1, 4, 1, 5))
        self.assertEqual([(l["type"], l["old"], l["new"], l["text"]) for l in first["lines"]], [
            ("CONTEXT", 1, 1, "import os"), ("REMOVED", 2, None, "x = 1"), ("ADDED", None, 2, "x = 2"),
            ("ADDED", None, 3, "y = 3"), ("CONTEXT", 3, 4, ""), ("CONTEXT", 4, 5, "def f():")])
        self.assertEqual((second["old_span"], second["new_span"]), (1, 1))
        self.assertEqual([(l["type"], l["old"], l["new"]) for l in second["lines"]], [("REMOVED", 20, None), ("ADDED", None, 21)])
        self.assertEqual([l["text"] for l in new["hunks"][0]["lines"]], ["# New", "-- not a header"])
        self.assertEqual(png["hunks"], [])
        self.assertTrue(all(not f["generated"] and not f["truncated"] for f in (a, new, old, moved, png)))

    def test_no_diff_is_no_files(self):
        self.assertEqual(fetch_mod.diff_files(""), [])


class FetchTest(GhBase):
    def pr(self, **kw):
        fields = dict(head="issue-41", title="Filter bar", body="What, why, how to test.", diff=DIFF, author="ann",
                      head_oid="abc123", closing=["lead/recipes#41"],
                      threads=[{"id": "T1", "path": "src/a.py", "line": 2, "isResolved": False,
                                "comments": [{"author": "lead", "body": "Why 2?"}]}])
        self.fake.add_pr("lead/recipes", 57, **{**fields, **kw})

    def test_the_bundle_parts(self):
        self.pr()
        got = fetch_mod.fetch("https://github.com/lead/recipes/pull/57")
        pr = got["pr"]
        self.assertEqual(review_bundle.problems({"runner": "lead", **got}), [])
        self.assertEqual((pr["id"], pr["repo_path"], pr["description"], pr["head_commit"], pr["clone"], pr["diff_truncated"]),
                         (57, "lead/recipes", "What, why, how to test.", "abc123", None, False))
        self.assertNotIn("role", pr)
        self.assertEqual([f["path"] for f in pr["files"]], ["src/a.py", "docs/new file.md", "old.txt", "lib/after.py", "logo.png"])
        self.assertEqual([t["id"] for t in pr["threads"]], ["T1"])
        self.assertEqual(pr["tracker"]["listing"]["unresolved"], 1)
        self.assertEqual(got["issue"], [{"repo": "lead/recipes", "number": 41, "title": "Add the filter bar", "body": ISSUE_BODY,
                                         "url": "https://github.com/lead/recipes/issues/41", "state": "OPEN", "labels": ["afk"],
                                         "linked": "closing reference"}])

    def test_by_branch_and_without_a_linked_issue(self):
        self.pr(closing=[])
        self.assertEqual(fetch_mod.fetch("https://github.com/lead/recipes/pull/57")["issue"][0]["linked"], "issue-N branch")
        self.fake.update_pr("lead/recipes", 57, head="filters")
        self.assertEqual(fetch_mod.fetch("https://github.com/lead/recipes/pull/57")["issue"], [])

    def test_a_diff_too_large_lists_the_files_without_hunks(self):
        self.pr(diff=None, files=[{"path": "a.py", "changeType": "MODIFIED"}, {"path": "b.py", "changeType": "RENAMED"}])
        pr = fetch_mod.fetch("https://github.com/lead/recipes/pull/57")["pr"]
        self.assertTrue(pr["diff_truncated"])
        self.assertEqual([(f["path"], f["change"], f["truncated"], f["hunks"]) for f in pr["files"]],
                         [("a.py", "MODIFY", True, []), ("b.py", "MOVE", True, [])])

    def test_gone(self):
        self.pr(state="MERGED", closed_at="2026-11-30T15:20:00Z")
        url = "https://github.com/lead/recipes/pull/57"
        self.assertEqual(fetch_mod.gone(url), {"state": "MERGED", "date": "2026-11-30T15:20"})
        self.fake.update_pr("lead/recipes", 57, state="OPEN", closed_at=None)
        self.assertEqual(fetch_mod.gone(url), {"state": "OPEN", "date": None})
        self.assertEqual(fetch_mod.gone("https://github.com/lead/recipes/pull/99"), {"state": "UNKNOWN", "date": None})

    def test_the_script_prints_the_fetch_part_and_gone(self):
        self.pr()
        done = self.run_script("gh_pr_fetch", "https://github.com/lead/recipes/pull/57")
        self.assertEqual(done.returncode, 0, done.stderr)
        out = json.loads(done.stdout)
        self.assertEqual((sorted(out), out["runner"]), (["issue", "pr", "runner"], "lead"))
        self.assertIn("lead/recipes#57: 5 files, 5 hunks, 1 threads, checks none, merge CLEAN, 1 linked issue.", done.stderr)
        done = self.run_script("gh_pr_fetch", "--gone", "https://github.com/lead/recipes/pull/57")
        self.assertEqual(json.loads(done.stdout)["state"], "OPEN")
        done = self.run_script("gh_pr_fetch", "https://github.com/lead/recipes/issues/57")
        self.assertEqual(done.returncode, 1)
        self.assertIn("Cannot parse PR URL", done.stderr)
        done = self.run_script("gh_pr_fetch", "https://github.com/lead/recipes/pull/99")
        self.assertEqual(done.returncode, 1)
        self.assertIn("no pull request lead/recipes#99", done.stderr)
