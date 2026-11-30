"""Every pickup connector.json follows pickup-loop's CONTRACT.md: its slots,
paths, headings, commands, and values. pickup_connector.py holds the checks;
this test runs them on every pickup connector and proves each rule refuses
what it should. Planning-loop's checks skip pickup connectors."""

import copy
import unittest

import support

pc = support.load_script("shared/pickup-loop/scripts/pickup_connector.py")
planning = support.load_script("shared/planning-loop/scripts/connector.py")
JIRA = support.SKILLS / "work" / "pickup-jira-issue"
GITHUB = support.SKILLS / "personal" / "pickup-github-issue"


def problems_of(change):
    c = pc.Connector(JIRA)
    c.data = copy.deepcopy(c.data)
    change(c.data)
    c.name, c.slots = c.data.get("name"), c.data.get("slots", {})
    return c.problems()


class EveryConnector(unittest.TestCase):
    def test_every_pickup_connector_follows_the_contract(self):
        found = pc.every()
        self.assertIn(JIRA / "connector.json", found)
        self.assertIn(GITHUB / "connector.json", found)
        for path in found:
            with self.subTest(connector=path.parent.name):
                self.assertEqual(pc.Connector(path.parent).problems(), [])

    def test_contract_table_reads(self):
        slots = pc.contract()
        self.assertEqual(len(slots), 12)
        self.assertEqual(slots["feedback"], "optional")
        self.assertEqual(slots["revise"], "required")

    def test_the_loops_keep_to_their_own_connectors(self):
        self.assertNotIn(JIRA / "connector.json", planning.every())
        self.assertTrue(all(pc.is_pickup(p) for p in pc.every()))
        with self.assertRaises(planning.ConnectorError):
            planning.find("pickup-jira-issue")
        with self.assertRaises(pc.ConnectorError):
            pc.find("plan-jira-issues")


class Rules(unittest.TestCase):
    def assertProblem(self, change, text):
        found = problems_of(change)
        self.assertTrue(any(text in p for p in found), f"{text!r} not in {found}")

    def test_header(self):
        self.assertProblem(lambda d: d.update(loop="planning-loop"), "loop: must be 'pickup-loop'")
        self.assertProblem(lambda d: d.update(name="other"), "isn't the folder's name")
        self.assertProblem(lambda d: d.pop("tracker"), "tracker: needs")

    def test_slots_missing_unknown_and_waived(self):
        self.assertProblem(lambda d: d["slots"].pop("finish"), "finish: missing")
        self.assertProblem(lambda d: d["slots"].update(extra={"value": 1}), "extra: not a slot")
        self.assertProblem(lambda d: d["slots"].update(finish={"waive": "no"}), "finish: is required")
        self.assertProblem(lambda d: d["slots"].update(hitl={"waive": "a\nb"}), "one-line reason")
        self.assertProblem(lambda d: d["slots"].update(hitl={"waive": "x", "file": "SKILL.md"}), "waive stands alone")

    def test_files_runs_and_placeholders(self):
        self.assertProblem(lambda d: d["slots"]["finish"].update(file="SKILL.md#Nope"), "no heading 'Nope'")
        self.assertProblem(lambda d: d["slots"]["finish"].update(file="../x.md"), "must be connector-relative")
        self.assertProblem(lambda d: d["slots"]["intake"].update(run="nope {id}"), "no such script")
        self.assertProblem(lambda d: d["slots"]["intake"].update(run="jira_pickup_start {key}"), "uses {key}")
        self.assertProblem(lambda d: d["slots"]["intake"].pop("file"), "needs run (the intake command) and file")

    def test_values(self):
        self.assertProblem(lambda d: d["slots"]["id"]["value"].update(example="fac-1"), "doesn't match pattern")
        self.assertProblem(lambda d: d["slots"]["scope"]["value"].update(rulesets=["no-ruleset"]), "doesn't exist")
        self.assertProblem(lambda d: d["slots"]["scope"]["value"].update(module="x.txt"), "module must name")
        self.assertProblem(lambda d: d["slots"]["approach"].update(value="guess"), "grill or script")
        self.assertProblem(lambda d: d["slots"]["approach"].update(value="script"), "script needs run")
        self.assertProblem(lambda d: d["slots"]["stops"]["value"]["rules"].pop("4"), "missing rule 4")
        self.assertProblem(lambda d: d["slots"]["stops"]["value"]["rules"].update(cap="choice"), "always wait")
        self.assertProblem(lambda d: d["slots"]["stops"]["value"]["rules"].update({"3": "skip"}), "isn't one of")
        self.assertProblem(lambda d: d["slots"]["revise"]["value"].update(lint="~/.agents/skills/plan-jira-issues/scripts/jira_lint"),
                           "must take {file}")
        self.assertProblem(lambda d: d["slots"]["base_verify"].update(value="later"), "approve or intake")

    def test_id_alias(self):
        alias = {"pattern": "#?([0-9]+)", "id": "FAC-\\1", "example": "413"}
        self.assertEqual(problems_of(lambda d: d["slots"]["id"]["value"].update(alias=alias)), [])
        self.assertProblem(lambda d: d["slots"]["id"]["value"].update(alias={**alias, "id": "fac-\\1"}),
                           "doesn't become an id the pattern matches")
        self.assertProblem(lambda d: d["slots"]["id"]["value"].update(alias={"pattern": "("}), "needs pattern, id, and example")


