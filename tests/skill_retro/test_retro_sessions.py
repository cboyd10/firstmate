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


def created_ms(when):
    """Junie's createdAt, milliseconds since the epoch, for a local 'YYYY-MM-DD HH:MM'."""
    return int(datetime.datetime.strptime(when, "%Y-%m-%d %H:%M").astimezone().timestamp()) * 1000


def utc_ms(start_utc):
    """Junie's createdAt for a UTC 'YYYY-MM-DDTHH:MM:SS'."""
    return int(datetime.datetime.fromisoformat(start_utc + "+00:00").timestamp()) * 1000


def task(description):
    """A checkpoint whose blob holds the task description the user typed."""
    blob = json.dumps({"lastAgentState": {"issue": {"description": description}}})
    return {"agentState": {"event": {"agentEvent": {"blob": blob}}}}


def read_skill(skill="demo-skill"):
    return f"# Session transcript\n\n### Read skill {skill}\n\nLoaded.\n"


class JunieBase(FindBase):
    """FindBase with a Junie store at HOME/.junie/sessions."""

    def setUp(self):
        super().setUp()
        self.sessions = self.home / ".junie" / "sessions"

    def index(self, *lines):
        """Append index lines: dicts, or raw strings written as given."""
        self.sessions.mkdir(parents=True, exist_ok=True)
        with open(self.sessions / "index.jsonl", "a") as fh:
            for line in lines:
                fh.write((line if isinstance(line, str) else json.dumps(line)) + "\n")

    def junie(self, session_id, created, project_dir="/work/app", transcript=None, checkpoints=(),
              subagents=(), stats=None, indexed=True):
        """A Junie session: its index line (created is a local 'YYYY-MM-DD HH:MM' or a raw
        createdAt; project_dir None leaves it out) and its folder. checkpoints and stats are
        dicts, or raw strings written as given."""
        created_at = created_ms(created) if isinstance(created, str) else created
        if indexed:
            line = {"sessionId": session_id, "createdAt": created_at, "updatedAt": 1, "taskName": "Task"}
            if project_dir is not None:
                line["projectDir"] = project_dir
            self.index(line)
        folder = self.sessions / session_id
        folder.mkdir(parents=True, exist_ok=True)

        def body(item):
            return item if isinstance(item, str) else json.dumps(item)

        if transcript is not None:
            (folder / "transcript.md").write_text(transcript)
        for n, checkpoint in enumerate(checkpoints):
            (folder / "checkpoints").mkdir(exist_ok=True)
            (folder / "checkpoints" / f"checkpoint-{n}.json").write_text(body(checkpoint))
        for n, sub in enumerate(subagents):
            (folder / "subagents").mkdir(exist_ok=True)
            (folder / "subagents" / f"agent-{n}-ticket-writer-transcript.md").write_text(sub)
        if stats is not None:
            (folder / "stats-aggregate.json").write_text(body(stats))

    def zero_line(self, cutoff=None):
        return f"demo-skill: no sessions since {cutoff or default_cutoff()}.\n"


class JunieDetectionTest(JunieBase, unittest.TestCase):
    def test_a_task_description_starting_with_the_slash_command_lists_the_session(self):
        when = days_ago(1)
        self.junie("j-args", when, checkpoints=[task("/demo-skill resume effort 001")])
        self.junie("j-alone", when, checkpoints=[task("/demo-skill")])
        self.junie("j-indented", when, checkpoints=[task("  \n/demo-skill\tgo")])
        self.junie("j-later-checkpoint", when, checkpoints=[task("hello"), "not json", task("/demo-skill now")])
        self.assertEqual(sorted(r[3] for r in self.listed()), ["j-alone", "j-args", "j-indented", "j-later-checkpoint"])

    def test_a_read_skill_heading_lists_the_session(self):
        self.junie("j-skill", days_ago(1), transcript=read_skill())
        self.junie("j-trailing", days_ago(1), transcript="### Read skill demo-skill  \t\n")
        self.assertEqual(sorted(r[3] for r in self.listed()), ["j-skill", "j-trailing"])

    def test_a_read_heading_for_the_skill_md_lists_the_session(self):
        self.junie("j-read", days_ago(1),
                   transcript=f"# Session transcript\n\n### Read {self.home}/.agents/skills/demo-skill/SKILL.md\n")
        self.assertEqual([r[3] for r in self.listed()], ["j-read"])

    def test_a_bare_mention_does_not_list_the_session(self):
        when = days_ago(1)
        descriptions = ["please run /demo-skill", "/demo-skill-v2 go", "/demo-skillx", "demo-skill", "/demo-lib"]
        for n, description in enumerate(descriptions):
            self.junie(f"j-task-{n}", when, checkpoints=[task(description)])
        transcripts = [
            "### Read skill demo-lib\n",
            "### Read skill demo-skill-v2\n",
            "### Read /h/.agents/skills/demo-skill/NOTES.md\n",
            "### Read /h/not-demo-skill/SKILL.md\n",
            "### Read C:\\h\\skills\\demo-skill\\SKILL.md\n",
            " ### Read skill demo-skill\n",
            "### read skill demo-skill\n",
            "#### Read skill demo-skill\n",
            "I ran /demo-skill and read demo-skill/SKILL.md.\n",
            "### Read skill demo-skill and more\n",
        ]
        for n, transcript in enumerate(transcripts):
            self.junie(f"j-text-{n}", when, transcript=transcript)
        result = self.find()
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, self.zero_line(), ""))

    def test_a_skill_load_only_in_a_subagent_transcript_does_not_list_the_session(self):
        self.junie("j-sub", days_ago(1), transcript="# Session transcript\n",
                   subagents=[read_skill(), "### Read /h/.agents/skills/demo-skill/SKILL.md\n"])
        self.assertEqual(self.find().stdout, self.zero_line())

    def test_a_session_folder_with_no_index_line_is_not_listed(self):
        self.junie("j-indexed", days_ago(1), transcript="# Session transcript\n")
        self.junie("j-orphan", days_ago(1), transcript=read_skill(), checkpoints=[task("/demo-skill")],
                   indexed=False)
        self.assertEqual(self.find().stdout, self.zero_line())

    def test_date_tool_repo_and_session_cells(self):
        when = days_ago(2, "09:15")
        self.junie("session-261128-220410-i7jr", when, project_dir=f"{self.home}/repos/app",
                   transcript=read_skill())
        row = self.listed()[0]
        self.assertEqual(row[:4], [when[:10], "Junie", "~/repos/app", "session-261128-220410-i7jr"])
        self.assertEqual(len(row), 6)

    def test_the_repo_cell_writes_home_as_tilde_and_unknown_with_no_project_folder(self):
        cases = {"j-home": (str(self.home), "~"), "j-inside": (f"{self.home}/a/b", "~/a/b"),
                 "j-sibling": (f"{self.home}x/app", f"{self.home}x/app"), "j-other": ("/srv/app", "/srv/app"),
                 "j-none": (None, "unknown"), "j-number": (7, "unknown")}
        for sid, (project_dir, _) in cases.items():
            self.junie(sid, days_ago(1), project_dir=project_dir, transcript=read_skill())
        repos = {r[3]: r[2] for r in self.listed()}
        self.assertEqual(repos, {sid: want for sid, (_, want) in cases.items()})

    def test_a_pipe_in_the_repo_is_escaped(self):
        self.junie("j-pipe", days_ago(1), project_dir="/srv/a|b", transcript=read_skill())
        line = self.find().stdout.splitlines()[-1]
        self.assertIn("| /srv/a\\|b |", line)


