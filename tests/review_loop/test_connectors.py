"""Every review connector.json follows review-loop's CONTRACT.md: its slots,
paths, headings, commands, and values (spec R17). review_connector.py holds
the checks; this test runs them on every review connector and proves each
rule refuses what it should. The planning and pickup loops skip review
connectors, and a PR folder finds the connector that made it."""

import copy
import json
import os
import pathlib
import tempfile
import unittest
from unittest import mock

import support

rc = support.load_script("shared/review-loop/scripts/review_connector.py")
planning = support.load_script("shared/planning-loop/scripts/connector.py")
pickup = support.load_script("shared/pickup-loop/scripts/pickup_connector.py")
BITBUCKET = support.SKILLS / "work" / "review-bitbucket-pr"
GITHUB = support.SKILLS / "personal" / "review-github-pr"


def problems_of(change):
    c = rc.Connector(BITBUCKET)
    c.data = copy.deepcopy(c.data)
    change(c.data)
    c.name, c.slots = c.data.get("name"), c.data.get("slots", {})
    return c.problems()


class EveryConnector(unittest.TestCase):
    def test_every_review_connector_follows_the_contract(self):
        found = rc.every()
        self.assertIn(BITBUCKET / "connector.json", found)
        self.assertIn(GITHUB / "connector.json", found)
        for path in found:
            with self.subTest(connector=path.parent.name):
                self.assertEqual(rc.Connector(path.parent).problems(), [])

    def test_no_two_connectors_share_a_root(self):
        roots = [rc.Connector(p.parent).value("root") for p in rc.every()]
        self.assertEqual(len(roots), len(set(roots)), roots)

    def test_contract_table_reads(self):
        slots = rc.contract()
        self.assertEqual(list(slots), ["url", "root", "setup", "inbox", "fetch", "gone", "skip", "scope",
                                       "facts", "hygiene", "wording"])
        self.assertEqual(set(slots.values()), {"required"})

    def test_the_loops_keep_to_their_own_connectors(self):
        self.assertNotIn(BITBUCKET / "connector.json", planning.every())
        self.assertNotIn(BITBUCKET / "connector.json", pickup.every())
        self.assertTrue(all(rc.is_review(p) for p in rc.every()))
        for name in ("review-bitbucket-pr", "review-github-pr"):
            with self.subTest(name=name):
                with self.assertRaises(planning.ConnectorError):
                    planning.find(name)
                with self.assertRaises(pickup.ConnectorError):
                    pickup.find(name)
        for other in ("plan-jira-issues", "pickup-jira-issue", "nope", "../x"):
            with self.subTest(name=other), self.assertRaises(rc.ConnectorError):
                rc.find(other)


