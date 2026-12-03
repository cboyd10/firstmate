"""retro_sessions: the command line, `home` through a link, and `find` run as a
subprocess from a copy of the script and firstmate-core inside a temp git
checkout, with HOME set to a temp folder holding fixture transcripts:
detection, the window, the Cost cell, and the Stale cell. Timestamps are
written from this machine's local time, so the tests hold in any zone."""

import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

import support

SCRIPT = support.SKILLS / "personal" / "skill-retro" / "scripts" / "retro_sessions"
SCRIPT_REL = pathlib.Path("skills/personal/skill-retro/scripts/retro_sessions")
HEADER = "| Date | Tool | Repo | Session | Cost | Stale |"
RULE = "|---|---|---|---|---|---|"


def run(script, *args, home=None, tz=None, cwd=None):
    env = dict(os.environ)
    if home is not None:
        env["HOME"] = str(home)
    if tz is not None:
        env["TZ"] = tz
    return subprocess.run([str(script), *args], capture_output=True, text=True, timeout=30,
                          stdin=subprocess.DEVNULL, env=env, cwd=cwd or tempfile.gettempdir())


def make_checkout(root):
    """A firstmate checkout at root: the script, firstmate-core, and the fixture skills
    demo-skill (personal, naming the library demo-lib and a missing one) and demo-lib
    (shared). Copies, not links: the script finds the checkout from its real location."""
    target = root / SCRIPT_REL
    target.parent.mkdir(parents=True)
    shutil.copy2(SCRIPT, target)
    shutil.copytree(support.SKILLS / "shared" / "firstmate-core", root / "skills" / "shared" / "firstmate-core",
                    ignore=shutil.ignore_patterns("__pycache__"))
    skill = root / "skills" / "personal" / "demo-skill"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("# demo-skill\n\nLoad `~/.agents/skills/demo-lib/SKILL.md` first.\n"
                                    "Skip ~/.agents/skills/no-such-lib/ if it's gone.\n")
    (skill / "NOTES.md").write_text("notes\n")
    lib = root / "skills" / "shared" / "demo-lib"
    lib.mkdir(parents=True)
    (lib / "SKILL.md").write_text("# demo-lib\n")
    return root


def local(text):
    """The UTC transcript timestamp for a local 'YYYY-MM-DD HH:MM'."""
    when = datetime.datetime.strptime(text, "%Y-%m-%d %H:%M").astimezone()
    return when.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def days_ago(days, hour="12:00"):
    """A local 'YYYY-MM-DD HH:MM' that many days before today."""
    return f"{(datetime.date.today() - datetime.timedelta(days=days)).isoformat()} {hour}"


def slash(skill, when, cwd="/work/app"):
    return {"type": "user", "timestamp": local(when), "cwd": cwd,
            "message": {"role": "user", "content": f"<command-name>/{skill}</command-name>\n"
                                                   f"<command-message>{skill}</command-message>\n"
                                                   "<command-args></command-args>"}}


def tool(name, tool_input, when, cwd="/work/app", msg_id="msg_tool", usage=None):
    message = {"id": msg_id, "role": "assistant",
               "content": [{"type": "tool_use", "id": "toolu_1", "name": name, "input": tool_input}]}
    if usage is not None:
        message["usage"] = usage
    return {"type": "assistant", "timestamp": local(when), "cwd": cwd, "message": message}


def text(role, body, when, cwd="/work/app"):
    return {"type": role, "timestamp": local(when), "cwd": cwd,
            "message": {"role": role, "content": [{"type": "text", "text": body}]}}


def reply(when, msg_id, usage):
    return {"type": "assistant", "timestamp": local(when), "cwd": "/work/app",
            "message": {"id": msg_id, "role": "assistant", "usage": usage,
                        "content": [{"type": "text", "text": "ok"}]}}


def cost(dollars):
    return {"type": "cost-state", "totalCostUSD": dollars}


def table_rows(stdout):
    """The table's data rows, each as its list of cells."""
    lines = stdout.splitlines()
    start = lines.index(RULE) + 1
    return [[cell.strip() for cell in line.strip("|").split(" | ")] for line in lines[start:]]


