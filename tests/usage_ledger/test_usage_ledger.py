"""usage_ledger: the record format, its writers (status line, session hooks,
Air credit samples, migration), the status summary, and install/uninstall."""

import io
import json
import os
import pathlib
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stdout
from unittest import mock

import support

SCRIPTS = support.SKILLS / "shared" / "usage-ledger" / "scripts"
lib = support.load_script("shared/usage-ledger/scripts/ledger.py")
cli = support.load_script("shared/usage-ledger/scripts/usage_ledger")

STATUS = {
    "session_id": "s1",
    "transcript_path": "/p/s1.jsonl",
    "model": {"id": "claude-opus-5-5", "display_name": "Opus 5.5"},
    "rate_limits": {
        "five_hour": {"used_percentage": 12, "resets_at": 1797372600},
        "seven_day": {"used_percentage": 30, "resets_at": 1797800000},
    },
}
AIR = {
    "email": "someone@example.com", "license_name": "Example Inc",
    "used_dollars": "55.44", "max_dollars": "100.00",
    "tariff_quota": {"current": "55.44", "maximum": "100.00", "available": "44.56"},
    "top_up_quota": {"current": "1.00", "maximum": "10.00", "available": "9.00"},
    "refill_last": 1796083200000, "refill_next": 1798761599999,
}


class LedgerCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        patcher = mock.patch.dict(os.environ, {"FIRSTMATE_HOME": str(self.root / "fm")})
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in ("CLAUDE_AIR_CREDITS",):
            os.environ.pop(name, None)
        self.ledger = self.root / "fm" / "usage" / "ledger.jsonl"

    def records(self):
        if not self.ledger.exists():
            return []
        return [json.loads(line) for line in self.ledger.read_text().splitlines()]

    def fake_air(self, payload=AIR, code=0):
        """An `air` on PATH that prints payload for `air limit --json`."""
        bindir = self.root / "bin"
        bindir.mkdir(exist_ok=True)
        air = bindir / "air"
        air.write_text("#!/bin/sh\n[ \"$1 $2\" = \"limit --json\" ] || exit 9\n"
                       f"cat <<'EOF'\n{json.dumps(payload)}\nEOF\nexit {code}\n")
        air.chmod(air.stat().st_mode | stat.S_IEXEC)
        return {"PATH": f"{bindir}:{os.environ['PATH']}"}

    def no_air(self):
        """A PATH with python3 and nothing else."""
        bindir = self.root / "noair"
        bindir.mkdir(exist_ok=True)
        (bindir / "python3").symlink_to(sys.executable)
        return {"PATH": str(bindir)}