class JunieWindowTest(JunieBase, unittest.TestCase):
    def mixed(self):
        """Claude Code sessions 1, 3, 5, and 33 days ago; Junie sessions 2, 4, and 31 days ago."""
        for day in (1, 3, 5, 33):
            self.session(f"c-{day:02d}", [slash("demo-skill", days_ago(day))])
        for day in (2, 4, 31):
            self.junie(f"j-{day:02d}", days_ago(day), transcript=read_skill())

    def summary(self, result):
        return result.stdout.splitlines()[0]

    def test_one_table_newest_first_across_both_tools_by_default(self):
        self.mixed()
        result = self.find()
        self.assertEqual(self.summary(result), f"demo-skill: 5 of 5 sessions since {default_cutoff()}, newest first.")
        self.assertEqual([(r[3], r[1]) for r in table_rows(result.stdout)],
                         [("c-01", "Claude Code"), ("j-02", "Junie"), ("c-03", "Claude Code"), ("j-04", "Junie"),
                          ("c-05", "Claude Code")])

    def test_sessions_counts_both_tools(self):
        self.mixed()
        result = self.find("--sessions", "3")
        self.assertEqual(self.summary(result), f"demo-skill: 3 of 5 sessions since {default_cutoff()}, newest first.")
        self.assertEqual([r[3] for r in table_rows(result.stdout)], ["c-01", "j-02", "c-03"])

    def test_since_covers_both_tools(self):
        self.mixed()
        since = days_ago(32)[:10]
        result = self.find("--since", since, "--sessions", "6")
        self.assertEqual(self.summary(result), f"demo-skill: 6 of 6 sessions since {since}, newest first.")
        self.assertEqual([r[3] for r in table_rows(result.stdout)], ["c-01", "j-02", "c-03", "j-04", "c-05", "j-31"])

    def test_sessions_starting_together_are_ordered_by_session_id_across_tools(self):
        when = days_ago(2, "09:15")
        self.session("b-claude", [slash("demo-skill", when)])
        self.junie("a-junie", when, transcript=read_skill())
        self.junie("c-junie", when, transcript=read_skill())
        self.assertEqual([r[3] for r in self.listed()], ["a-junie", "b-claude", "c-junie"])

    def test_no_index_lists_only_claude_code_sessions(self):
        self.session("c-01", [slash("demo-skill", days_ago(1))])
        self.junie("j-orphan", days_ago(1), transcript=read_skill(), indexed=False)
        result = self.find()
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual([(r[3], r[1]) for r in table_rows(result.stdout)], [("c-01", "Claude Code")])

    def test_no_match_in_either_store_prints_only_the_zero_line(self):
        self.session("c-none", [text("user", "hello", days_ago(1))])
        self.junie("j-none", days_ago(1), transcript="# Session transcript\n", checkpoints=[task("hello")])
        self.junie("j-old", days_ago(31), transcript=read_skill())
        result = self.find()
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, self.zero_line(), ""))

    def test_claude_code_rows_are_unchanged_when_no_junie_session_matches(self):
        when = days_ago(2)
        self.session("c-cost", [slash("demo-skill", when, cwd=f"{self.home}/app"),
                                reply(when, "msg_a", usage(1000, 200, 300)), cost(0.4486078)])
        self.session("c-two", [slash("demo-skill", days_ago(4), cwd="/srv/app")])
        before = self.find()
        self.junie("j-none", days_ago(1), transcript="### Read skill demo-lib\n", checkpoints=[task("/demo-lib")])
        after = self.find()
        self.assertEqual((after.returncode, after.stdout, after.stderr), (before.returncode, before.stdout, ""))
        self.assertEqual([r[:5] for r in table_rows(after.stdout)],
                         [[when[:10], "Claude Code", "~/app", "c-cost", "1.5K tokens · $0.45"],
                          [days_ago(4)[:10], "Claude Code", "/srv/app", "c-two", "0 tokens · $ unknown"]])

    def test_the_date_bound_uses_the_local_date_of_created_at(self):
        # In UTC+9, 2026-11-10 00:30 local is 2026-11-09 15:30 UTC; 2026-11-09 23:30 local is 14:30 UTC.
        self.junie("j-inside", utc_ms("2026-11-09T15:30:00"), transcript=read_skill())
        self.junie("j-outside", utc_ms("2026-11-09T14:30:00"), transcript=read_skill())
        result = self.find("--since", "2026-11-10", tz="JST-9")
        self.assertEqual(self.summary(result), "demo-skill: 1 of 1 sessions since 2026-11-10, newest first.")
        self.assertEqual([r[:4] for r in table_rows(result.stdout)],
                         [["2026-11-10", "Junie", "/work/app", "j-inside"]])

    def test_a_repeated_session_id_is_listed_once_from_its_last_line(self):
        self.junie("j-twice", days_ago(5), project_dir="/srv/first", transcript=read_skill())
        self.junie("j-twice", days_ago(2), project_dir="/srv/last")
        self.junie("j-dropped", days_ago(3), transcript=read_skill())
        self.index({"sessionId": "j-dropped", "createdAt": 1.0, "projectDir": "/srv/x"})
        self.assertEqual([r[:4] for r in self.listed()], [[days_ago(2)[:10], "Junie", "/srv/last", "j-twice"]])

    def test_lines_and_files_that_are_not_json_and_odd_records_are_skipped(self):
        when = days_ago(1)
        # A line nested too deep for the decoder, and a createdAt past the integer digit limit,
        # are skipped like any other line that can't be read.
        self.index("not json at all", "[1, 2, 3]", '"a string"', "", "{broken", "[" * 100000,
                   '{"sessionId": "j-digits", "createdAt": ' + "1" * 5000 + "}",
                   {"sessionId": 5, "createdAt": created_ms(when)},
                   {"sessionId": ["j-list"], "createdAt": created_ms(when)},
                   {"createdAt": created_ms(when)})
        # A session id that doesn't name one folder under sessions/ is never read, even when the
        # folder it would reach holds a skill load.
        (self.home / ".junie" / "transcript.md").write_text(read_skill())
        (self.sessions / "nested").mkdir(parents=True)
        (self.sessions / "nested" / "transcript.md").write_text(read_skill())
        self.index(*({"sessionId": sid, "createdAt": created_ms(when)} for sid in ("..", ".", "", "nested/..", "a\0b")))
        for sid, created in {"j-float": float(created_ms(when)), "j-true": True, "j-false": False,
                             "j-text": str(created_ms(when)), "j-missing": None, "j-huge": 10 ** 30}.items():
            line = {"sessionId": sid, "projectDir": "/srv/odd"}
            if created is not None:
                line["createdAt"] = created
            self.index(line)
            self.junie(sid, when, transcript=read_skill(), indexed=False)
        self.junie("j-checkpoints", when, checkpoints=[
            "not json", "[1, 2]", '"text"', {"agentState": "x"}, {"agentState": {"event": {"agentEvent": {"blob": 5}}}},
            {"agentState": {"event": {"agentEvent": {"blob": "not json"}}}},
            {"agentState": {"event": {"agentEvent": {"blob": '"/demo-skill"'}}}},
            {"agentState": {"event": {"agentEvent": {"blob": '{"lastAgentState": {"issue": {"description": 5}}}'}}}},
            {"agentState": {"event": {"agentEvent": {"blob": '{"lastAgentState": ["/demo-skill"]}'}}}}])
        self.junie("j-good", when, project_dir="/srv/good", checkpoints=["not json", task("/demo-skill")])
        result = self.find()
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual([r[:4] for r in table_rows(result.stdout)], [[when[:10], "Junie", "/srv/good", "j-good"]])


def by_model(*entries):
    return {"stats": {"byModel": list(entries)}}


def model(cost=None, input_tokens=None, cache_input=None, cache_create=None, output_tokens=None):
    entry = {"model": "claude-sonnet-5-5", "cost": cost, "inputTokens": input_tokens,
             "cacheInputTokens": cache_input, "cacheCreateTokens": cache_create, "outputTokens": output_tokens}
    return {k: v for k, v in entry.items() if v is not None}


class JunieCostTest(JunieBase, unittest.TestCase):
    def costs(self):
        return {r[3]: r[4] for r in self.listed()}

    def test_tokens_and_dollars_add_up_over_every_model(self):
        # 18 + 154751 + 38121 + 2254 = 195144; 6 + 15000 + 1200 + 350 = 16556; 211700 tokens.
        # 0.1333536 + 0.0056039 = 0.1389575 dollars.
        self.junie("j-cost", days_ago(1), transcript=read_skill(),
                   stats=by_model(model(0.1333536, 18, 154751, 38121, 2254), model(0.0056039, 6, 15000, 1200, 350)))
        self.assertEqual(self.costs(), {"j-cost": "211.7K tokens · $0.14"})

    def test_token_and_dollar_formats(self):
        cases = {"j-m": (model(1.2349, 2_000_000, 300_000), "2.3M tokens · $1.23"),
                 "j-k": (model(0.5, output_tokens=1000), "1.0K tokens · $0.50"),
                 "j-small": (model(0.004, 999), "999 tokens · $0.00"),
                 "j-zero": (model(0), "0 tokens · $0.00")}
        for sid, (entry, _) in cases.items():
            self.junie(sid, days_ago(1), transcript=read_skill(), stats=by_model(entry))
        self.junie("j-empty", days_ago(1), transcript=read_skill(), stats=by_model())
        self.assertEqual(self.costs(), {**{sid: want for sid, (_, want) in cases.items()},
                                        "j-empty": "0 tokens · $0.00"})

    def test_odd_fields_add_nothing(self):
        stats = ('{"stats": {"byModel": ['
                 '{"cost": 0.25, "inputTokens": "500", "outputTokens": true, "cacheInputTokens": 20},'
                 '{"cost": "1", "cacheCreateTokens": false, "outputTokens": NaN},'
                 '{"cost": true, "inputTokens": [5]}, {"cost": Infinity}, "x", 7, null]}}')
        self.junie("j-odd", days_ago(1), transcript=read_skill(), stats=stats)
        self.assertEqual(self.costs(), {"j-odd": "20 tokens · $0.25"})

    def test_no_recorded_totals_shows_unknown_and_still_lists(self):
        cases = {"j-missing": None, "j-not-json": "{not json", "j-no-stats": {"other": 1},
                 "j-stats-not-object": {"stats": [1]}, "j-no-list": {"stats": {}},
                 "j-list-not-list": {"stats": {"byModel": {"model": "x"}}}, "j-top-list": "[1, 2]"}
        for sid, stats in cases.items():
            self.junie(sid, days_ago(1), transcript=read_skill(), stats=stats)
        self.assertEqual(self.costs(), {sid: "unknown" for sid in cases})


