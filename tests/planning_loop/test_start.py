"""effort_map start: session start's checks in one call. A fake connector's
intake, descriptions, and code check scripts each print one known line, log
that they ran, and exit with the code a `<script>.exit` file in the connector
folder names (0 when absent), so each part's output and failure is whatever the
test says it is."""

import contextlib
import io
import json
import pathlib
import subprocess
import tempfile
import textwrap
import unittest
from unittest import mock

import support

SCRIPT = """#!/usr/bin/env python3
import pathlib, sys
here = pathlib.Path(__file__).resolve()
folder = here.parents[1]
with open(folder / "ran.log", "a") as log:
    log.write(" ".join([here.name] + sys.argv[1:]) + "\\n")
out = folder / (here.name + ".out")
print(out.read_text() if out.exists() else {out!r}, end="")
print({err!r}, end="", file=sys.stderr)
code = folder / (here.name + ".exit")
sys.exit(int(code.read_text()) if code.exists() else 0)
"""
SETUP = {"id": "PROJ-2", "title": "Set up", "text": "The project exists.", "subtasks": []}
SHOW = {"id": "PROJ-3", "title": "Show holds", "text": "Admins see holds.", "subtasks": []}
DESCRIPTIONS = "".join(json.dumps(r) + "\n" for r in (SETUP, SHOW))
FAKE = {"contract": 1, "name": "plan-fake", "target": {"name": "Fake", "outside": True},
        "slots": {"ticket": {"value": {"name": "fake issue", "id_pattern": "PROJ-[0-9]+", "id_example": "PROJ-1",
                                       "map_heading": "Issues", "heading_syntax": "h3.", "write_first": [],
                                       "kinds": {"vertical": "issue"}}},
                  "container": {"value": {"label": "Epic"}},
                  "intake": {"run": "intake {effort}"},
                  "fingerprint": {"run": "descriptions {effort}"},
                  "source_drift": {"run": "codecheck {effort}"}},
        "bends": []}
MAP = textwrap.dedent("""\
    # 009 · holds

    **Status:** OPEN · **Home repo:** app · **Epic:** {epic}
    **Connector:** plan-fake · **Started:** 2026-11-01 · **Updated:** 2026-11-01

    ## Ready to release

    - #3 Release a hold (issues/3-release.md)

    ## Issues

    | # | Title | Kind | State | Key | Blocked by | Waits on | Rests on | Size |
    |---|---|---|---|---|---|---|---|---|
    | 1 | Set up | vertical | {state} | {key1} | — | — | — | 3h |
    | 2 | Show holds | vertical | {state} | {key2} | — | — | — | 6h |
    | 3 | Release a hold | vertical | READY | | — | — | — | 6h |

    ## Out of scope

    None.
    """)
RELEASED = {"epic": "PROJ-1", "state": "RELEASED", "key1": "PROJ-2", "key2": "PROJ-3"}
DRIFT_STARTED = ["Drift: 0 changed, 0 unchanged, 2 started.",
                 "PROJ-2 (#1): fingerprint started now; earlier edits not checked.",
                 "PROJ-3 (#2): fingerprint started now; earlier edits not checked."]


HOME = str(pathlib.Path.home())


def absolute(check_lines):
    """check's lines as start prints them: each Read line's ~/ spelled out."""
    return [l.replace("~/", HOME + "/") if l.startswith("Read: ") else l for l in check_lines]


class StartTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = pathlib.Path(self.tmp.name)
        files = {"scripts/intake": SCRIPT.format(out="intake: PROJ-3 has 1 new comment\n",
                                                 err="intake: cache is 2 hours old\n"),
                 "scripts/descriptions": SCRIPT.format(out=DESCRIPTIONS, err=""),
                 "scripts/codecheck": SCRIPT.format(out="Cited files that changed: src/Hold.java\n", err="")}
        skills = support.fake_skills_root(root, FAKE, files, copy=("shared/planning-loop", "shared/issue-content"))
        self.connector = skills / "test" / "plan-fake"
        self.em = support.load_script("shared/planning-loop/scripts/effort_map")
        patch = mock.patch.object(self.em.connector, "SKILLS_ROOT", skills)
        patch.start()
        self.addCleanup(patch.stop)
        self.effort = root / "009-holds"
        (self.effort / "issues").mkdir(parents=True)
        (self.effort / "issues" / "3-release.md").write_text("# Release a hold\n\n## Description\n\nx\n")
        self.write_map(**RELEASED)

    def write_map(self, **fields):
        (self.effort / "MAP.md").write_text(MAP.format(**fields))

    def set_connector(self, **changes):
        data = json.loads(json.dumps(FAKE))
        for key, value in changes.items():
            if key == "bends":
                data["bends"] = value
            else:
                data["slots"][key] = value
        (self.connector / "connector.json").write_text(json.dumps(data))

    def exit_with(self, script, code):
        (self.connector / f"{script}.exit").write_text(str(code))

    def ran(self):
        log = self.connector / "ran.log"
        return log.read_text().splitlines() if log.exists() else []

    def run_map(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = self.em.main(["effort_map", str(self.effort), *args])
        return code, out.getvalue(), err.getvalue()

    def parts(self, out):
        """{heading: [lines]} in printed order, blank separator lines dropped."""
        parts, current = {}, None
        for line in out.splitlines():
            if line.startswith("## "):
                current = line[3:]
                parts[current] = []
            elif line.strip():
                parts[current].append(line)
        return parts


class Parts(StartTest):
    def test_parts_in_order(self):
        code, out, _ = self.run_map("start")
        parts = self.parts(out)
        self.assertEqual(list(parts), ["Read", "Intake", "Drift", "Code check", "Check"])
        self.assertTrue(out.startswith("## Read\n"))
        self.assertEqual(parts["Intake"], ["intake: PROJ-3 has 1 new comment", "intake: cache is 2 hours old"])
        self.assertEqual(parts["Drift"], DRIFT_STARTED)
        self.assertEqual(parts["Code check"], ["Cited files that changed: src/Hold.java"])
        self.assertIn("Next: RELEASE #3", parts["Check"])
        effort = str(self.effort)
        self.assertEqual(self.ran(), [f"intake {effort}", f"descriptions {effort}", f"codecheck {effort}"])
        self.assertEqual(code, self.run_map("check")[0])

    def test_check_part_matches_check(self):
        code, out, _ = self.run_map("start")
        check_code, check_out, _ = self.run_map("check")  # the map as drift left it
        self.assertEqual(out.split("## Check\n", 1)[1].strip("\n").splitlines(),
                         absolute(check_out.strip("\n").splitlines()))
        self.assertEqual(code, check_code)
        self.assertIn("## Released fingerprints", (self.effort / "MAP.md").read_text())


class Intake(StartTest):
    def test_intake_needs_an_id(self):
        self.write_map(epic="none", state="CANDIDATE", key1="", key2="")
        _, out, _ = self.run_map("start")
        self.assertEqual(self.parts(out)["Intake"], ["Skipped: the map has no container id or ticket id yet."])
        self.assertNotIn(f"intake {self.effort}", self.ran())

    def test_a_container_id_alone_runs_intake(self):
        self.write_map(epic="PROJ-1", state="CANDIDATE", key1="", key2="")
        _, out, _ = self.run_map("start")
        self.assertEqual(self.parts(out)["Intake"][0], "intake: PROJ-3 has 1 new comment")
        self.assertIn(f"intake {self.effort}", self.ran())

    def test_a_reserved_id_alone_runs_intake(self):
        for epic in ("—", ""):
            with self.subTest(epic=epic):
                (self.connector / "ran.log").unlink(missing_ok=True)
                self.write_map(epic=epic, state="CANDIDATE", key1="PROJ-2 (reserved)", key2="")
                self.run_map("start")
                self.assertIn(f"intake {self.effort}", self.ran())

    def test_silent_intake_leaves_no_lines(self):
        (self.connector / "scripts" / "intake").write_text(SCRIPT.format(out="", err=""))
        _, out, _ = self.run_map("start")
        self.assertEqual(self.parts(out)["Intake"], [])
        self.assertIn("## Intake\n\n## Drift\n", out)


class Waived(StartTest):
    def test_waived_slots_skip(self):
        self.set_connector(intake={"waive": "no intake here"}, source_drift={"waive": "no code"},
                           fingerprint={"waive": "no descriptions"})
        for fields in (RELEASED, dict(epic="none", state="CANDIDATE", key1="", key2="")):
            with self.subTest(fields=fields):
                self.write_map(**fields)
                code, out, _ = self.run_map("start")
                parts = self.parts(out)
                self.assertEqual(parts["Intake"], ["Skipped: the connector waives intake."])
                self.assertEqual(parts["Drift"], self.run_map("drift")[1].splitlines())
                self.assertEqual(parts["Code check"], ["Skipped: the connector waives source_drift."])
                self.assertEqual(list(parts), ["Read", "Intake", "Drift", "Code check", "Check"])
                self.assertEqual(self.ran(), [])

    def test_no_released_ticket(self):
        self.write_map(epic="PROJ-1", state="CANDIDATE", key1="", key2="")
        _, out, _ = self.run_map("start")
        self.assertEqual(self.parts(out)["Drift"], ["No released tickets; nothing to check."])


class Failures(StartTest):
    def test_failed_commands_keep_going(self):
        self.exit_with("intake", 3)
        self.exit_with("descriptions", 1)
        self.exit_with("codecheck", 4)
        code, out, _ = self.run_map("start")
        parts = self.parts(out)
        self.assertEqual(list(parts), ["Read", "Intake", "Drift", "Code check", "Check"])
        self.assertEqual(parts["Intake"], ["intake: PROJ-3 has 1 new comment", "intake: cache is 2 hours old",
                                           "Exited 3."])
        self.assertEqual(len(parts["Drift"]), 1)
        self.assertTrue(parts["Drift"][0].startswith("Refused: "), parts["Drift"])
        self.assertEqual(parts["Drift"], self.run_map("drift")[1].splitlines())
        self.assertEqual(parts["Code check"], ["Cited files that changed: src/Hold.java", "Exited 4."])
        check_code, check_out, _ = self.run_map("check")
        self.assertEqual(parts["Check"], absolute(check_out.splitlines()))
        self.assertEqual(code, check_code)

    def test_exit_code_is_checks(self):
        self.exit_with("intake", 3)
        self.assertEqual(self.run_map("start")[0], 0)  # Map OK: a clean map, whatever intake exits
        self.assertEqual(self.run_map("check")[0], 0)
        text = (self.effort / "MAP.md").read_text()
        (self.effort / "MAP.md").write_text(text.replace("- #3 Release a hold (issues/3-release.md)", "Nothing yet."))
        code, out, _ = self.run_map("start")
        self.assertEqual(code, 1)
        self.assertNotIn("Map OK", self.parts(out)["Check"])


class Hooks(StartTest):
    def test_session_start_hooks(self):
        self.set_connector(bends=[
            {"kind": "hook", "point": "session-start", "do": "RELEASE.md#Say what changed", "reason": "the lead asked"},
            {"kind": "hook", "point": "before-sign-off", "do": "RELEASE.md#Risk", "reason": "risk first"},
            {"kind": "hook", "point": "session-start", "run": "intake {effort} --report", "reason": "a report"}])
        _, out, _ = self.run_map("start")
        parts = self.parts(out)
        self.assertEqual(list(parts), ["Read", "Intake", "Drift", "Code check", "Hooks", "Check"])
        self.assertEqual(parts["Hooks"], [
            "Bend: hook session-start: RELEASE.md#Say what changed (the lead asked)",
            "Bend: hook session-start: intake {effort} --report (a report)"])

    def test_no_hooks_no_heading(self):
        self.set_connector(bends=[{"kind": "hook", "point": "before-sign-off", "do": "RELEASE.md#Risk",
                                   "reason": "risk first"}])
        _, out, _ = self.run_map("start")
        self.assertNotIn("## Hooks", out)


class Edges(StartTest):
    def test_no_connector_diagnosing_and_usage(self):
        text = (self.effort / "MAP.md").read_text()
        (self.effort / "MAP.md").write_text(text.replace("**Connector:** plan-fake · ", ""))
        code, out, _ = self.run_map("start")
        parts = self.parts(out)
        skipped = ["Skipped: the map has no usable connector."]
        self.assertEqual(list(parts), ["Read", "Intake", "Drift", "Code check", "Check"])
        self.assertEqual([parts["Intake"], parts["Drift"], parts["Code check"]], [skipped] * 3)
        check_code, check_out, _ = self.run_map("check")
        self.assertEqual(parts["Check"], absolute(check_out.splitlines()))
        self.assertTrue(any("no Connector line" in line for line in parts["Check"]), parts["Check"])
        self.assertEqual(code, check_code)
        self.assertEqual(self.ran(), [])

    def test_unknown_connector(self):
        text = (self.effort / "MAP.md").read_text()
        (self.effort / "MAP.md").write_text(text.replace("plan-fake", "plan-missing"))
        _, out, _ = self.run_map("start")
        self.assertEqual(self.parts(out)["Drift"], ["Skipped: the map has no usable connector."])

    def test_diagnosing_map(self):
        text = (self.effort / "MAP.md").read_text()
        (self.effort / "MAP.md").write_text(text.replace(
            "**Status:** OPEN", "**Status:** DIAGNOSING").replace("**Started:**", "**Diagnosed by:** debug-fake · **Started:**"))
        code, out, _ = self.run_map("start")
        parts = self.parts(out)
        self.assertEqual(list(parts), ["Read", "Check"])
        self.assertIn("Next: DIAGNOSING (run /debug-fake 009)", parts["Check"])
        check_code, check_out, _ = self.run_map("check")
        self.assertEqual(parts["Check"], absolute(check_out.splitlines()))
        self.assertEqual(code, check_code)
        self.assertEqual(self.ran(), [])

    def test_any_argument_is_usage(self):
        for extra in (["extra"], ["--set-aside", "3"], ["--writing", "2"]):
            with self.subTest(extra=extra):
                code, out, err = self.run_map("start", *extra)
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn("effort_map <effort folder> check", err)
        self.assertEqual(self.ran(), [])


class ReadPart(StartTest):
    """`## Read`: every file session start reads, as an absolute path, so no step needs a cd or
    a glob (021 F3); and a warning when the home repo is behind its origin branch (021 F9)."""

    def git(self, *args, cwd):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "init.defaultBranch=main",
                        *args], cwd=cwd, check=True, capture_output=True)

    def move_to_repo(self, repo):
        """The effort at <repo>/.claude/efforts/009-holds, as a shared-doc root holds it."""
        target = repo / ".claude" / "efforts" / "009-holds"
        target.parent.mkdir(parents=True)
        self.effort.rename(target)
        self.effort = target
        return repo / ".claude" / "context"

    def test_bare_effort_lists_the_map_header(self):
        _, out, _ = self.run_map("start")
        self.assertEqual(self.parts(out)["Read"], [f"{self.effort.resolve()}/MAP.md (lines 1-5: the header)"])

    def test_lists_effort_and_context_files_absolute(self):
        repo = pathlib.Path(self.tmp.name) / "app"
        context = self.move_to_repo(repo)
        context.mkdir()
        for name in ("GLOSSARY.md", "PLANNING-RULES.md"):
            (context / name).write_text("x\n")
        for name in ("SESSION.md", "ORIENTATION.md"):
            (self.effort / name).write_text("x\n")
        effort, ctx = self.effort.resolve(), context.resolve()
        _, out, _ = self.run_map("start")
        self.assertEqual(self.parts(out)["Read"], [
            f"{effort}/SESSION.md", f"{effort}/ORIENTATION.md", f"{effort}/MAP.md (lines 1-5: the header)",
            f"{ctx}/GLOSSARY.md", f"{ctx}/PLANNING-RULES.md"])
        (context / "GLOSSARY.md").unlink()
        (context / "CONTEXT.md").write_text("x\n")
        (context / "RELATED-REPOS.md").write_text("x\n")
        _, out, _ = self.run_map("start")
        self.assertEqual(self.parts(out)["Read"][3:], [
            f"{ctx}/CONTEXT.md (move it to GLOSSARY.md first)", f"{ctx}/RELATED-REPOS.md",
            f"{ctx}/PLANNING-RULES.md"])

    def test_check_read_lines_are_absolute(self):
        _, out, _ = self.run_map("start")
        reads = [l for l in self.parts(out)["Check"] if l.startswith("Read: ")]
        self.assertTrue(reads)
        self.assertFalse([l for l in reads if "~" in l], reads)
        self.assertIn(f"{HOME}/.agents/skills/planning-loop/LOOP.md", reads[0])

    def test_warns_when_the_home_repo_is_behind_origin(self):
        origin = pathlib.Path(self.tmp.name) / "origin"
        origin.mkdir()
        self.git("init", cwd=origin)
        self.git("commit", "--allow-empty", "-m", "one", cwd=origin)
        repo = pathlib.Path(self.tmp.name) / "app"
        self.git("clone", str(origin), str(repo), cwd=self.tmp.name)
        self.move_to_repo(repo)
        _, out, _ = self.run_map("start")
        self.assertFalse([l for l in self.parts(out)["Read"] if l.startswith("Warning:")])
        self.git("commit", "--allow-empty", "-m", "two", cwd=origin)
        self.git("commit", "--allow-empty", "-m", "three", cwd=origin)
        self.git("fetch", cwd=repo)
        _, out, _ = self.run_map("start")
        self.assertEqual(self.parts(out)["Read"][-1],
                         f"Warning: {repo.resolve()} is 2 commits behind origin/main (as of its last fetch). "
                         "Writers and cold readers read a worktree of origin/main (WRITE.md, Writers rule 10).")


