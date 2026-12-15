"""usage_share: the ledger's reader. Claude-plan sessions share the 5-hour
limit's rises; Air sessions share the Air credit balance's rises; neither is
charged for the other's spend."""

import io
import json
import os
import pathlib
import tempfile
import unittest
from contextlib import redirect_stdout

import support

share = support.load_script("shared/usage-ledger/scripts/usage_share")

A, B, C = "aaaaaaaa-1111", "bbbbbbbb-2222", "cccccccc-3333"


def ts(minute):
    return f"2026-12-15T10:{minute:02d}:00Z"


class ShareCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        self.projects = self.root / "projects"
        (self.projects / "proj").mkdir(parents=True)
        self.ledger = self.root / "ledger.jsonl"
        self.lines = []
        # $1 per million input tokens, from one cost-state record.
        (self.projects / "proj" / "pricing.jsonl").write_text(json.dumps({
            "type": "cost-state", "modelUsage": {"m": {"inputTokens": 1_000_000, "costUSD": 1.0}}}) + "\n")

    def session(self, sid, calls, billing=None, start_minute=0):
        """calls: [(minute, dollars)]."""
        rows = []
        for i, (minute, dollars) in enumerate(calls):
            rows.append({"timestamp": ts(minute), "message": {
                "id": f"{sid}-{i}", "model": "m", "usage": {"input_tokens": int(dollars * 1_000_000)}}})
        (self.projects / "proj" / f"{sid}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        if billing:
            self.lines.append({"v": 1, "ts": ts(start_minute), "kind": "session", "source": "hook",
                               "event": "start", "session_id": sid, "billing": billing})

    def claude(self, minute, pct, reset=1797372600):
        self.lines.append({"v": 1, "ts": ts(minute), "kind": "claude-limit", "source": "statusline",
                           "five_pct": pct, "five_reset": reset, "week_pct": 1, "week_reset": 1797800000})

    def air(self, minute, used, start=1796083200):
        self.lines.append({"v": 1, "ts": ts(minute), "kind": "air-limit", "source": "hook",
                           "used": used, "maximum": 100.0, "remaining": 100.0 - used,
                           "period_start": start, "period_end": 1798761599})

    def run_share(self, *args):
        self.ledger.write_text("".join(json.dumps(r) + "\n" for r in self.lines))
        out = io.StringIO()
        with redirect_stdout(out):
            share.main(["--ledger", str(self.ledger), "--projects", str(self.projects), "--markdown", *args])
        text = out.getvalue()
        table = [line for line in text.splitlines() if line.startswith("| ")]
        headers = [c.strip() for c in table[0].strip("|").split("|")]
        rows = {}
        for line in table[1:]:
            cells = [c.strip() for c in line.strip("|").split("|")]
            rows[cells[0]] = dict(zip(headers, cells))
        return headers, rows, text


class ClaudeSplitTest(ShareCase):
    def test_air_spend_is_not_charged_a_claude_rise(self):
        self.claude(0, 5)
        self.claude(10, 6)           # first rise: baseline only
        self.session(A, [(15, 1.0)])
        self.session(B, [(15, 1.0)], billing="air")
        self.claude(20, 10)          # 4% rise: all of it A's
        headers, rows, _ = self.run_share()
        self.assertEqual(rows["aaaaaaaa"]["Logged %"], "4.0%")
        self.assertEqual(rows["bbbbbbbb"]["Logged %"], "-")
        self.assertEqual(rows["bbbbbbbb"]["Est. %"], "-")
        self.assertEqual(rows["aaaaaaaa"]["Billing"], "Claude")
        self.assertEqual(rows["bbbbbbbb"]["Billing"], "Air")

    def test_claude_only_table_keeps_its_columns(self):
        self.claude(0, 5)
        self.claude(10, 6)
        self.session(A, [(15, 1.0)])
        self.claude(20, 10)
        headers, rows, text = self.run_share()
        self.assertEqual(headers, ["Session", "Started", "Context", "Peak", "Tokens", "Cost",
                                   "Logged %", "Coverage", "Est. %"])
        self.assertNotIn("Air", text)


class AirSplitTest(ShareCase):
    def test_credit_rise_split_across_air_sessions_only(self):
        self.air(0, 10.0)
        self.air(10, 10.5)           # first rise: baseline only
        self.session(A, [(15, 5.0)])
        self.session(B, [(15, 1.0)], billing="air")
        self.session(C, [(15, 3.0)], billing="air")
        self.air(20, 12.5)           # 2 credits: B 0.5, C 1.5
        headers, rows, text = self.run_share()
        self.assertEqual(rows["bbbbbbbb"]["Air credits"], "0.50")
        self.assertEqual(rows["cccccccc"]["Air credits"], "1.50")
        self.assertEqual(rows["aaaaaaaa"]["Air credits"], "-")
        self.assertEqual(rows["cccccccc"]["Est. credits"], "1.50")
        self.assertIn("Air credits:", text)

    def test_new_period_starts_from_zero(self):
        self.air(0, 90.0)
        self.air(5, 91.0)            # baseline
        self.session(B, [(12, 1.0)], billing="air")
        start = int(share.parse_ts(ts(10)).timestamp())
        self.air(20, 2.0, start=start)   # new period at minute 10: 2 credits since then
        _, rows, _ = self.run_share()
        self.assertEqual(rows["bbbbbbbb"]["Air credits"], "2.00")

    def test_resumed_under_air_splits_by_time(self):
        self.claude(0, 5)
        self.claude(5, 6)
        self.air(0, 10.0)
        self.air(5, 10.5)
        self.session(A, [(10, 1.0), (30, 2.0)], billing="claude", start_minute=8)
        self.lines.append({"v": 1, "ts": ts(25), "kind": "session", "source": "hook",
                           "event": "start", "session_id": A, "billing": "air"})
        self.claude(20, 9)
        self.air(40, 12.5)
        _, rows, _ = self.run_share()
        self.assertEqual(rows["aaaaaaaa"]["Logged %"], "3.0%")
        self.assertEqual(rows["aaaaaaaa"]["Air credits"], "2.00")
        self.assertEqual(rows["aaaaaaaa"]["Billing"], "Both")


if __name__ == "__main__":
    unittest.main()
