"""gh_release: creates READY issues on GitHub after the user's go, only in the
user's own repos, with labels, milestone, and native blocking, edits a reserved
issue in place, and holds one (plan-github-issues RELEASE.md). Runs against the fake gh."""

import pathlib
import shutil
import subprocess
import tempfile
import unittest

import support
from fakes.gh import FakeGh

SCRIPTS = support.SKILLS / "personal" / "plan-github-issues" / "scripts"
SLUG = "004-archive"
DEFERRED_FILE = """# Share a recipe by link

**Labels:** deferred

## Idea

Share a recipe by link.

## Why it matters

Friends ask for recipes.

## Why deferred

Archive comes first.

## Trigger

A second user asks for it.

## Rough size

small

## Origin

standalone, 2026-12-01
"""


class GhReleaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.fake = FakeGh(f"{self.tmp}/fake")
        self.fake.add_repo("lead/recipes", labels=["bug"])
        self.fake.add_issue("lead/recipes", 12, "Add the filter bar", milestone=SLUG, labels=["afk"])
        self.fake.update(lambda s: s["repos"]["lead/recipes"].update(next=41))

    def run_script(self, name, *args, cwd=None):
        return subprocess.run([str(SCRIPTS / name), *map(str, args)], capture_output=True, text=True,
                              env=self.fake.env, cwd=cwd)

    def commands(self):
        return [" ".join(c[:2]) for c in self.fake.calls]


class Release(GhReleaseTest):
    def test_creates_the_issue_with_label_milestone_body_and_blocking(self):
        effort = support.github_effort(self.tmp, state="READY")
        result = self.run_script("gh_release", effort, 2)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.splitlines(), ["  lead/recipes: created labels afk, hitl, on-hold", "#2 -> #41"])
        issue = self.fake.issue("lead/recipes", 41)
        self.assertEqual(issue["title"], "Archive a recipe from the recipe list")
        self.assertEqual((issue["labels"], issue["milestone"], issue["blocked_by"]),
                         (["afk"], SLUG, ["lead/recipes#12"]))
        body = issue["body"]
        self.assertTrue(body.startswith("Cooks archive recipes"))
        self.assertIn("## Planned against\n\na1b2c3d", body)
        for absent in ("**Repo:**", "## Review", "## Attachments", "archive-mockup", "Audience"):
            self.assertNotIn(absent, body)
        self.assertEqual((effort / "MAP.md").read_text().count("| READY |"), 1)  # no map writes

    def test_creates_a_missing_milestone_and_another_repos_issue(self):
        self.fake.add_repo("lead/infra", labels=["afk", "hitl", "on-hold"])
        text = support.GITHUB_TICKET.read_text().replace("**Repo:** lead/recipes", "**Repo:** lead/infra")
        text = text.replace("- #12: the", "- lead/recipes#12: the")
        effort = support.github_effort(self.tmp, state="READY", ticket=text)
        result = self.run_script("gh_release", effort, 2)
        self.assertEqual(result.stdout.splitlines(), ["  lead/infra: created milestone 004-archive",
                                                      "#2 -> lead/infra#1"], result.stderr)
        self.assertEqual(self.fake.issue("lead/infra", 1)["blocked_by"], ["lead/recipes#12"])

    def test_refuses_a_repo_the_lead_does_not_own_before_writing(self):
        self.fake.add_repo("someone/recipes", permission="WRITE")
        text = support.GITHUB_TICKET.read_text().replace("**Repo:** lead/recipes", "**Repo:** someone/recipes")
        effort = support.github_effort(self.tmp, state="READY", ticket=text)
        result = self.run_script("gh_release", effort, 2)
        self.assertEqual(result.returncode, 1)
        self.assertIn("isn't the user's own repo", result.stdout)
        self.assertNotIn("label create", self.commands())
        self.assertNotIn("issue create", self.commands())

    def test_admin_rights_count_as_own(self):
        self.fake.add_repo("club/recipes", permission="ADMIN", labels=["afk", "hitl", "on-hold"])
        text = support.GITHUB_TICKET.read_text().replace("**Repo:** lead/recipes", "**Repo:** club/recipes")
        effort = support.github_effort(self.tmp, state="READY", ticket=text.replace("- #12: the", "- lead/recipes#12: the"))
        self.assertEqual(self.run_script("gh_release", effort, 2).returncode, 0)

    def test_refuses_a_ticket_that_is_not_ready_and_a_signed_out_gh(self):
        effort = support.github_effort(self.tmp, state="DRAFT")
        result = self.run_script("gh_release", effort, 2)
        self.assertEqual((result.returncode, result.stdout.strip()), (1, "Refused: #2 is DRAFT, not READY."))
        self.assertEqual(self.fake.calls, [])
        ready = support.github_effort(tempfile.mkdtemp(dir=self.tmp), state="READY")
        self.fake.update(lambda s: s.update(signed_in=False))
        result = self.run_script("gh_release", ready, 2)
        self.assertEqual(result.returncode, 1)
        self.assertIn("gh auth login", result.stdout)

    def test_no_native_blocking_keeps_the_text_line(self):
        self.fake.update(lambda s: s["repos"]["lead/recipes"].update(native_blocking=False))
        effort = support.github_effort(self.tmp, state="READY")
        result = self.run_script("gh_release", effort, 2)
        self.assertEqual(result.returncode, 0)
        self.assertIn("native blocking not wired", result.stdout)
        self.assertIn("- #12: the recipe list's filter bar", self.fake.issue("lead/recipes", 41)["body"])

    def test_a_reserved_id_is_edited_in_place_and_released_from_hold(self):
        self.fake.add_issue("lead/recipes", 30, "Old title", body="old", milestone=SLUG,
                            labels=["hitl", "on-hold"], blocked_by=["lead/recipes#12"])
        effort = support.github_effort(self.tmp, state="READY", key="#30 (reserved)")
        result = self.run_script("gh_release", effort, 2)
        self.assertEqual(result.stdout.splitlines()[-1], "#2 -> #30 (reserved, edited)", result.stderr)
        issue = self.fake.issue("lead/recipes", 30)
        self.assertEqual((issue["title"], issue["labels"]), ("Archive a recipe from the recipe list", ["afk"]))
        self.assertEqual(issue["blocked_by"], ["lead/recipes#12"])
        self.assertIsNone(self.fake.issue("lead/recipes", 41))
        self.assertNotIn("api -X", self.commands())  # the blocker was already wired

    def test_a_reserved_release_removes_a_stale_deferred(self):
        self.fake.update(lambda s: s["repos"]["lead/recipes"]["labels"].append("deferred"))
        self.fake.add_issue("lead/recipes", 30, "Old", body="old", milestone=SLUG, labels=["deferred", "on-hold"])
        effort = support.github_effort(self.tmp, state="READY", key="#30 (reserved)")
        result = self.run_script("gh_release", effort, 2)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.fake.issue("lead/recipes", 30)["labels"], ["afk"])


