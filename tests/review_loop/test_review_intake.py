"""review_intake with review-bitbucket-pr against FakeBitbucket and FakeJira:
batch filters and routing, the files each route writes, gone lookups, URL and
--comments modes, and the helpers for generated files, diffs, clones, and
since-diffs. The connector's inbox, fetch, and gone commands run in-process
(intake.call is replaced), so the JSON crossing the slot is the real one."""

import contextlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import support
import firstmate_http
from fakes.bitbucket import FakeBitbucket, lines
from fakes.jira import FakeJira

intake = support.load_script("shared/review-loop/scripts/review_intake")
open_prs = support.load_script("work/review-bitbucket-pr/scripts/bitbucket_open_prs")
fetch_mod = support.load_script("work/review-bitbucket-pr/scripts/bitbucket_pr_fetch")
CONNECTOR = "review-bitbucket-pr"


def ctx(old, new, text="x"):
    return {"type": "CONTEXT", "old": old, "new": new, "text": text}


def add(new, text="+"):
    return {"type": "ADDED", "old": None, "new": new, "text": text}


# ---------------------------------------------------------------- helpers

class GeneratedTest(unittest.TestCase):
    def test_any_folder_pattern_matches_root_and_nested(self):
        patterns = ["**/package-lock.json", "**/*.min.js", "docs/api.yaml"]
        for path, expected in [("package-lock.json", True), ("web/app/package-lock.json", True),
                               ("x.min.js", True), ("a/b/x.min.js", True), ("x.js", False),
                               ("docs/api.yaml", True), ("sub/docs/api.yaml", False),
                               ("package-lock.json.bak", False)]:
            with self.subTest(path=path):
                self.assertIs(intake.is_generated(path, patterns), expected)


class DiffTextTest(unittest.TestCase):
    def test_trim_keeps_context_around_changes_and_splits_far_ones(self):
        rows = [ctx(n, n) for n in range(1, 4)] + [add(4)] + [ctx(n, n) for n in range(5, 15)] + [add(15)]
        trimmed = intake.trim_hunks([{"lines": rows, "truncated": True}], 2)
        self.assertEqual([[l["new"] for l in h["lines"]] for h in trimmed], [[2, 3, 4, 5, 6], [13, 14, 15]])
        self.assertEqual([h["truncated"] for h in trimmed], [False, True])

    def test_trim_drops_context_only_hunks(self):
        self.assertEqual(intake.trim_hunks([{"lines": [ctx(1, 1)]}], 3), [])

    def test_diff_text_columns(self):
        hunk = {"lines": [ctx(9, 10, "a"), {"type": "REMOVED", "old": 10, "new": None, "text": "b"}, add(11, "c")],
                "truncated": True}
        self.assertEqual(intake.diff_text([hunk]).splitlines(), [
            "@@ near line 10 @@", "   10   a", "   10 - b", "   11 + c", "      … hunk truncated by the server"])


class RouteTest(unittest.TestCase):
    item = {"head_commit": "h2", "updated": 5, "comment_count": 3}

    def test_routes(self):
        for state, expected in [
                ({}, ("full", "first review")),
                ({"reviewed_commit": "h1", "updated": 5, "comment_count": 3}, ("full", "new commits")),
                ({"reviewed_commit": "h2", "updated": 4, "comment_count": 3}, ("comments", "new or changed comments")),
                ({"reviewed_commit": "h2", "updated": 5, "comment_count": 2}, ("comments", "new or changed comments")),
                ({"reviewed_commit": "h2", "updated": 5, "comment_count": 3}, ("skip", "no change"))]:
            with self.subTest(state=state):
                self.assertEqual(intake.route_for(self.item, state), expected)


class NewMessagesTest(unittest.TestCase):
    def message(self, id, author, text="", replies=()):
        return {"id": str(id), "author": {"name": author, "display": author.title()}, "at": None,
                "text": text, "replies": list(replies)}

    def thread(self, *messages):
        return {"id": messages[0]["id"], "state": "open", "kind": "general", "messages": list(messages)}

    def test_unseen_messages_by_others_in_threads_the_runner_joined(self):
        m = self.message
        pr = {"threads": [
            self.thread(m(1, "me", replies=[m(2, "pat"), m(3, "pat"), m(4, "me")])),
            self.thread(m(5, "pat", "ping @me", replies=[m(6, "sam")])),
            self.thread(m(7, "pat", replies=[m(8, "sam")]))]}
        self.assertEqual(intake.new_messages_for(pr, "me", {"1", "2"}), ["3", "5", "6"])

    def test_old_numeric_seen_ids_still_match(self):
        m = self.message
        pr = {"threads": [self.thread(m(1, "me", replies=[m(2, "pat"), m(3, "pat")]))]}
        self.assertEqual(intake.new_messages_for(pr, "me", {1, 2}), ["3"])

    def test_nothing_on_a_first_run_or_without_a_runner(self):
        m = self.message
        pr = {"threads": [self.thread(m(1, "me", replies=[m(2, "pat")]))]}
        self.assertEqual(intake.new_messages_for(pr, "me", set()), [])
        self.assertEqual(intake.new_messages_for(pr, None, {"1"}), [])


