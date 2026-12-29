"""cold_read_check: the cold read's brief and its report check (issue-content
COLD-READ.md; planning-loop WRITE.md, Cold read), on a
GitHub effort, whose connector fails a plan that doesn't match its tables."""

import json
import shutil
import subprocess
import tempfile
import unittest

import support

SCRIPT = support.SKILLS / "shared" / "issue-content" / "scripts" / "cold_read_check"
PLAN = {"files": ["migrations/0007_archived_at.sql", "src/recipes/service.py", "src/recipes/routes.py",
                  "web/src/RecipeList.tsx", "tests/test_archive.py", "web/src/RecipeList.test.tsx"],
        "test_seams": ["RecipeService.archive", "GET /recipes", "`RecipeList`"],
        "verify": ["pytest -q"], "steps": ["Add the migration"]}


def report(**changes):
    out = {"model": "sonnet-5.5", "questions": [], "assumptions": [], "plan": dict(PLAN)}
    out.update(changes)
    return out


class ColdReadTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        text = support.GITHUB_TICKET.read_text()
        start = text.index("Cold read:")
        self.effort = support.github_effort(self.tmp, ticket=text[:start] + text[text.index("\n", start) + 1:])
        self.ticket = self.effort / "issues" / "2-archive.md"

    def run_check(self, *args):
        result = subprocess.run([str(SCRIPT), str(self.effort), "2", *args], capture_output=True, text=True)
        return result.returncode, result.stdout

    def check(self, data, *extra):
        path = self.effort / "cold-read" / "2.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(data))
        return self.run_check("--report", "cold-read/2.json", *extra)


class Brief(ColdReadTest):
    def test_brief_copies_what_reaches_the_target(self):
        code, out = self.run_check("--brief")
        self.assertEqual(code, 0, out)
        copy = self.effort / "cold-read" / "2-ticket.md"
        lines = out.splitlines()
        self.assertEqual(lines[0], f"Ticket:   {copy.resolve()}")
        self.assertEqual(lines[1], f"Repo:     {(self.effort.parents[2]).resolve()}")
        self.assertEqual(lines[2], "Headings: ##")
        self.assertIn("Read nothing else under .claude/efforts/", out)
        text = copy.read_text()
        self.assertTrue(text.startswith("# Archive a recipe from the recipe list\n\nCooks archive"))
        for absent in ("Audience", "**Repo:**", "## Review", "## Attachments", "archive-mockup", "Breakdown:"):
            self.assertNotIn(absent, text)
        self.assertIn("## Planned against\n\na1b2c3d", text)

    def test_brief_takes_another_repo(self):
        code, out = self.run_check("--brief", "--repo", self.tmp)
        self.assertIn(f"Repo:     {self.tmp}", out)


class Behind(ColdReadTest):
    """--brief warns on stderr when the repo's checkout is behind its origin branch (021 F9);
    the brief itself is unchanged, so the reader still gets it word for word."""

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True, capture_output=True)

    def run_brief(self, *extra):
        result = subprocess.run([str(SCRIPT), str(self.effort), "2", "--brief", *extra],
                                capture_output=True, text=True)
        return result.returncode, result.stdout, result.stderr

    def test_warns_when_behind(self):
        repo = self.effort.parents[2]
        up = f"{self.tmp}/up"
        self.git("init", "-q", "-b", "main", up)
        self.git("-C", up, "commit", "-q", "--allow-empty", "-m", "one")
        self.git("-C", up, "commit", "-q", "--allow-empty", "-m", "two")
        self.git("-C", str(repo), "remote", "set-url", "origin", up)
        self.git("-C", str(repo), "fetch", "-q", "origin")
        self.git("-C", str(repo), "checkout", "-q", "-B", "main", "origin/main")
        self.assertEqual(self.run_brief()[2], "")  # up to date
        self.git("-C", str(repo), "reset", "-q", "--hard", "HEAD~1")
        code, out, err = self.run_brief()
        self.assertEqual(code, 0, err)
        self.assertEqual(out.splitlines()[1], f"Repo:     {repo.resolve()}")
        self.assertNotIn("Warning", out)
        self.assertEqual(err.strip(), f"Warning: {repo.resolve()} is 1 commit behind origin/main (as of its last "
                         "fetch). Brief the reader on a worktree of origin/main: run --brief again with --repo "
                         "<it> (WRITE.md, Writers rule 10).")
        self.assertEqual(self.run_brief("--repo", self.tmp)[2], "")  # no upstream: nothing to warn


