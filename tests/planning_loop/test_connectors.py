"""Every connector.json under skills/ follows CONTRACT.md's rules: its slots,
paths, headings, commands, ticket value, and bends. connector.py holds the checks; this test runs them on every
connector and proves each rule refuses what it should."""

import copy
import json
import unittest

import support

connector = support.load_script("shared/planning-loop/scripts/connector.py")
JIRA = support.SKILLS / "work" / "plan-jira-issues"
GITHUB = support.SKILLS / "personal" / "plan-github-issues"


def problems_of(change):
    """The Jira connector's problems after `change(data)` edits a copy of its connector.json."""
    c = connector.Connector(JIRA)
    c.data = copy.deepcopy(c.data)
    change(c.data)
    c.name, c.slots, c.bends = c.data.get("name"), c.data.get("slots", {}), c.data.get("bends", [])
    return c.problems()


class EveryConnector(unittest.TestCase):
    def test_every_connector_json_follows_the_contract(self):
        found = connector.every()
        self.assertIn(JIRA / "connector.json", found)
        self.assertIn(GITHUB / "connector.json", found)
        for path in found:
            with self.subTest(connector=path.parent.name):
                self.assertEqual(connector.Connector(path.parent).problems(), [])

    def test_contract_tables_read(self):
        c = connector.contract()
        self.assertEqual(len(c["slots"]), 26)
        self.assertEqual(c["slots"]["cold_read"], "optional")
        self.assertEqual(c["slots"]["ticket"], "required")
        self.assertEqual(c["slots"]["verify"], "required if outside")
        self.assertEqual(c["slots"]["defer"], "optional")
        self.assertEqual(c["slots"]["adopt"], "required if `defer`")
        self.assertNotIn("backlog", c["slots"])
        self.assertIn("write.front_end", c["defaults"])
        self.assertEqual(c["points"], ["session-start", "before-write", "before-draft", "before-sign-off",
                                       "after-release", "before-close"])

    def test_find_by_name(self):
        self.assertEqual(connector.find("plan-jira-issues"), JIRA)
        for name in ("plan-nothing", "../work", ""):
            with self.assertRaises(connector.ConnectorError):
                connector.find(name)


class Slots(unittest.TestCase):
    def test_missing_unknown_and_waived_required(self):
        def change(d):
            del d["slots"]["done_signal"]
            d["slots"]["extra"] = {"value": 1}
            d["slots"]["write"] = {"waive": "No."}
        p = problems_of(change)
        self.assertIn("done_signal: missing", p)
        self.assertIn("extra: not a slot in CONTRACT.md", p)
        self.assertIn("write: is required; it can't be waived", p)

    def test_outside_slots_follow_target_outside(self):
        waive = {"waive": "Tickets stay local."}
        self.assertIn("verify: is required; it can't be waived",
                      problems_of(lambda d: d["slots"].update(verify=waive)))
        self.assertEqual(problems_of(lambda d: (d["target"].update(outside=False), d["slots"].update(verify=waive))),
                         [])

    def test_adopt_follows_defer(self):
        waive = {"waive": "This target can't hold deferred issues."}
        self.assertIn("adopt: is required; it can't be waived",
                      problems_of(lambda d: d["slots"].update(adopt=waive)))
        self.assertEqual(problems_of(lambda d: d["slots"].update(defer=waive, adopt=waive)), [])

    def test_an_old_backlog_slot_is_refused(self):
        self.assertIn("backlog: not a slot in CONTRACT.md",
                      problems_of(lambda d: d["slots"].update(backlog={"file": "RELEASE.md#Defer"})))

    def test_waive_needs_a_one_line_reason_and_stands_alone(self):
        p = problems_of(lambda d: d["slots"].update(defer={"waive": "two\nlines", "file": "RELEASE.md"}))
        self.assertIn("defer: waive needs a one-line reason", p)
        self.assertIn("defer: waive stands alone", p)

    def test_fills_and_pairs(self):
        p = problems_of(lambda d: d["slots"].update(
            sources={}, write={"skill": "jira-formats", "file": "WRITE.md"}, checklist={"file": "x.md", "y": 1}))
        self.assertIn("sources: needs file, run, skill, or value", p)
        self.assertIn("write: may pair file with run or value only, not file + skill", p)
        self.assertIn("checklist: unknown key 'y'", p)

    def test_files_and_headings(self):
        p = problems_of(lambda d: d["slots"].update(
            identity={"file": "RELEASE.md#No such heading"}, done_signal={"file": "../RELEASE.md"},
            defer={"file": "~/.agents/skills/code-breakdown/NOPE.md"}))
        self.assertIn("identity: file 'RELEASE.md#No such heading': no heading 'No such heading' in RELEASE.md", p)
        self.assertIn("done_signal: file '../RELEASE.md' must be connector-relative or ~/.agents/skills/<skill>/FILE",
                      p)
        self.assertIn("defer: file '~/.agents/skills/code-breakdown/NOPE.md': no such file", p)

    def test_runs_and_placeholders(self):
        p = problems_of(lambda d: d["slots"].update(
            lint={"run": "jira_lint {effort} {num}"}, intake={"run": "nope_intake {effort}"},
            status={"run": "bin/jira_intake {ids}"}))
        self.assertIn("lint: run uses {num}; the placeholders are effort, file, id, ids, n, nums", p)
        self.assertIn("intake: run 'nope_intake': no such script", p)
        self.assertIn("status: run 'bin/jira_intake' must be a script in scripts/ or ~/.agents/skills/<skill>/...", p)

    def test_ticket_value(self):
        p = problems_of(lambda d: d["slots"]["ticket"]["value"].update(
            id_pattern="[A-Z]+-[0-9]+", id_example="sec-12", write_first=["spike"]))
        self.assertIn("ticket: id_example 'sec-12' doesn't match id_pattern", p)
        self.assertIn("ticket: write_first kind 'spike' isn't in kinds", p)
        p = problems_of(lambda d: d["slots"]["ticket"]["value"].update(id_pattern="(", map_heading=""))
        self.assertTrue(any(x.startswith("ticket: id_pattern doesn't compile") for x in p), p)
        self.assertIn("ticket: value needs map_heading", p)

    def test_cold_read_value(self):
        good = {"file": "WRITE.md", "value": {"match": {"files": "Files to change"}, "on_mismatch": "flag"}}
        self.assertEqual(problems_of(lambda d: d["slots"].update(cold_read=good)), [])
        p = problems_of(lambda d: d["slots"].update(cold_read={"file": "WRITE.md", "value": {
            "match": {"steps": "Steps", "files": ""}, "on_mismatch": "warn", "extra": 1}}))
        self.assertIn("cold_read: match field 'steps' isn't one of files, test_seams", p)
        self.assertIn("cold_read: match 'files' needs a ticket section name", p)
        self.assertIn("cold_read: on_mismatch must be fail or flag", p)
        self.assertIn("cold_read: unknown key 'extra' in value", p)

    def test_header_fields(self):
        p = problems_of(lambda d: d.update(contract=2, name="plan-other", target={"name": "Jira"}))
        self.assertIn("contract: must be 1", p)
        self.assertIn("name: 'plan-other' isn't the folder's name 'plan-jira-issues'", p)
        self.assertIn("target: needs a name and outside (true or false)", p)


