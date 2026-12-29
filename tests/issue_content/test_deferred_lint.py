"""deferred_lint checks a deferred issue file against DEFERRED.md's table, in
either heading syntax."""

import contextlib
import io
import pathlib
import re
import tempfile
import unittest

import support

dl = support.load_script("shared/issue-content/scripts/deferred_lint")
DEFERRED = support.SKILLS / "shared" / "issue-content" / "DEFERRED.md"

JIRA = """# Bulk release of holds

**Issue Type:** Improvement

**Labels:** deferred

**Status:** In Planning

## Description

h3. Idea
Release many holds at once from the holds list.
h3. Why it matters
Admins clear dozens of holds after an audit, one at a time.
h3. Why deferred
The single release must ship first.
h3. Trigger
Admins ask for it after single release ships.
h3. Known so far
* Holds live in one table.
h3. Rough size
medium, mostly the list screen
"""

GITHUB = """# Bulk release of holds

## Idea

Release many holds at once.

## Why it matters

Admins clear dozens of holds.

## Why deferred

Single release first.

## Trigger

Admins ask for it.

## Rough size

small
"""


class Lint(unittest.TestCase):
    def test_both_syntaxes_pass(self):
        self.assertEqual(dl.problems_of(JIRA), [])
        self.assertEqual(dl.problems_of(GITHUB), [])  # Known so far is optional

    def test_field_list_is_deferred_md_table(self):
        text = DEFERRED.read_text()
        names = re.findall(r"(?m)^\| ([A-Z][a-z ]+) \| (?:yes|no) \|", text)
        self.assertEqual([n for n, _ in dl.fields()], names)
        self.assertEqual([n for n, r in dl.fields() if not r], ["Known so far"])

    def test_missing_empty_and_out_of_order(self):
        text = GITHUB.replace("## Trigger\n\nAdmins ask for it.\n\n", "").replace("Single release first.", "")
        p = dl.problems_of(text)
        self.assertIn("Missing required field: Trigger.", p)
        self.assertIn("Why deferred is empty.", p)
        swapped = GITHUB.replace("## Idea", "## TMP").replace("## Why it matters", "## Idea").replace(
            "## TMP", "## Why it matters")
        self.assertTrue(any(l.startswith("Fields are out of order") for l in dl.problems_of(swapped)))

    def test_values(self):
        p = dl.problems_of(GITHUB.replace("\nsmall\n", "\n3 days\n"))
        self.assertIn("Rough size '3 days' must start with small, medium, or large.", p)

    def test_no_origin_field(self):
        """An effort or its date means nothing to a backlog reviewer (021 F17)."""
        self.assertNotIn("Origin", [name for name, _ in dl.fields()])
        p = dl.problems_of(GITHUB + "\n## Origin\n\neffort 009-holds, 2026-11-01\n")
        self.assertIn("## Origin: not a DEFERRED.md field.", p)

    def test_no_estimate_tasks_title_or_stray_sections(self):
        text = JIRA.replace("# Bulk release of holds\n", "").replace(
            "**Status:** In Planning", "**Status:** In Planning\n\n**Original Estimate:** 6h") + \
            "\n## Sub-tasks\n\nh3. Notes\nmore\n"
        p = dl.problems_of(text)
        self.assertIn("No `# ` title line.", p)
        self.assertIn("Has an estimate field; a deferred issue has none.", p)
        self.assertIn("Has a 'Sub-tasks' section; a deferred issue has none.", p)
        self.assertIn("h3. Notes: not a DEFERRED.md field.", p)

    def test_main_prints_and_exits(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "idea.md"
            path.write_text(GITHUB)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(dl.main(["deferred_lint", str(path)]), 0)
            self.assertEqual(out.getvalue().strip(), "Deferred OK")
            path.write_text(GITHUB.replace("## Trigger\n\nAdmins ask for it.\n", ""))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(dl.main(["deferred_lint", str(path)]), 1)
            self.assertIn("Missing required field: Trigger.", out.getvalue())


if __name__ == "__main__":
    unittest.main()
