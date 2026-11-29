import contextlib
import io
import json
import pathlib
import tempfile
import unittest

import support

sc = support.load_script("../scripts/session_cost")

EFFORT = ".claude/efforts/001-x"


def bash(command):
    return ("Bash", {"command": command})


class Categorize(unittest.TestCase):
    def cat(self, name, tool_input):
        return sc.categorize(name, tool_input)

    def test_issue_file_writes(self):
        self.assertEqual(self.cat("Write", {"file_path": f"/r/{EFFORT}/issues/12-holds.md", "content": "x"}), sc.ISSUES)
        self.assertEqual(self.cat("Edit", {"file_path": f"/r/{EFFORT}/issues/12-holds.md"}), sc.ISSUES)
        self.assertEqual(self.cat(*bash("python3 - <<'EOF'\np='issues/12-holds.md'; s=open(p).read()\ns=s.replace('a','b'); open(p,'w').write(s)\nEOF")), sc.ISSUES)
        self.assertEqual(self.cat(*bash("cat > issues/12-holds.md <<'EOF'\nbody\nEOF")), sc.ISSUES)

    def test_reading_an_issue_file_is_an_effort_read(self):
        self.assertEqual(self.cat("Read", {"file_path": f"/r/{EFFORT}/issues/12-holds.md"}), sc.EFFORT_READS)
        self.assertEqual(self.cat(*bash("sed -n 1,40p issues/12-holds.md 2>&1")), sc.EFFORT_READS)

    def test_state_transition_touching_map_and_issue_is_bookkeeping(self):
        cmd = ("python3 - <<'EOF'\np='issues/12-holds.md'; s=open(p).read()\n"
               "open(p,'w').write(s[:s.index('## Review')])\np='MAP.md'; s=open(p).read()\n"
               "s=s.replace('| 12 | READY |','| 12 | RELEASED |'); open(p,'w').write(s)\nEOF")
        self.assertEqual(self.cat(*bash(cmd)), sc.BOOKKEEPING)
        self.assertEqual(self.cat(*bash("rm issues/12-holds.md attachments/12-mock.html")), sc.BOOKKEEPING)

    def test_bookkeeping(self):
        self.assertEqual(self.cat("Edit", {"file_path": f"/r/{EFFORT}/DECISIONS.md"}), sc.BOOKKEEPING)
        self.assertEqual(self.cat(*bash("sed -i 's/a/b/' SESSION.md")), sc.BOOKKEEPING)
        self.assertEqual(self.cat(*bash("echo '- note' >> SESSION.md")), sc.BOOKKEEPING)
        self.assertEqual(self.cat(*bash('"$X/effort_map" ready 12')), sc.BOOKKEEPING)

    def test_mockups(self):
        self.assertEqual(self.cat(*bash("google-chrome --headless --screenshot=a.png attachments/12-mock.html")), sc.MOCKUPS)
        self.assertEqual(self.cat(*bash('"$X/mockup_render" attachments/12-mock.html')), sc.MOCKUPS)
        self.assertEqual(self.cat("Write", {"file_path": f"/r/{EFFORT}/attachments/12-mock.html"}), sc.MOCKUPS)
        self.assertEqual(self.cat("Read", {"file_path": "/tmp/scratchpad/12-mock.png"}), sc.MOCKUPS)

    def test_angular_template_is_code_not_mockup(self):
        self.assertEqual(self.cat(*bash("cat src/app/holds/holds.component.html")), sc.CODE)

    def test_m_checks_and_planning_scripts(self):
        self.assertEqual(self.cat(*bash('X="$(readlink -f ~/.claude/skills/plan-with-me)/scripts"; "$X/effort_map" lint issues/12-holds.md')), sc.MCHECKS)
        self.assertEqual(self.cat(*bash('"$X/effort_map" check')), sc.MCHECKS)
        self.assertEqual(self.cat(*bash('X=~/.agents/skills/plan-with-me/scripts; "$X/effort_map" gather 12')), sc.EFFORT_READS)
        self.assertEqual(self.cat(*bash('X=~/.agents/skills/plan-with-me/scripts; "$X/effort_jira_intake" a.csv')), sc.OTHER)

    def test_skill_rereads(self):
        self.assertEqual(self.cat("Skill", {"skill": "jira-formats"}), sc.SKILLS)
        self.assertEqual(self.cat("Read", {"file_path": "/home/u/.claude/skills/plan-with-me/WRITE.md"}), sc.SKILLS)
        self.assertEqual(self.cat(*bash('R="$(readlink -f ~/.claude/skills/plan-with-me)/../.claude/ruleset"; cat $R/angular.md')), sc.SKILLS)
        self.assertEqual(self.cat("Read", {"file_path": "/home/u/.agents/skills/team-ruleset/angular.md"}), sc.SKILLS)
        self.assertEqual(self.cat(*bash('cat ~/.agents/skills/team-ruleset/README.md')), sc.SKILLS)

    def test_effort_reads(self):
        self.assertEqual(self.cat(*bash(f"cd /r/{EFFORT}; grep -n '^| 12' MAP.md")), sc.EFFORT_READS)
        self.assertEqual(self.cat(*bash("python3 - <<'EOF'\nprint(open('MAP.md').read()[:100])\nEOF")), sc.EFFORT_READS)

    def test_code_and_other(self):
        self.assertEqual(self.cat(*bash("git show origin/master:src/Foo.java | head")), sc.CODE)
        self.assertEqual(self.cat("Grep", {"pattern": "holds", "path": "/r/src"}), sc.CODE)
        self.assertEqual(self.cat(*bash("git fetch -q origin")), sc.OTHER)
        self.assertEqual(self.cat("Agent", {"prompt": "look around"}), sc.OTHER)
        self.assertEqual(self.cat("Write", {"file_path": "/r/.claude/context/GLOSSARY.md"}), sc.OTHER)