SECTIONS = ["User turns", "Skill loads", "Errors and denials", "Interrupts and clears", "Ended"]


def digest_sections(text):
    """Each `##` section's entries, an entry's further lines joined to it with newlines;
    a section with none gives ["None."]."""
    found = {}
    for chunk in text.split("\n## ")[1:]:
        heading, _, content = chunk.partition("\n\n")
        entries = []
        for line in content.rstrip("\n").split("\n"):
            if line.startswith("- [") or not entries:
                entries.append(line)
            else:
                entries[-1] += "\n" + line
        found[heading] = entries
    return found


class DigestBase(JunieBase):
    """JunieBase with a digest folder at tmp/out."""

    def setUp(self):
        super().setUp()
        self.out = self.tmp / "out"

    def digest(self, *ids, out=None):
        return run(self.script, "digest", *ids, "--out", str(out or self.out), home=self.home)

    def digest_text(self, session_id):
        result = self.digest(session_id)
        self.assertEqual((result.returncode, result.stderr), (0, ""), result.stdout)
        return (self.out / f"{session_id}.md").read_text()

    def sections(self, session_id):
        return digest_sections(self.digest_text(session_id))


class DigestCommandLineTest(DigestBase, unittest.TestCase):
    def test_help_names_the_digest_command(self):
        result = run(SCRIPT, "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("retro_sessions digest <session id>... --out <dir>", result.stdout)

    def test_writes_one_digest_per_session_and_prints_each_path_once_in_argument_order(self):
        self.session("c-one", [text("user", "hello", days_ago(1))])
        self.junie("j-two", days_ago(2), transcript="# Session transcript\n")
        out = self.tmp / "out" / "nested" / "digests"
        result = self.digest("j-two", "c-one", "j-two", out=out)
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual(result.stdout, f"{out}/j-two.md\n{out}/c-one.md\n")
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["c-one.md", "j-two.md"])
        self.assertTrue((out / "c-one.md").read_text().startswith("# c-one\n\n- Tool: Claude Code\n"))
        self.assertTrue((out / "j-two.md").read_text().startswith("# j-two\n\n- Tool: Junie\n"))

    def test_replaces_an_existing_digest_file(self):
        self.session("c-one", [text("user", "hello", days_ago(1))])
        self.out.mkdir()
        (self.out / "c-one.md").write_text("an old digest\n" * 50)
        written = self.digest_text("c-one")
        self.assertTrue(written.startswith("# c-one\n"), written)
        self.assertNotIn("an old digest", written)

    def test_a_session_with_no_entries_has_the_whole_layout_with_none_sections(self):
        when = days_ago(1, "10:00")
        self.session("c-empty", [{"type": "summary", "timestamp": local(when), "cwd": "/srv/app"}])
        self.assertEqual(self.digest_text("c-empty"),
                         "# c-empty\n\n"
                         f"- Tool: Claude Code\n- Date: {when[:10]}\n- Repo: /srv/app\n- Cost: 0 tokens · $ unknown\n\n"
                         "## User turns\n\nNone.\n\n"
                         "## Skill loads\n\nNone.\n\n"
                         "## Errors and denials\n\nNone.\n\n"
                         "## Interrupts and clears\n\nNone.\n\n"
                         "## Ended\n\nNone.\n")

    def test_an_id_matching_no_session_is_an_error_and_writes_nothing(self):
        self.session("c-one", [text("user", "hello", days_ago(1))])
        self.junie("j-two", days_ago(2), transcript="# Session transcript\n")
        self.junie("j-orphan", days_ago(2), transcript="# Session transcript\n", indexed=False)
        result = self.digest("c-one", "nope", "j-two", "j-orphan")
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertEqual(result.stderr,
                         'retro_sessions: no single session "nope" under ~/.claude/projects or ~/.junie/sessions\n'
                         'retro_sessions: no single session "j-orphan" under ~/.claude/projects or ~/.junie/sessions\n')
        self.assertFalse(self.out.exists())

    def test_an_id_matching_more_than_one_session_is_an_error_and_writes_nothing(self):
        self.session("c-twice", [text("user", "hello", days_ago(1))])
        self.session("c-twice", [text("user", "hello", days_ago(1))], project="-other")
        self.session("both", [text("user", "hello", days_ago(1))])
        self.junie("both", days_ago(2), transcript="# Session transcript\n")
        self.junie("j-ok", days_ago(2), transcript="# Session transcript\n")
        result = self.digest("j-ok", "c-twice", "both")
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertEqual(result.stderr,
                         'retro_sessions: no single session "c-twice" under ~/.claude/projects or ~/.junie/sessions\n'
                         'retro_sessions: no single session "both" under ~/.claude/projects or ~/.junie/sessions\n')
        self.assertFalse(self.out.exists())

    def test_a_repeated_junie_index_line_is_one_session_read_from_its_last_line(self):
        self.junie("j-twice", days_ago(5), project_dir="/srv/first", transcript="# Session transcript\n")
        self.junie("j-twice", days_ago(2), project_dir="/srv/last")
        self.assertEqual(self.header("j-twice")[1:3], [f"- Date: {days_ago(2)[:10]}", "- Repo: /srv/last"])

    def test_a_malformed_digest_command_line_prints_the_usage_on_stderr_and_exits_2(self):
        out = str(self.out)
        cases = {
            "no session id": ["digest", "--out", out],
            "nothing at all": ["digest"],
            "no --out": ["digest", "c-one"],
            "--out with no value": ["digest", "c-one", "--out"],
            "--out with an empty value": ["digest", "c-one", "--out", ""],
            "--out twice": ["digest", "c-one", "--out", out, "--out", out],
            "a dot in the id": ["digest", "c.one", "--out", out],
            "a slash in the id": ["digest", "a/b", "--out", out],
            "a space in the id": ["digest", "c one", "--out", out],
            "a glob in the id": ["digest", "c-*", "--out", out],
            "an empty id": ["digest", "", "--out", out],
        }
        self.session("c-one", [text("user", "hello", days_ago(1))])
        for name, args in cases.items():
            with self.subTest(name):
                result = run(self.script, *args, home=self.home)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr.startswith("Usage:"), result.stderr[:200])
                self.assertFalse(self.out.exists())

    def header(self, session_id):
        return self.digest_text(session_id).split("\n\n")[1].splitlines()

    def test_the_claude_code_header_equals_the_session_lists_cells(self):
        when = days_ago(2, "09:15")
        self.session("c-cost", [slash("demo-skill", when, cwd=f"{self.home}/work/a|b"),
                                reply(when, "msg_a", usage(1000, 200, 300)), cost(0.4486078)],
                     subagents=[[reply(when, "msg_b", usage(500))]])
        row = self.listed()[0]
        self.assertEqual(row[:5], [when[:10], "Claude Code", "~/work/a\\|b", "c-cost", "2.0K tokens · $0.45"])
        self.assertEqual(self.header("c-cost"),
                         [f"- Tool: {row[1]}", f"- Date: {row[0]}", f"- Repo: {row[2]}", f"- Cost: {row[4]}"])

    def test_the_junie_header_equals_the_session_lists_cells(self):
        when = days_ago(2, "09:15")
        self.junie("j-cost", when, project_dir=f"{self.home}/repos/app", transcript=read_skill(),
                   stats=by_model(model(0.1333536, 18, 154751, 38121, 2254)))
        row = self.listed()[0]
        self.assertEqual(row[:5], [when[:10], "Junie", "~/repos/app", "j-cost", "195.1K tokens · $0.13"])
        self.assertEqual(self.header("j-cost"),
                         [f"- Tool: {row[1]}", f"- Date: {row[0]}", f"- Repo: {row[2]}", f"- Cost: {row[4]}"])

    def test_a_session_the_list_cannot_date_has_date_unknown(self):
        undated = text("user", "hello", days_ago(1))
        del undated["timestamp"]
        self.session("c-undated", [undated])
        self.index({"sessionId": "j-text-date", "createdAt": str(created_ms(days_ago(1)))},
                   {"sessionId": "j-huge-date", "createdAt": 10 ** 30, "projectDir": "/srv/app"})
        self.assertEqual(self.header("c-undated"),
                         ["- Tool: Claude Code", "- Date: unknown", "- Repo: /work/app", "- Cost: 0 tokens · $ unknown"])
        self.assertEqual(self.header("j-text-date"),
                         ["- Tool: Junie", "- Date: unknown", "- Repo: unknown", "- Cost: unknown"])
        self.assertEqual(self.header("j-huge-date"),
                         ["- Tool: Junie", "- Date: unknown", "- Repo: /srv/app", "- Cost: unknown"])