class Report(ColdReadTest):
    def setUp(self):
        super().setUp()
        self.run_check("--brief")

    def test_pass_writes_the_line_with_flags(self):
        code, out = self.check(report(assumptions=[{"section": "Out of scope", "text": "leave delete() alone"}]))
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines()[:3], ["PASS", "Cold read: pass, 0 questions, 1 assumption, sonnet-5.5",
                                                "- Assumption (Out of scope): leave delete() alone"])
        review = self.ticket.read_text().split("## Review\n")[1]
        self.assertTrue(review.startswith("\nBreakdown: One issue"))
        self.assertIn("(rules 2, 5).\nCold read: pass, 0 questions, 1 assumption, sonnet-5.5\n"
                      "- Assumption (Out of scope): leave delete() alone\n", review)

    def test_a_later_read_replaces_the_block_and_its_fixes(self):
        self.check(report(questions=[{"section": "Opening", "text": "Who archives?"}]))
        text = self.ticket.read_text().replace("- Failed: Question (Opening): Who archives?\n",
                                               "- Failed: Question (Opening): Who archives?\n  - Fixed: owners only.\n")
        self.ticket.write_text(text)
        self.check(report(), "--not-cold")
        review = self.ticket.read_text().split("## Review\n")[1]
        self.assertEqual(review.count("Cold read:"), 1)
        self.assertNotIn("Fixed:", review)
        self.assertIn("Cold read: not cold, 0 questions, 0 assumptions, sonnet-5.5\n\n###", review)

    def test_after_written_in_the_main_session(self):
        text = self.ticket.read_text().replace("(rules 2, 5).\n", "(rules 2, 5).\nWritten in the main session.\n")
        self.ticket.write_text(text)
        self.check(report())
        self.assertIn("Written in the main session.\nCold read: pass", self.ticket.read_text())

    def test_questions_and_binding_assumptions_fail(self):
        code, out = self.check(report(
            questions=[{"section": "Opening", "text": "Who archives?"}],
            assumptions=[{"section": "Recipe list, recipe row", "text": "menu order"},
                         {"section": "Test criteria", "text": "items"}]))
        self.assertEqual(code, 1)
        failed = ["Cold read: failed, 1 question, 2 assumptions, sonnet-5.5",
                  "- Failed: Question (Opening): Who archives?",
                  "- Failed: Assumption in a binding section (Recipe list, recipe row): menu order",
                  "- Failed: Assumption in a binding section (Test criteria): items"]
        self.assertEqual(out.splitlines()[:5], ["FAIL: 3 to fix"] + failed)
        self.assertIn("(rules 2, 5).\n" + "\n".join(failed) + "\n", self.ticket.read_text())

    def test_a_plan_that_misses_the_tables_fails(self):
        plan = dict(PLAN, files=PLAN["files"][1:] + ["src/recipes/models.py"])
        code, out = self.check(report(plan=plan))
        self.assertEqual(code, 1)
        self.assertIn("- Failed: Plan mismatch: Files to change has migrations/0007_archived_at.sql; the reader's "
                      "plan.files doesn't", out)
        self.assertIn("- Failed: Plan mismatch: the reader's plan.files has src/recipes/models.py; Files to change doesn't", out)

    def test_a_model_above_the_floor_says_so(self):
        code, out = self.check(report(model="opus-5.5"))
        self.assertIn("Cold read: pass, 0 questions, 0 assumptions, opus-5.5 (above the pickup floor, sonnet)",
                      out)

    def test_a_report_off_the_schema_is_no_report(self):
        code, out = self.check({"model": "", "questions": [{"section": "Nope", "text": "x"}], "plan": {}})
        self.assertEqual(code, 2)
        self.assertIn("Report invalid (treat it as no report):", out)
        self.assertIn("- model: needs the model the reader ran on", out)
        self.assertIn("- questions[0]: section 'Nope' isn't a heading in the ticket or \"Opening\"", out)
        self.assertIn("- assumptions: needs a list (empty when there are none)", out)
        self.assertIn("- plan.files: needs a list of strings", out)

    def test_refusals_and_usage(self):
        path = self.effort / "cold-read" / "report.json"
        path.write_text("{}")
        code, out = self.run_check("--report", "cold-read/report.json")
        self.assertEqual((code, out.startswith("Report invalid")), (2, True))
        text = self.ticket.read_text()
        self.ticket.write_text(text[:text.index("## Review")])
        code, out = self.check(report())
        self.assertEqual((code, out.startswith("Refused:")), (1, True))
        self.assertEqual(self.run_check("--bogus")[0], 2)


