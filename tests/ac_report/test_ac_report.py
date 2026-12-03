"""ac_report: grouping by the epic each criterion tests, the no-epic group
last, the Test column from "is tested by" links, paging, the rendered
table, and main's exits."""

import contextlib
import io
import unittest

import support
import firstmate_http

ac = support.load_script("work/ac-report/scripts/ac_report")


def other(key, kind, summary=""):
    return {"key": key, "fields": {"summary": summary, "issuetype": {"name": kind}}}


def tests_link(target):
    """This issue tests `target` (an outward Tests link)."""
    return {"type": {"name": "Tests"}, "outwardIssue": target}


def tested_by(source):
    """`source` tests this issue (an inward Tests link)."""
    return {"type": {"name": "Tests"}, "inwardIssue": source}


def criterion(key, parent, status="Documented", links=(), summary=None):
    return {"key": key, "fields": {"summary": summary or f"Should do {key}", "status": {"name": status},
                                   "parent": {"key": parent} if parent else None, "issuelinks": list(links)}}


class Client:
    """Serves the search POST in pages of `size`; records each request body."""

    def __init__(self, issues, size=2, fail=None):
        self.issues, self.size, self.fail, self.bodies = issues, size, fail, []
        self.base_url = "https://jira.test"

    def post(self, path, body):
        if self.fail:
            raise self.fail
        assert path == "rest/api/2/search"
        self.bodies.append(body)
        start = body["startAt"]
        return {"issues": self.issues[start:start + self.size], "total": len(self.issues)}

    def summary(self):
        return "fake"


EPIC_B = other("LDB-900", "Epic", "Course page criteria")
EPIC_A = other("LDB-50", "Epic", "Admin criteria")
ISSUES = [
    criterion("LDB-12", "LDB-3", links=[tests_link(EPIC_B)]),
    criterion("LDB-11", "LDB-9", "In Test Plan", [tests_link(EPIC_B), tested_by(other("LDB-70", "Test"))]),
    criterion("LDB-10", "LDB-9", links=[tests_link(EPIC_A), tests_link(EPIC_B)]),
    criterion("LDB-13", "LDB-1", "In Test Plan", [tested_by(other("LDB-81", "Test")), tested_by(other("LDB-8", "Test")),
                                                 tested_by(other("LDB-5", "Bug")),
                                                 {"type": {"name": "Relates"}, "outwardIssue": EPIC_A}]),
    criterion("LDB-14", None, summary="a | b"),
]


class GroupTest(unittest.TestCase):
    def setUp(self):
        self.groups = ac.group(ISSUES)

    def test_epics_by_key_then_the_no_epic_group(self):
        self.assertEqual([(k, t) for k, t, _ in self.groups],
                         [("LDB-50", "Admin criteria"), ("LDB-900", "Course page criteria"), (None, "")])

    def test_a_criterion_testing_two_epics_is_in_both(self):
        keys = {k: [r["key"] for r in rows] for k, _, rows in self.groups}
        self.assertEqual(keys["LDB-50"], ["LDB-10"])
        self.assertIn("LDB-10", keys["LDB-900"])

    def test_rows_sort_by_parent_then_key(self):
        rows = dict((k, rows) for k, _, rows in self.groups)["LDB-900"]
        self.assertEqual([(r["parent"], r["key"]) for r in rows],
                         [("LDB-3", "LDB-12"), ("LDB-9", "LDB-10"), ("LDB-9", "LDB-11")])

    def test_other_link_types_do_not_group(self):
        rows = dict((k, rows) for k, _, rows in self.groups)[None]
        self.assertEqual([r["key"] for r in rows], ["LDB-14", "LDB-13"])  # no parent sorts first

    def test_test_column_lists_only_tested_by_test_issues_in_key_order(self):
        rows = {r["key"]: r for _, _, rs in self.groups for r in rs}
        self.assertEqual(rows["LDB-13"]["tests"], ["LDB-8", "LDB-81"])
        self.assertEqual(rows["LDB-11"]["tests"], ["LDB-70"])
        self.assertEqual(rows["LDB-12"]["tests"], [])


class RenderTest(unittest.TestCase):
    def test_tables_and_escaping(self):
        text = ac.render("LDB", ac.group(ISSUES), len(ISSUES), "https://jira.test")
        self.assertIn("## [LDB-900](https://jira.test/browse/LDB-900) · Course page criteria", text)
        self.assertIn("## Not linked to an epic", text)
        self.assertIn("| [LDB-11](https://jira.test/browse/LDB-11) | Should do LDB-11 "
                      "| [LDB-9](https://jira.test/browse/LDB-9) | In Test Plan "
                      "| [LDB-70](https://jira.test/browse/LDB-70) |", text)
        self.assertIn("| [LDB-13](https://jira.test/browse/LDB-13) | Should do LDB-13 "
                      "| [LDB-1](https://jira.test/browse/LDB-1) | In Test Plan "
                      "| [LDB-8](https://jira.test/browse/LDB-8), [LDB-81](https://jira.test/browse/LDB-81) |", text)
        self.assertIn("| [LDB-14](https://jira.test/browse/LDB-14) | a \\| b |  | Documented |  |", text)
        self.assertLess(text.index("## [LDB-900]"), text.index("## Not linked"))


class MainTest(unittest.TestCase):
    def run_main(self, argv, client):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ac.main(argv, client)
        return code, out.getvalue(), err.getvalue()

    def test_pages_through_every_issue(self):
        client = Client(ISSUES, size=2)
        code, out, _ = self.run_main(["ldb"], client)
        self.assertEqual(code, 0)
        self.assertEqual([b["startAt"] for b in client.bodies], [0, 2, 4])
        self.assertEqual(client.bodies[0]["jql"],
                         'project = "LDB" AND issuetype = "Acceptance Criteria" ORDER BY key')
        self.assertIn("5 acceptance criteria in 3 groups.", out)

    def test_bad_arguments_exit_2(self):
        self.assertEqual(self.run_main([], Client([]))[0], 2)
        self.assertEqual(self.run_main(["LDB", "X"], Client([]))[0], 2)

    def test_jira_refusal_exits_4_with_its_message(self):
        error = firstmate_http.HttpError(400, "https://jira.test/rest/api/2/search",
                                         '{"errorMessages": ["The value \'NOPE\' does not exist"]}')
        code, out, err = self.run_main(["NOPE"], Client([], fail=error))
        self.assertEqual((code, out), (4, ""))
        self.assertIn("does not exist", err)


if __name__ == "__main__":
    unittest.main()