class CommandLineTest(unittest.TestCase):
    def test_help_prints_the_usage_on_stdout_and_exits_0(self):
        for flag in ("-h", "--help"):
            with self.subTest(flag=flag):
                result = run(SCRIPT, flag)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(result.stdout.startswith("Usage:"), result.stdout[:200])
                self.assertIn("retro_sessions find <skill> [--sessions N] [--since YYYY-MM-DD]", result.stdout)
                self.assertIn("retro_sessions home", result.stdout)
                self.assertEqual(result.stderr, "")

    def test_a_malformed_command_line_prints_the_usage_on_stderr_and_exits_2(self):
        cases = {
            "no subcommand": [],
            "unknown subcommand": ["list"],
            "find without a skill": ["find"],
            "find with only an option": ["find", "--sessions", "3"],
            "extra argument to find": ["find", "demo-skill", "extra"],
            "extra argument to home": ["home", "extra"],
            "--sessions 0": ["find", "demo-skill", "--sessions", "0"],
            "--sessions negative": ["find", "demo-skill", "--sessions", "-2"],
            "--sessions not a whole number": ["find", "demo-skill", "--sessions", "1.5"],
            "--sessions a word": ["find", "demo-skill", "--sessions", "ten"],
            "--sessions with no value": ["find", "demo-skill", "--sessions"],
            "--since not a date": ["find", "demo-skill", "--since", "yesterday"],
            "--since no such month": ["find", "demo-skill", "--since", "2026-13-01"],
            "--since unpadded": ["find", "demo-skill", "--since", "2026-1-05"],
            "--since with no value": ["find", "demo-skill", "--since"],
            "unknown option": ["find", "demo-skill", "--limit", "3"],
        }
        for name, args in cases.items():
            with self.subTest(name):
                result = run(SCRIPT, *args)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr.startswith("Usage:"), result.stderr[:200])


class HomeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.checkout = make_checkout(self.tmp / "firstmate")

    def test_home_prints_the_checkout_path(self):
        result = run(self.checkout / SCRIPT_REL, "home")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, f"{self.checkout}\n", ""))

    def test_home_through_a_link_prints_the_real_checkout(self):
        elsewhere = self.tmp / "elsewhere" / "skills" / "personal" / "skill-retro" / "scripts"
        elsewhere.mkdir(parents=True)
        link = elsewhere / "retro_sessions"
        link.symlink_to(self.checkout / SCRIPT_REL)
        result = run(link, "home", cwd=self.tmp / "elsewhere")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, f"{self.checkout}\n", ""))


OLD_DATE = "2020-01-01T00:00:00+00:00"


class FindBase(support.GitRepoMixin):
    """A fixture checkout at tmp/firstmate, a git repo whose files were committed on
    OLD_DATE, and an empty HOME at tmp/home."""

    def setUp(self):
        self.setup_tmp()
        self.tmp = self.tmp.resolve()
        self.checkout = make_checkout(self.repo(self.tmp / "firstmate"))
        self.commit_all("fixture checkout", OLD_DATE)
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.script = self.checkout / SCRIPT_REL

    def commit_all(self, subject, date):
        env = dict(os.environ, GIT_COMMITTER_DATE=date, GIT_AUTHOR_DATE=date)
        for args in (["add", "-A"], ["commit", "-qm", subject]):
            subprocess.run(["git", "-C", str(self.checkout), "-c", "user.name=t", "-c", "user.email=t@t",
                            "-c", "commit.gpgsign=false", *args], check=True, env=env, capture_output=True)
        return self.git(self.checkout, "rev-parse", "--short", "HEAD")

    def session(self, session_id, records, project="-work-app", subagents=()):
        """Write a main transcript (records are dicts, or raw strings written as given)
        and its subagent transcripts (each a list of records)."""
        folder = self.home / ".claude" / "projects" / project
        folder.mkdir(parents=True, exist_ok=True)

        def lines(items):
            return "".join((r if isinstance(r, str) else json.dumps(r)) + "\n" for r in items)

        (folder / f"{session_id}.jsonl").write_text(lines(records))
        for n, sub in enumerate(subagents):
            sub_folder = folder / session_id / "subagents"
            sub_folder.mkdir(parents=True, exist_ok=True)
            (sub_folder / f"agent-{n}.jsonl").write_text(lines(sub))

    def find(self, *args, skill="demo-skill", tz=None):
        return run(self.script, "find", skill, *args, home=self.home, tz=tz)

    def listed(self, *args, **kwargs):
        result = self.find(*args, **kwargs)
        self.assertEqual(result.returncode, 0, result.stderr)
        return table_rows(result.stdout)