class Jira(unittest.TestCase):
    """The Jira connector fills cold_read with the base pass rule alone. Its
    description sections are `h3.` headings inside `## Description`, and its acceptance
    criteria sit under `## Acceptance Criteria`: each is a section of its own for the rule."""

    def setUp(self):
        from planning_loop.test_effort_map import DECISIONS, MAP
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        text = support.JIRA_TICKET.read_text()
        start = text.index("Cold read:")
        end = text.index("\n### ", start)
        self.effort = support.jira_effort(self.tmp, MAP, DECISIONS, ticket=text[:start] + text[end + 1:])
        self.ticket = self.effort / "issues" / "2-show-holds.md"

    def run_check(self, *args):
        result = subprocess.run([str(SCRIPT), str(self.effort), "2", *args], capture_output=True, text=True)
        return result.returncode, result.stdout

    def check(self, data):
        path = self.effort / "cold-read" / "2.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(data))
        return self.run_check("--report", "cold-read/2.json")

    def test_brief(self):
        code, out = self.run_check("--brief")
        self.assertEqual(code, 0, out)
        self.assertIn("Headings: h3.", out)
        copy = (self.effort / "cold-read" / "2-ticket.md").read_text()
        self.assertTrue(copy.startswith("# As an admin, I can see every open hold\n\n## Description"))
        for absent in ("**Issue Type:**", "**Original Estimate:** 12", "## Review", "## Attachments"):
            self.assertNotIn(absent, copy)

    def test_binding_sections_fail_whatever_their_heading(self):
        self.run_check("--brief")
        code, out = self.check(report(assumptions=[
            {"section": "Required behavior", "text": "admins only"},
            {"section": "Acceptance Criteria", "text": "the toast stays 5 seconds"},
            {"section": "Test criteria", "text": "a service test"}]))
        self.assertEqual(code, 1, out)
        self.assertEqual(out.splitlines()[2:5], [
            "- Failed: Assumption in a binding section (Required behavior): admins only",
            "- Failed: Assumption in a binding section (Acceptance Criteria): the toast stays 5 seconds",
            "- Failed: Assumption in a binding section (Test criteria): a service test"])

    def test_a_section_off_by_case_is_the_tickets_heading(self):
        """The reader's "Acceptance criteria" against the ticket's "Acceptance Criteria"
        rejected the whole report, and main read the ticket itself."""
        self.run_check("--brief")
        code, out = self.check(report(assumptions=[
            {"section": "acceptance  criteria", "text": "the toast stays 5 seconds"}]))
        self.assertEqual(code, 1, out)
        self.assertIn("- Failed: Assumption in a binding section (Acceptance Criteria): the toast stays 5 seconds",
                      out)

    def test_guide_assumptions_flag_and_no_plan_is_matched(self):
        self.run_check("--brief")
        code, out = self.check(report(assumptions=[
            {"section": "Implementation guide", "text": "Spring Data's derived-query naming"},
            {"section": "1. Holds endpoint returns open holds newest first", "text": "one controller method"}],
            plan=dict(PLAN, files=["somewhere/Else.java"])))
        self.assertEqual(code, 0, out)
        review = self.ticket.read_text().split("## Review", 1)[1]
        self.assertTrue(review.startswith(
            "\n\nBreakdown: One issue: one behavior, 12h, no reuse found (rules 2, 5).\n"
            "Cold read: pass, 0 questions, 2 assumptions, sonnet-5.5\n"
            "- Assumption (Implementation guide): Spring Data's derived-query naming\n"
            "- Assumption (1. Holds endpoint returns open holds newest first): one controller method\n"), review)


if __name__ == "__main__":
    unittest.main()