class LayerTest(unittest.TestCase):
    def test_layer_files_by_path(self):
        files = [{"path": p} for p in ("src/main/A.java", "src/test/ATest.java", "web/a.component.ts",
                                       "web/a.spec.ts", "db/V1.sql")] + [{"path": "x.java", "generated": True}]
        self.assertEqual(intake.layer_files(files),
                         ["all-layers.md", "spring-boot.md", "testing.md", "angular.md", "oracle-sql.md"])


# ---------------------------------------------------------------- clones

class GitBase(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.tmp)])

    def git(self, repo, *args):
        return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t",
                               "-c", "commit.gpgsign=false", *args],
                              capture_output=True, text=True, check=True).stdout.strip()

    def repo(self, path, origin=None):
        path.mkdir(parents=True)
        self.git(path, "init", "-q", "-b", "main")
        if origin:
            self.git(path, "remote", "add", "origin", origin)
        return path

    def commit(self, repo, name, text):
        (repo / name).write_text(text)
        self.git(repo, "add", name)
        self.git(repo, "commit", "-qm", name)
        return self.git(repo, "rev-parse", "HEAD")


class FindClonesTest(GitBase):
    def test_maps_project_repo_from_origin_and_skips_hidden_and_deep(self):
        root = self.tmp / "repos"
        self.repo(root / "fac" / "roombook", "https://bb.test/scm/FAC/RoomBook.git")
        self.repo(root / "ssh-one", "ssh://git@bb.test:7999/ops/tools.git")
        self.repo(root / ".hidden" / "x", "https://bb.test/scm/h/x.git")
        self.repo(root / "a" / "b" / "c" / "d" / "deep", "https://bb.test/scm/d/deep.git")
        self.repo(root / "noorigin")
        clones = intake.find_clones(str(root))
        self.assertEqual(sorted(clones), ["fac/roombook", "ops/tools"])
        self.assertEqual(clones["fac/roombook"], root / "fac" / "roombook")

    def test_missing_or_unset_root_is_empty(self):
        self.assertEqual(intake.find_clones(None), {})
        self.assertEqual(intake.find_clones(str(self.tmp / "nope")), {})


class SinceDiffTest(GitBase):
    def setUp(self):
        super().setUp()
        self.clone = self.repo(self.tmp / "r")
        self.old = self.commit(self.clone, "a.txt", "one\ntwo\n")

    def test_lists_added_lines_by_file(self):
        new = self.commit(self.clone, "a.txt", "one\nTWO\nthree\n")
        since, text = intake.since_diff(self.clone, self.old, new)
        self.assertEqual(since, {"from_commit": self.old, "files": {"a.txt": [2, 3]}, "fallback": None})
        self.assertIn("+three", text)

    def test_fallbacks(self):
        new = self.commit(self.clone, "a.txt", "changed\n")
        self.assertEqual(intake.since_diff(None, self.old, new)[0]["fallback"], "no clone")
        self.assertEqual(intake.since_diff(self.clone, "0" * 40, new)[0]["fallback"], "force-push")
        self.git(self.clone, "checkout", "-q", "-b", "side", self.old)
        side = self.commit(self.clone, "b.txt", "b\n")
        self.assertEqual(intake.since_diff(self.clone, side, new), ({"from_commit": side, "files": {}, "fallback": "force-push"}, None))
        self.git(self.clone, "checkout", "-q", "main")
        self.git(self.clone, "merge", "-q", "--no-edit", "side")
        merged = self.git(self.clone, "rev-parse", "HEAD")
        self.assertEqual(intake.since_diff(self.clone, new, merged)[0]["fallback"], "target merged in")


# ---------------------------------------------------------------- main

