"""Every debug connector.json follows debug-loop's CONTRACT.md: its slots,
paths, headings, commands, and values. debug_connector.py holds the checks;
this test runs them on every debug connector and proves each rule refuses
what it should. The other loops skip debug connectors, and debug skips
theirs."""

import copy
import unittest

import support

dc = support.load_script("shared/debug-loop/scripts/debug_connector.py")
planning = support.load_script("shared/planning-loop/scripts/connector.py")
pickup = support.load_script("shared/pickup-loop/scripts/pickup_connector.py")
review = support.load_script("shared/review-loop/scripts/review_connector.py")
JIRA = support.SKILLS / "work" / "debug-jira-issue"
GITHUB = support.SKILLS / "personal" / "debug-github-issue"


def problems_of(change):
    c = dc.Connector(JIRA)
    c.data = copy.deepcopy(c.data)
    change(c.data)
    c.name, c.slots = c.data.get("name"), c.data.get("slots", {})
    return c.problems()


class EveryConnector(unittest.TestCase):
    def test_every_debug_connector_follows_the_contract(self):
        found = dc.every()
        self.assertIn(JIRA / "connector.json", found)
        self.assertIn(GITHUB / "connector.json", found)
        for path in found:
            with self.subTest(connector=path.parent.name):
                self.assertEqual(dc.Connector(path.parent).problems(), [])

    def test_contract_table_reads(self):
        slots = dc.contract()
        self.assertEqual(list(slots), ["intake", "planning", "stack", "route", "evidence", "reply", "wording"])
        self.assertEqual([s for s, need in slots.items() if need == "optional"], ["stack", "route", "evidence"])

    def test_the_loops_keep_to_their_own_connectors(self):
        self.assertNotIn(JIRA / "connector.json", planning.every())
        self.assertNotIn(JIRA / "connector.json", pickup.every())
        self.assertNotIn(JIRA / "connector.json", review.every())
        for loop in (planning, pickup, review):
            self.assertNotIn(GITHUB / "connector.json", loop.every())
        self.assertTrue(all(dc.is_debug(p) for p in dc.every()))
        with self.assertRaises(planning.ConnectorError):
            planning.find("debug-jira-issue")
        with self.assertRaises(dc.ConnectorError):
            dc.find("plan-jira-issues")
        with self.assertRaises(dc.ConnectorError):
            dc.find("pickup-jira-issue")

    def test_intake_command_expands(self):
        argv = dc.Connector(JIRA).command("intake", input="SEC-12")
        self.assertTrue(argv[0].endswith("debug-jira-issue/scripts/jira_debug_intake"))
        self.assertEqual(argv[1:], ["SEC-12"])
        argv = dc.Connector(GITHUB).command("intake", input="#41")
        self.assertTrue(argv[0].endswith("debug-github-issue/scripts/gh_debug_intake"))
        self.assertEqual(argv[1:], ["#41"])


class Rules(unittest.TestCase):
    def assertProblem(self, change, text):
        found = problems_of(change)
        self.assertTrue(any(text in p for p in found), f"{text!r} not in {found}")

    def test_header(self):
        self.assertProblem(lambda d: d.update(loop="pickup-loop"), "loop: must be 'debug-loop'")
        self.assertProblem(lambda d: d.update(name="other"), "isn't the folder's name")
        self.assertProblem(lambda d: d.pop("tracker"), "tracker: needs")
        self.assertProblem(lambda d: d.update(contract=2), "contract: must be 1")

    def test_slots_missing_unknown_and_waived(self):
        self.assertProblem(lambda d: d["slots"].pop("reply"), "reply: missing")
        self.assertProblem(lambda d: d["slots"].update(extra={"value": 1}), "extra: not a slot")
        self.assertProblem(lambda d: d["slots"].update(reply={"waive": "no comments"}), "can't be waived")
        self.assertProblem(lambda d: d["slots"].update(stack={"waive": ""}), "one-line reason")
        self.assertProblem(lambda d: d["slots"].update(stack={"waive": "x", "file": "STACK.md"}), "waive stands alone")
        self.assertEqual(problems_of(lambda d: d["slots"].update(stack={"waive": "inferred from the repo"},
                                                                 route={"waive": "always planning"},
                                                                 evidence={"waive": "inferred from the repo"})), [])

    def test_files_and_headings(self):
        self.assertProblem(lambda d: d["slots"].update(stack={"file": "NOPE.md"}), "no such file")
        self.assertProblem(lambda d: d["slots"].update(reply={"file": "SKILL.md#Nope"}), "no heading 'Nope'")
        self.assertProblem(lambda d: d["slots"].update(stack={"file": "../x.md"}), "connector-relative")

    def test_intake(self):
        self.assertProblem(lambda d: d["slots"].update(intake={"run": "jira_debug_intake"}), "taking {input}")
        self.assertProblem(lambda d: d["slots"].update(intake={"run": "nope {input}"}), "no such script")
        self.assertProblem(lambda d: d["slots"].update(intake={"run": "jira_debug_intake {id}"}),
                           "the only placeholder is {input}")

    def test_planning_names_a_planning_connector(self):
        self.assertProblem(lambda d: d["slots"].update(planning={"value": "pickup-jira-issue"}),
                           "isn't a planning connector")
        self.assertProblem(lambda d: d["slots"].update(planning={"value": ""}), "must name the planning connector")

    def test_wording(self):
        self.assertProblem(lambda d: d["slots"]["wording"]["value"].pop("id_example"), "value needs id_example")
        self.assertProblem(lambda d: d["slots"]["wording"]["value"].update(command="/debug"),
                           "command must be /debug-jira-issue")


if __name__ == "__main__":
    unittest.main()