def user(content, **extra):
    return {"type": "user", "timestamp": local(days_ago(1)), "cwd": "/work/app",
            "message": {"role": "user", "content": content}, **extra}


def assistant(*blocks):
    return {"type": "assistant", "timestamp": local(days_ago(1)), "cwd": "/work/app",
            "message": {"role": "assistant", "content": list(blocks)}}


def said(body):
    return {"type": "text", "text": body}


def call(name, tool_input, call_id):
    return {"type": "tool_use", "id": call_id, "name": name, "input": tool_input}


def result_of(call_id, content, is_error=True):
    block = {"type": "tool_result", "tool_use_id": call_id, "content": content}
    if is_error is not None:
        block["is_error"] = is_error
    return block


def command(name, args=""):
    return user(f"<command-message>{name}</command-message>\n<command-name>/{name}</command-name>\n"
                f"<command-args>{args}</command-args>")


LONG_TURN = "\n".join(f"turn line {n}" for n in range(1, 26))
LONG_REPLY = "\n".join(f"reply line {n}" for n in range(1, 19))
LONG_ERROR = "0123456789" * 25

# Line n of the fixture's main transcript is CLAUDE_CODE_LINES[n - 1].
CLAUDE_CODE_LINES = [
    user("\n\nplease review the plan\n  \n"),                                                       # 1
    user([said("first part"), said(""), said("second part")]),                                      # 2
    command("demo-skill", "resume 001"),                                                            # 3
    command("plan"),                                                                                # 4
    user([said("Base directory for this skill: /h/.agents/skills/demo-skill")], isMeta=True),      # 5
    user("This session is being continued from a previous conversation.", isCompactSummary=True),  # 6
    user("<local-command-caveat>Caveat: the messages below were generated</local-command-caveat>"), # 7
    user("<local-command-stdout>Compacted</local-command-stdout>"),                                # 8
    user("<task-notification><task-id>a1</task-id> agent report</task-notification>"),             # 9
    user([said("<system-reminder>a note</system-reminder>")]),                                      # 10
    assistant(call("Skill", {"skill": "demo-skill"}, "toolu_skill"),                                # 11
              call("Read", {"file_path": "/h/.agents/skills/demo-skill/SKILL.md"}, "toolu_read1"),
              call("Read", {"file_path": "skills/personal/demo-skill/NOTES.md"}, "toolu_read2"),
              call("Read", {"file_path": "/work/app/src/main.py"}, "toolu_read3"),
              call("Read", {"file_path": "/work/myskills/notes.md"}, "toolu_read4"),
              call("Bash", {"command": "cat /h/.agents/skills/demo-skill/SKILL.md"}, "toolu_bash")),
    user([result_of("toolu_bash", "Exit code 1\n\tboom   went\n\nthe build\n"),                     # 12
          result_of("toolu_read3", "file text", is_error=False),
          result_of("toolu_read4", "file text", is_error=None)]),
    user([result_of("toolu_read2", [said("Permission for this action was denied."),                # 13
                                    said("Reason:\n  policy")])]),
    user([result_of("toolu_skill", "Permission to use Skill has been denied.")]),                   # 14
    user([result_of("toolu_elsewhere", "The user doesn't want to proceed with this tool use.")]),   # 15
    user([result_of("toolu_read1", LONG_ERROR), result_of("toolu_read3", "y" * 200)]),              # 16
    user([said("[Request interrupted by user]")]),                                                  # 17
    user("[Request interrupted by user for tool use]"),                                             # 18
    command("clear"),                                                                               # 19
    command("compact", "keep the plan"),                                                            # 20
    {"type": "system", "subtype": "compact_boundary", "compactMetadata": {"trigger": "manual"}},    # 21
    {"type": "system", "subtype": "compact_boundary", "compactMetadata": {"trigger": "auto"}},      # 22
    {"type": "system", "subtype": "compact_boundary"},                                              # 23
    user(LONG_TURN),                                                                                # 24
    "not json at all",                                                                              # 25
    "[1, 2, 3]",                                                                                    # 26
    {"type": "user", "message": "text"},                                                            # 27
    {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": "x"}, "y",
                                                  {"type": "tool_use", "name": "Read",
                                                   "input": {"file_path": ["skills/a"]}}]}},        # 28
    {"type": "user", "message": {"content": [{"type": "tool_result", "is_error": "yes", "content": "x"},
                                             {"type": "tool_result", "is_error": True, "content": 5}]}},  # 29
    {"type": "system", "subtype": "compact_boundary", "compactMetadata": {"trigger": 5}},           # 30
    assistant(said("First reply")),                                                                 # 31
    assistant(said(LONG_REPLY), call("Bash", {"command": "ls"}, "toolu_ls")),                      # 32
    assistant(call("Bash", {"command": "pwd"}, "toolu_pwd")),                                       # 33
    assistant(said("  \n ")),                                                                       # 34
]