def default_cutoff():
    return (datetime.date.today() - datetime.timedelta(days=30)).isoformat()


class DetectionTest(FindBase, unittest.TestCase):
    def test_a_slash_command_lists_the_session(self):
        self.session("s-slash", [slash("demo-skill", days_ago(1))])
        self.assertEqual([r[3] for r in self.listed()], ["s-slash"])

    def test_a_slash_command_in_text_blocks_lists_the_session(self):
        record = slash("demo-skill", days_ago(1))
        record["message"]["content"] = [{"type": "text", "text": record["message"]["content"]}]
        self.session("s-blocks", [record])
        self.assertEqual([r[3] for r in self.listed()], ["s-blocks"])

    def test_a_skill_tool_call_with_the_exact_name_lists_the_session(self):
        self.session("s-skill", [tool("Skill", {"skill": "demo-skill"}, days_ago(1))])
        self.assertEqual([r[3] for r in self.listed()], ["s-skill"])

    def test_a_read_of_the_skill_md_lists_the_session(self):
        path = f"{self.home}/.agents/skills/demo-skill/SKILL.md"
        self.session("s-read", [tool("Read", {"file_path": path}, days_ago(1))])
        self.assertEqual([r[3] for r in self.listed()], ["s-read"])

    def test_a_bare_mention_does_not_list_the_session(self):
        when = days_ago(1)
        mentions = {
            "user text": [text("user", "please run /demo-skill on demo-skill", when)],
            "user string": [{"type": "user", "timestamp": local(when), "message": {"content": "/demo-skill now"}}],
            "assistant text": [text("assistant", "I'll use /demo-skill", when)],
            "another slash command": [slash("demo-skill-extra", when)],
            "a plugin's skill": [tool("Skill", {"skill": "plugin:demo-skill"}, when)],
            "another skill": [tool("Skill", {"skill": "demo-lib"}, when)],
            "another file in the folder": [tool("Read", {"file_path": "/h/.agents/skills/demo-skill/NOTES.md"}, when)],
            "a folder ending in the name": [tool("Read", {"file_path": "/h/not-demo-skill/SKILL.md"}, when)],
            "another tool": [tool("Bash", {"command": "cat /h/.agents/skills/demo-skill/SKILL.md"}, when)],
            "a tool call in a user record": [dict(tool("Skill", {"skill": "demo-skill"}, when), type="user")],
        }
        for n, records in enumerate(mentions.values()):
            self.session(f"s-mention-{n}", records)
        result = self.find()
        self.assertEqual((result.returncode, result.stdout),
                         (0, f"demo-skill: no sessions since {default_cutoff()}.\n"))

    def test_a_read_by_a_subagent_only_does_not_list_the_session(self):
        path = f"{self.home}/.agents/skills/demo-skill/SKILL.md"
        self.session("s-sub", [text("user", "hello", days_ago(1))],
                     subagents=[[tool("Read", {"file_path": path}, days_ago(1))]])
        result = self.find()
        self.assertEqual(result.stdout, f"demo-skill: no sessions since {default_cutoff()}.\n")

    def test_the_summary_line_and_table_newest_first(self):
        self.session("s-old", [slash("demo-skill", days_ago(5))])
        self.session("s-new", [slash("demo-skill", days_ago(1))], project="-other")
        self.session("s-mid", [slash("demo-skill", days_ago(3))])
        result = self.find()
        lines = result.stdout.splitlines()
        self.assertEqual(lines[:4], [f"demo-skill: 3 of 3 sessions since {default_cutoff()}, newest first.",
                                     "", HEADER, RULE])
        self.assertEqual([r[3] for r in table_rows(result.stdout)], ["s-new", "s-mid", "s-old"])
        self.assertEqual(len(lines), 7)

    def test_sessions_starting_together_are_ordered_by_session_id(self):
        for sid in ("s-b", "s-c", "s-a"):
            self.session(sid, [slash("demo-skill", days_ago(2, "09:15"))])
        self.assertEqual([r[3] for r in self.listed()], ["s-a", "s-b", "s-c"])

    def test_date_tool_repo_and_session_cells(self):
        when = days_ago(2, "09:15")
        self.session("abc-123", [text("user", "hi", days_ago(2, "09:20"), cwd=f"{self.home}/work/app"),
                                 slash("demo-skill", when, cwd="/elsewhere")])
        row = self.listed()[0]
        self.assertEqual(row[:4], [when[:10], "Claude Code", "~/work/app", "abc-123"])
        self.assertEqual(len(row), 6)

    def test_the_start_is_the_earliest_parseable_timestamp(self):
        late = slash("demo-skill", days_ago(1, "08:00"))
        early = text("user", "hi", days_ago(4, "08:00"))
        broken = text("user", "hi", days_ago(9, "08:00"))
        broken["timestamp"] = "not a time"
        self.session("s-start", [late, broken, early])
        self.assertEqual(self.listed()[0][0], days_ago(4)[:10])

    def test_a_transcript_with_no_timestamp_is_never_listed(self):
        record = slash("demo-skill", days_ago(1))
        del record["timestamp"]
        self.session("s-none", [record])
        self.assertEqual(self.find().stdout, f"demo-skill: no sessions since {default_cutoff()}.\n")

    def test_home_is_written_as_tilde_only_for_the_home_folder_or_inside_it(self):
        cases = {"s-home": (str(self.home), "~"), "s-inside": (f"{self.home}/a/b", "~/a/b"),
                 "s-sibling": (f"{self.home}x/app", f"{self.home}x/app"), "s-other": ("/srv/app", "/srv/app")}
        for sid, (cwd, _) in cases.items():
            self.session(sid, [slash("demo-skill", days_ago(1), cwd=cwd)])
        self.session("s-nocwd", [{k: v for k, v in slash("demo-skill", days_ago(1)).items() if k != "cwd"}])
        repos = {r[3]: r[2] for r in self.listed()}
        self.assertEqual(repos, {**{sid: want for sid, (_, want) in cases.items()}, "s-nocwd": "unknown"})

    def test_a_pipe_in_the_repo_is_escaped(self):
        self.session("s-pipe", [slash("demo-skill", days_ago(1), cwd="/srv/a|b")])
        line = self.find().stdout.splitlines()[-1]
        self.assertIn("| /srv/a\\|b |", line)

    def test_lines_that_are_not_json_and_odd_records_are_skipped(self):
        when = days_ago(2)
        self.session("s-odd", [
            "not json at all",
            "[1, 2, 3]",
            '"a string"',
            "",
            {"type": "user", "timestamp": 12, "cwd": 7, "message": "text"},
            {"type": "assistant", "timestamp": local(when), "message": {"content": 5, "usage": "lots"}},
            {"type": "assistant", "timestamp": local(when), "message": {"content": ["x", {"type": "tool_use"}]}},
            {"type": "assistant", "timestamp": local(when), "message": {"content": [
                {"type": "tool_use", "name": "Read", "input": "SKILL.md"},
                {"type": "tool_use", "name": "Read", "input": {"file_path": 3}},
                {"type": "tool_use", "name": "Skill", "input": {"skill": ["demo-skill"]}}]}},
            {"type": "cost-state", "totalCostUSD": "a lot"},
            slash("demo-skill", when, cwd="/srv/app"),
        ])
        row = self.listed()[0]
        self.assertEqual(row[:4], [when[:10], "Claude Code", "/srv/app", "s-odd"])

    def test_no_projects_folder_prints_only_the_zero_line(self):
        result = self.find()
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (0, f"demo-skill: no sessions since {default_cutoff()}.\n", ""))

    def test_an_unknown_skill_is_an_error(self):
        self.session("s-slash", [slash("nope", days_ago(1))])
        result = self.find(skill="nope")
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (1, "", f'retro_sessions: no skill named "nope" under {self.checkout / "skills"}\n'))

    def test_a_glob_is_not_a_skill_name(self):
        self.session("s-slash", [slash("demo-skill", days_ago(1))])
        result = self.find(skill="demo-s*")
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (1, "", f'retro_sessions: no skill named "demo-s*" under {self.checkout / "skills"}\n'))

    def test_a_skill_name_in_two_buckets_is_an_error(self):
        twin = self.checkout / "skills" / "shared" / "demo-skill"
        twin.mkdir()
        (twin / "SKILL.md").write_text("# twin\n")
        result = self.find()
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (1, "", f'retro_sessions: no skill named "demo-skill" under {self.checkout / "skills"}\n'))


