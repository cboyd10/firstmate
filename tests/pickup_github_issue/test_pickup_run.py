"""pickup-github-issue end to end on pickup-loop's scripts, against the fake
gh and real temp git repos (a bare origin the clone reaches through
url.insteadOf, so its remote still reads as GitHub): intake refusals,
blockers and the base, stale, base red, approach.json from
github-complete.md, the link, push and the pull request body, routing by
the unattended contract, ready with failing checks, review threads, reply,
revise, merge, and the assisted hitl run (spec section 14)."""

import json
import os
import pathlib
import subprocess
import unittest

import support
from fakes.gh import FakeGh

LOOP = support.SKILLS / "shared" / "pickup-loop" / "scripts"
GH = support.SKILLS / "personal" / "pickup-github-issue" / "scripts"
FIXTURE = support.REPO / "tests" / "fixtures" / "tickets" / "github-complete.md"
REPO = "lead/recipes"
URL = "git@github.com:lead/recipes.git"

VERIFY = """| Name | Command | Timeout min |
|---|---|---|
| tests | `test -d src` | 15 |
| lint | `test -f src/recipes/service.py` | 5 |"""


def fixture_text():
    text = FIXTURE.read_text(encoding="utf-8")
    start = text.index("| Name | Command | Timeout min |")
    end = text.index("\n\n", start)
    return text[:start] + VERIFY + text[end:]


def posted(text=None):
    return support.load_script("personal/github-formats/scripts/gh_tables.py").parse(text or fixture_text()).posted_body()


class GhPickupBase(support.GitRepoMixin, unittest.TestCase):
    def setUp(self):
        self.setup_tmp()
        self.fake = FakeGh(self.tmp / "fake")
        self.fake.add_repo(REPO, labels=["afk", "hitl", "on-hold"])
        self.fake.add_issue(REPO, 12, "Add the filter bar", state="CLOSED", reason="COMPLETED")
        self.fake.add_issue(REPO, 41, "Archive a recipe from the recipe list", body=posted(), labels=["afk"])
        src = self.repo(self.tmp / "src-repo")
        self.commit(src, "src/recipes/service.py", "def archive_shopping_items(recipe):\n    pass\n")
        self.commit(src, "src/recipes/routes.py", "def list_recipes():\n    pass\n")
        self.commit(src, "web/src/RecipeList.tsx", "export function RecipeList() {}\n")
        self.bare = self.tmp / "recipes.git"
        self.git(self.tmp, "clone", "-q", "--bare", str(src), str(self.bare))
        self.app = self.tmp / "recipes"
        self.git(self.tmp, "clone", "-q", str(self.bare), str(self.app))
        self.git(self.app, "config", "remote.origin.url", URL)
        self.git(self.app, "config", f"url.{self.bare}.insteadOf", URL)
        self.env = {k: v for k, v in self.fake.env.items() if not k.startswith(("FIRSTMATE_", "GIT_"))}
        self.env |= {"FIRSTMATE_HOME": str(self.tmp / "fm"), "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                     "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t", "GIT_CONFIG_COUNT": "1",
                     "GIT_CONFIG_KEY_0": "commit.gpgsign", "GIT_CONFIG_VALUE_0": "false"}
        self.rec = self.tmp / "fm" / "pickups" / "recipes-issue-41"
        self.wt = self.tmp / "recipes-worktrees" / "issue-41"

    def run_script(self, path, *args):
        done = subprocess.run([str(path), *args], cwd=self.app, env=self.env, capture_output=True, text=True)
        return done.returncode, done.stdout, done.stderr

    def loop(self, name, *args):
        return self.run_script(LOOP / name, *args)

    def gh(self, name, *args):
        return self.run_script(GH / name, *args)

    def ok(self, result):
        code, out, err = result
        self.assertEqual(code, 0, f"{out}\n{err}")
        return out

    def state(self):
        return json.loads((self.rec / "state.json").read_text())

    def write(self, name, data):
        path = self.rec / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))

    def answer(self, *answers):
        body = json.loads((self.rec / "waiting.json").read_text())
        for q, a in zip(body["questions"], answers):
            q.update(a)
        self.write("waiting.json", body)

    def start_and_approve(self):
        self.ok(self.gh("gh_pickup_start", "41"))
        self.ok(self.loop("pickup_approve", "41"))

    def implement(self, extra=""):
        files = {"migrations/0007_archived_at.sql": "alter table recipes add archived_at text;\n",
                 "src/recipes/service.py": "def archive_shopping_items(recipe):\n    pass\n\n\ndef archive(recipe):\n    pass\n" + extra,
                 "tests/test_archive.py": "def test_archives_items():\n    pass\n\n\ndef test_lists_archived():\n    pass\n"}
        for path, text in files.items():
            (self.wt / path).parent.mkdir(parents=True, exist_ok=True)
            (self.wt / path).write_text(text)
        loc = lambda f, l: [{"file": f, "line": l}]
        code, test = loc("src/recipes/service.py", 5), loc("tests/test_archive.py", 1)
        self.write("trace.json", {
            "files": {"migrations/0007_archived_at.sql": {"serves": ["TR-1"], "kind": "prod"},
                      "src/recipes/service.py": {"serves": ["AC-1", "AC-2", "AC-3", "AC-4", "TR-1"], "kind": "prod"},
                      "tests/test_archive.py": {"serves": ["TC-1", "AC-1"], "kind": "test"}},
            "criteria": {cid: {"code": code, "tests": test} for cid in ("TR-1", "AC-1", "AC-2", "AC-3", "AC-4", "TC-1")},
            "choices": [{"choice": "a text column", "alternative": "a timestamp", "reason": "matches created_at",
                         "cite": "migrations/0007_archived_at.sql:1", "adr_candidate": True}]})

    def findings(self, n, items):
        crit = json.loads((self.rec / "criteria.json").read_text())
        f = {"round": n, "mode": "full" if n == 1 else "rereview", "tree": self.state()["snapshots"][str(n)],
             "criteria": {r["id"]: {"status": "met"} for r in crit["rows"]}, "findings": items, "candidates": []}
        if n == 1:
            f["issue_checks"] = {k: {"pass": True, "quote": "Should list only archived recipes", "source": "#41"}
                                 for k in ("what", "why", "criteria")}
        self.write(f"round-{n}/findings.json", f)

    def to_claimed_done(self):
        self.start_and_approve()
        self.implement()
        self.ok(self.loop("pickup_check", "41"))
        self.ok(self.gh("gh_pickup_pr", "41", "push"))
        self.findings(1, [])
        self.ok(self.loop("pickup_round", "41"))
        self.assertEqual(self.state()["stage"], "claimed-done")


