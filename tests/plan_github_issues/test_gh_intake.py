"""gh_intake: the session-start report, status, descriptions, and verify, read
straight from GitHub (plan-github-issues RELEASE.md).
Runs against the fake gh."""

import json
import pathlib
import shutil
import subprocess
import tempfile
import unittest

import support
from fakes.gh import FakeGh

SCRIPTS = support.SKILLS / "personal" / "plan-github-issues" / "scripts"
SLUG = "004-archive"
OPEN_PR = {"number": 57, "state": "OPEN", "isDraft": False}
DEFERRED_BODY = """## Idea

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
DEFERRED_FILE = "# Share a recipe by link\n\n**Labels:** deferred\n\n" + DEFERRED_BODY


class GhIntakeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.fake = FakeGh(f"{self.tmp}/fake")
        self.fake.add_repo("lead/recipes", labels=["afk", "hitl", "on-hold"])

    def intake(self, effort, *args, cwd=None):
        result = subprocess.run([str(SCRIPTS / "gh_intake"), str(effort), *args], capture_output=True, text=True,
                                env=self.fake.env, cwd=cwd)
        return result.returncode, result.stdout

    def home(self, origin="git@github.com:lead/recipes.git"):
        """The home repo with no effort folder in use: (repo folder, effort folder)."""
        effort = support.github_effort(self.tmp, origin=origin)
        return effort.parents[2], effort

    def no_effort(self, *args, cwd):
        """gh_intake run with no effort folder (args start at the flag), from cwd."""
        result = subprocess.run([str(SCRIPTS / "gh_intake"), *args], capture_output=True, text=True,
                                env=self.fake.env, cwd=cwd)
        return result.returncode, result.stdout + result.stderr


class Report(GhIntakeTest):
    def test_a_clean_effort(self):
        self.fake.add_issue("lead/recipes", 12, "Add the filter bar", milestone=SLUG, state="CLOSED", reason="COMPLETED")
        code, out = self.intake(support.github_effort(self.tmp))
        self.assertEqual(code, 0)
        self.assertIn("Read from GitHub: lead/recipes (milestone 004-archive).", out)
        self.assertIn("1 released issues match", out)
        self.assertIn("## Exact title matches for map issues without an id\n\nNone.", out)
        self.assertIn("Every issue is closed as completed (1 issues).", out)

    def test_findings(self):
        self.fake.add_issue("lead/recipes", 12, "Add the filter bar", milestone="other")
        self.fake.add_issue("lead/recipes", 14, "Archive a recipe from the recipe list", milestone=SLUG)
        self.fake.add_issue("lead/recipes", 15, "Stray", milestone=SLUG)
        code, out = self.intake(support.github_effort(self.tmp))
        self.assertIn("| 1 | #12 | OPEN | Add the filter bar | milestone other on GitHub |", out)
        self.assertIn("| 2 | Archive a recipe from the recipe list | #14 | OPEN |", out)
        self.assertIn("| #15 | OPEN | Stray |", out)
        self.assertIn("Not every issue is closed as completed (3 of 3)", out)

    def test_missing_and_not_planned(self):
        effort = support.github_effort(self.tmp)
        code, out = self.intake(effort)
        self.assertEqual(code, 0, out)
        self.assertIn("| 1 | #12 |  |  | not on GitHub |", out)
        self.fake.add_issue("lead/recipes", 12, "Add the filter bar", milestone=SLUG, state="CLOSED", reason="NOT_PLANNED")
        self.assertIn("closed as not planned", self.intake(effort)[1])

    def test_unreachable(self):
        self.fake.update(lambda s: s["repos"].clear())
        code, out = self.intake(support.github_effort(self.tmp))
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("GitHub can't be read:"), out)


class Status(GhIntakeTest):
    def test_status_from_links_and_close_state(self):
        self.fake.add_issue("lead/recipes", 12, "Done", state="CLOSED", reason="COMPLETED")
        self.fake.add_issue("lead/recipes", 13, "Review", prs=[OPEN_PR])
        self.fake.add_issue("lead/recipes", 14, "Draft PR", prs=[{"number": 58, "state": "OPEN", "isDraft": True}])
        self.fake.add_issue("lead/recipes", 15, "Branch", branches=["15-branch"], labels=["afk"])
        self.fake.add_issue("lead/recipes", 16, "Held", labels=["afk", "on-hold"])
        code, out = self.intake(support.github_effort(self.tmp), "--status", "#12", "#13", "#14", "#15", "#16", "#99")
        self.assertEqual(out.splitlines()[2:], [
            "- #12: done (closed as completed); STARTED",
            "- #13: in review (pull request #57); STARTED",
            "- #14: started (pull request #58); STARTED",
            "- #15: started (branch 15-branch); STARTED",
            "- #16: open, nothing linked; unstarted; on hold",
            "- #99: not on GitHub"])


class Descriptions(GhIntakeTest):
    def test_description_and_descriptions(self):
        self.fake.add_issue("lead/recipes", 12, "Add the filter bar", body="Edit `src/recipes/routes.py`.\n")
        effort = support.github_effort(self.tmp)
        self.assertEqual(self.intake(effort, "--description", "#12"), (0, "Edit `src/recipes/routes.py`.\n\n"))
        code, out = self.intake(effort, "--descriptions")
        self.assertEqual(json.loads(out), {"id": "#12", "title": "Add the filter bar",
                                           "text": "Edit `src/recipes/routes.py`.\n", "subtasks": []})
        self.assertEqual(self.intake(effort, "--description", "#77")[0], 1)


class Verify(GhIntakeTest):
    def release(self, effort):
        self.fake.add_issue("lead/recipes", 12, "Add the filter bar", milestone=SLUG)
        result = subprocess.run([str(SCRIPTS / "gh_release"), str(effort), "2"], capture_output=True, text=True,
                                env=self.fake.env)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_a_released_issue_matches_its_file(self):
        effort = support.github_effort(self.tmp, state="READY")
        self.release(effort)
        code, out = self.intake(effort, "--verify", "#13", str(effort / "issues" / "2-archive.md"))
        self.assertEqual(code, 0)
        self.assertIn("Matches: everything the file posts is on GitHub as written (native blocking wired).", out)

    def test_every_difference(self):
        effort = support.github_effort(self.tmp, state="READY")
        self.release(effort)

        def change(s):
            issue = s["repos"]["lead/recipes"]["issues"]["13"]
            issue.update(title="Archive recipes", milestone=None, labels=["hitl"],
                         body=issue["body"].replace("a1b2c3d", "ffffff0"), blocked_by=["lead/recipes#9"])
        self.fake.update(change)
        code, out = self.intake(effort, "--verify", "#13", str(effort / "issues" / "2-archive.md"))
        self.assertIn("5 differences:", out)
        self.assertIn("- Title: file \"Archive a recipe from the recipe list\", GitHub \"Archive recipes\".", out)
        self.assertIn("- Label: the file is afk; GitHub has hitl.", out)
        self.assertIn("- Milestone: GitHub has none, not 004-archive.", out)
        self.assertIn("native blocking has lead/recipes#9", out)
        self.assertIn("Body differs", out)


class Deferred(GhIntakeTest):
    def test_lists_open_deferred_issues_in_the_home_repo(self):
        repo, _ = self.home()
        self.fake.add_repo("lead/other", labels=["deferred"])
        self.fake.add_issue("lead/recipes", 21, "Share a recipe by link", body=DEFERRED_BODY, labels=["deferred"])
        self.fake.add_issue("lead/recipes", 20, "No origin", body="## Idea\n\nx\n", labels=["deferred"])
        self.fake.add_issue("lead/recipes", 22, "Unlabeled", body=DEFERRED_BODY)
        self.fake.add_issue("lead/recipes", 23, "Closed", body=DEFERRED_BODY, labels=["deferred"],
                            state="CLOSED", reason="NOT_PLANNED")
        self.fake.add_issue("lead/other", 5, "Elsewhere", body=DEFERRED_BODY, labels=["deferred"])
        code, out = self.no_effort("--deferred", cwd=repo)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines(), ["#20 · No origin · ?",
                                            "#21 · Share a recipe by link · standalone, 2026-12-01"])

    def test_none_prints_nothing(self):
        repo, _ = self.home()
        self.assertEqual(self.no_effort("--deferred", cwd=repo), (0, ""))

    def test_github_unreachable_exits_3(self):
        repo, _ = self.home()
        self.fake.update(lambda s: s["repos"].clear())
        code, out = self.no_effort("--deferred", cwd=repo)
        self.assertEqual(code, 3)
        self.assertTrue(out.startswith("GitHub couldn't be reached"), out)

    def test_origin_not_on_github_exits_4(self):
        repo, _ = self.home(origin="git@gitlab.com:lead/recipes.git")
        code, out = self.no_effort("--deferred", cwd=repo)
        self.assertEqual(code, 4)
        self.assertIn("isn't inside a repo whose origin is on GitHub", out)


class NoEffortFolder(GhIntakeTest):
    def setUp(self):
        super().setUp()
        self.fake.update(lambda s: s["repos"]["lead/recipes"]["labels"].append("deferred"))
        self.repo, self.effort = self.home()
        self.file = pathlib.Path(self.tmp) / "share.md"
        self.file.write_text(DEFERRED_FILE)

    def test_status_with_dash_marks_deferred(self):
        self.fake.add_issue("lead/recipes", 21, "Share", labels=["deferred"])
        self.fake.add_issue("lead/recipes", 22, "Held", labels=["on-hold", "deferred"])
        code, out = self.intake("-", "--status", "#21", "#22", cwd=self.repo)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines(), ["# Status", "",
                                            "- #21: open, nothing linked; unstarted; deferred",
                                            "- #22: open, nothing linked; unstarted; on hold; deferred"])

    def test_status_in_an_effort_marks_deferred(self):
        self.fake.add_issue("lead/recipes", 21, "Share", labels=["deferred"])
        out = self.intake(self.effort, "--status", "#21")[1]
        self.assertIn("- #21: open, nothing linked; unstarted; deferred", out)

    def test_verify_a_deferred_file_matches(self):
        self.fake.add_issue("lead/recipes", 21, "Share a recipe by link", body=DEFERRED_BODY, labels=["deferred"])
        code, out = self.intake("-", "--verify", "#21", self.file, cwd=self.repo)
        self.assertEqual(code, 0, out)
        self.assertIn("Matches:", out)

    def test_verify_a_deferred_file_lists_each_difference(self):
        self.fake.add_issue("lead/recipes", 21, "Share recipes", body=DEFERRED_BODY.replace("small", "large"),
                            labels=["on-hold"], milestone=SLUG)
        code, out = self.intake("-", "--verify", "#21", self.file, cwd=self.repo)
        self.assertIn("5 differences:", out)
        self.assertIn("- Title: file \"Share a recipe by link\", GitHub \"Share recipes\".", out)
        self.assertIn("- Label `deferred` not set on GitHub.", out)
        self.assertIn("- Label: GitHub also has on-hold; a deferred issue has none of afk, hitl, on-hold.", out)
        self.assertIn(f"- Milestone: GitHub has {SLUG}; a deferred issue has none.", out)
        self.assertIn("Body differs", out)

    def test_verify_an_ordinary_file_with_deferred_still_set(self):
        effort = support.github_effort(pathlib.Path(self.tmp) / "second", state="READY")
        self.fake.add_issue("lead/recipes", 12, "Add the filter bar", milestone=SLUG)
        released = subprocess.run([str(SCRIPTS / "gh_release"), str(effort), "2"], capture_output=True, text=True,
                                  env=self.fake.env)
        self.assertEqual(released.returncode, 0, released.stdout)
        number = released.stdout.strip().splitlines()[-1].split("#")[-1]
        self.fake.update(lambda s: s["repos"]["lead/recipes"]["issues"][number]["labels"].append("deferred"))
        out = self.intake(effort, "--verify", f"#{number}", effort / "issues" / "2-archive.md")[1]
        self.assertIn("1 differences:", out)
        self.assertIn("- Label `deferred` still set.", out)

    def test_dash_with_the_report_or_descriptions_is_usage(self):
        self.assertEqual(self.intake("-", cwd=self.repo)[0], 2)
        self.assertEqual(self.intake("-", "--descriptions", cwd=self.repo)[0], 2)


if __name__ == "__main__":
    unittest.main()