class MainBase(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.tmp)])
        self.root = self.tmp / "fm" / "pr-reviews"
        env = {k: v for k, v in os.environ.items() if not k.startswith("FIRSTMATE_")}
        env |= {"FIRSTMATE_HOME": str(self.tmp / "fm"), "FIRSTMATE_JIRA_CACHE_DIR": str(self.tmp / "cache"),
                "FIRSTMATE_JIRA_TOKEN": "t", "FIRSTMATE_BITBUCKET_TOKEN": "t"}
        patch = mock.patch.dict(os.environ, env, clear=True)
        patch.start()
        self.addCleanup(patch.stop)
        self.bb = FakeBitbucket(username="me")
        self.jira = FakeJira()
        self.jira.add("FAC-100", summary="Room holds", description="h3. Goal\nHold rooms")
        self.jira.add("FAC-101", type="Technical Task", parent="FAC-100", summary="API")
        self.calls = []

    def call(self, connector, slot, **values):
        """The connector's command, in-process against the fakes; JSON out and back like the real slot."""
        self.assertEqual(connector.name, CONNECTOR)
        self.calls.append(slot)
        if slot == "inbox":
            prs = [item for role in ("reviewer", "author") for item in open_prs.list_inbox(self.bb, role)]
            result = {"runner": self.bb.runner(), "prs": prs}
        elif slot == "fetch":
            pr = fetch_mod.fetch(values["url"], self.bb)
            result = {"runner": self.bb.runner(), "pr": pr, "issue": fetch_mod.issue_for(pr["issue_keys"], self.jira)}
        elif slot == "gone":
            result = fetch_mod.gone(values["url"], self.bb)
        else:
            raise AssertionError(f"unexpected slot {slot}")
        return json.loads(json.dumps(result))

    def pr(self, id=412, title="FAC-101 Holds API", head="h1", **kw):
        key = self.bb.add_pr(id=id, title=title, head=head, comment_count=kw.pop("comment_count", 0), **kw)
        self.bb.add_file(key, "src/Hold.java", hunks=[(1, 1, lines(("ADDED", None, 1, "class Hold {}")))])
        self.bb.add_file(key, "web/package-lock.json", hunks=[(1, 1, lines(("ADDED", None, 1, "{}")))])
        return key

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(intake, "call", self.call), \
                mock.patch.object(sys, "argv", ["review_intake", "--connector", CONNECTOR, *args]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            intake.main()
        self.err = err.getvalue()
        return [line.split()[:1] + [line] for line in out.getvalue().splitlines()]

    def folder(self, id=412):
        return self.root / f"FAC-roombook-{id}"

    def load(self, name, id=412):
        return json.loads((self.folder(id) / name).read_text())

    def state(self, id=412, **fields):
        self.folder(id).mkdir(parents=True, exist_ok=True)
        firstmate_http.write_json(self.folder(id) / "state.json", fields)


class BatchTest(MainBase):
    def test_skips_drafts_bots_and_keyless_and_records_them(self):
        self.pr(id=1, draft=True)
        self.pr(id=2, author="@renovate-bot")  # its Bitbucket name (slug _renovate-bot)
        self.pr(id=3, title="Bump deps")
        self.pr(id=4)
        table = self.run_main()
        self.assertEqual([row[0] for row in table], ["full", "skipped", "skipped", "skipped"])
        self.assertEqual([s["reason"] for s in self.load_root("last-run.json")["skipped"]], ["draft", "bot", "no-key"])
        self.assertEqual(sorted(p.name for p in self.root.iterdir() if p.is_dir()), ["FAC-roombook-4"])

    def load_root(self, name):
        return json.loads((self.root / name).read_text())

    def test_first_review_writes_bundle_brief_and_run(self):
        self.pr(comment_count=3, open_task_count=1, updated=777)
        [row] = self.run_main()
        self.assertEqual(row[0], "full")
        self.assertIn("first review · brief", row[1])
        bundle = self.load("bundle.json")
        self.assertEqual((bundle["connector"], bundle["runner"], bundle["since"]), (CONNECTOR, "me", None))
        self.assertEqual([p["key"] for p in bundle["issue"]], ["FAC-100"])
        self.assertEqual((bundle["pr"]["comment_count"], bundle["pr"]["tracker"]["open_task_count"],
                          bundle["pr"]["updated"]), (3, 1, 777))
        self.assertEqual(intake.review_bundle.problems(bundle), [])
        self.assertEqual({f["path"]: f["generated"] for f in bundle["pr"]["files"]},
                         {"src/Hold.java": False, "web/package-lock.json": True})
        brief = (self.folder() / "brief.md").read_text()
        for text in ("# FAC-101 Holds API", "## Issue FAC-100", "FAC-101 (Ready For Development): API  ← this PR",
                     "class Hold {}", "Generated files, not shown", "## Rules", "Run: 1",
                     "reviewed from the diff only (no local clone found)",
                     "- Scope file: `~/.agents/skills/jira-formats/REVIEW-SCOPE.md`",
                     "## Hygiene checks", "~/.agents/skills/review-bitbucket-pr/SKILL.md#Hygiene"):
            self.assertIn(text, brief)
        self.assertNotIn("+ {}", brief)
        run = self.load("run.json")
        self.assertEqual((run["route"], run["changes"]["new_commits"], run["listing"]["files"]), ("full", False, 1))
        self.assertEqual((run["listing"]["open_tasks"], run["listing"]["approvals"]), (1, 0))
        last = self.load_root("last-run.json")
        self.assertEqual((last["inbox"], last["connector"]), (1, CONNECTOR))
        self.assertIn("FIRSTMATE_REPOS_ROOT", self.err)

    def test_a_pr_in_both_inboxes_is_reviewed_once_with_the_first_role(self):
        key = self.pr()
        self.bb.inbox["AUTHOR"].append(key)
        self.assertEqual(len(self.run_main()), 1)
        self.assertEqual(self.load("run.json")["listing"]["role"], "reviewer")

    def test_same_head_and_comments_is_skip_and_still_writes_run(self):
        self.pr(comment_count=2, updated=5)
        self.state(reviewed_commit="h1", updated=5, comment_count=2)
        [row] = self.run_main()
        self.assertEqual(row[0], "skip")
        self.assertEqual(self.load("run.json")["route"], "skip")
        self.assertFalse((self.folder() / "bundle.json").exists())
        self.assertEqual(self.calls, ["inbox"])

    def test_new_comments_route_writes_the_comments_brief_only(self):
        self.pr(comment_count=3, updated=6)
        self.state(reviewed_commit="h1", updated=5, comment_count=2)
        [row] = self.run_main()
        self.assertEqual(row[0], "comments")
        self.assertTrue((self.folder() / "comments-brief.md").exists())
        self.assertFalse((self.folder() / "brief.md").exists())

    def test_new_head_is_a_full_review_flagged_as_new_commits(self):
        self.pr(head="h2")
        self.state(reviewed_commit="h1", updated=1, comment_count=0)
        [row] = self.run_main()
        self.assertEqual(row[0], "full")
        self.assertTrue(self.load("run.json")["changes"]["new_commits"])

    def test_gone_pr_gets_one_lookup_recording_why(self):
        self.bb.add_pr(id=7, role=None, state="MERGED", closed=1_700_000_000_000)
        self.state(id=7, reviewed_commit="h1")
        # Archives written before review-loop: the old bundle shape still gives the URL.
        firstmate_http.write_json(self.folder(7) / "bundle.json",
                                  {"pr": {"project": "FAC", "repo": "roombook", "id": 7, "url": self.bb.url(id=7)}})
        self.state(id=8, reviewed_commit="h1")
        firstmate_http.write_json(self.folder(8) / "bundle.json",
                                  {"pr": {"project": "FAC", "repo": "roombook", "id": 8, "url": self.bb.url(id=8)}})
        self.run_main()
        gone = self.load("state.json", 7)["gone"]
        self.assertEqual(gone["state"], "MERGED")
        self.assertRegex(gone["date"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d$")
        self.assertEqual(self.load("state.json", 8)["gone"], {"state": "DELETED", "date": None})
        self.assertEqual(self.calls.count("gone"), 2)
        self.run_main()
        self.assertEqual(self.calls.count("gone"), 2)  # no lookups again

    def test_last_run_keeps_the_previous_time(self):
        self.pr()
        self.root.mkdir(parents=True)
        firstmate_http.write_json(self.root / "last-run.json", {"at": "2026-01-01T00:00"})
        self.run_main()
        self.assertEqual(self.load_root("last-run.json")["previous_at"], "2026-01-01T00:00")


class ConnectorSlotTest(MainBase):
    def test_no_issue_fetch_lists_the_pr_without_reviewing_it(self):
        self.pr(title="Bump deps")
        rules = {"draft": True, "bots": "bot-authors.txt", "no_issue": "fetch"}
        with mock.patch.object(intake.review_connector.Connector, "skip", lambda connector: rules):
            [row] = self.run_main()
        self.assertEqual(row[0], "skip")
        self.assertIn("no linked issue", row[1])
        self.assertEqual(self.load("bundle.json")["issue"], [])
        self.assertEqual(self.load("run.json")["route"], "skip")
        self.assertFalse((self.folder() / "brief.md").exists())

    def test_a_fetch_that_isnt_a_bundle_stops_the_run(self):
        self.pr()
        real = self.call

        def broken(connector, slot, **values):
            got = real(connector, slot, **values)
            if slot == "fetch":
                del got["pr"]["head_commit"]
                got["pr"]["threads"] = "none"
            return got

        self.call = broken
        with self.assertRaises(SystemExit) as caught:
            self.run_main()
        self.assertIn(f"{CONNECTOR} fetch of {self.bb.url()} isn't a PR bundle", str(caught.exception))
        self.assertFalse((self.folder() / "bundle.json").exists())

    def test_a_failed_command_stops_the_run_with_its_message(self):
        def failing(connector, slot, **values):
            raise intake.review_connector.ConnectorError(f"{connector.name} {slot} failed (bitbucket_open_prs exited 1)")

        self.call = failing
        with self.assertRaises(SystemExit) as caught:
            self.run_main()
        self.assertEqual(str(caught.exception), f"{CONNECTOR} inbox failed (bitbucket_open_prs exited 1)")

    def test_a_failed_gone_lookup_records_unknown(self):
        self.state(id=7, reviewed_commit="h1")
        firstmate_http.write_json(self.folder(7) / "bundle.json",
                                  {"connector": CONNECTOR, "pr": {"url": self.bb.url(id=7)}})
        real = self.call

        def gone_fails(connector, slot, **values):
            if slot == "gone":
                raise intake.review_connector.ConnectorError("gone failed")
            return real(connector, slot, **values)

        self.call = gone_fails
        self.run_main()
        self.assertEqual(self.load("state.json", 7)["gone"], {"state": "UNKNOWN", "date": None})

    def test_unknown_connector_exits(self):
        with mock.patch.object(sys, "argv", ["review_intake", "--connector", "nope"]):
            with self.assertRaises(SystemExit) as caught:
                intake.main()
        self.assertIn("no review connector named 'nope'", str(caught.exception))


class UrlModeTest(MainBase):
    def test_given_urls_skip_the_filters_and_always_review_in_full(self):
        self.pr(id=1, draft=True, title="no key", role=None)
        self.state(id=1, reviewed_commit="h1", updated=1_700_000_000_000, comment_count=0)
        [row] = self.run_main(self.bb.url(id=1))
        self.assertEqual(row[0], "full")
        self.assertIn("requested by URL", row[1])
        self.assertIn("No Jira issue", (self.folder(1) / "brief.md").read_text())
        self.assertFalse((self.root / "last-run.json").exists())
        self.assertEqual(self.calls, ["fetch"])

    # URL mode's item has no head_commit; run_record uses the
    # fetched PR's, so the same head isn't reported as new commits.
    def test_same_head_by_url_is_not_new_commits(self):
        self.pr(role=None)
        self.state(reviewed_commit="h1", updated=1, comment_count=0)
        self.run_main(self.bb.url())
        self.assertFalse(self.load("run.json")["changes"]["new_commits"])

    def test_role_is_author_when_the_runner_wrote_the_pr(self):
        self.pr(author="me", role=None)
        self.run_main(self.bb.url())
        self.assertEqual(self.load("run.json")["listing"]["role"], "author")
        self.assertIn("Your role: author (your own PR)", (self.folder() / "brief.md").read_text())

    def test_comments_flag_routes_to_comments(self):
        self.pr(role=None)
        [row] = self.run_main("--comments", self.bb.url())
        self.assertEqual(row[0], "comments")
        self.assertTrue((self.folder() / "comments-brief.md").exists())

    def test_comments_needs_exactly_one_url(self):
        for args in (["--comments"], ["--comments", self.bb.url(), self.bb.url(id=2)]):
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    self.run_main(*args)
                self.assertEqual(caught.exception.code, 2)

    def test_unparseable_url_exits(self):
        with self.assertRaises(SystemExit) as caught:
            self.run_main("https://bitbucket.test/nope")
        self.assertIn("Cannot parse PR URL", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
