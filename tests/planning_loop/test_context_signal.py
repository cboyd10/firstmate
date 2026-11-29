"""Tests for the planning loop's context_signal hook script."""

import io
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from support import SKILLS, load_script

cs = load_script("shared/planning-loop/scripts/context_signal")
SCRIPT = SKILLS / "shared" / "planning-loop" / "scripts" / "context_signal"


def assistant(read, creation=0, inp=2, sidechain=False):
    return {"type": "assistant", "isSidechain": sidechain,
            "message": {"usage": {"input_tokens": inp, "cache_read_input_tokens": read,
                                  "cache_creation_input_tokens": creation, "output_tokens": 500}}}


class Transcript:
    def __init__(self, entries, raw_tail=""):
        self.dir = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.dir.name) / "t.jsonl"
        self.path.write_text("".join(json.dumps(e) + "\n" for e in entries) + raw_tail)

    def __enter__(self):
        return str(self.path)

    def __exit__(self, *exc):
        self.dir.cleanup()


class SignalTest(unittest.TestCase):
    def test_below_reset_point_prints_nothing(self):
        with Transcript([assistant(100_000)]) as path:
            self.assertEqual(cs.signal({"transcript_path": path}), "")

    def test_at_or_over_reset_point_states_the_size(self):
        with Transcript([assistant(140_000, creation=1_800)]) as path:
            self.assertEqual(cs.signal({"transcript_path": path}),
                             "Context ~142K (reset point 130K).")
        with Transcript([assistant(129_998)]) as path:
            self.assertEqual(cs.signal({"transcript_path": path}),
                             "Context ~130K (reset point 130K).")

    def test_uses_the_last_main_session_entry(self):
        entries = [assistant(150_000), {"type": "user", "message": {}},
                   assistant(20_000), assistant(200_000, sidechain=True)]
        with Transcript(entries) as path:
            self.assertEqual(cs.signal({"transcript_path": path}), "")

    def test_skips_a_truncated_last_line(self):
        with Transcript([assistant(150_000)], raw_tail='{"type": "assist') as path:
            self.assertEqual(cs.signal({"transcript_path": path}),
                             "Context ~150K (reset point 130K).")

    def test_finds_usage_before_the_tail_window(self):
        filler = [{"type": "user", "message": {"content": "x" * 1000}}] * 50
        with Transcript([assistant(160_000)] + filler) as path, \
                mock.patch.object(cs, "TAIL_BYTES", 4096):
            self.assertEqual(cs.signal({"transcript_path": path}),
                             "Context ~160K (reset point 130K).")

    def test_no_transcript_or_no_usage_prints_nothing(self):
        self.assertEqual(cs.signal({}), "")
        self.assertEqual(cs.signal({"transcript_path": "/nonexistent/t.jsonl"}), "")
        with Transcript([{"type": "user", "message": {}}]) as path:
            self.assertEqual(cs.signal({"transcript_path": path}), "")


class MainTest(unittest.TestCase):
    def run_script(self, stdin):
        return subprocess.run([sys.executable, str(SCRIPT)], input=stdin,
                              capture_output=True, text=True, timeout=10)

    def test_prints_the_line_and_exits_zero(self):
        with Transcript([assistant(150_000)]) as path:
            result = self.run_script(json.dumps({"transcript_path": path}))
        self.assertEqual((result.returncode, result.stdout),
                         (0, "Context ~150K (reset point 130K).\n"))

    def test_bad_input_never_blocks(self):
        result = self.run_script("not json")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))


if __name__ == "__main__":
    unittest.main()