class JiraValues(unittest.TestCase):
    def test_jira_connector_reads(self):
        c = pc.Connector.named("pickup-jira-issue")
        self.assertTrue(c.id_re.fullmatch("FAC-413"))
        self.assertEqual(c.rulesets(), ("shared-ruleset", "team-ruleset"))
        self.assertEqual(c.scope_module().name, "jira_review_scope.py")
        self.assertEqual(c.scope_file(), "~/.agents/skills/jira-formats/REVIEW-SCOPE.md")
        self.assertEqual({c.stop(r) for r in pc.RULES}, {"waiting"})
        self.assertFalse(c.flags())
        self.assertEqual(c.file_line("signoff"), "~/.agents/skills/pickup-jira-issue/SKILL.md#Sign-off")
        argv = c.command(c.value("revise")["lint"], file="/r/issue.md")
        self.assertTrue(argv[0].endswith("plan-jira-issues/scripts/jira_lint"))
        self.assertEqual(argv[1:], ["--file", "/r/issue.md"])


class GitHubValues(unittest.TestCase):
    def test_github_connector_reads(self):
        c = pc.Connector.named("pickup-github-issue")
        self.assertEqual([c.canonical(g) for g in ("issue-41", "41", "#41", "lead/recipes#41", "FAC-41")],
                         ["issue-41", "issue-41", "issue-41", "issue-41", None])
        self.assertEqual(c.rulesets(), ("shared-ruleset", "personal-ruleset"))
        self.assertEqual(c.scope_module().name, "gh_review_scope.py")
        self.assertEqual(c.scope_file(), "~/.agents/skills/github-formats/REVIEW-SCOPE.md")
        self.assertEqual({r: c.stop(r) for r in pc.RULES},
                         {"1": "waiting", "2": "waiting", "3": "choice", "4": "choice", "5": "proceed", "6": "choice",
                          "stuck": "waiting", "cap": "waiting"})
        self.assertTrue(c.flags())
        self.assertEqual((c.value("approach"), c.value("base_verify")), ("script", "intake"))
        argv = c.command(c.slots["feedback"]["run"], id="issue-41")
        self.assertTrue(argv[0].endswith("pickup-github-issue/scripts/gh_pickup_pr"))
        self.assertEqual(argv[1:], ["issue-41", "threads"])


if __name__ == "__main__":
    unittest.main()