class DigestClaudeCodeTest(DigestBase, unittest.TestCase):
    def setUp(self):
        super().setUp()
        subagent = [user("a subagent prompt"), assistant(call("Skill", {"skill": "demo-lib"}, "toolu_sub")),
                    user([result_of("toolu_sub", "failed in the subagent")]), user("[Request interrupted by user]"),
                    {"type": "system", "subtype": "compact_boundary"}, assistant(said("the subagent's last words"))]
        self.session("c-digest", CLAUDE_CODE_LINES, subagents=[subagent])

    def test_user_turns_are_what_the_lead_typed_and_slash_commands(self):
        self.assertEqual(self.sections("c-digest")["User turns"], [
            "- [1] please review the plan",
            "- [2] first part\n  \n  second part",
            "- [3] /demo-skill resume 001",
            "- [4] /plan",
            "- [24] " + "\n  ".join(f"turn line {n}" for n in range(1, 21)) + "\n  … 5 more lines",
        ])

    def test_a_user_turn_of_exactly_20_lines_is_not_cut(self):
        body = "\n".join(f"line {n}" for n in range(1, 21))
        self.session("c-twenty", [user(body)])
        self.assertEqual(self.sections("c-twenty")["User turns"], ["- [1] " + body.replace("\n", "\n  ")])

    def test_skill_loads_are_skill_calls_and_reads_under_a_skills_folder(self):
        self.assertEqual(self.sections("c-digest")["Skill loads"], [
            "- [11] Skill: demo-skill",
            "- [11] Read: /h/.agents/skills/demo-skill/SKILL.md",
            "- [11] Read: skills/personal/demo-skill/NOTES.md",
        ])

    def test_errors_and_denials_name_the_tool_and_each_refusal_text(self):
        self.assertEqual(self.sections("c-digest")["Errors and denials"], [
            "- [12] error · Bash: Exit code 1 boom went the build",
            "- [13] denied · Read: Permission for this action was denied. Reason: policy",
            "- [14] denied · Skill: Permission to use Skill has been denied.",
            "- [15] denied · unknown: The user doesn't want to proceed with this tool use.",
            "- [16] error · Read: " + LONG_ERROR[:200] + "…",
            "- [16] error · Read: " + "y" * 200,
            "- [29] error · unknown: ",
        ])

    def test_a_refusal_text_counts_only_at_the_start(self):
        self.session("c-refusal", [
            assistant(call("Bash", {"command": "ls"}, "toolu_a")),
            user([result_of("toolu_a", "Hook said: Permission to use Bash was denied")]),
            user([result_of("toolu_a", " Permission to use Bash was denied")]),
        ])
        self.assertEqual(self.sections("c-refusal")["Errors and denials"], [
            "- [2] error · Bash: Hook said: Permission to use Bash was denied",
            "- [3] error · Bash: Permission to use Bash was denied",
        ])

    def test_interrupts_clears_and_compactions(self):
        self.assertEqual(self.sections("c-digest")["Interrupts and clears"], [
            "- [17] [Request interrupted by user]",
            "- [18] [Request interrupted by user for tool use]",
            "- [19] /clear",
            "- [20] /compact",
            "- [21] compacted (manual)",
            "- [22] compacted (auto)",
            "- [23] compacted",
            "- [30] compacted",
        ])

    def test_ended_is_the_last_assistant_text_cut_to_15_lines(self):
        self.assertEqual(self.sections("c-digest")["Ended"], [
            "- [32] " + "\n  ".join(f"reply line {n}" for n in range(1, 16)) + "\n  … 3 more lines"])

    def test_ended_joins_text_blocks_with_newlines(self):
        self.session("c-short", [user("hi"), assistant(said("one"), call("Bash", {}, "t"), said("two"))])
        self.assertEqual(self.sections("c-short")["Ended"], ["- [2] one\n  two"])

    def test_nothing_comes_from_a_subagent_transcript(self):
        sub_only = self.sections("c-digest")
        for section in sub_only.values():
            self.assertNotIn("subagent", "\n".join(section))
            self.assertNotIn("demo-lib", "\n".join(section))
        self.session("c-sub-only", [{"type": "summary", "timestamp": local(days_ago(1))}],
                     subagents=[[user("typed in a subagent"), assistant(call("Skill", {"skill": "x"}, "t")),
                                 user([result_of("t", "boom")]), user("[Request interrupted by user]"),
                                 assistant(said("bye"))]])
        self.assertEqual(self.sections("c-sub-only"), {name: ["None."] for name in SECTIONS})

    def test_each_turn_index_is_the_line_of_its_source_record(self):
        markers = {"please review the plan": 1, "second part": 2, "resume 001": 3, "<command-name>/plan<": 4,
                   "toolu_skill": 11, "toolu_bash": 12, "Reason:": 13, "Permission to use Skill": 14,
                   "toolu_elsewhere": 15, LONG_ERROR: 16, "[Request interrupted by user]": 17,
                   "for tool use": 18, "/clear": 19, "keep the plan": 20, "manual": 21, "auto": 22,
                   "turn line 25": 24, "reply line 18": 32}
        path = self.home / ".claude" / "projects" / "-work-app" / "c-digest.jsonl"
        lines = path.read_text().split("\n")
        for marker, n in markers.items():
            self.assertIn(marker, lines[n - 1], (marker, n))
        indexes = sorted({int(entry[3:entry.index("]")]) for section in self.sections("c-digest").values()
                          for entry in section if entry.startswith("- [")})
        self.assertEqual(indexes, [1, 2, 3, 4, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 29, 30, 32])

    def test_malformed_lines_never_fail_the_run(self):
        self.session("c-broken", ["{broken", "[" * 100000, '"text"', "", {"type": 5, "message": []},
                                  {"type": "user", "message": {"content": [7, None, {"type": "text", "text": 3}]}},
                                  {"type": "assistant", "message": {"content": "just a string"}},
                                  {"type": "user", "isMeta": "yes", "message": {"content": "typed"}}])
        self.assertEqual(self.sections("c-broken"), {**{name: ["None."] for name in SECTIONS},
                                                     "User turns": ["- [8] typed"]})


# Line n of the fixture's transcript.md is JUNIE_LINES[n - 1].
JUNIE_LINES = [
    "# Session transcript",                         # 1
    "",
    "## User",                                      # 3
    "",
    "Please plan the retro.",                       # 5
    "Second line.",
    "",
    "## Thinking",                                  # 8
    "",
    "I will read the skill.",                       # 10
    "",
    "### Read skill demo-skill",                    # 12
    "",
    "### Read /h/.agents/skills/demo-skill/SKILL.md",  # 14
    "",
    "### Read skills/personal/demo-skill/NOTES.md",    # 16
    "",
    "### Read /work/app/README.md",                 # 18
    "",
    "### Ran ls",                                   # 20
    "",
    "```text",                                      # 22
    "## User",
    "### Read skill fake",
    "```",                                          # 25
    "",
    "### Edited src/a.py",                          # 27
    "",
    "````diff",                                     # 29
    "```",
    "## Error",
    "### Failed to run fake",
    "```",                                          # 33
    "````",                                         # 34
    "",
    "### Failed to run   npm   test",               # 36
    "",
    "```text",
    "boom",
    "```",                                          # 40
    "",
    "## Error",                                     # 42
    "",
    "Connection   reset",
    "by peer",
    "",
    "## User response",                             # 47
    "",
    "Yes",
    "",
    "## Error",                                     # 51
    "",
    "Task was interrupted",
    "",
    "## Task result",                               # 55
    "",
    "Done with step one.",
    "",
    "### Changes",                                  # 59
    "",
    "- a.py",
    "",
    "## Thinking",                                  # 63
    "",
    "Final thought.",
]


def checkpoint(offset, previous=None, description=None):
    """A checkpoint at transcriptEndOffset `offset` whose blob holds the earlier prompts and its own."""
    state = {}
    if previous is not None:
        state["previousPromptDescriptions"] = previous
    if description is not None:
        state["lastAgentState"] = {"issue": {"description": description}}
    return {"transcriptEndOffset": offset, "agentState": {"event": {"agentEvent": {"blob": json.dumps(state)}}}}


# No `## User` heading: the prompts come from the checkpoints.
CHECKPOINT_LINES = [
    "# Session transcript",                         # 1
    "",
    "## Thinking",                                  # 3
    "",
    "Reading.",
    "",
    "## Task result",                               # 7
    "",
    "First done.",
    "",
    "## User response",                             # 11
    "",
    'Always allow ("git *")',
    "",
    "## Thinking",                                  # 15
    "",
    "Second task.",
    "",
    "## Task result",                               # 19
    "",
    "Second done.",
    "",
    "### Changes",                                  # 23
    "",
    "- b.py",                                       # 25
]

CHECKPOINTS = [
    checkpoint(10, [], "an early prompt"),
    checkpoint(300, ["Plan the retro\nnow", "## Issue Task\nSecond prompt\nwith two lines", "## Issue Task\n", 7],
               "Fourth prompt"),
    checkpoint("999", [], "WRONG: offset is not an integer"),
    "not json",
    "[1, 2]",
    {"transcriptEndOffset": 5, "agentState": {"event": {"agentEvent": {"blob": "not json"}}}},
]