class WindowTest(FindBase, unittest.TestCase):
    def sessions_on(self, *days):
        for day in days:
            self.session(f"s-{day:02d}", [slash("demo-skill", days_ago(day))])

    def summary(self, result):
        return result.stdout.splitlines()[0]

    def test_by_default_the_10_newest_since_30_days_ago(self):
        self.sessions_on(*range(1, 12), 30, 31)
        result = self.find()
        self.assertEqual(self.summary(result),
                         f"demo-skill: 10 of 12 sessions since {default_cutoff()}, newest first.")
        self.assertEqual([r[3] for r in table_rows(result.stdout)], [f"s-{d:02d}" for d in range(1, 11)])

    def test_sessions_sets_the_count_and_keeps_the_30_day_cutoff(self):
        self.sessions_on(*range(1, 12), 30, 31)
        result = self.find("--sessions", "3")
        self.assertEqual(self.summary(result),
                         f"demo-skill: 3 of 12 sessions since {default_cutoff()}, newest first.")
        self.assertEqual([r[3] for r in table_rows(result.stdout)], ["s-01", "s-02", "s-03"])
        rows = self.listed("--sessions", "20")
        self.assertEqual([r[3] for r in rows], [f"s-{d:02d}" for d in (*range(1, 12), 30)])

    def test_since_sets_the_cutoff_and_keeps_10(self):
        self.sessions_on(*range(1, 12), 31, 35, 45)
        since = days_ago(40)[:10]
        result = self.find("--since", since)
        self.assertEqual(self.summary(result), f"demo-skill: 10 of 13 sessions since {since}, newest first.")
        self.assertEqual([r[3] for r in table_rows(result.stdout)], [f"s-{d:02d}" for d in range(1, 11)])

    def test_since_and_sessions_together(self):
        self.sessions_on(1, 2, 31, 35, 45)
        since = days_ago(40)[:10]
        result = self.find("--since", since, "--sessions", "3")
        self.assertEqual(self.summary(result), f"demo-skill: 3 of 4 sessions since {since}, newest first.")
        self.assertEqual([r[3] for r in table_rows(result.stdout)], ["s-01", "s-02", "s-31"])

    def test_no_session_since_the_cutoff_prints_only_the_zero_line(self):
        self.sessions_on(31)
        result = self.find()
        self.assertEqual((result.returncode, result.stdout), (0, f"demo-skill: no sessions since {default_cutoff()}.\n"))

    def test_the_date_bound_uses_the_local_date_of_the_start(self):
        # 00:30 and 23:30 in UTC+9: 2026-11-10 00:30 local is 2026-11-09 15:30 UTC.
        inside = slash("demo-skill", "2026-11-10 00:30")
        inside["timestamp"] = "2026-11-09T15:30:00.000Z"
        outside = slash("demo-skill", "2026-11-09 23:30")
        outside["timestamp"] = "2026-11-09T14:30:00.000Z"
        self.session("s-inside", [inside])
        self.session("s-outside", [outside])
        result = self.find("--since", "2026-11-10", tz="JST-9")
        self.assertEqual(self.summary(result), "demo-skill: 1 of 1 sessions since 2026-11-10, newest first.")
        self.assertEqual([r[:4] for r in table_rows(result.stdout)],
                         [["2026-11-10", "Claude Code", "/work/app", "s-inside"]])