class Deferred(GhReleaseTest):
    def setUp(self):
        super().setUp()
        self.repo = support.github_effort(self.tmp).parents[2]
        self.file = pathlib.Path(self.tmp) / "share.md"
        self.file.write_text(DEFERRED_FILE)

    def test_creates_the_label_when_missing_then_the_issue(self):
        result = self.run_script("gh_release", "--deferred", self.file, cwd=self.repo)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.splitlines(), ["  lead/recipes: created label deferred", "#41"])
        issue = self.fake.issue("lead/recipes", 41)
        self.assertEqual((issue["title"], issue["labels"], issue["milestone"]),
                         ("Share a recipe by link", ["deferred"], None))
        self.assertTrue(issue["body"].startswith("## Idea"))
        self.assertNotIn("**Labels:**", issue["body"])

    def test_an_existing_label_is_not_created_again(self):
        self.fake.update(lambda s: s["repos"]["lead/recipes"]["labels"].append("deferred"))
        result = self.run_script("gh_release", "--deferred", self.file, cwd=self.repo)
        self.assertEqual(result.stdout.splitlines(), ["#41"], result.stderr)
        self.assertNotIn("label create", self.commands())

    def test_refuses_a_file_failing_the_lint_or_without_the_label_line(self):
        for text, why in ((DEFERRED_FILE.replace("## Trigger\n\nA second user asks for it.\n\n", ""), "deferred_lint"),
                          (DEFERRED_FILE.replace("**Labels:** deferred", "**Labels:** afk"), "Labels line")):
            with self.subTest(why=why):
                self.file.write_text(text)
                result = self.run_script("gh_release", "--deferred", self.file, cwd=self.repo)
                self.assertEqual(result.returncode, 1)
                self.assertIn(why, result.stdout)
                self.assertIsNone(self.fake.issue("lead/recipes", 41))

    def test_adopt_swaps_deferred_for_on_hold_in_one_edit(self):
        self.fake.update(lambda s: s["repos"]["lead/recipes"]["labels"].append("deferred"))
        self.fake.add_issue("lead/recipes", 21, "Share", labels=["deferred"])
        result = self.run_script("gh_release", "--adopt", "#21", cwd=self.repo)
        self.assertEqual(result.stdout.strip().splitlines()[-1], "#21 adopted: deferred -> on-hold", result.stderr)
        self.assertEqual(self.fake.issue("lead/recipes", 21)["labels"], ["on-hold"])
        self.assertEqual(self.commands().count("issue edit"), 1)

    def test_adopt_refuses_an_issue_that_is_not_deferred(self):
        result = self.run_script("gh_release", "--adopt", "#12", cwd=self.repo)
        self.assertEqual(result.returncode, 1)
        self.assertIn("isn't an open deferred issue", result.stdout)
        self.assertEqual(self.fake.issue("lead/recipes", 12)["labels"], ["afk"])


class Hold(GhReleaseTest):
    def test_hold_adds_on_hold(self):
        effort = support.github_effort(self.tmp, state="CANDIDATE")
        result = self.run_script("gh_release", effort, "--hold", "#12")
        self.assertEqual(result.stdout.strip().splitlines()[-1], "lead/recipes#12 on hold (label on-hold)")
        self.assertIn("on-hold", self.fake.issue("lead/recipes", 12)["labels"])

    def test_usage(self):
        effort = support.github_effort(self.tmp)
        self.assertEqual(self.run_script("gh_release", effort).returncode, 2)
        self.assertEqual(self.run_script("gh_release", effort, "--hold").returncode, 2)


if __name__ == "__main__":
    unittest.main()