class DigestJunieTest(DigestBase, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.junie("j-digest", days_ago(1), transcript="\n".join(JUNIE_LINES) + "\n",
                   checkpoints=[checkpoint(50, [], "never read: the transcript has a ## User heading")],
                   subagents=["## User\n\nsub prompt\n\n### Read skill demo-lib\n\n### Failed to run x\n\n"
                              "## Error\n\nTask was interrupted\n\n## Task result\n\nsubagent result\n"])

    def test_user_and_user_response_sections_are_user_turns_at_their_headings(self):
        self.assertEqual(self.sections("j-digest")["User turns"],
                         ["- [3] Please plan the retro.\n  Second line.", "- [47] Yes"])

    def test_skill_loads_are_read_skill_headings_and_reads_under_a_skills_folder(self):
        self.assertEqual(self.sections("j-digest")["Skill loads"], [
            "- [12] Skill: demo-skill",
            "- [14] Read: /h/.agents/skills/demo-skill/SKILL.md",
            "- [16] Read: skills/personal/demo-skill/NOTES.md",
        ])

    def test_failed_to_run_and_errors_other_than_an_interruption(self):
        self.assertEqual(self.sections("j-digest")["Errors and denials"], [
            "- [36] error · Failed to run npm test",
            "- [42] error · Connection reset",
        ])

    def test_an_interrupted_task_is_listed_under_interrupts(self):
        self.assertEqual(self.sections("j-digest")["Interrupts and clears"], ["- [51] Task was interrupted"])

    def test_ended_is_the_later_of_the_last_thinking_and_task_result(self):
        self.assertEqual(self.sections("j-digest")["Ended"], ["- [63] Final thought."])
        self.junie("j-checkpoints", days_ago(1), transcript="\n".join(CHECKPOINT_LINES) + "\n",
                   checkpoints=CHECKPOINTS)
        self.assertEqual(self.sections("j-checkpoints")["Ended"],
                         ["- [19] Second done.\n  \n  ### Changes\n  \n  - b.py"])

    def test_ended_is_cut_to_15_lines(self):
        body = "\n".join(f"result line {n}" for n in range(1, 17))
        self.junie("j-long", days_ago(1), transcript=f"# Session transcript\n\n## Task result\n\n{body}\n")
        self.assertEqual(self.sections("j-long")["Ended"],
                         ["- [3] " + "\n  ".join(f"result line {n}" for n in range(1, 16)) + "\n  … 1 more lines"])

    def test_checkpoint_prompts_are_placed_at_the_start_of_their_tasks(self):
        self.junie("j-checkpoints", days_ago(1), transcript="\n".join(CHECKPOINT_LINES) + "\n",
                   checkpoints=CHECKPOINTS)
        self.assertEqual(self.sections("j-checkpoints")["User turns"], [
            "- [1] Plan the retro\n  now",
            "- [11] Second prompt\n  with two lines",
            '- [11] Always allow ("git *")',
            "- [25] Fourth prompt",
        ])

    def test_the_latest_checkpoint_with_a_blob_that_is_not_json_gives_no_prompts(self):
        self.junie("j-bad-blob", days_ago(1), transcript="# Session transcript\n",
                   checkpoints=[checkpoint(10, [], "older prompt"),
                                {"transcriptEndOffset": 20, "agentState": {"event": {"agentEvent": {"blob": "{bad"}}}},
                                {"transcriptEndOffset": 30, "agentState": {"event": {"agentEvent": {"blob": "[1]"}}}}])
        self.assertEqual(self.sections("j-bad-blob")["User turns"], ["None."])

    def test_headings_inside_fences_are_body_text(self):
        digest_text = self.digest_text("j-digest")
        for fenced in ("fake", "[23]", "[24]", "[31]", "[32]"):
            self.assertNotIn(fenced, digest_text)

    def test_nothing_comes_from_a_subagent_transcript(self):
        digest_text = self.digest_text("j-digest")
        for text_from_subagent in ("sub prompt", "demo-lib", "Failed to run x", "subagent result", "never read"):
            self.assertNotIn(text_from_subagent, digest_text)

    def test_a_session_with_no_transcript_gets_its_prompts_at_line_1_and_its_cost(self):
        self.junie("j-no-transcript", days_ago(1), checkpoints=[checkpoint(4, ["## Issue Task\nFirst"], "Second")],
                   stats=by_model(model(0.5, output_tokens=1000)))
        text_written = self.digest_text("j-no-transcript")
        self.assertIn("- Cost: 1.0K tokens · $0.50\n", text_written)
        self.assertEqual(digest_sections(text_written),
                         {**{name: ["None."] for name in SECTIONS}, "User turns": ["- [1] First", "- [1] Second"]})

    def test_a_session_with_no_folder_still_gets_a_digest(self):
        self.index({"sessionId": "j-no-folder", "createdAt": created_ms(days_ago(1)), "projectDir": "/srv/app"})
        text_written = self.digest_text("j-no-folder")
        self.assertIn("- Tool: Junie\n", text_written)
        self.assertIn("- Cost: unknown\n", text_written)
        self.assertEqual(digest_sections(text_written), {name: ["None."] for name in SECTIONS})

    def test_each_turn_index_is_the_line_of_its_heading(self):
        expected = {3: "## User", 12: "### Read skill demo-skill", 14: "### Read /h/.agents/skills/demo-skill/SKILL.md",
                    16: "### Read skills/personal/demo-skill/NOTES.md", 36: "### Failed to run   npm   test",
                    42: "## Error", 47: "## User response", 51: "## Error", 63: "## Thinking"}
        lines = (self.sessions / "j-digest" / "transcript.md").read_text().split("\n")
        for n, heading in expected.items():
            self.assertEqual(lines[n - 1], heading)
        indexes = sorted(int(entry[3:entry.index("]")]) for section in self.sections("j-digest").values()
                         for entry in section if entry.startswith("- ["))
        self.assertEqual(indexes, sorted(expected))

    def test_malformed_checkpoints_and_odd_fields_never_fail_the_run(self):
        self.junie("j-odd", days_ago(1), transcript="# Session transcript\n\n## Thinking\n\nok\n", checkpoints=[
            "not json", "[1]", '"text"', {"transcriptEndOffset": True},
            {"transcriptEndOffset": 9, "agentState": {"event": {"agentEvent": {"blob": 5}}}},
            {"transcriptEndOffset": 10, "agentState": {"event": {"agentEvent": {"blob": json.dumps(
                {"previousPromptDescriptions": "not a list", "lastAgentState": {"issue": {"description": 5}}})}}}}])
        self.assertEqual(self.sections("j-odd"), {**{name: ["None."] for name in SECTIONS}, "Ended": ["- [3] ok"]})


NO_SINGLE_SESSION = 'retro_sessions: no single session "{}" under ~/.claude/projects or ~/.junie/sessions\n'


class StretchBase(DigestBase):
    """DigestBase with `stretch` run on the same fixture checkout and HOME."""

    def stretch(self, session_id, first, last):
        return run(self.script, "stretch", session_id, "--from", str(first), "--to", str(last), home=self.home)

    def stretch_text(self, session_id, first, last):
        result = self.stretch(session_id, first, last)
        self.assertEqual((result.returncode, result.stderr), (0, ""), result.stdout)
        return result.stdout

    def entries(self, session_id, first, last):
        """The stretch's output after its title line and blank line."""
        title, blank, *rest = self.stretch_text(session_id, first, last).split("\n")
        self.assertEqual(blank, "")
        return "\n".join(rest)


class StretchCommandLineTest(StretchBase, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.session("c-five", [user(f"line {n}") for n in range(1, 6)])

    def test_help_names_the_stretch_command(self):
        for flag in ("-h", "--help"):
            with self.subTest(flag=flag):
                result = run(SCRIPT, flag)
                self.assertEqual((result.returncode, result.stderr), (0, ""))
                self.assertTrue(result.stdout.startswith("Usage:"), result.stdout[:200])
                self.assertIn("retro_sessions stretch <session id> --from <first> --to <last>", result.stdout)

    def test_prints_the_title_line_a_blank_line_and_the_lines_in_the_range(self):
        self.assertEqual(self.stretch_text("c-five", 2, 4),
                         "# c-five · lines 2-4 of 5\n\n[2] user: line 2\n[3] user: line 3\n[4] user: line 4\n")

    def test_a_range_of_one_line_at_either_end(self):
        self.assertEqual(self.stretch_text("c-five", 1, 1), "# c-five · lines 1-1 of 5\n\n[1] user: line 1\n")
        self.assertEqual(self.stretch_text("c-five", 5, 5), "# c-five · lines 5-5 of 5\n\n[5] user: line 5\n")

    def test_to_past_the_last_line_stops_at_the_last_line(self):
        self.assertEqual(self.stretch_text("c-five", 4, 99),
                         "# c-five · lines 4-5 of 5\n\n[4] user: line 4\n[5] user: line 5\n")

    def test_a_range_with_no_entries_prints_only_the_title_and_the_blank_line(self):
        self.session("c-quiet", [user("hi"), {"type": "attachment"}, {"type": "cost-state", "totalCostUSD": 1.0}])
        self.assertEqual(self.stretch_text("c-quiet", 2, 3), "# c-quiet · lines 2-3 of 3\n\n")

    def test_from_past_the_last_line_is_an_error(self):
        result = self.stretch("c-five", 6, 9)
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (1, "", "retro_sessions: c-five has 5 lines\n"))

    def test_a_junie_session_with_no_transcript_has_0_lines(self):
        self.junie("j-no-transcript", days_ago(1), checkpoints=[checkpoint(4, [], "a prompt")])
        self.index({"sessionId": "j-no-folder", "createdAt": created_ms(days_ago(1))})
        for session_id in ("j-no-transcript", "j-no-folder"):
            with self.subTest(session_id):
                result = self.stretch(session_id, 1, 1)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (1, "", f"retro_sessions: {session_id} has 0 lines\n"))

    def test_an_id_matching_no_session_is_an_error(self):
        self.junie("j-orphan", days_ago(2), transcript="# Session transcript\n", indexed=False)
        for session_id in ("nope", "j-orphan"):
            with self.subTest(session_id):
                result = self.stretch(session_id, 1, 1)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (1, "", NO_SINGLE_SESSION.format(session_id)))

    def test_an_id_matching_more_than_one_session_is_an_error(self):
        self.session("c-twice", [user("hello")])
        self.session("c-twice", [user("hello")], project="-other")
        self.session("both", [user("hello")])
        self.junie("both", days_ago(2), transcript="# Session transcript\n")
        for session_id in ("c-twice", "both"):
            with self.subTest(session_id):
                result = self.stretch(session_id, 1, 1)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (1, "", NO_SINGLE_SESSION.format(session_id)))

    def test_a_malformed_stretch_command_line_prints_the_usage_on_stderr_and_exits_2(self):
        cases = {
            "nothing at all": ["stretch"],
            "no session id": ["stretch", "--from", "1", "--to", "2"],
            "two session ids": ["stretch", "c-five", "c-six", "--from", "1", "--to", "2"],
            "no --from": ["stretch", "c-five", "--to", "2"],
            "no --to": ["stretch", "c-five", "--from", "1"],
            "--from with no value": ["stretch", "c-five", "--to", "2", "--from"],
            "--to with no value": ["stretch", "c-five", "--from", "1", "--to"],
            "--from followed by an option": ["stretch", "c-five", "--from", "--to", "2"],
            "--from 0": ["stretch", "c-five", "--from", "0", "--to", "2"],
            "--from negative": ["stretch", "c-five", "--from", "-1", "--to", "2"],
            "--to not a whole number": ["stretch", "c-five", "--from", "1", "--to", "2.5"],
            "--to a word": ["stretch", "c-five", "--from", "1", "--to", "two"],
            "--to empty": ["stretch", "c-five", "--from", "1", "--to", ""],
            "--from greater than --to": ["stretch", "c-five", "--from", "3", "--to", "2"],
            "a dot in the id": ["stretch", "c.five", "--from", "1", "--to", "2"],
            "a slash in the id": ["stretch", "a/b", "--from", "1", "--to", "2"],
            "a glob in the id": ["stretch", "c-*", "--from", "1", "--to", "2"],
            "an empty id": ["stretch", "", "--from", "1", "--to", "2"],
            "unknown option": ["stretch", "c-five", "--from", "1", "--to", "2", "--out", "x"],
            "unknown option before the id": ["stretch", "--bogus", "--from", "1", "--to", "2"],
            "unknown option alone before the id": ["stretch", "--bogus", "c-five", "--from", "1", "--to", "2"],
            "--from twice": ["stretch", "c-five", "--from", "1", "--from", "1", "--to", "2"],
            "--to twice": ["stretch", "c-five", "--from", "1", "--to", "2", "--to", "2"],
            "an extra argument": ["stretch", "c-five", "--from", "1", "--to", "2", "extra"],
        }
        for name, args in cases.items():
            with self.subTest(name):
                result = run(self.script, *args, home=self.home)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr.startswith("Usage:"), result.stderr[:200])