def usage(input_tokens=None, output_tokens=None, cache_write=None, cache_read=None):
    return {"input_tokens": input_tokens, "output_tokens": output_tokens,
            "cache_creation_input_tokens": cache_write, "cache_read_input_tokens": cache_read}


class CostTest(FindBase, unittest.TestCase):
    def cost_cell(self, *args):
        return self.listed(*args)[0][4]

    def test_tokens_and_the_recorded_dollars(self):
        when = days_ago(1)
        self.session("s-cost", [slash("demo-skill", when),
                                reply(when, "msg_a", usage(1000, 200, 300)), cost(0.4486078)])
        self.assertEqual(self.cost_cell(), "1.5K tokens · $0.45")

    def test_each_api_message_counts_once_and_subagents_are_included(self):
        when = days_ago(1)
        split = usage(1000, 200, 300, None)
        self.session("s-dedup", [slash("demo-skill", when), reply(when, "msg_a", split), reply(when, "msg_a", split),
                                 reply(when, "msg_b", {"input_tokens": 100}), cost(1.0)],
                     subagents=[[reply(when, "msg_c", usage(output_tokens=50, cache_read=350)),
                                 reply(when, "msg_a", split)],
                                [reply(when, "msg_d", usage(cache_write=1000))]])
        # 1500 (msg_a once) + 100 (msg_b) + 400 (msg_c) + 1000 (msg_d)
        self.assertEqual(self.cost_cell(), "3.0K tokens · $1.00")

    def test_a_message_without_an_id_counts_each_time(self):
        when = days_ago(1)
        no_id = reply(when, "x", usage(400))
        del no_id["message"]["id"]
        self.session("s-noid", [slash("demo-skill", when), no_id, no_id, cost(0.5)])
        self.assertEqual(self.cost_cell(), "800 tokens · $0.50")

    def test_token_formats(self):
        when = days_ago(1)
        cases = {"s-m": (2_300_000, "2.3M"), "s-k": (1000, "1.0K"), "s-small": (999, "999"), "s-zero": (0, "0")}
        for sid, (tokens, _) in cases.items():
            records = [slash("demo-skill", when), cost(0.01)]
            if tokens:
                records.insert(1, reply(when, f"msg_{sid}", usage(tokens)))
            self.session(sid, records)
        cells = {r[3]: r[4] for r in self.listed()}
        self.assertEqual(cells, {sid: f"{want} tokens · $0.01" for sid, (_, want) in cases.items()})

    def test_odd_usage_fields_count_as_absent(self):
        when = days_ago(1)
        self.session("s-odd", [slash("demo-skill", when),
                               reply(when, "msg_a", {"input_tokens": "500", "output_tokens": True,
                                                     "cache_read_input_tokens": 20}),
                               reply(when, "msg_b", "lots"), cost(0.2)])
        self.assertEqual(self.cost_cell(), "20 tokens · $0.20")

    def test_the_last_cost_record_gives_the_dollars(self):
        when = days_ago(1)
        self.session("s-last", [cost(0.10), slash("demo-skill", when), cost(0.25),
                                reply(when, "msg_a", usage(10)), cost(1.2349), {"type": "cost-state"}],
                     subagents=[[cost(99.0)]])
        self.assertEqual(self.cost_cell(), "10 tokens · $1.23")

    def test_no_cost_record_shows_unknown_dollars_and_still_lists(self):
        when = days_ago(1)
        self.session("s-unknown", [slash("demo-skill", when), reply(when, "msg_a", usage(1500))],
                     subagents=[[cost(3.0)]])
        rows = self.listed()
        self.assertEqual([(r[3], r[4]) for r in rows], [("s-unknown", "1.5K tokens · $ unknown")])