class Rules(unittest.TestCase):
    def assertProblem(self, change, text):
        found = problems_of(change)
        self.assertTrue(any(text in p for p in found), f"{text!r} not in {found}")

    def test_header(self):
        self.assertProblem(lambda d: d.update(contract=2), "contract: must be 1")
        self.assertProblem(lambda d: d.update(loop="pickup-loop"), "loop: must be 'review-loop'")
        self.assertProblem(lambda d: d.update(name="other"), "isn't the folder's name")
        self.assertProblem(lambda d: d.pop("tracker"), "tracker: needs")

    def test_slots_missing_unknown_and_waived(self):
        self.assertProblem(lambda d: d["slots"].pop("gone"), "gone: missing")
        self.assertProblem(lambda d: d["slots"].update(extra={"value": 1}), "extra: not a slot")
        self.assertProblem(lambda d: d["slots"].update(hygiene={"waive": "no"}), "hygiene: is required")
        self.assertProblem(lambda d: d["slots"].update(hygiene={}), "needs file, run, or value")
        self.assertProblem(lambda d: d["slots"]["root"].update(other=1), "unknown key 'other'")

    def test_files_runs_and_placeholders(self):
        self.assertProblem(lambda d: d["slots"]["hygiene"].update(file="SKILL.md#Nope"), "no heading 'Nope'")
        self.assertProblem(lambda d: d["slots"]["hygiene"].update(file="../x.md"), "must be connector-relative")
        self.assertProblem(lambda d: d["slots"]["setup"].update(file="NOPE.md"), "no such file")
        self.assertProblem(lambda d: d["slots"]["fetch"].update(run="nope {url}"), "no such script")
        self.assertProblem(lambda d: d["slots"]["fetch"].update(run="bin/x {url}"), "must be a script in scripts/")
        self.assertProblem(lambda d: d["slots"]["fetch"].update(run="bitbucket_pr_fetch {key}"), "uses {key}")
        self.assertProblem(lambda d: d["slots"]["fetch"].update(run="bitbucket_pr_fetch"), "run must take {url}")
        self.assertProblem(lambda d: d["slots"]["gone"].update(run="bitbucket_pr_fetch --gone"), "run must take {url}")
        self.assertProblem(lambda d: d["slots"].update(inbox={"value": 1}), "needs run")
        self.assertProblem(lambda d: d["slots"].update(setup={"value": "x"}), "needs file")

    def test_url_and_root(self):
        url = lambda d: d["slots"]["url"]["value"]  # noqa: E731
        self.assertProblem(lambda d: url(d).pop("folder"), "needs pattern, example, and folder")
        self.assertProblem(lambda d: url(d).update(pattern="("), "doesn't compile")
        self.assertProblem(lambda d: url(d).update(example="https://x.test/nope"), "doesn't match pattern")
        self.assertProblem(lambda d: url(d).update(folder="{owner}-{id}"), "isn't a named group")
        self.assertProblem(lambda d: d["slots"]["root"].update(value="a/b"), "one folder name")

    def test_skip(self):
        skip = lambda d: d["slots"]["skip"]["value"]  # noqa: E731
        self.assertProblem(lambda d: d["slots"]["skip"].update(value="all"), "value needs draft, bots, and no_issue")
        self.assertProblem(lambda d: skip(d).update(draft="yes"), "draft must be true or false")
        self.assertProblem(lambda d: skip(d).update(bots="nope.txt"), "no such file")
        self.assertProblem(lambda d: skip(d).update(no_issue="ignore"), "no_issue must be one of skip, fetch")
        self.assertEqual(problems_of(lambda d: skip(d).update(no_issue="fetch")), [])
        self.assertEqual(problems_of(lambda d: skip(d).pop("bots")), [])

    def test_scope_and_facts(self):
        scope = lambda d: d["slots"]["scope"]["value"]  # noqa: E731
        self.assertProblem(lambda d: scope(d).update(rulesets=["no-ruleset"]), "doesn't exist")
        self.assertProblem(lambda d: scope(d).update(rulesets=[]), "at least one ruleset")
        self.assertProblem(lambda d: scope(d).update(module="x.txt"), "module must name")
        self.assertProblem(lambda d: d["slots"]["scope"].pop("file"), "needs file (the scope file)")
        self.assertProblem(lambda d: d["slots"]["facts"].update(value={"module": "x.txt"}), "facts module's .py")
        self.assertProblem(lambda d: d["slots"]["facts"].update(value={"module": "scripts/nope.py"}), "no such file")

    def test_facts_module_names_and_imports(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = pathlib.Path(tmp) / "review-bitbucket-pr"
            (folder / "scripts").mkdir(parents=True)
            (folder / "connector.json").write_text((BITBUCKET / "connector.json").read_text())
            (folder / "scripts" / "bitbucket_review_facts.py").write_text("def chips(bundle):\n    return []\n")
            c = rc.Connector(folder)
            found = c._value_facts(c.value("facts"), c.slots["facts"])
            self.assertIn("module has no issue_header", found)
            self.assertIn("module has no GROUPS", found)
            (folder / "scripts" / "bitbucket_review_facts.py").write_text("raise ValueError('broken')\n")
            self.assertEqual(c._value_facts(c.value("facts"), c.slots["facts"]), ["module doesn't import: broken"])

    def test_wording(self):
        words = lambda d: d["slots"]["wording"]["value"]  # noqa: E731
        self.assertProblem(lambda d: words(d).pop("diff_tab"), "value needs diff_tab")
        self.assertProblem(lambda d: words(d).update(open_in=""), "value needs open_in")
        self.assertProblem(lambda d: words(d).update(issue_key="("), "issue_key doesn't compile")
        self.assertProblem(lambda d: words(d).update(issue_url="{A_URL}/{B_URL}/{key}"), "one environment variable")
        self.assertProblem(lambda d: words(d).update(issue_url="https://x/{repo}/{key}"),
                           "value.issue_url uses {repo}; it may use key and one environment variable")
        self.assertProblem(lambda d: words(d).update(file_url="{pr_url}/{path}"),
                           "value.file_url uses {path}; it may use file, file_sha256, pr_url")
        ok = problems_of(lambda d: words(d).update(issue_key="(?P<repo>[a-z]+)#(?P<number>\\d+)",
                                                   issue_url="https://x/{repo}/issues/{number}?k={key}"))
        self.assertEqual([p for p in ok if "wording" in p], [])


class BitbucketValues(unittest.TestCase):
    def setUp(self):
        self.c = rc.Connector.named("review-bitbucket-pr")

    def test_url_and_folder(self):
        parsed = self.c.parse_url(" https://bitbucket.test/projects/FAC/repos/roombook/pull-requests/412 ")
        self.assertEqual((parsed["folder"], parsed["url"]),
                         ("FAC-roombook-412", "https://bitbucket.test/projects/FAC/repos/roombook/pull-requests/412"))
        self.assertIsNone(self.c.parse_url("https://bitbucket.test/projects/FAC/repos/roombook/browse"))

    def test_root_candidates_and_bots(self):
        with mock.patch.dict(os.environ, {"FIRSTMATE_HOME": "/fm"}):
            self.assertEqual(self.c.root(), pathlib.Path("/fm/pr-reviews"))
            self.assertEqual(self.c.candidates_file(), pathlib.Path("/fm/pr-reviews/candidates.json"))
        self.assertTrue(self.c.bots())
        self.assertFalse(any(b.startswith("#") or not b for b in self.c.bots()))

    def test_scope_facts_and_files(self):
        self.assertEqual(self.c.rulesets(), ("shared-ruleset", "team-ruleset"))
        self.assertEqual(self.c.scope_module().__name__, "jira_review_scope")
        self.assertEqual(self.c.scope_file(), "~/.agents/skills/jira-formats/REVIEW-SCOPE.md")
        self.assertEqual(self.c.hygiene_file(), "~/.agents/skills/review-bitbucket-pr/SKILL.md#Hygiene")
        self.assertEqual(self.c.setup_file(), "~/.agents/skills/review-bitbucket-pr/README.md#Setup (once)")
        self.assertTrue(all(hasattr(self.c.facts(), name) for name in rc.FACTS))

    def test_commands(self):
        url = "https://bitbucket.test/projects/FAC/repos/roombook/pull-requests/412"
        inbox = self.c.command("inbox")
        self.assertTrue(inbox[0].endswith("review-bitbucket-pr/scripts/bitbucket_open_prs"))
        self.assertEqual(inbox[1:], ["--inbox"])
        self.assertEqual(self.c.command("fetch", url=url)[1:], [url])
        self.assertEqual(self.c.command("gone", url=url)[1:], ["--gone", url])

    def test_fill_takes_values_and_one_environment_variable(self):
        with mock.patch.dict(os.environ, {"FIRSTMATE_JIRA_BASE_URL": "https://jira.test/"}):
            self.assertEqual(self.c.fill("issue_url", key="FAC-1"), "https://jira.test/browse/FAC-1")
        self.assertEqual(self.c.fill("file_url", pr_url="https://p", file="a/B.java", file_sha256="x"),
                         "https://p/diff#a/B.java")
        env = {k: v for k, v in os.environ.items() if k != "FIRSTMATE_JIRA_BASE_URL"}
        with mock.patch.dict(os.environ, env, clear=True), self.assertRaises(SystemExit) as caught:
            self.c.fill("issue_url", key="FAC-1")
        self.assertIn("FIRSTMATE_JIRA_BASE_URL is not set", str(caught.exception))
        self.assertIn("README.md#Setup (once)", str(caught.exception))


class GitHubValues(unittest.TestCase):
    def setUp(self):
        self.c = rc.Connector.named("review-github-pr")

    def test_url_folder_and_root(self):
        parsed = self.c.parse_url("https://github.com/lead/my.recipes/pull/57")
        self.assertEqual(parsed["folder"], "lead-my.recipes-57")
        self.assertIsNone(self.c.parse_url("https://github.com/lead/recipes/issues/57"))
        with mock.patch.dict(os.environ, {"FIRSTMATE_HOME": "/fm"}):
            self.assertEqual(self.c.root(), pathlib.Path("/fm/gh-pr-reviews"))
            self.assertEqual(self.c.candidates_file(), pathlib.Path("/fm/pr-reviews/candidates.json"))
        self.assertEqual(self.c.bots(), [])
        self.assertEqual(self.c.skip(), {"draft": True, "bots": "bot-authors.txt", "no_issue": "fetch"})

    def test_scope_facts_and_files(self):
        self.assertEqual(self.c.rulesets(), ("shared-ruleset", "personal-ruleset"))
        self.assertEqual(self.c.scope_module().__name__, "gh_review_scope")
        self.assertEqual(self.c.scope_file(), "~/.agents/skills/github-formats/REVIEW-SCOPE.md")
        self.assertEqual(self.c.hygiene_file(), "~/.agents/skills/review-github-pr/SKILL.md#Hygiene")
        self.assertEqual(self.c.setup_file(), "~/.agents/skills/review-github-pr/README.md#Setup (once)")

    def test_commands_and_links(self):
        url = "https://github.com/lead/recipes/pull/57"
        self.assertTrue(self.c.command("inbox")[0].endswith("review-github-pr/scripts/gh_open_prs"))
        self.assertEqual(self.c.command("gone", url=url)[1:], ["--gone", url])
        self.assertEqual(self.c.issue_url("ann/tools#3"), "https://github.com/ann/tools/issues/3")
        self.assertEqual(self.c.fill("file_url", pr_url=url, file="a.py", file_sha256="abc"), f"{url}/files#diff-abc")


class CommandRun(unittest.TestCase):
    """run(): a slot's command as a subprocess, its JSON returned, a failure a ConnectorError."""

    def connector(self, body):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = pathlib.Path(tmp.name) / "review-bitbucket-pr"
        (folder / "scripts").mkdir(parents=True)
        script = folder / "scripts" / "x"
        script.write_text(f"#!/usr/bin/env python3\nimport sys\n{body}\n")
        script.chmod(0o755)
        data = json.loads((BITBUCKET / "connector.json").read_text())
        data["slots"]["fetch"] = {"run": "x {url}"}
        (folder / "connector.json").write_text(json.dumps(data))
        return rc.Connector(folder)

    def test_json_out(self):
        c = self.connector("import json; print(json.dumps({'got': sys.argv[1:]}))")
        self.assertEqual(c.run("fetch", url="u v"), {"got": ["u v"]})

    def test_failure_and_non_json(self):
        with self.assertRaises(rc.ConnectorError) as caught:
            self.connector("sys.exit(3)").run("fetch", url="u")
        self.assertEqual(str(caught.exception), "review-bitbucket-pr fetch failed (x exited 3)")
        with self.assertRaises(rc.ConnectorError) as caught:
            self.connector("print('nope')").run("fetch", url="u")
        self.assertIn("printed something that isn't JSON", str(caught.exception))


class ForFolder(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name)

    def folder(self, parent, files=None):
        f = self.tmp / parent / "FAC-roombook-1"
        f.mkdir(parents=True)
        for name, data in (files or {}).items():
            (f / name).write_text(json.dumps(data))
        return f

    def test_named_in_the_bundle_or_state(self):
        self.assertEqual(rc.for_folder(self.folder("a", {"bundle.json": {"connector": "review-bitbucket-pr"}})).name,
                         "review-bitbucket-pr")
        self.assertEqual(rc.for_folder(self.folder("b", {"state.json": {"connector": "review-bitbucket-pr"}})).name,
                         "review-bitbucket-pr")

    def test_an_old_archive_by_its_root(self):
        self.assertEqual(rc.for_folder(self.folder("pr-reviews", {"bundle.json": {"source": "bitbucket"}})).name,
                         "review-bitbucket-pr")

    def test_unknown(self):
        with self.assertRaises(rc.ConnectorError) as caught:
            rc.for_folder(self.folder("elsewhere"))
        self.assertIn("can't tell which review connector made", str(caught.exception))
        with self.assertRaises(rc.ConnectorError):
            rc.for_folder(self.folder("c", {"bundle.json": {"connector": "review-nope"}}))


if __name__ == "__main__":
    unittest.main()