STRETCH_LONG = "\n".join([f"long line {n}" for n in range(1, 31)] + ["", "x" * 5000, "", "the end"])

# Line n of the stretch fixture's main transcript is STRETCH_LINES[n - 1].
STRETCH_LINES = [
    assistant(call("Bash", {"command": "ls -la"}, "toolu_early")),                                  # 1
    user("please <b>review</b>\n<system-reminder>a note</system-reminder>\n\n"),                    # 2
    user([said("first part"), said("second part\n")]),                                              # 3
    user([said("Base directory for this skill: /h/.agents/skills/demo-skill")], isMeta=True),      # 4
    user("Summary of the earlier conversation.\n", isCompactSummary=True),                         # 5
    user([result_of("toolu_early", "file a\nfile b\n", is_error=False)]),                           # 6
    user([result_of("toolu_early", "Exit code 1\nboom", is_error=True)]),                           # 7
    user([result_of("toolu_nowhere", [said("first"), {"type": "image", "source": {}}, said("last\n")],
                    is_error=None)]),                                                               # 8
    assistant(said("Let me look."), {"type": "thinking", "thinking": "hmm\nmaybe"},                 # 9
              {"type": "thinking", "thinking": ""}, {"type": "thinking"},
              call("Read", {"file_path": "/a/ü.md", "limit": 5}, "toolu_read"),
              {"type": "redacted_thinking", "data": "x"}, {"type": "tool_use", "id": "toolu_bare"}),
    user([said("look at this"), {"type": "image", "source": {}}]),                                  # 10
    {"type": "system", "subtype": "compact_boundary", "compactMetadata": {"trigger": "manual"}},    # 11
    {"type": "system", "subtype": "compact_boundary", "compactMetadata": {"trigger": "auto"}},      # 12
    {"type": "system", "subtype": "compact_boundary"},                                              # 13
    {"type": "attachment", "attachment": {"type": "file", "content": "attached text"}},             # 14
    {"type": "api-request", "requestId": "req_1"},                                                  # 15
    {"type": "api-request-blob", "body": {"messages": [{"role": "user", "content": "blob text"}]}},  # 16
    {"type": "cost-state", "totalCostUSD": 1.5},                                                    # 17
    {"type": "system", "subtype": "turn_duration", "content": "took 5s"},                           # 18
    {"type": "file-history-snapshot", "snapshot": {}},                                              # 19
    user([result_of("toolu_read", "late result", is_error=False)]),                                 # 20
    "not json at all",                                                                              # 21
    "[1, 2, 3]",                                                                                    # 22
    {"type": "user", "message": "text"},                                                            # 23
    {"type": "assistant", "message": {"content": "just a string"}},                                 # 24
    {"type": "user", "message": {"content": [7, None, {"type": "text", "text": 3},                  # 25
                                             {"type": "tool_result", "tool_use_id": 5, "content": 5}]}},
    user(STRETCH_LONG),                                                                             # 26
    assistant(call("Bash", {"command": "pwd"}, "toolu_later")),                                     # 27
]


class StretchClaudeCodeTest(StretchBase, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.session("c-stretch", STRETCH_LINES,
                     subagents=[[user("typed in a subagent"), assistant(said("the subagent's words"))]])

    def test_user_text_is_verbatim_with_tags_and_each_further_line_indented(self):
        self.assertEqual(self.entries("c-stretch", 2, 3),
                         "[2] user: please <b>review</b>\n"
                         "  <system-reminder>a note</system-reminder>\n"
                         "[3] user: first part\n"
                         "[3] user: second part\n")

    def test_meta_and_compact_summary_labels(self):
        self.assertEqual(self.entries("c-stretch", 4, 5),
                         "[4] meta: Base directory for this skill: /h/.agents/skills/demo-skill\n"
                         "[5] compact summary: Summary of the earlier conversation.\n")

    def test_results_and_errors_name_the_tool_of_their_call(self):
        self.assertEqual(self.entries("c-stretch", 6, 7),
                         "[6] result · Bash: file a\n  file b\n"
                         "[7] error · Bash: Exit code 1\n  boom\n")

    def test_a_result_with_no_call_names_unknown_and_other_blocks_in_it_name_their_type(self):
        self.assertEqual(self.entries("c-stretch", 8, 8),
                         "[8] result · unknown: first\n  (image block)\n  last\n")

    def test_a_result_names_the_tool_of_a_call_before_from(self):
        self.assertEqual(self.entries("c-stretch", 20, 20), "[20] result · Read: late result\n")

    def test_assistant_text_thinking_calls_and_other_blocks(self):
        self.assertEqual(self.entries("c-stretch", 9, 9),
                         "[9] assistant: Let me look.\n"
                         "[9] thinking: hmm\n  maybe\n"
                         '[9] call · Read: {"file_path": "/a/ü.md", "limit": 5}\n'
                         "[9] (redacted_thinking block)\n"
                         "[9] call · unknown: null\n")
        self.assertEqual(self.entries("c-stretch", 1, 1), '[1] call · Bash: {"command": "ls -la"}\n')

    def test_another_block_in_a_user_message_names_its_type(self):
        self.assertEqual(self.entries("c-stretch", 10, 10), "[10] user: look at this\n[10] (image block)\n")

    def test_compactions_with_and_without_a_trigger(self):
        self.assertEqual(self.entries("c-stretch", 11, 13),
                         "[11] compacted (manual)\n[12] compacted (auto)\n[13] compacted\n")

    def test_records_with_no_conversation_print_nothing(self):
        self.assertEqual(self.stretch_text("c-stretch", 14, 19), "# c-stretch · lines 14-19 of 27\n\n")

    def test_lines_that_are_not_json_and_odd_records_are_skipped(self):
        self.assertEqual(self.entries("c-stretch", 21, 25), "[25] result · unknown: \n")
        self.session("c-broken", ["{broken", "[" * 100000, '"text"', "", {"type": 5, "message": []},
                                  {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": 3,
                                                                                 "input": {"a": [1]}}, "y"]}},
                                  {"type": "system", "subtype": "compact_boundary", "compactMetadata": {"trigger": 5}},
                                  '{"type": "user", "message": {"content": "bad \\ud83d end"}}',
                                  user("still read")])
        self.assertEqual(self.stretch_text("c-broken", 1, 9),
                         "# c-broken · lines 1-9 of 9\n\n"
                         '[6] call · unknown: {"a": [1]}\n'
                         "[7] compacted\n"
                         "[8] user: bad \ufffd end\n"
                         "[9] user: still read\n")

    def test_a_long_text_is_printed_whole(self):
        expected = "[26] user: long line 1\n" + "".join(f"  long line {n}\n" for n in range(2, 31)) + \
                   "  \n  " + "x" * 5000 + "\n  \n  the end\n"
        self.assertEqual(self.entries("c-stretch", 26, 26), expected)

    def test_nothing_comes_from_a_subagent_transcript(self):
        whole = self.stretch_text("c-stretch", 1, 99)
        self.assertTrue(whole.startswith("# c-stretch · lines 1-27 of 27\n\n"), whole[:100])
        self.assertNotIn("subagent", whole)

    def test_odd_lines_count_once_each_with_the_digests_numbers(self):
        folder = self.home / ".claude" / "projects" / "-work-app"
        records = [json.dumps(user("before\u2028after"), ensure_ascii=False).encode() + b"\n",
                   json.dumps(user("a crlf line")).encode() + b"\r\n",
                   b'{"type": "user", "message": {"content": "bad \xff byte"}}\n',
                   json.dumps(user("last")).encode() + b"\n"]
        (folder / "c-odd.jsonl").write_bytes(b"".join(records))
        self.assertEqual(self.stretch_text("c-odd", 1, 4),
                         "# c-odd · lines 1-4 of 4\n\n"
                         "[1] user: before\u2028after\n"
                         "[2] user: a crlf line\n"
                         "[3] user: bad \ufffd byte\n"
                         "[4] user: last\n")
        self.assertEqual(self.sections("c-odd")["User turns"],
                         ["- [1] before\u2028after", "- [2] a crlf line", "- [3] bad \ufffd byte", "- [4] last"])