def utc(days, clock="12:00:00"):
    """The UTC ISO time that many days before today, at clock."""
    return f"{(datetime.date.today() - datetime.timedelta(days=days)).isoformat()}T{clock}"


def started(start_utc):
    """A slash-command record starting at a UTC 'YYYY-MM-DDTHH:MM:SS'."""
    record = slash("demo-skill", "2026-01-01 00:00")
    record["timestamp"] = start_utc + ".000Z"
    return record


class StaleTest(FindBase, unittest.TestCase):
    def change(self, rel, subject, when):
        """Commit a change to rel (relative to the checkout) with committer time `when` (UTC)."""
        target = self.checkout / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(subject + "\n")
        return self.commit_all(subject, when + "+00:00")

    def stale(self, *args):
        return {r[3]: r[5] for r in self.listed(*args)}

    def test_a_session_before_the_skills_newest_commit_is_marked(self):
        short = self.change("skills/personal/demo-skill/NOTES.md", "demo-skill: tighten the notes", utc(3))
        self.session("s-before", [started(utc(5))])
        self.session("s-after", [started(utc(1))])
        self.assertEqual(self.stale(), {"s-before": f"before {short}: demo-skill: tighten the notes", "s-after": ""})

    def test_a_newer_commit_to_a_named_library_is_the_one_marked(self):
        self.change("skills/personal/demo-skill/NOTES.md", "skill change", utc(6))
        short = self.change("skills/shared/demo-lib/SKILL.md", "library change", utc(3))
        self.change("skills/shared/firstmate-core/README.md", "unrelated change", utc(2))
        self.change("README.md", "top-level change", utc(2, "13:00:00"))
        self.session("s-before", [started(utc(4))])
        self.session("s-between", [started(utc(2, "06:00:00"))])
        self.assertEqual(self.stale(), {"s-before": f"before {short}: library change",
                                        "s-between": ""})

    def test_a_session_starting_at_the_commit_is_not_marked(self):
        self.change("skills/personal/demo-skill/NOTES.md", "skill change", utc(3))
        self.session("s-same", [started(utc(3))])
        self.session("s-second-before", [started(utc(3, "11:59:59"))])
        self.assertEqual(self.stale()["s-same"], "")
        self.assertTrue(self.stale()["s-second-before"].startswith("before "))

    def test_no_commit_touching_the_folders_leaves_stale_empty(self):
        shutil.rmtree(self.checkout / ".git")
        self.git(self.checkout, "init", "-q", "-b", "main")
        self.git(self.checkout, "add", str(SCRIPT_REL), "skills/shared/firstmate-core")
        self.git(self.checkout, "commit", "-qm", "only the script")
        self.session("s-old", [started(utc(20))])
        self.assertEqual(self.stale(), {"s-old": ""})

    def test_a_pipe_in_the_subject_is_escaped(self):
        short = self.change("skills/personal/demo-skill/NOTES.md", "a | b", utc(3))
        self.session("s-pipe", [started(utc(5))])
        line = self.find().stdout.splitlines()[-1]
        self.assertTrue(line.endswith(f"| before {short}: a \\| b |"), line)
        self.assertEqual(line.replace("\\|", "").count("|"), 7)

    def test_unreadable_history_shows_unknown_and_still_lists(self):
        outside = self.tmp / "no-git" / "firstmate"
        shutil.copytree(self.checkout, outside, ignore=shutil.ignore_patterns(".git"))
        self.session("s-one", [started(utc(5))])
        self.session("s-two", [started(utc(1))])
        result = run(outside / SCRIPT_REL, "find", "demo-skill", home=self.home)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual({r[3]: r[5] for r in table_rows(result.stdout)}, {"s-one": "unknown", "s-two": "unknown"})

    def test_git_missing_shows_unknown(self):
        bin_folder = self.tmp / "bin"
        bin_folder.mkdir()
        (bin_folder / "python3").symlink_to(sys.executable)
        self.session("s-one", [started(utc(5))])
        env = dict(os.environ, HOME=str(self.home), PATH=str(bin_folder))
        result = subprocess.run([str(self.script), "find", "demo-skill"], capture_output=True, text=True,
                                timeout=30, env=env, cwd=self.tmp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(table_rows(result.stdout)[0][5], "unknown")


if __name__ == "__main__":
    unittest.main()