def finding(fid, sev="nonblock", status="open", **kw):
    return {"id": fid, "severity": sev, "status": status, "title": f"{fid} title", "triggers": [{"ref": "AC-1"}],
            "locations": [{"file": "src/recipes/service.py", "line": 5}], "body": "b", **kw}


class IntakeTest(GhPickupBase):
    def test_intake_builds_the_record_approach_and_link(self):
        out = self.ok(self.gh("gh_pickup_start", "41"))
        self.assertIn(f"record: {self.rec}", out)
        self.assertIn("base verify: green", out)
        self.assertIn("branch issue-41 linked to #41", out)
        self.assertIn("next: pickup_approve issue-41", out)
        state = self.state()
        self.assertEqual((state["key"], state["connector"], state["stage"], state["kind"]),
                         ("issue-41", "pickup-github-issue", "approach", "afk"))
        self.assertEqual(state["base"]["ref"], "origin/main")
        self.assertTrue(self.wt.is_dir())
        self.assertEqual(self.fake.issue(REPO, 41)["branches"], ["issue-41"])
        a = json.loads((self.rec / "approach.json").read_text())
        self.assertEqual(a["summary"][0], "Add `migrations/0007_archived_at.sql`; `alembic upgrade head` exits 0.")
        self.assertEqual(len(a["steps"]), 4)
        self.assertEqual(a["paths"], ["migrations/", "src/recipes/", "web/src/", "tests/"])
        self.assertEqual(a["layers"], ["oracle-sql", "testing"])
        self.assertEqual([v["name"] for v in a["verify"]], ["tests", "lint"])
        self.assertEqual(a["test_seams"][0]["criteria"], ["AC-3", "AC-4", "TC-1"])
        self.assertEqual(a["out_of_scope"], ["Renaming the service's `delete()`: a cleanup with no behavior change; not planned."])
        md = (self.rec / "PICKUP.md").read_text()
        self.assertIn("- **Layers (the issue's):** data, back end, front end", md)
        self.assertIn("Blocker lead/recipes#12: closed as completed", md)
        self.assertIn("Planned against a1b2c3d isn't in this clone", md)
        crit = json.loads((self.rec / "criteria.json").read_text())
        self.assertEqual([r["id"] for r in crit["rows"]], ["TR-1", "AC-1", "AC-2", "AC-3", "AC-4", "TC-1"])
        self.assertIn("Scope file: `~/.agents/skills/github-formats/REVIEW-SCOPE.md`", (self.rec / "pre-brief.md").read_text())
        out = self.ok(self.loop("pickup_approve", "#41"))
        self.assertIn("issue-41 approved", out)
        self.assertEqual(self.state()["stage"], "implementing")
        self.assertIn("Built from the issue by script.", (self.rec / "PICKUP.md").read_text())

    def test_refusals_make_no_record(self):
        for change, why in ((dict(state="CLOSED"), "is closed"), (dict(labels=["afk", "on-hold"]), "on hold"),
                            (dict(labels=["deferred"]), "adopt it with plan-github-issues"),
                            (dict(body=posted().replace("## Verify", "## Checks")), "missing Verify"),
                            (dict(body=posted().replace("## Autonomy\n\nafk", "## Autonomy\n\nsoon")), "no Autonomy")):
            with self.subTest(why=why):
                self.fake.update(lambda s: s["repos"][REPO]["issues"]["41"].update(
                    {"state": "OPEN", "labels": ["afk"], "body": posted(), **change}))
                code, _, err = self.gh("gh_pickup_start", "41")
                self.assertEqual(code, 2)
                self.assertIn(why, err)
                self.assertFalse((self.rec / "state.json").exists())
        self.assertIn("plan it with plan-github-issues", err)

    def test_another_repo_is_refused(self):
        code, _, err = self.gh("gh_pickup_start", "lead/other#41")
        self.assertEqual(code, 2)
        self.assertIn("run inside a checkout of lead/other", err)

    def test_stacks_on_one_open_blocker_with_one_pull_request(self):
        self.git(self.app, "push", "-q", "origin", "main:issue-12")
        self.git(self.app, "fetch", "-q", "origin")
        self.fake.update(lambda s: s["repos"][REPO]["issues"]["12"].update(
            state="OPEN", stateReason=None, prs=[{"number": 57, "state": "OPEN", "isDraft": False, "headRefName": "issue-12"}]))
        out = self.ok(self.gh("gh_pickup_start", "41"))
        self.assertIn("base origin/issue-12", out)
        self.assertEqual(json.loads((self.rec / "pr.json").read_text())["base"], "issue-12")
        self.assertIn("Stacked on blocker lead/recipes#12's pull request #57", (self.rec / "PICKUP.md").read_text())

    def test_a_blocker_with_no_pull_request_waits_and_flags_the_breakdown_rule(self):
        self.fake.update(lambda s: s["repos"][REPO]["issues"]["12"].update(state="OPEN", stateReason=None))
        out = self.ok(self.gh("gh_pickup_start", "41"))
        self.assertIn("waiting (blockers)", out)
        self.assertFalse(self.wt.exists())
        self.assertEqual(self.fake.issue(REPO, 41)["branches"], [])
        body = json.loads((self.rec / "waiting.json").read_text())
        self.assertEqual(body["flag"]["rule"], "~/.agents/skills/plan-github-issues/BREAKDOWN-CASES.md#Check against the cases")
        self.assertIn("open with 0 open pull requests", body["questions"][0]["text"])
        self.answer({"answer": "go on from main", "kind": "choice"})
        self.ok(self.loop("pickup_status", "41", "--resume"))
        out = self.ok(self.gh("gh_pickup_start", "41"))
        self.assertIn("base origin/main", out)
        self.assertTrue((self.rec / "approach.json").exists())

    def test_stale_waits_with_no_flag_then_goes_on_by_choice(self):
        self.fake.update(lambda s: s["repos"][REPO]["issues"]["41"].update(
            body=posted().replace("routes.py#list_recipes", "routes.py#list_all")))
        out = self.ok(self.gh("gh_pickup_start", "41"))
        self.assertIn("waiting (stale)", out)
        body = json.loads((self.rec / "waiting.json").read_text())
        self.assertIsNone(body["flag"])
        self.assertIn("Read first `src/recipes/routes.py` has no `list_all`", body["questions"][0]["text"])
        self.assertEqual(self.fake.issue(REPO, 41)["branches"], [])
        self.answer({"answer": "go on; the function was renamed", "kind": "choice"})
        self.ok(self.loop("pickup_status", "41", "--resume"))
        out = self.ok(self.gh("gh_pickup_start", "41"))
        self.assertIn("linked to #41", out)

    def test_a_red_base_waits(self):
        self.fake.update(lambda s: s["repos"][REPO]["issues"]["41"].update(
            body=posted().replace("`test -d src`", "`false`")))
        out = self.ok(self.gh("gh_pickup_start", "41"))
        self.assertIn("waiting (base-red)", out)
        self.assertTrue((self.rec / "checks" / "base-1.log").exists())
        self.assertFalse((self.rec / "approach.json").exists())