class StretchJunieTest(StretchBase, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.junie("j-stretch", days_ago(1), transcript="\n".join(JUNIE_LINES) + "\n",
                   checkpoints=[checkpoint(50, [], "never read: a checkpoint prompt")],
                   subagents=["## User\n\nsub prompt\n\n## Task result\n\nsubagent result\n"])

    def test_each_line_is_printed_verbatim_and_an_empty_line_alone(self):
        self.assertEqual(self.stretch_text("j-stretch", 1, 6),
                         "# j-stretch · lines 1-6 of 65\n\n"
                         "[1] # Session transcript\n[2]\n[3] ## User\n[4]\n[5] Please plan the retro.\n"
                         "[6] Second line.\n")

    def test_lines_inside_three_and_four_backtick_fences_print_the_same_way(self):
        self.assertEqual(self.entries("j-stretch", 22, 34),
                         "[22] ```text\n[23] ## User\n[24] ### Read skill fake\n[25] ```\n[26]\n"
                         "[27] ### Edited src/a.py\n[28]\n[29] ````diff\n[30] ```\n[31] ## Error\n"
                         "[32] ### Failed to run fake\n[33] ```\n[34] ````\n")

    def test_to_past_the_last_line_stops_at_the_last_line(self):
        self.assertEqual(self.stretch_text("j-stretch", 64, 1000),
                         "# j-stretch · lines 64-65 of 65\n\n[64]\n[65] Final thought.\n")

    def test_from_past_the_last_line_is_an_error(self):
        result = self.stretch("j-stretch", 66, 70)
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (1, "", "retro_sessions: j-stretch has 65 lines\n"))

    def test_nothing_comes_from_a_subagent_transcript_or_a_checkpoint(self):
        whole = self.stretch_text("j-stretch", 1, 65)
        for left_out in ("sub prompt", "subagent result", "never read"):
            self.assertNotIn(left_out, whole)

    def test_odd_lines_count_once_each_with_the_digests_numbers(self):
        self.junie("j-odd", days_ago(1))
        (self.sessions / "j-odd" / "transcript.md").write_bytes(
            b"# Session transcript\r\nbefore\xe2\x80\xa8after\nbad \xff byte\n## User\r\n\r\ntyped\r\n")
        self.assertEqual(self.stretch_text("j-odd", 1, 6),
                         "# j-odd · lines 1-6 of 6\n\n"
                         "[1] # Session transcript\n[2] before\u2028after\n[3] bad \ufffd byte\n[4] ## User\n[5]\n"
                         "[6] typed\n")
        self.assertEqual(self.sections("j-odd")["User turns"], ["- [4] typed"])


def first_word(digest_entry):
    """The first word a digest entry took from its source line: the entry's text without its
    `[<n>]`, without a `Skill: `, `Read: `, `error · <tool>: `, or `denied · <tool>: ` lead and
    without a closing `…` cut mark; None when nothing is left."""
    entry = digest_entry.split("\n")[0].split("] ", 1)[-1]
    for lead in ("Skill: ", "Read: "):
        entry = entry.removeprefix(lead)
    if entry.startswith(("error · ", "denied · ")):
        entry = entry.split(": ", 1)[-1]
    words = entry.removesuffix("…").split()
    return words[0] if words else None


class StretchAgreementTest(StretchBase, unittest.TestCase):
    def digest_entries(self, session_id):
        """(turn index, entry) for every entry in the session's digest."""
        return [(int(entry[3:entry.index("]")]), entry) for section in self.sections(session_id).values()
                for entry in section if entry.startswith("- [")]

    def test_a_claude_code_digest_entrys_turn_index_prints_its_source_record(self):
        self.session("c-digest", CLAUDE_CODE_LINES)
        entries = self.digest_entries("c-digest")
        self.assertGreater(len(entries), 15)
        for number, entry in entries:
            with self.subTest(entry):
                printed = self.entries("c-digest", number, number)
                self.assertTrue(printed.startswith(f"[{number}] "), printed)
                self.assertTrue(all(line.startswith((f"[{number}] ", "  ")) for line in printed.splitlines()))
                word = first_word(entry)
                if word is not None:
                    self.assertIn(word, printed)

    def test_a_junie_digest_entrys_turn_index_prints_its_source_line(self):
        self.junie("j-digest", days_ago(1), transcript="\n".join(JUNIE_LINES) + "\n")
        entries = self.digest_entries("j-digest")
        self.assertGreater(len(entries), 8)
        for number, entry in entries:
            with self.subTest(entry):
                self.assertEqual(self.entries("j-digest", number, number), f"[{number}] {JUNIE_LINES[number - 1]}\n")


class JunieStaleTest(JunieBase, unittest.TestCase):
    change = StaleTest.change

    def stale(self):
        return {r[3]: r[5] for r in self.listed()}

    def test_a_session_before_the_skills_newest_commit_is_marked(self):
        short = self.change("skills/personal/demo-skill/NOTES.md", "demo-skill: tighten the notes", utc(3))
        self.junie("j-before", utc_ms(utc(5)), transcript=read_skill())
        self.junie("j-after", utc_ms(utc(1)), transcript=read_skill())
        self.session("c-before", [started(utc(4))])
        self.assertEqual(self.stale(), {"j-before": f"before {short}: demo-skill: tighten the notes", "j-after": "",
                                        "c-before": f"before {short}: demo-skill: tighten the notes"})

    def test_a_newer_commit_to_a_named_library_is_the_one_marked(self):
        self.change("skills/personal/demo-skill/NOTES.md", "skill change", utc(6))
        short = self.change("skills/shared/demo-lib/SKILL.md", "library change", utc(3))
        self.junie("j-before", utc_ms(utc(4)), transcript=read_skill())
        self.assertEqual(self.stale(), {"j-before": f"before {short}: library change"})

    def test_only_a_start_before_the_commits_second_is_marked(self):
        self.change("skills/personal/demo-skill/NOTES.md", "skill change", utc(3))
        commit_ms = utc_ms(utc(3))
        self.junie("j-same", commit_ms, transcript=read_skill())
        self.junie("j-later-in-the-second", commit_ms + 500, transcript=read_skill())
        self.junie("j-just-before", commit_ms - 1, transcript=read_skill())
        stale = self.stale()
        self.assertEqual((stale["j-same"], stale["j-later-in-the-second"]), ("", ""))
        self.assertTrue(stale["j-just-before"].startswith("before "), stale)

    def test_a_pipe_in_the_subject_is_escaped(self):
        short = self.change("skills/personal/demo-skill/NOTES.md", "a | b", utc(3))
        self.junie("j-pipe", utc_ms(utc(5)), transcript=read_skill())
        line = self.find().stdout.splitlines()[-1]
        self.assertTrue(line.endswith(f"| before {short}: a \\| b |"), line)

    def test_unreadable_history_shows_unknown_and_still_lists(self):
        outside = self.tmp / "no-git" / "firstmate"
        shutil.copytree(self.checkout, outside, ignore=shutil.ignore_patterns(".git"))
        self.junie("j-one", utc_ms(utc(5)), transcript=read_skill())
        result = run(outside / SCRIPT_REL, "find", "demo-skill", home=self.home)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual({r[3]: r[5] for r in table_rows(result.stdout)}, {"j-one": "unknown"})


if __name__ == "__main__":
    unittest.main()
