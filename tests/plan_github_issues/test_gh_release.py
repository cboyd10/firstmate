"""gh_release: creates READY issues on GitHub after the lead's go, only in the
lead's own repos, with labels, milestone, and native blocking, edits a reserved
issue in place, and holds one (plan-github-issues RELEASE.md). Runs against the fake gh."""

import shutil
import subprocess
import tempfile
import unittest

import support
from fakes.gh import FakeGh

SCRIPTS = support.SKILLS / "personal" / "plan-github-issues" / "scripts"
SLUG = "004-archive"


class GhReleaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.fake = FakeGh(f"{self.tmp}/fake")
        self.fake.add_repo("lead/recipes", labels=["bug"])
        self.fake.add_issue("lead/recipes", 12, "Add the filter bar", milestone=SLUG, labels=["afk"])
        self.fake.update(lambda s: s["repos"]["lead/recipes"].update(next=41))

    def run_script(self, name, *args):
        return subprocess.run([str(SCRIPTS / name), *map(str, args)], capture_output=True, text=True,
                              env=self.fake.env)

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
        self.assertIn("isn't the lead's own repo", result.stdout)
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
