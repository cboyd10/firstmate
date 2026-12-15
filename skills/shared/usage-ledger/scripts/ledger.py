"""
ledger: the usage ledger's record format, writer, and reader.

The ledger is one JSON Lines file, ~/firstmate/usage/ledger.jsonl
($FIRSTMATE_HOME moves it). Every line is one record with these fields:

  v       format version (1)
  ts      when it was written, UTC, ISO 8601 with Z
  kind    claude-limit | air-limit | session
  source  the writer: statusline | hook | air | migrate

claude-limit  the Claude plan's account-wide limits, as Claude Code hands them
              to the status line: five_pct, five_reset, week_pct, week_reset
              (resets in epoch seconds), and the session_id that saw them.
air-limit     the JetBrains Air credit balance from `air limit --json`:
              used, maximum, remaining (credits, plan quota plus top-up),
              period_start, period_end (epoch seconds). Never the account's
              email or organization.
session       a Claude Code session starting or ending: event (start | end),
              reason (the hook's source or reason), session_id,
              transcript_path, billing (claude | air).

A session bills Air credits when CLAUDE_AIR_CREDITS is set in its
environment (the shell wrapper that runs `air agents run claude` sets it);
otherwise it bills the Claude plan. Standard library only.
"""

import bisect
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys

VERSION = 1
SKILLS_ROOT = pathlib.Path(__file__).resolve().parents[3]
_core = sorted(SKILLS_ROOT.glob("*/firstmate-core/scripts"))
if _core:
    sys.path.insert(0, str(_core[0]))
import firstmate_core  # noqa: E402

AIR_MARKERS = ("CLAUDE_AIR_CREDITS",)
AIR_TIMEOUT = 20


def ledger_path():
    return firstmate_core.output_dir("usage") / "ledger.jsonl"


def stamp(when=None):
    when = when or dt.datetime.now(dt.timezone.utc)
    return when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_ts(text):
    if not isinstance(text, str) or not text:
        return None
    try:
        when = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=dt.timezone.utc)


def _base(kind, source, now):
    return {"v": VERSION, "ts": now or stamp(), "kind": kind, "source": source}


def billing(env=None):
    env = os.environ if env is None else env
    return "air" if any(env.get(name) for name in AIR_MARKERS) else "claude"


def _num(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def limit_record(status, now=None, source="statusline"):
    """A claude-limit record from the status line's JSON input; None without a 5-hour reading."""
    limits = status.get("rate_limits") if isinstance(status, dict) else None
    if not isinstance(limits, dict):
        return None
    five = limits.get("five_hour") or {}
    week = limits.get("seven_day") or {}
    if _num(five.get("used_percentage")) is None or _num(five.get("resets_at")) is None:
        return None
    rec = _base("claude-limit", source, now)
    rec.update({
        "session_id": status.get("session_id"),
        "five_pct": five["used_percentage"], "five_reset": int(five["resets_at"]),
        "week_pct": _num(week.get("used_percentage")),
        "week_reset": int(week["resets_at"]) if _num(week.get("resets_at")) is not None else None,
    })
    return rec


def air_record(data, now=None, source="air"):
    """An air-limit record from `air limit --json` output: numbers only."""
    def quota(name, field):
        try:
            return float((data.get(name) or {}).get(field) or 0)
        except (TypeError, ValueError):
            return 0.0
    if not isinstance(data, dict) or not isinstance(data.get("tariff_quota"), dict):
        return None
    rec = _base("air-limit", source, now)
    rec.update({
        "used": round(quota("tariff_quota", "current") + quota("top_up_quota", "current"), 2),
        "maximum": round(quota("tariff_quota", "maximum") + quota("top_up_quota", "maximum"), 2),
        "remaining": round(quota("tariff_quota", "available") + quota("top_up_quota", "available"), 2),
        "period_start": int(data["refill_last"]) // 1000 if _num(data.get("refill_last")) else None,
        "period_end": int(data["refill_next"]) // 1000 if _num(data.get("refill_next")) else None,
    })
    return rec


def session_record(hook, env=None, now=None):
    """A session record from a SessionStart or SessionEnd hook's JSON input."""
    event = {"SessionStart": "start", "SessionEnd": "end"}.get(hook.get("hook_event_name"))
    if not event or not hook.get("session_id"):
        return None
    rec = _base("session", "hook", now)
    rec.update({
        "event": event, "reason": hook.get("source") or hook.get("reason"),
        "session_id": hook["session_id"], "transcript_path": hook.get("transcript_path"),
        "billing": billing(env),
    })
    return rec


def append(record, path=None):
    """Append one record. One short write in append mode, so concurrent
    sessions never interleave lines."""
    if not record:
        return
    path = pathlib.Path(path or ledger_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, separators=(",", ":")) + "\n")


def read(path=None, kinds=None):
    """Every well-formed record, oldest first; bad lines are skipped."""
    path = pathlib.Path(path or ledger_path())
    found = []
    try:
        handle = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return found
    with handle:
        for line in handle:
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if not isinstance(rec, dict) or parse_ts(rec.get("ts")) is None or not rec.get("kind"):
                continue
            if kinds and rec["kind"] not in kinds:
                continue
            found.append(rec)
    found.sort(key=lambda r: parse_ts(r["ts"]))
    return found


def fetch_air(runner=subprocess.run):
    """`air limit --json` parsed, or None when air is missing or fails."""
    try:
        result = runner(["air", "limit", "--json"], capture_output=True, text=True,
                        timeout=AIR_TIMEOUT, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    try:
        return json.loads(result.stdout)
    except ValueError:
        return None


def sample_air(source="air", path=None):
    data = fetch_air()
    rec = air_record(data, source=source) if data is not None else None
    append(rec, path)
    return rec


# ── Reading back ────────────────────────────────────────────────────────────


def billing_spans(records):
    """{session_id: ([start times], [billing])}: each start (or resume) sets
    the session's billing from then on."""
    spans = {}
    for rec in records:
        if rec.get("kind") != "session" or rec.get("event") != "start" or not rec.get("session_id"):
            continue
        times, bills = spans.setdefault(rec["session_id"], ([], []))
        times.append(parse_ts(rec["ts"]))
        bills.append(rec.get("billing") or "claude")
    return spans


def billing_at(spans, session_id, when):
    """The billing of session_id at time when: the latest start at or before
    it, the first start's when it comes earlier, claude for an unknown session."""
    if session_id not in spans:
        return "claude"
    times, bills = spans[session_id]
    i = bisect.bisect_right(times, when) - 1
    return bills[max(i, 0)]


def status(records, now=None):
    """The latest Claude limit and Air credit readings, with their age."""
    now = now or dt.datetime.now(dt.timezone.utc)
    out = {"claude": None, "air": None}
    for rec in records:
        key = {"claude-limit": "claude", "air-limit": "air"}.get(rec.get("kind"))
        if key:
            out[key] = rec
    for key, rec in out.items():
        if rec:
            fields = (["five_pct", "five_reset", "week_pct", "week_reset"] if key == "claude"
                      else ["used", "maximum", "remaining", "period_start", "period_end"])
            age = int((now - parse_ts(rec["ts"])).total_seconds())
            out[key] = {"ts": rec["ts"], **{f: rec.get(f) for f in fields}, "age_seconds": age}
    return out
