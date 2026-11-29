"""Tests for the issue_trace dev script."""

import json
import pathlib
import tempfile
import unittest

import support

it = support.load_script("../scripts/issue_trace")

EFFORT = "/r/.claude/efforts/001-x"


class Builder:
    """Writes a main transcript and its subagents the way Claude Code lays them out."""

    def __init__(self, root):
        self.root = pathlib.Path(root)
        self.main = self.root / "s1.jsonl"
        self.subagents = self.root / "s1" / "subagents"
        self.subagents.mkdir(parents=True)
        self.lines, self.turn, self.uid = [], 0, 0

    def _id(self):
        self.uid += 1
        return f"u{self.uid}"

    def assistant(self, *calls):
        self.turn += 1
        content = [{"type": "tool_use", "id": cid, "name": name, "input": inp} for cid, name, inp in calls]
        self.lines.append({"type": "assistant", "message": {"id": f"m{self.turn}", "content": content}})

    def result(self, cid, text):
        self.lines.append({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": cid, "content": [{"type": "text", "text": text}]}]}})

    def prompt(self, text):
        self.lines.append({"type": "user", "message": {"content": text}})

    def call(self, name, inp, result="ok"):
        cid = self._id()
        self.assistant((cid, name, inp))
        self.result(cid, result)

    def agent(self, kind, agent_id, description, prompt, calls=()):
        cid = self._id()
        self.assistant((cid, "Agent", {"subagent_type": kind, "description": description, "prompt": prompt}))
        self.result(cid, f"Async agent launched successfully.\nagentId: {agent_id} (internal ID)")
        sub = [{"type": "fork-context-ref", "agentId": agent_id}]
        for i, (name, inp, out) in enumerate(calls):
            sid = f"{agent_id}-c{i}"
            sub.append({"type": "assistant", "message": {"id": f"{agent_id}-m{i}", "content": [
                {"type": "tool_use", "id": sid, "name": name, "input": inp}]}})
            sub.append({"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": sid, "content": out}]}})
        (self.subagents / f"agent-{agent_id}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in sub))

    def notify(self, agent_id, result):
        self.prompt(f"<task-notification>\n<task-id>{agent_id}</task-id>\n<status>completed</status>\n"
                    f"<result>{result}</result>\n</task-notification>")

    def handback(self, agent_id, report):
        self.prompt(f'Another Claude session sent a message:\n<agent-message from="{agent_id}">\n{report}')

    def write(self):
        self.main.write_text("".join(json.dumps(r) + "\n" for r in self.lines))
        return str(self.main)


REPORT = """Status: WRITTEN
File: issues/7-release-a-hold.md
Questions: none
Terms: none
Map changes: Size 12h, Rests on D4, D5
Flags: none
Sources: HoldService.java:40-52, V12__holds.sql:3, D4, D5
Checks: J1-J24 pass; lint Issue OK"""


def fork_calls(read_files=("HoldService.java",), lint_out="Issue OK", extra=()):
    calls = [("Read", {"file_path": f"/repo/src/{f}"}, "code") for f in read_files]
    calls.append(("Write", {"file_path": f"{EFFORT}/issues/7-release-a-hold.md", "content": "x"}, "ok"))
    calls.append(("Bash", {"command": f'"$X/effort_map" {EFFORT} lint 7'}, lint_out))
    return calls + list(extra)


class Trace(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.b = Builder(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def trace(self, issue="#7"):
        return it.trace(self.b.write(), issue)

    def test_chain_lists_brief_revisions_and_reports_in_order(self):
        self.b.prompt("go")
        self.b.agent("fork", "f1", "Write issue #7", "Write #7 per WRITE.md", fork_calls())
        self.b.notify("f1", REPORT.replace("WRITTEN", "STOPPED"))
        self.b.call("SendMessage", {"to": "f1", "summary": "Answer to Q3", "message": "..."})
        self.b.notify("f1", REPORT)
        out = self.trace()
        chain = out.split("## Chain")[1].split("## Provenance")[0]
        self.assertIn("fork f1: Write issue #7", chain)
        self.assertIn("brief: Write #7 per WRITE.md", chain)
        self.assertLess(chain.index("report from f1: STOPPED"), chain.index("SendMessage to f1: Answer to Q3"))
        self.assertLess(chain.index("Answer to Q3"), chain.index("report from f1: WRITTEN"))

    def test_issue_file_path_and_bare_number_both_work(self):
        self.b.agent("fork", "f1", "Write issue #7", "brief", fork_calls())
        self.b.notify("f1", REPORT)
        for arg in ("7", "#7", f"{EFFORT}/issues/7-release-a-hold.md"):
            self.assertIn("fork f1", it.trace(self.b.write(), arg))

    def test_a_fork_belongs_to_the_first_issue_it_names(self):
        self.b.agent("fork", "f9", "Write setup issue #9", "Write #9. Unlike #7, it has no UI.", ())
        self.b.agent("fork", "f1", "Write issue #7", "brief", fork_calls())
        self.b.notify("f1", REPORT)
        out = self.trace()
        self.assertNotIn("f9", out.split("## Rule checks")[0])

    def test_provenance_separates_own_inherited_and_explore_reads(self):
        self.b.call("Read", {"file_path": "/repo/src/V12__holds.sql"})
        self.b.agent("Explore", "e1", "Find hold code", "find it",
                     [("Grep", {"pattern": "hold", "path": "/repo/src/HoldController.java"}, "hits")])
        self.b.handback("e1", "## Answer\nHoldController.java:10")
        self.b.agent("fork", "f1", "Write issue #7", "brief", fork_calls(("HoldService.java",)))
        self.b.notify("f1", REPORT.replace("V12__holds.sql:3", "V12__holds.sql:3, HoldController.java:10"))
        prov = self.trace().split("## Provenance")[1].split("## Rule checks")[0]
        self.assertIn("Decisions cited: D4, D5", prov)
        line = lambda name: next(l for l in prov.splitlines() if l.startswith(f"- {name}"))
        self.assertIn("fork f1 own turn", line("HoldService.java:40-52"))
        self.assertNotIn("<<", line("HoldService.java:40-52"))
        self.assertIn("inherited, main turn", line("V12__holds.sql:3"))
        self.assertIn("<< fork never read it", line("V12__holds.sql:3"))
        self.assertIn("Explore e1 hand-back", line("HoldController.java:10"))

    def test_missing_sources_is_reported(self):
        self.b.agent("fork", "f1", "Write issue #7", "brief", fork_calls())
        self.b.notify("f1", "Status: WRITTEN\nFile: issues/7-x.md")
        self.assertIn("no Sources", self.trace())

    def test_clean_fork_passes_rule_checks(self):
        self.b.agent("fork", "f1", "Write issue #7", "brief", fork_calls())
        self.b.notify("f1", REPORT)
        checks = self.trace().split("## Rule checks")[1]
        self.assertIn("Lint: 1 run(s); last printed: Issue OK", checks)
        for rule in ("rule 2 (own files only): ok", "rule 7 (replace only on a logged discard): ok",
                     "rule 1 (one fork at a time): ok", "rule 4 (main never reads the issue): ok",
                     "wide sweeps go to Explore: ok"):
            self.assertIn(rule, checks)
        self.assertIn("f1: WRITTEN", checks)

    def test_stray_edits_and_missing_lint_are_flagged(self):
        stray = [("Edit", {"file_path": f"{EFFORT}/MAP.md"}, "ok"),
                 ("Bash", {"command": "python3 - <<'EOF'\np='SESSION.md'; open(p,'w').write('x')\nEOF"}, "ok"),
                 ("Write", {"file_path": f"{EFFORT}/attachments/hold-list-mockup.html", "content": "x"}, "ok")]
        calls = [c for c in fork_calls(extra=stray) if "lint" not in str(c[1])]
        self.b.agent("fork", "f1", "Write issue #7", "brief", calls)
        self.b.notify("f1", REPORT)
        checks = self.trace().split("## Rule checks")[1]
        self.assertIn("Lint: never run on #7", checks)
        self.assertIn("rule 2 (own files only): VIOLATED", checks)
        self.assertIn("Edit /r/.claude/efforts/001-x/MAP.md", checks)
        self.assertIn("Bash edit naming SESSION.md", checks)
        self.assertNotIn("mockup.html", checks)

    def test_replacement_needs_a_logged_discard(self):
        self.b.agent("fork", "f1", "Write issue #7", "brief", ())
        self.b.notify("f1", "Status: BLOCKED")
        self.b.agent("fork", "f2", "Write issue #7", "brief, retry", fork_calls())
        self.b.notify("f2", REPORT)
        self.assertIn("1 replacement fork(s), 0 discard(s) logged", self.trace())

    def test_logged_discard_shows_in_chain_and_satisfies_rule_7(self):
        self.b.agent("fork", "f1", "Write issue #7", "brief", ())
        self.b.notify("f1", "Status: WRITTEN")
        self.b.call("Write", {"file_path": f"{EFFORT}/SESSION.md",
                              "content": "## This session\n- Fork discards: #7: wrong premise on hold types (c)\n"})
        self.b.agent("fork", "f2", "Write issue #7", "brief, corrected", fork_calls())
        self.b.notify("f2", REPORT)
        out = self.trace()
        self.assertIn("discard logged: #7: wrong premise on hold types (c)", out)
        self.assertIn("rule 7 (replace only on a logged discard): ok", out)

    def test_overlapping_forks_and_main_issue_reads_are_flagged(self):
        self.b.agent("fork", "f1", "Write issue #7", "brief", fork_calls())
        self.b.agent("fork", "f8", "Write issue #8", "brief", ())
        self.b.notify("f1", REPORT)
        self.b.call("Read", {"file_path": f"{EFFORT}/issues/7-release-a-hold.md"})
        checks = self.trace().split("## Rule checks")[1]
        self.assertIn("another fork started meanwhile: f8", checks)
        self.assertIn("rule 4 (main never reads the issue): read at main turn(s)", checks)

    def test_assumption_lines_are_listed_for_a_hand_check(self):
        self.b.agent("fork", "f1", "Write issue #7", "brief", fork_calls())
        self.b.notify("f1", REPORT + "\nI assumed holds can't overlap.")
        self.assertIn("check by hand", self.trace())
        self.assertIn("I assumed holds can't overlap.", self.trace())

    def test_wide_inline_sweep_is_flagged_unless_explore_ran(self):
        self.b.prompt("how do holds work?")
        for i in range(10):
            self.b.call("Read", {"file_path": f"/repo/src/main/java/Hold{i}.java"})
        self.b.prompt("next")
        self.b.call("Read", {"file_path": "/repo/src/main/java/Only.java"})
        out = self.trace("#99")
        self.assertIn("No fork names #99", out)
        self.assertIn("wide sweeps go to Explore: 1 stretch(es)", out)
        self.assertIn("10 code files read inline", out)

    def test_bad_issue_argument_exits(self):
        with self.assertRaises(SystemExit):
            self.trace("notes.md")


if __name__ == "__main__":
    unittest.main()
