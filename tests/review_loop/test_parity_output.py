"""Bitbucket output unchanged (D7): the sample PR and a reviews folder that
fills every index section, read as archives written before review-loop
(old bundle shape, no connector named, a folder under pr-reviews/), render
byte-identical guide.html and index.html through review-loop and
review-bitbucket-pr. The expected pages in parity/ were rendered by
review-pr's scripts at commit 3205e14 (spec R18) from parity_build's inputs;
a change to them needs a decision (D8.1)."""

import contextlib
import io
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

import support
from review_loop import parity_build as pb

rg = support.load_script("shared/review-loop/scripts/render_guide")
ri = support.load_script("shared/review-loop/scripts/render_index")
EXPECTED = pathlib.Path(__file__).with_name("parity")


class ParityOutput(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name) / "pr-reviews"
        self.root.mkdir()
        env = mock.patch.dict(os.environ, {"FIRSTMATE_JIRA_BASE_URL": pb.JIRA_BASE_URL})
        env.start()
        self.addCleanup(env.stop)

    def guide(self, comments_only):
        page, errs, _ = rg.build(pb.guide_folder(self.root, comments_only))
        self.assertEqual(list(errs), [])
        return pb.stamp(page)

    def assertSamePage(self, got, name):
        expected = (EXPECTED / name).read_text()
        if got != expected:
            at = next(i for i, (a, b) in enumerate(zip(got, expected)) if a != b) if len(got) == len(expected) or \
                any(a != b for a, b in zip(got, expected)) else min(len(got), len(expected))
            self.fail(f"{name} differs at character {at}:\n got: {got[max(0, at - 80):at + 80]!r}\n"
                      f"want: {expected[max(0, at - 80):at + 80]!r}")

    def test_full_guide(self):
        self.assertSamePage(self.guide(False), "guide-full.html")

    def test_comments_only_guide(self):
        self.assertSamePage(self.guide(True), "guide-comments.html")

    def test_index(self):
        pb.index_root(self.root)
        with mock.patch.object(sys, "argv", ["render_index", "--connector", "review-bitbucket-pr", str(self.root)]), \
                contextlib.redirect_stdout(io.StringIO()):
            ri.main()
        self.assertSamePage((self.root / "index.html").read_text(), "index.html")


if __name__ == "__main__":
    unittest.main()