class IssuesWritten(unittest.TestCase):
    def test_write_tool_and_shell_redirect_count_edit_does_not(self):
        self.assertEqual(sc.issue_files_written("Write", {"file_path": f"/r/{EFFORT}/issues/12-holds.md"}), {"12-holds.md"})
        self.assertEqual(sc.issue_files_written(*bash("cat > issues/13-terms.md <<'EOF'\nx\nEOF")), {"13-terms.md"})
        self.assertEqual(sc.issue_files_written("Edit", {"file_path": f"/r/{EFFORT}/issues/12-holds.md"}), set())
        self.assertEqual(sc.issue_files_written(*bash("sed -n 1,5p issues/12-holds.md")), set())


def assistant(msg_id, blocks, output=10, cache_read=100):
    return {"type": "assistant", "message": {"id": msg_id, "role": "assistant", "content": blocks,
            "usage": {"input_tokens": 1, "output_tokens": output, "cache_creation_input_tokens": 5,
                      "cache_read_input_tokens": cache_read}}}


def use(call_id, name, tool_input):
    return {"type": "tool_use", "id": call_id, "name": name, "input": tool_input}


def result(call_id, content):
    return {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": call_id, "content": content}]}}


class Transcripts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = pathlib.Path(self.tmp.name)

    def write(self, path, records):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(json.dumps(r) for r in records) + "\n")
        return path

    def session(self, name="aaaaaaaa-1111"):
        write_input = {"file_path": f"/r/{EFFORT}/issues/12-holds.md", "content": "x" * 396}
        main = self.write(self.dir / f"{name}.jsonl", [
            {"type": "mode", "mode": "default"},
            # One API message written over two lines: usage must count once.
            assistant("m1", [use("t1", "Write", write_input)]),
            assistant("m1", [use("t2", "Bash", {"command": "cat src/Foo.java"})]),
            result("t1", "ok"),
            result("t2", [{"type": "text", "text": "y" * 4000}]),
            assistant("m2", [use("t3", "Read", {"file_path": "/tmp/scratchpad/12-mock.png"})]),
            result("t3", [{"type": "image", "source": {"type": "base64", "data": "AAAA"}}]),
            "a JSON line that is not an object",
        ])
        self.write(self.dir / name / "subagents" / "agent-1.jsonl", [
            assistant("s1", [use("u1", "Bash", {"command": "git fetch -q origin"})], output=7, cache_read=0),
            result("u1", ""),
        ])
        return main

    def test_session_tally_folds_in_subagents_and_dedupes_usage(self):
        path = self.session()
        # A truncated last line (a session still being written) is skipped too.
        path.write_text(path.read_text() + '{"type": "assist')
        tally = sc.read_session(path)
        self.assertEqual(tally.calls, 4)
        self.assertEqual(tally.rows[sc.ISSUES][0], 1)
        self.assertEqual(tally.rows[sc.ISSUES][1], len(json.dumps({"file_path": f"/r/{EFFORT}/issues/12-holds.md", "content": "x" * 396})) // 4)
        self.assertEqual(tally.rows[sc.CODE], [1, len(json.dumps({"command": "cat src/Foo.java"})) // 4, 1000])
        self.assertEqual(tally.rows[sc.MOCKUPS][2], sc.IMAGE_TOKENS)
        self.assertEqual(tally.rows[sc.OTHER][0], 1)
        self.assertEqual(tally.issues, {"12-holds.md"})
        self.assertEqual(tally.usage, {"input": 3, "output": 27, "cache_write": 15, "cache_read": 200})
        self.assertEqual(len(tally.unsorted), 1)
        self.assertTrue(tally.unsorted[0].startswith("Bash: git fetch"))

    def run_main(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = sc.main([str(a) for a in args])
        return code, out.getvalue()

    def test_single_session_output(self):
        code, out = self.run_main(self.session())
        self.assertEqual(code, 0)
        self.assertIn("## aaaaaaaa · 4 tool calls · issues written: 1", out)
        self.assertIn("Written/issue", out)
        self.assertIn("API usage (real, not split): output 27", out)
        self.assertNotIn("Combined", out)

    def test_issues_override_and_unsorted(self):
        _, out = self.run_main("--issues", 4, "--unsorted", self.session())
        self.assertIn("issues written: 4", out)
        self.assertIn("Other (aaaaaaaa):", out)

    def test_no_issues_prints_raw_totals_only(self):
        path = self.write(self.dir / "bbbbbbbb.jsonl", [
            assistant("m1", [use("t1", "Skill", {"skill": "grilling"})]), result("t1", "z" * 40)])
        _, out = self.run_main(path)
        self.assertNotIn("Written/issue", out)
        self.assertIn("No issue files written: raw totals only.", out)

    def test_several_sessions_add_a_combined_table(self):
        a = self.session("aaaaaaaa-1")
        b = self.session("bbbbbbbb-2")
        _, out = self.run_main(a, b)
        # The same issue name in two sessions counts twice: they are different files.
        self.assertIn("## Combined (2 sessions) · 8 tool calls · issues written: 2", out)

    def test_missing_transcript_is_an_error(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            sc.main([str(self.dir / "nope.jsonl")])


class Split(unittest.TestCase):
    """--split: main vs subagent usage, carry cost, subagent prices."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = pathlib.Path(self.tmp.name)

    def write(self, path, records):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(json.dumps(r) for r in records) + "\n")
        return path

    def session(self, compact=False):
        records = [
            assistant("m1", [use("t1", "Bash", {"command": "cat src/Foo.java"})]),
            result("t1", "y" * 400),  # 100 tokens, read before turn m2
            assistant("m2", [use("a1", "Agent", {"subagent_type": "Explore", "description": "Find holds"})]),
            result("a1", "r" * 80),  # 20-token launch notice, read before turn m3
            assistant("m3", [use("t2", "Read", {"file_path": "/r/src/Bar.java"})]),
            result("t2", "z" * 40),  # 10 tokens, read before turn m4
            # The background agent's report comes back later as a user message.
            {"type": "user", "message": {"role": "user", "content":
                'Another Claude session sent a message:\n<agent-message from="x">' + "h" * 137}},
        ]
        if compact:
            records.append({"type": "system", "subtype": "compact_boundary"})
        records += [assistant("m4", []), assistant("m5", [])]
        main = self.write(self.dir / "cccccccc-1.jsonl", records)
        subs = self.dir / "cccccccc-1" / "subagents"
        self.write(subs / "agent-x.jsonl", [
            assistant("s1", [use("u1", "Grep", {"pattern": "Hold"})], output=7, cache_read=50),
            result("u1", "q" * 400),
            assistant("s2", [], output=3, cache_read=60),
        ])
        (subs / "agent-x.meta.json").write_text(json.dumps(
            {"agentType": "Explore", "description": "Find holds", "toolUseId": "a1"}))
        return main

    def test_carry_is_tokens_times_later_main_turns(self):
        split = sc.split_session(self.session())
        self.assertEqual(split.turns, 5)
        # Foo: 100 tokens x 4 later turns; Bar: 10 x 2. Launch notice (Other): 20 x 3.
        self.assertEqual(split.carry[sc.CODE], 100 * 4 + 10 * 2)
        self.assertEqual(split.carry[sc.OTHER], 20 * 3)
        # The 50-token hand-back arrives before m4: 50 x 2.
        self.assertEqual(split.handback_carry, 50 * 2)

    def test_carry_stops_at_a_compact_boundary(self):
        split = sc.split_session(self.session(compact=True))
        # The boundary comes after m3: Foo carries 2 turns, Bar 0, the notice 1.
        self.assertEqual(split.carry[sc.CODE], 100 * 2)
        self.assertEqual(split.carry[sc.OTHER], 20 * 1)
        self.assertEqual(split.handback_carry, 0)

    def test_usage_splits_main_from_subagents(self):
        split = sc.split_session(self.session())
        self.assertEqual(split.main.usage, {"input": 5, "output": 50, "cache_write": 25, "cache_read": 500})
        self.assertEqual(split.subs.usage, {"input": 2, "output": 10, "cache_write": 10, "cache_read": 110})
        self.assertEqual(split.main.rows[sc.CODE][0], 2)
        self.assertEqual(split.subs.rows[sc.CODE][0], 1)

    def test_each_subagent_is_priced_and_linked_to_its_report(self):
        (agent,) = sc.split_session(self.session()).agents
        self.assertEqual(agent["type"], "Explore")
        self.assertEqual(agent["description"], "Find holds")
        self.assertEqual(agent["turns"], 2)
        self.assertEqual(agent["total"], 2 + 10 + 10 + 110)
        self.assertEqual(agent["report"], 50)
        self.assertEqual(agent["report_carry"], 100)

    def test_a_fork_reports_in_its_task_notification(self):
        main = self.session()
        with open(main, "a") as fh:
            fh.write(json.dumps({"type": "user", "message": {"role": "user", "content":
                "<task-notification>\n<task-id>x</task-id>\n<result>" + "f" * 360 + "</result>"}}) + "\n")
        (agent,) = sc.split_session(main).agents
        # 50 tokens before m4 (x 2 later turns) plus the notification after m5 (x 0).
        self.assertEqual(agent["report"], 50 + (len("<task-notification>\n<task-id>x</task-id>\n<result></result>") + 360) // 4)
        self.assertEqual(agent["report_carry"], 100)

    def test_split_output(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            sc.main(["--split", str(self.session()), str(self.session())])
        text = out.getvalue()
        self.assertIn("### Main vs subagents", text)
        self.assertIn("### Carry cost by category (main session)", text)
        self.assertIn("### Subagents", text)
        self.assertIn("Explore", text)
        self.assertIn("Subagent hand-backs", text)
        self.assertIn("Combined (2 sessions)", text)


if __name__ == "__main__":
    unittest.main()
