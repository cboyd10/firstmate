"""review_dismiss on the sample PR: dismiss and undo, how PR is resolved
(ID, folder name, path; ambiguous IDs stop), the refusals, and that the
guide re-renders."""

import contextlib
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

import support

dismiss = support.load_script("shared/review-loop/scripts/review_dismiss")


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name) / "pr-reviews"
        self.folder = support.copy_pr_fixture(self.root)
        env = mock.patch.dict(os.environ, {"FIRSTMATE_HOME": tmp.name, "FIRSTMATE_JIRA_BASE_URL": "https://jira.example.edu"})
        env.start()
        self.addCleanup(env.stop)

    def data(self, name):
        return json.loads((self.folder / name).read_text())

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "argv", ["review_dismiss", "--connector", "review-bitbucket-pr", *args]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                dismiss.main()
                code = 0
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue()


class DismissTest(Base):
    def test_dismiss_records_reason_notes_history_and_rerenders(self):
        code, out = self.run_main("412", "f5", "covered", "by", "the", "IT suite")
        self.assertEqual(code, 0)
        entry = self.data("dismissed.json")["F5"]
        review = self.data("review.json")
        f5 = next(f for f in review["findings"] if f["id"] == "F5")
        self.assertEqual((entry["reason"], entry["commit"], entry["locations"]),
                         ("covered by the IT suite", review["commit"], f5["locations"]))
        self.assertEqual(self.data("history.json")[-1]["later"][-1]["text"], "You dismissed {F5}: covered by the IT suite")
        self.assertIn("F3", self.data("dismissed.json"))
        self.assertTrue((self.folder / "guide.html").exists())
        self.assertRegex(out, r"^Dismissed F5 on FAC-roombook-412\. Now: .+\. .+guide\.html\n$")

    def test_undo_brings_it_back(self):
        code, out = self.run_main("--undo", "FAC-roombook-412", "F3")
        self.assertEqual(code, 0)
        self.assertEqual(self.data("dismissed.json"), {})
        self.assertEqual(self.data("history.json")[-1]["later"][-1]["text"], "You brought back {F3}.")
        self.assertTrue(out.startswith("Brought back F3 on FAC-roombook-412."))

    def test_pr_by_path(self):
        self.assertEqual(self.run_main(str(self.folder), "F5", "x")[0], 0)


class RefusalTest(Base):
    def assertRefused(self, args, message):
        before = {p.name: p.read_text() for p in self.folder.iterdir()}
        code, _ = self.run_main(*args)
        self.assertIn(message, str(code))
        self.assertEqual({p.name: p.read_text() for p in self.folder.iterdir()}, before)

    def test_refusals_change_nothing(self):
        for args, message in [
                (["412", "F9", "x"], "F9 is not a finding on FAC-roombook-412."),
                (["412", "F1", "x"], "F1 on FAC-roombook-412 is already fixed."),
                (["412", "F5"], "Give a reason: review_dismiss --connector NAME PR F-ID REASON"),
                (["--undo", "412", "F5"], "F5 on FAC-roombook-412 isn't dismissed."),
                (["999", "F5", "x"], "No reviewed PR matches '999'")]:
            with self.subTest(args=args):
                self.assertRefused(args, message)

    def test_ambiguous_id_lists_the_folders(self):
        support.copy_pr_fixture(self.root, as_name="PROJ-other-412")
        self.assertRefused(["412", "F5", "x"], "'412' matches more than one PR: FAC-roombook-412, PROJ-other-412. Rerun with the folder name.")
        self.assertEqual(self.run_main("FAC-roombook-412", "F5", "x")[0], 0)

    def test_no_review_or_no_finished_run(self):
        (self.folder / "history.json").write_text("[]")
        self.assertRefused(["412", "F5", "x"], "FAC-roombook-412 has no finished review yet; run review_finish first.")
        (self.folder / "review.json").unlink()
        self.assertRefused(["412", "F5", "x"], "FAC-roombook-412 has no review yet, so there is nothing to dismiss.")


if __name__ == "__main__":
    unittest.main()
