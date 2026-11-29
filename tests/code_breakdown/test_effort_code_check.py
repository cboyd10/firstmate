"""effort_code_check over a real temp origin and clone: changed files cited by
local ticket files or released tickets (a fake connector's descriptions
command supplies them), path matching, --head, and the
fallbacks."""

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import textwrap
import unittest

import support

DESCRIPTIONS = """#!/usr/bin/env python3
import pathlib, sys
folder = pathlib.Path(__file__).resolve().parents[1]
if (folder / "fail").exists():
    sys.exit("cache unreadable")
lines = folder / "descriptions.jsonl"
print(lines.read_text() if lines.exists() else "", end="")
"""
FAKE = {"contract": 1, "name": "plan-fake", "target": {"name": "Fake", "outside": True},
        "slots": {"ticket": {"value": {"name": "fake issue", "id_pattern": "PROJ-[0-9]+", "id_example": "PROJ-1",
                                       "map_heading": "Issues", "heading_syntax": "##", "write_first": [],
                                       "kinds": {"vertical": "issue"}}},
                  "fingerprint": {"run": "descriptions {effort}"}}}
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True,
                          env={**os.environ, **GIT_ENV}).stdout.strip()


def commit(repo, files, message):
    for name, text in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "--short", "HEAD")


class CodeCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = pathlib.Path(self.tmp.name)
        self.origin = root / "origin"
        self.origin.mkdir()
        git(self.origin, "init", "-q", "-b", "main")
        self.base = commit(self.origin, {"api/src/HoldService.java": "1", "web/hold.component.ts": "1",
                                         "README.md": "x"}, "start")
        self.clone = root / "clone"
        git(root, "clone", "-q", str(self.origin), str(self.clone))
        skills = support.fake_skills_root(root, FAKE, {"scripts/descriptions": DESCRIPTIONS},
                                          copy=("shared/planning-loop", "shared/code-breakdown"))
        self.script = skills / "shared" / "code-breakdown" / "scripts" / "effort_code_check"
        self.connector = skills / "test" / "plan-fake"
        self.effort = root / "009-holds"
        (self.effort / "issues").mkdir(parents=True)
        self.write_map()

    def write_map(self, checked=None, key="PROJ-3", connector="plan-fake"):
        checked = checked or self.base
        (self.effort / "MAP.md").write_text(textwrap.dedent(f"""\
            # 009 · holds

            **Connector:** {connector} · **Started:** 2026-11-01 · **Updated:** 2026-11-01
            **Code checked:** {checked}

            ## Issues

            | # | Title | Kind | State | Key | Blocked by | Waits on | Rests on | Size |
            |---|---|---|---|---|---|---|---|---|
            | 1 | Show holds | vertical | RELEASED | {key} | — | — | D1 | 6h |
            | 2 | Place a hold | vertical | CANDIDATE | PROJ-4 (reserved) | — | — | D2 | |

            ## Open questions
            """))

    def cache_released(self, key, text):
        (self.connector / "descriptions.jsonl").write_text(json.dumps({"id": key, "text": text}) + "\n")

    def run_check(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("FIRSTMATE_")}
        env.update(GIT_ENV)
        return subprocess.run([sys.executable, str(self.script), *args], cwd=self.clone, capture_output=True,
                              text=True, env=env, timeout=60)

    def test_reports_changed_files_cited_by_issue_files_and_released_issues(self):
        (self.effort / "issues" / "02-place-hold.md").write_text("Edit `HoldService.java` and web/hold.component.ts.")
        self.cache_released("PROJ-3", "Change api/src/HoldService.java")
        new = commit(self.origin, {"api/src/HoldService.java": "2", "README.md": "y"}, "Hold | fix")
        result = self.run_check(str(self.effort))
        self.assertEqual(result.returncode, 0, result.stderr)
        out = result.stdout
        self.assertIn(f"Checked {self.base}..{new} on origin/main: 1 commits, 2 files changed.", out)
        self.assertIn("| api/src/HoldService.java |", out)
        self.assertIn("Hold / fix", out)  # pipes in subjects can't break the table
        self.assertIn("PROJ-3 (#1), issues/02-place-hold.md", out)
        self.assertNotIn("README.md |", out)
        self.assertNotIn("hold.component.ts |", out)  # cited but unchanged
        self.assertTrue(out.rstrip().endswith(f"**Code checked:** {new}"))

    def test_subtask_and_unplanned_text_is_searched(self):
        # The descriptions line carries sub-tasks as objects; the check reads them all.
        (self.connector / "descriptions.jsonl").write_text(json.dumps({
            "id": "PROJ-3", "title": "Holds", "text": "No paths here.",
            "subtasks": [{"key": "PROJ-31", "type": "Technical Task", "summary": "Endpoint",
                          "description": "Change api/src/HoldService.java", "estimate_hours": 6}],
            "unplanned": [{"key": "PROJ-39", "type": "Defect", "summary": "Broken in web/hold.component.ts",
                           "description": "", "estimate_hours": None}]}) + "\n")
        commit(self.origin, {"api/src/HoldService.java": "2", "web/hold.component.ts": "2"}, "both")
        out = self.run_check(str(self.effort)).stdout
        self.assertIn("| api/src/HoldService.java |", out)
        self.assertIn("| web/hold.component.ts |", out)

    def test_no_hits_says_none_and_reserved_keys_are_ignored(self):
        commit(self.origin, {"README.md": "y"}, "docs")
        result = self.run_check(str(self.effort))
        self.assertIn("None.", result.stdout)
        self.assertIn("not in Fake's descriptions, so not checked: PROJ-3", result.stdout)
        self.assertNotIn("PROJ-4", result.stdout)

    def test_waived_or_missing_connector_checks_local_files_only(self):
        (self.effort / "issues" / "a.md").write_text("api/src/HoldService.java")
        commit(self.origin, {"api/src/HoldService.java": "2"}, "change")
        cases = [(lambda: self.write_map(connector="plan-gone"), "Connector plan-gone: no connector named"),
                 (lambda: (self.effort / "MAP.md").write_text(
                     (self.effort / "MAP.md").read_text().replace("**Connector:** plan-fake · ", "")),
                  "The map has no Connector line"),
                 (lambda: self.waive_descriptions(), "plan-fake gives no released descriptions")]
        for setup, note in cases:
            self.write_map()
            setup()
            out = self.run_check(str(self.effort)).stdout
            self.assertIn(note, out)
            self.assertIn("issues/a.md", out)

    def waive_descriptions(self):
        data = json.loads((self.connector / "connector.json").read_text())
        data["slots"]["fingerprint"] = {"waive": "No released copies."}
        (self.connector / "connector.json").write_text(json.dumps(data))

    def test_failed_descriptions_command_is_a_note(self):
        (self.connector / "fail").write_text("")
        out = self.run_check(str(self.effort)).stdout
        self.assertIn("descriptions command failed (cache unreadable); released tickets aren't checked.", out)

    def test_path_matching_is_whole_trailing_segments(self):
        (self.effort / "issues" / "a.md").write_text("See Service.java and src/HoldService.java")
        commit(self.origin, {"api/src/HoldService.java": "2"}, "change")
        out = self.run_check(str(self.effort)).stdout
        self.assertIn("| api/src/HoldService.java |", out)
        self.assertIn("issues/a.md", out)
        (self.effort / "issues" / "a.md").write_text("See Service.java only")
        self.assertIn("None.", self.run_check(str(self.effort)).stdout)

    def test_long_logs_are_cut_to_three_commits(self):
        (self.effort / "issues" / "a.md").write_text("api/src/HoldService.java")
        for n in range(4):
            commit(self.origin, {"api/src/HoldService.java": str(n + 10)}, f"c{n}")
        self.assertIn(" ...", self.run_check(str(self.effort)).stdout)

    def test_map_without_code_checked_line_exits(self):
        (self.effort / "MAP.md").write_text("# 009\n")
        result = self.run_check(str(self.effort))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no `**Code checked:** <hash>` line", result.stderr)

    def test_head_prints_origin_default_branch_hash(self):
        new = commit(self.origin, {"README.md": "z"}, "docs")
        result = self.run_check("--head")
        self.assertEqual((result.returncode, result.stdout.strip()), (0, new))

    def test_failed_fetch_warns_and_uses_last_fetched_refs(self):
        git(self.clone, "remote", "set-url", "origin", str(pathlib.Path(self.tmp.name) / "gone"))
        result = self.run_check("--head")
        self.assertEqual((result.returncode, result.stdout.strip()), (0, self.base))
        self.assertIn("git fetch failed or timed out", result.stderr)

    def test_falls_back_to_origin_main_without_origin_head(self):
        git(self.clone, "remote", "set-head", "origin", "-d")
        self.assertEqual(self.run_check("--head").stdout.strip(), self.base)

    def test_bad_arguments_print_usage_and_exit_2(self):
        for args in [(), ("-x",), ("a", "b")]:
            result = self.run_check(*args)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Usage", result.stderr)