class Bends(unittest.TestCase):
    def bend(self, **bend):
        return problems_of(lambda d: d.update(bends=[bend]))

    def test_good_bends(self):
        self.assertEqual(self.bend(kind="waive", target="chart.sweeps", reason="One repo only."), [])
        self.assertEqual(self.bend(kind="replace", target="write.front_end", do="WRITE.md#Write",
                                   reason="Our own UI rules."), [])
        self.assertEqual(self.bend(kind="hook", point="after-release", run="jira_intake {effort}",
                                   reason="Refresh after each paste."), [])

    def test_an_invariant_never_bends(self):
        self.assertIn("bends[0]: target 'loop.order' isn't a default in CONTRACT.md (invariants can't bend)",
                      self.bend(kind="waive", target="loop.order", reason="Faster."))

    def test_bad_hooks(self):
        p = self.bend(kind="hook", point="mid-grill", do="RELEASE.md", run="x", reason="")
        self.assertIn("bends[0]: point 'mid-grill' isn't a hook point in CONTRACT.md", p)
        self.assertIn("bends[0]: hook needs do or run, not both", p)
        self.assertIn("bends[0]: do must name <file>#<Heading>", p)
        self.assertIn("bends[0]: needs a one-line reason", p)
        self.assertIn("bends[0]: kind must be one of waive, replace, hook", self.bend(kind="skip", reason="x"))


class Commands(unittest.TestCase):
    def test_command_expands_placeholders_and_lists(self):
        c = connector.Connector(JIRA)
        argv = c.command("status", effort="e/009", ids=["SEC-1", "SEC-2"])
        self.assertEqual(argv, [str(JIRA / "scripts" / "jira_intake"), "e/009", "--status", "SEC-1", "SEC-2"])
        argv = c.command("source_drift", effort="e/009")
        self.assertEqual(argv, [str(support.SKILLS / "shared" / "code-breakdown" / "scripts" / "effort_code_check"),
                                "e/009"])

    def test_values(self):
        c = connector.Connector(JIRA)
        self.assertEqual((c.target, c.id_example, c.map_heading, c.write_first),
                         ("Jira", "SEC-12", "Issues", ("investigation", "setup")))
        self.assertTrue(c.id_re.fullmatch("SEC-12"))
        self.assertTrue(c.filled("fingerprint"))
        # Its one bend: session start asks for the Jira project when PLANNING-RULES.md has none (021 F16).
        self.assertEqual([(b["kind"], b["point"], b["do"]) for b in c.bends],
                         [("hook", "session-start", "RELEASE.md#Jira project")])

    def test_github_values(self):
        c = connector.Connector(GITHUB)
        self.assertEqual((c.target, c.id_example, c.write_first), ("GitHub", "#41", ("setup",)))
        for good in ("#41", "lead/recipes#41", "lead/my.repo-2#7"):
            self.assertTrue(c.id_re.fullmatch(good), good)
        for bad in ("41", "SEC-12", "lead#4"):
            self.assertFalse(c.id_re.fullmatch(bad), bad)
        self.assertFalse(c.filled("delegated"))
        self.assertEqual(c.slots["cold_read"]["value"]["on_mismatch"], "fail")
        argv = c.command("verify", effort="e/004", id="#41", file="e/004/issues/2-a.md")
        self.assertEqual(argv, [str(GITHUB / "scripts" / "gh_intake"), "e/004", "--verify", "#41",
                                "e/004/issues/2-a.md"])


if __name__ == "__main__":
    unittest.main()