class RunTest(GhPickupBase):
    def test_push_opens_a_draft_whose_body_comes_from_the_record(self):
        self.start_and_approve()
        self.implement()
        self.ok(self.loop("pickup_check", "41"))
        out = self.ok(self.gh("gh_pickup_pr", "41", "push"))
        self.assertIn("draft pull request #42 opened", out)
        pr = self.fake.pr(REPO, 42)
        self.assertEqual((pr["draft"], pr["base"], pr["head"], pr["title"]),
                         (True, "main", "issue-41", "Archive a recipe from the recipe list"))
        self.assertTrue(pr["body"].startswith("Closes #41\n"))
        for part in ("## Criteria", "| AC-4 | Should still delete", "## Deviations", "- a text column, instead of a timestamp",
                     "## ADR candidates", "## Verify", "| tests | `test -d src` | pass"):
            self.assertIn(part, pr["body"])
        log = self.git(self.wt, "log", "--format=%s", "-1")
        self.assertEqual(log, "issue-41: implementation")
        self.assertEqual(self.git(self.bare, "rev-parse", "issue-41"), self.git(self.wt, "rev-parse", "HEAD"))
        out = self.ok(self.loop("pickup_status", "41"))
        self.assertIn("round 1", out)

    def test_routing_follows_the_unattended_contract(self):
        self.start_and_approve()
        self.implement()
        self.ok(self.loop("pickup_check", "41"))
        self.findings(1, [finding("F1", "question"), finding("F2", "block"), finding("F3")])
        self.write("round-1/routing.json", {
            "F1": {"route": "user", "rule": "3", "cause": "issue-gap", "cause_note": "n", "question": "q?"},
            "F2": {"route": "user", "rule": "1", "cause": "issue-gap", "cause_note": "n", "question": "Add undo?"},
            "F3": {"route": "proceed", "rule": "5", "cause": "deviation", "cause_note": "n", "choice": "the list's toast",
                   "cite": "web/src/RecipeList.tsx:1", "instruction": "use the list's toast"}})
        code, _, err = self.loop("pickup_round", "41")
        self.assertEqual(code, 2)
        self.assertIn("F1.route: rule 3 is choice for pickup-github-issue: route it choice", err)
        self.assertIn("F2.flag: name the planning rule", err)
        routing = json.loads((self.rec / "round-1/routing.json").read_text())
        routing["F1"] = {"route": "choice", "rule": "3", "cause": "issue-gap", "cause_note": "n",
                         "choice": "5 seconds", "cite": "#41 · Required behavior", "resolution": "accepted",
                         "resolution_note": "the issue says 5 seconds"}
        routing["F2"]["flag"] = {"rule": "~/.agents/skills/plan-github-issues/WRITE.md#Judgment checks",
                                 "why": "undo behavior wasn't grilled"}
        self.write("round-1/routing.json", routing)
        out = self.ok(self.loop("pickup_round", "41"))
        self.assertIn("2 settled by choice", out)
        self.assertIn("→ waiting", out)
        body = json.loads((self.rec / "waiting.json").read_text())
        self.assertEqual(body["flag"]["rule"], "~/.agents/skills/plan-github-issues/WRITE.md#Judgment checks")
        self.assertEqual([q["source"] for q in body["questions"]], ["F2"])
        out = self.ok(self.loop("pickup_findings_report"))
        self.assertIn("recipes-issue-41 · findings · ~/.agents/skills/plan-github-issues/WRITE.md#Judgment checks", out)
        self.ok(self.gh("gh_pickup_pr", "41", "body"))   # no pull request yet: printed
        self.answer({"answer": "No undo", "kind": "choice", "resolution": "accepted", "resolution_note": "not in scope"})
        self.ok(self.loop("pickup_status", "41", "--resume"))
        out = self.ok(self.loop("pickup_round", "41"))
        self.assertIn("→ implementing", out)
        self.assertIn("F3", out)

    def test_ready_failing_checks_feedback_threads_reply_and_merge(self):
        self.to_claimed_done()
        self.fake.update_pr(REPO, 42, checks=[{"name": "tests", "state": "fail", "url": "https://ci/1"}])
        code, out, _ = self.gh("gh_pickup_pr", "41", "ready")
        self.assertEqual(code, 1)
        self.assertIn("tests: https://ci/1", out)
        self.assertEqual(self.state()["stage"], "implementing")
        items = json.loads((self.rec / "round-2/feedback.json").read_text())["items"]
        self.assertEqual((items[0]["source"], items[0]["id"]), ("ci", "U1"))

        self.implement(extra="# fixed\n")
        self.ok(self.loop("pickup_check", "41"))
        self.ok(self.gh("gh_pickup_pr", "41", "push"))
        self.assertEqual(self.git(self.wt, "log", "--format=%s", "-1"), "issue-41: feedback fixes")
        self.findings(2, [finding("F1", status="fixed", fixed_reason="fixed at service.py:7", source="ci",
                                  title="U1: CI check failed")])
        self.ok(self.loop("pickup_round", "41"))
        self.fake.update_pr(REPO, 42, checks=[{"name": "tests", "state": "pass"}])
        out = self.ok(self.gh("gh_pickup_pr", "41", "ready"))
        self.assertIn("ready for review", out)
        self.assertFalse(self.fake.pr(REPO, 42)["draft"])

        self.fake.update_pr(REPO, 42, threads=[{"id": "T1", "path": "src/recipes/service.py", "line": 5, "isResolved": False,
                                                "comments": [{"author": "lead", "body": "Name it archive_recipe"}]},
                                               {"id": "T2", "path": "x", "line": 1, "isResolved": True,
                                                "comments": [{"author": "lead", "body": "Settled"}]}],
                            comments=[{"author": "lead", "body": "Looks close"}])  # a PR comment isn't feedback
        out = self.ok(self.loop("pickup_status", "41", "--feedback"))
        self.assertIn("1 feedback item for round 3", out)
        item = json.loads((self.rec / "round-3/feedback.json").read_text())["items"][0]
        self.assertEqual((item["source"], item["thread_id"], item["text"]), ("thread", "T1", "lead: Name it archive_recipe"))
        self.implement(extra="# renamed\n")
        self.ok(self.loop("pickup_check", "41"))
        self.ok(self.gh("gh_pickup_pr", "41", "push"))
        self.findings(3, [finding("F1", status="fixed", fixed_reason="fixed", source="ci", title="U1: CI check failed"),
                          finding("F2", status="fixed", fixed_reason="renamed at service.py:5", source="thread",
                                  title="U1: Name it archive_recipe")])
        self.ok(self.loop("pickup_round", "41"))
        self.assertIn("replied to and resolved 1 review thread", self.ok(self.gh("gh_pickup_pr", "41", "reply")))
        thread = self.fake.pr(REPO, 42)["threads"][0]
        self.assertTrue(thread["isResolved"])
        self.assertIn(f"Fixed in {self.git(self.wt, 'rev-parse', 'HEAD')}", thread["comments"][-1]["body"])

        code, _, err = self.gh("gh_pickup_pr", "41", "merge")
        self.assertIn("issue-41 is at stage claimed-done", err)   # not signed off yet
        self.ok(self.loop("pickup_status", "41", "--signoff"))
        self.fake.update_pr(REPO, 42, checks=[{"name": "tests", "state": "pending"}])
        code, _, err = self.gh("gh_pickup_pr", "41", "merge")
        self.assertIn("Not merged: checks pending", err)
        self.fake.update_pr(REPO, 42, checks=[{"name": "tests", "state": "pass"}])
        out = self.ok(self.gh("gh_pickup_pr", "41", "merge"))
        self.assertIn("squash-merged", out)
        self.assertEqual(self.fake.pr(REPO, 42)["state"], "MERGED")
        self.assertFalse(self.wt.exists())

    def test_review_by_eye_needs_how_to_reach_each_bullet(self):
        text = fixture_text().replace("## Read first", "## Review by eye\n\n- The toast sits above the list's footer\n\n## Read first")
        self.fake.update(lambda s: s["repos"][REPO]["issues"]["41"].update(body=posted(text)))
        self.to_claimed_done()
        code, _, err = self.gh("gh_pickup_pr", "41", "ready")
        self.assertEqual(code, 2)
        self.assertIn("missing: The toast sits above the list's footer", err)
        self.write("review-by-eye.json", [{"bullet": "The toast sits above the list's footer", "reach": "archive any recipe"}])
        self.ok(self.gh("gh_pickup_pr", "41", "ready"))
        self.assertIn("- [ ] The toast sits above the list's footer · archive any recipe", self.fake.pr(REPO, 42)["body"])

    def test_revise_applies_the_linted_revision(self):
        self.start_and_approve()
        revision = self.tmp / "rev.md"
        text = fixture_text()
        revision.write_text(text[:text.index("\n## Review")].replace("for 5 seconds", "for 8 seconds") + "\n")
        out = self.ok(self.loop("pickup_status", "41", "--revision", str(revision)))
        self.assertIn("Issue OK (standalone)", out)
        out = self.ok(self.gh("gh_pickup_pr", "41", "revise", "the toast lasts 8 seconds"))
        self.assertIn("issue #41 revised", out)
        self.assertIn("for 8 seconds", self.fake.issue(REPO, 41)["body"])
        self.assertNotIn("## Attachments", self.fake.issue(REPO, 41)["body"])
        self.assertIn("for 8 seconds", json.loads((self.rec / "issue.json").read_text())["body"])
        self.assertIn("## Issue revised", self.ok(self.gh("gh_pickup_pr", "41", "body")))