class RecordTest(LedgerCase):
    def test_ledger_lives_under_firstmate_home(self):
        self.assertEqual(lib.ledger_path(), self.ledger)

    def test_limit_record_from_status_line_input(self):
        rec = lib.limit_record(STATUS, now="2026-12-15T22:00:00Z")
        self.assertEqual(rec, {
            "v": 1, "ts": "2026-12-15T22:00:00Z", "kind": "claude-limit", "source": "statusline",
            "session_id": "s1", "five_pct": 12, "five_reset": 1797372600,
            "week_pct": 30, "week_reset": 1797800000,
        })

    def test_no_limit_record_without_five_hour_reading(self):
        self.assertIsNone(lib.limit_record({"session_id": "s1"}))
        self.assertIsNone(lib.limit_record({"rate_limits": {"five_hour": {}}}))

    def test_air_record_keeps_numbers_only(self):
        rec = lib.air_record(AIR, now="2026-12-15T22:00:00Z", source="hook")
        self.assertEqual(rec, {
            "v": 1, "ts": "2026-12-15T22:00:00Z", "kind": "air-limit", "source": "hook",
            "used": 56.44, "maximum": 110.0, "remaining": 53.56,
            "period_start": 1796083200, "period_end": 1798761599,
        })
        self.assertNotIn("example", json.dumps(rec))

    def test_billing_follows_the_air_marker(self):
        self.assertEqual(lib.billing({}), "claude")
        self.assertEqual(lib.billing({"CLAUDE_AIR_CREDITS": "1"}), "air")
        self.assertEqual(lib.billing({"CLAUDE_AIR_CREDITS": ""}), "claude")

    def test_session_record_from_hook_input(self):
        hook = {"hook_event_name": "SessionStart", "session_id": "s1",
                "transcript_path": "/p/s1.jsonl", "source": "resume"}
        rec = lib.session_record(hook, {"CLAUDE_AIR_CREDITS": "1"}, now="2026-12-15T22:00:00Z")
        self.assertEqual(rec, {
            "v": 1, "ts": "2026-12-15T22:00:00Z", "kind": "session", "source": "hook",
            "event": "start", "reason": "resume", "session_id": "s1",
            "transcript_path": "/p/s1.jsonl", "billing": "air",
        })
        end = lib.session_record({"hook_event_name": "SessionEnd", "session_id": "s1", "reason": "exit"}, {})
        self.assertEqual((end["event"], end["reason"], end["billing"]), ("end", "exit", "claude"))

    def test_read_sorts_by_time_and_skips_bad_lines(self):
        self.ledger.parent.mkdir(parents=True)
        self.ledger.write_text(
            '{"v":1,"ts":"2026-12-15T22:00:00Z","kind":"claude-limit","five_pct":2}\n'
            "not json\n"
            '{"v":1,"ts":"2026-12-15T21:00:00Z","kind":"claude-limit","five_pct":1}\n'
            '{"v":1,"kind":"claude-limit"}\n')
        self.assertEqual([r["five_pct"] for r in lib.read()], [1, 2])


class BillingSpanTest(unittest.TestCase):
    def test_billing_at_follows_the_latest_start(self):
        recs = [
            {"ts": "2026-12-15T10:00:00Z", "kind": "session", "event": "start", "session_id": "a", "billing": "claude"},
            {"ts": "2026-12-15T12:00:00Z", "kind": "session", "event": "start", "session_id": "a", "billing": "air"},
            {"ts": "2026-12-15T12:30:00Z", "kind": "session", "event": "end", "session_id": "a", "billing": "air"},
        ]
        spans = lib.billing_spans(recs)
        at = lambda t: lib.billing_at(spans, "a", lib.parse_ts(t))
        self.assertEqual(at("2026-12-15T09:59:00Z"), "claude")  # before the first start: its billing
        self.assertEqual(at("2026-12-15T11:00:00Z"), "claude")
        self.assertEqual(at("2026-12-15T13:00:00Z"), "air")
        self.assertEqual(lib.billing_at(spans, "unknown", lib.parse_ts("2026-12-15T13:00:00Z")), "claude")


class StatusTest(LedgerCase):
    def test_status_reports_latest_readings(self):
        lib.append(lib.limit_record(STATUS, now="2026-12-15T21:00:00Z"))
        later = json.loads(json.dumps(STATUS))
        later["rate_limits"]["five_hour"]["used_percentage"] = 20
        lib.append(lib.limit_record(later, now="2026-12-15T22:00:00Z"))
        lib.append(lib.air_record(AIR, now="2026-12-15T21:30:00Z", source="air"))
        got = lib.status(lib.read(), now=lib.parse_ts("2026-12-15T22:10:00Z"))
        self.assertEqual(got["claude"]["five_pct"], 20)
        self.assertEqual(got["claude"]["week_reset"], 1797800000)
        self.assertEqual(got["claude"]["age_seconds"], 600)
        self.assertEqual(got["air"]["remaining"], 53.56)
        self.assertEqual(got["air"]["age_seconds"], 2400)

    def test_status_with_empty_ledger(self):
        self.assertEqual(lib.status([]), {"claude": None, "air": None})