class ResolveMainWorktreeTest(unittest.TestCase):
    SCRIPT = support.SKILLS / "shared" / "worktree-conventions" / "scripts" / "resolve-main-worktree.sh"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name).resolve()

    def resolve(self, cwd):
        return subprocess.run([str(self.SCRIPT)], cwd=cwd, capture_output=True, text=True,
                              env={**os.environ, **GIT_ENV}, timeout=20)

    def repo(self, branch):
        repo = self.root / branch
        repo.mkdir()
        git(repo, "init", "-q", "-b", branch)
        commit(repo, {"a": "1"}, "start")
        return repo

    def test_prints_main_worktree_from_a_feature_worktree(self):
        main = self.repo("main")
        git(main, "worktree", "add", "-q", "-b", "feature", str(self.root / "feature"))
        result = self.resolve(self.root / "feature")
        self.assertEqual((result.returncode, result.stdout.strip()), (0, str(main)))

    def test_master_wins_over_main(self):
        master = self.repo("master")
        git(master, "branch", "main")
        git(master, "worktree", "add", "-q", str(self.root / "m"), "main")
        self.assertEqual(self.resolve(self.root / "m").stdout.strip(), str(master))

    def test_prunable_worktree_is_skipped(self):
        main = self.repo("dev")
        git(main, "branch", "main")
        git(main, "worktree", "add", "-q", str(self.root / "mainwt"), "main")
        subprocess.run(["rm", "-rf", str(self.root / "mainwt")], check=True)
        result = self.resolve(main)
        self.assertEqual((result.returncode, result.stdout), (0, ""))

    def test_outside_a_repo_prints_nothing(self):
        result = self.resolve(self.root)
        self.assertEqual((result.returncode, result.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