class HitlTest(GhPickupBase):
    def test_an_assisted_run_waits_checks_and_closes(self):
        hitl = "hitl — **Cannot:** add the port forward on the router — **Because:** pickup has no credential for it"
        self.fake.update(lambda s: s["repos"][REPO]["issues"]["41"].update(
            body=posted().replace("## Autonomy\n\nafk", f"## Autonomy\n\n{hitl}"), labels=["hitl"]))
        out = self.ok(self.gh("gh_pickup_start", "41"))
        self.assertIn("waiting (hitl)", out)
        self.assertIn("**Cannot:** add the port forward", out)
        self.assertFalse(self.wt.exists())
        state = self.state()
        self.assertEqual((state["kind"], state["worktree"]), ("hitl", None))
        self.assertIn("no worktree (assisted run)", self.ok(self.loop("pickup_status", "41")))
        self.answer({"answer": "done", "kind": "choice"})
        self.ok(self.loop("pickup_status", "41", "--resume"))
        self.assertEqual(self.state()["stage"], "claimed-done")
        self.ok(self.loop("pickup_status", "41", "--signoff"))
        code, _, err = self.gh("gh_pickup_pr", "41", "close")
        self.assertEqual(code, 2)
        self.assertIn("AC-1: needs status", err)
        crit = json.loads((self.rec / "criteria.json").read_text())
        self.write("checks/hitl.json", {r["id"]: {"status": "you confirm", "how": "look at the router"} for r in crit["rows"]})
        self.ok(self.gh("gh_pickup_pr", "41", "close"))
        issue = self.fake.issue(REPO, 41)
        self.assertEqual((issue["state"], issue["stateReason"]), ("CLOSED", "COMPLETED"))
        self.assertIn("AC-1 (you confirm): look at the router", issue["comments"][0])


class InstallTest(support.GitRepoMixin, unittest.TestCase):
    def test_install_writes_the_workflow_once(self):
        self.setup_tmp()
        repo = self.repo(self.tmp / "r")
        run = lambda: subprocess.run([str(GH / "install_issue_status"), str(repo)], capture_output=True, text=True)
        self.assertIn("written", run().stdout)
        self.assertIn("already current", run().stdout)
        text = (repo / ".github/workflows/issue-status.yml").read_text()
        self.assertIn("issue-[0-9]*", text)
        self.assertEqual(subprocess.run([str(GH / "install_issue_status"), str(self.tmp)], capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