class CheckUnchanged(StartTest):
    """check's output on the start fixture, worked out by hand from its docstring: start
    leaves check's arguments and lines alone (TR-2, AC-16)."""

    def test_check_lines(self):
        read = "Read: ~/.agents/skills/planning-loop/LOOP.md (2 · RELEASE)"
        self.assertEqual(self.run_map("check")[:2], (0, f"Map OK\nNext: RELEASE #3\n{read}\n"))
        self.assertEqual(self.run_map("check", "--set-aside", "3")[:2], (0, f"Map OK\nNext: RELEASE #3\n{read}\n"))
        self.assertEqual(self.run_map("check", "--writing", "3")[:2],
                         (0, "Map OK\nNext: WRITING #3 (wait for its report)\n"))

    def test_bend_lines_on_check(self):
        self.set_connector(bends=[
            {"kind": "hook", "point": "after-release", "run": "intake {effort}", "reason": "refresh"},
            {"kind": "hook", "point": "session-start", "do": "RELEASE.md#Say what changed", "reason": "asked"}])
        lines = self.run_map("check")[1].splitlines()
        self.assertEqual([line for line in lines if line.startswith("Bend: ")],
                         ["Bend: hook after-release: intake {effort} (refresh)"])


if __name__ == "__main__":
    unittest.main()