class StatuslineCommandTest(LedgerCase):
    def run_cli(self, argv, stdin, env=None):
        out = io.StringIO()
        with mock.patch.dict(os.environ, env or {}), mock.patch("sys.stdin", io.StringIO(stdin)), \
                redirect_stdout(out):
            code = cli.main(argv)
        return code, out.getvalue()

    def test_records_and_prints_a_default_line(self):
        code, out = self.run_cli(["statusline"], json.dumps(STATUS))
        self.assertEqual(code, 0)
        self.assertIn("Opus 5.5", out)
        self.assertIn("12%", out)
        self.assertEqual([r["kind"] for r in self.records()], ["claude-limit"])

    def test_passes_the_same_input_to_the_wrapped_command(self):
        result = subprocess.run(
            [str(SCRIPTS / "usage_ledger"), "statusline", "--", "sh", "-c", "echo wrapped; cat"],
            input=json.dumps(STATUS), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith("wrapped\n"))
        self.assertEqual(json.loads(result.stdout.split("\n", 1)[1]), STATUS)
        self.assertEqual(len(self.records()), 1)

    def test_air_session_writes_no_limit_reading(self):
        code, out = self.run_cli(["statusline"], json.dumps(STATUS), {"CLAUDE_AIR_CREDITS": "1"})
        self.assertEqual(code, 0)
        self.assertEqual(self.records(), [])

    def test_bad_input_still_prints_a_line(self):
        code, out = self.run_cli(["statusline"], "not json")
        self.assertEqual(code, 0)
        self.assertTrue(out.strip())
        self.assertEqual(self.records(), [])


class HookCommandTest(LedgerCase):
    def run_hook(self, payload, env):
        return subprocess.run([str(SCRIPTS / "usage_ledger"), "hook", "--wait"],
                              input=json.dumps(payload), capture_output=True, text=True,
                              env={**os.environ, **env})

    def test_claude_session_writes_a_session_record_only(self):
        env = self.fake_air()
        result = self.run_hook({"hook_event_name": "SessionStart", "session_id": "s1",
                                "transcript_path": "/p/s1.jsonl", "source": "startup"}, env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([(r["kind"], r["billing"]) for r in self.records()], [("session", "claude")])

    def test_air_session_also_samples_credits(self):
        env = {**self.fake_air(), "CLAUDE_AIR_CREDITS": "1"}
        result = self.run_hook({"hook_event_name": "SessionEnd", "session_id": "s1", "reason": "exit"}, env)
        self.assertEqual(result.returncode, 0, result.stderr)
        kinds = sorted(r["kind"] for r in self.records())
        self.assertEqual(kinds, ["air-limit", "session"])

    def test_hook_never_fails(self):
        result = self.run_hook({"hook_event_name": "SessionStart", "session_id": "s1"},
                               {**self.no_air(), "CLAUDE_AIR_CREDITS": "1"})
        self.assertEqual(result.returncode, 0)
        bad = subprocess.run([str(SCRIPTS / "usage_ledger"), "hook"], input="garbage",
                             capture_output=True, text=True)
        self.assertEqual(bad.returncode, 0)


class AirCommandTest(LedgerCase):
    def test_air_samples_credits(self):
        env = self.fake_air()
        result = subprocess.run([str(SCRIPTS / "usage_ledger"), "air"], capture_output=True, text=True,
                                env={**os.environ, **env})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.records()[0]["remaining"], 53.56)
        self.assertEqual(self.records()[0]["source"], "air")

    def test_air_unavailable_exits_1(self):
        result = subprocess.run([str(SCRIPTS / "usage_ledger"), "air"], capture_output=True, text=True,
                                env={**os.environ, **self.no_air()})
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.records(), [])


