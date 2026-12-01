"""jira_debug_intake against the fake Jira: a key, text, a started issue, a
sub-task with its parent, an unknown key, and Jira unreachable. The output
is debug-loop's intake JSON (its CONTRACT.md)."""

import contextlib
import io
import json
import os
import unittest
from unittest import mock

import support
from fakes.jira import FakeJira, unreachable

import firstmate_http

intake = support.load_script("work/debug-jira-issue/scripts/jira_debug_intake")
KEYS = {"kind", "id", "url", "type", "status", "started", "assignee", "title", "text", "comments",
        "attachments", "parent"}


class Intake(support.GitRepoMixin, unittest.TestCase):
    def setUp(self):
        self.setup_tmp()
        env = {k: v for k, v in os.environ.items() if not k.startswith("FIRSTMATE_")}
        env |= {"FIRSTMATE_JIRA_CACHE_DIR": str(self.tmp / "cache"), "FIRSTMATE_JIRA_TOKEN": "t",
                "FIRSTMATE_JIRA_BASE_URL": "https://jira.test"}
        self.jira = FakeJira()
        self.jira.add("SEC-12", type="Bug", status="Open", summary="Export drops rows after 1000",
                      description="h3. Current behavior\n# Export 1500 rows\n# The file has 1000",
                      attachments=["export.csv"])
        self.jira.add("SEC-20", type="User Story", status="In Progress", summary="Holds")
        self.jira.add("SEC-21", type="Defect", status="Open", parent="SEC-20", summary="Hold saves twice",
                      description="Saving once makes two rows.")
        for p in (mock.patch.dict(os.environ, env, clear=True),
                  mock.patch.object(firstmate_http, "jira", lambda base_url=None: self.jira)):
            p.start()
            self.addCleanup(p.stop)

    def run_intake(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = intake.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_a_bug_key(self):
        code, out, _ = self.run_intake("sec-12")
        self.assertEqual(code, 0)
        got = json.loads(out)
        self.assertEqual(set(got), KEYS)
        self.assertEqual((got["kind"], got["id"], got["type"], got["status"]), ("issue", "SEC-12", "Bug", "Open"))
        self.assertFalse(got["started"])
        self.assertIsNone(got["assignee"])
        self.assertIsNone(got["parent"])
        self.assertEqual(got["title"], "Export drops rows after 1000")
        self.assertIn("h3. Current behavior", got["text"])
        self.assertIn("# The file has 1000", got["text"])
        self.assertEqual(got["attachments"], ["export.csv"])
        self.assertEqual(got["comments"], [])
        self.assertTrue(got["url"].endswith("/browse/SEC-12"))

    def test_text_is_not_an_id(self):
        for text in (["the", "export", "drops", "rows"], ["SEC-12 is broken"]):
            code, out, _ = self.run_intake(*text)
            self.assertEqual((code, json.loads(out)), (0, {"kind": "text"}))
        self.assertEqual(self.jira.calls, 0)

    def test_a_started_issue_is_flagged(self):
        got = json.loads(self.run_intake("SEC-20")[1])
        self.assertTrue(got["started"])

    def test_a_sub_task_names_its_parent(self):
        got = json.loads(self.run_intake("SEC-21")[1])
        self.assertEqual((got["id"], got["type"], got["parent"]), ("SEC-21", "Defect", "SEC-20"))
        self.assertEqual(got["text"], "Saving once makes two rows.")
        self.assertTrue(got["url"].endswith("/browse/SEC-21"))

    def test_an_unknown_key(self):
        code, out, err = self.run_intake("SEC-99")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("SEC-99 isn't in Jira", err)

    def test_jira_unreachable(self):
        self.jira.fail = unreachable()
        code, _, err = self.run_intake("SEC-12")
        self.assertEqual(code, 3)
        self.assertIn("paste SEC-12's text", err)


if __name__ == "__main__":
    unittest.main()