class MigrateTest(LedgerCase):
    OLD = [
        {"ts": "2026-12-01T10:00:00Z", "session_id": "a", "transcript_path": "/p/a.jsonl",
         "model": "claude-opus-5-5", "five_pct": 3, "five_reset": 1796000000, "week_pct": 10},
        {"ts": "2026-12-01T10:05:00Z", "session_id": "a", "five_pct": None, "five_reset": 1},
    ]

    def write_old(self):
        old = self.root / "usage-log.jsonl"
        old.write_text("".join(json.dumps(r) + "\n" for r in self.OLD) + "junk\n")
        return old

    def test_migrate_converts_old_lines(self):
        old = self.write_old()
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(cli.main(["migrate", str(old)]), 0)
        recs = self.records()
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0], {
            "v": 1, "ts": "2026-12-01T10:00:00Z", "kind": "claude-limit", "source": "migrate",
            "session_id": "a", "five_pct": 3, "five_reset": 1796000000, "week_pct": 10,
        })
        self.assertIn("1 ", out.getvalue())

    def test_migrate_twice_is_refused(self):
        old = self.write_old()
        with redirect_stdout(io.StringIO()):
            cli.main(["migrate", str(old)])
        err = io.StringIO()
        with mock.patch("sys.stderr", err):
            self.assertEqual(cli.main(["migrate", str(old)]), 2)
        self.assertEqual(len(self.records()), 1)


class InstallTest(LedgerCase):
    CMD = "/x/usage_ledger"

    def test_install_wraps_status_line_and_adds_hooks(self):
        settings = {"statusLine": {"type": "command", "command": "bash ~/s.sh"},
                    "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "beep"}]}]}}
        new = cli.install_settings(settings, self.CMD, statusline=True)
        self.assertEqual(new["statusLine"]["command"], "/x/usage_ledger statusline -- bash ~/s.sh")
        self.assertEqual(new["hooks"]["Stop"], settings["hooks"]["Stop"])
        for event in ("SessionStart", "SessionEnd"):
            cmds = [h["command"] for g in new["hooks"][event] for h in g["hooks"]]
            self.assertEqual(cmds, ["/x/usage_ledger hook"])
        self.assertEqual(cli.install_settings(new, self.CMD, statusline=True), new)  # idempotent

    def test_install_without_status_line_or_with_none(self):
        new = cli.install_settings({}, self.CMD, statusline=True)
        self.assertEqual(new["statusLine"], {"type": "command", "command": "/x/usage_ledger statusline"})
        bare = cli.install_settings({}, self.CMD, statusline=False)
        self.assertNotIn("statusLine", bare)

    def test_uninstall_restores(self):
        settings = {"statusLine": {"type": "command", "command": "bash ~/s.sh", "padding": 0},
                    "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "beep"}]}]}}
        new = cli.install_settings(json.loads(json.dumps(settings)), self.CMD, statusline=True)
        self.assertEqual(cli.uninstall_settings(new), settings)
        alone = cli.uninstall_settings(cli.install_settings({}, self.CMD, statusline=True))
        self.assertEqual(alone, {})

    def test_install_writes_through_a_symlink(self):
        real = self.root / "dotfiles-settings.json"
        real.write_text(json.dumps({"model": "opus"}))
        link = self.root / "settings.json"
        link.symlink_to(real)
        bindir = self.root / "bin"
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["install", "--settings", str(link), "--bin", str(bindir)])
        self.assertEqual(code, 0)
        self.assertTrue(link.is_symlink())
        data = json.loads(real.read_text())
        self.assertEqual(data["model"], "opus")
        self.assertIn("SessionStart", data["hooks"])
        self.assertTrue((bindir / "usage_share").exists())
        self.assertTrue((bindir / "usage_ledger").exists())
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["uninstall", "--settings", str(link), "--bin", str(bindir)]), 0)
        self.assertEqual(json.loads(real.read_text()), {"model": "opus"})
        self.assertFalse((bindir / "usage_share").exists())

    def test_install_dry_run_changes_nothing(self):
        path = self.root / "settings.json"
        path.write_text("{}")
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.main(["install", "--settings", str(path), "--bin",
                                       str(self.root / "bin"), "--dry-run"]), 0)
        self.assertEqual(path.read_text(), "{}")
        self.assertFalse((self.root / "bin").exists())


if __name__ == "__main__":
    unittest.main()
