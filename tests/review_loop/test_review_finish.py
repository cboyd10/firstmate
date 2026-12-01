"""review_finish on the sample PR (run 2 of a re-review): --check changes
nothing, a finish records history, dismissed, state, and candidates and
renders the guide, and a second finish replaces its own run."""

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

finish = support.load_script("shared/review-loop/scripts/review_finish")
HEAD = "9f8e7d6c0b1a2938475665aa01bc23de45f67890"


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name) / "pr-reviews"
        self.folder = support.copy_pr_fixture(self.root)
        env = mock.patch.dict(os.environ, {"FIRSTMATE_HOME": tmp.name, "FIRSTMATE_JIRA_BASE_URL": "https://jira.example.edu"})
        env.start()
        self.addCleanup(env.stop)

    def data(self, name, folder=None):
        return json.loads(((folder or self.folder) / name).read_text())

    def write(self, name, data, folder=None):
        ((folder or self.folder) / name).write_text(json.dumps(data))

    def snapshot(self, folder=None):
        folder = folder or self.folder
        return {p.name: p.read_text() for p in sorted(folder.parent.rglob("*")) if p.is_file()}

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "argv", ["review_finish", *args]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                finish.main()
                code = 0
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue(), err.getvalue()


class CheckTest(Base):
    def test_check_passes_and_changes_nothing(self):
        before = self.snapshot()
        code, _, err = self.run_main("--check", str(self.folder))
        self.assertEqual((code, self.snapshot()), (0, before))
        self.assertIn("OK: FAC-roombook-412 passes", err)

    def test_a_failed_check_or_finish_changes_nothing(self):
        review = self.data("review.json")
        del review["commit"]
        self.write("review.json", review)
        before = self.snapshot()
        for args in (["--check", str(self.folder)], [str(self.folder)]):
            with self.subTest(args=args):
                code, _, err = self.run_main(*args)
                self.assertEqual((code, self.snapshot()), (2, before))
                self.assertIn("Not finished. Fix these and run again:\n  review.json: commit: missing", err)

    def test_usage(self):
        self.assertEqual(self.run_main()[0], "Usage: review_finish [--check] PR-FOLDER")


class FinishTest(Base):
    def test_appends_run_2_to_history(self):
        code, out, _ = self.run_main(str(self.folder))
        self.assertEqual(code, 0)
        history = self.data("history.json")
        self.assertEqual([h["run"] for h in history], [1, 2])
        run = history[1]
        self.assertEqual((run["commit"], run["route"], run["counts"]), (HEAD, "rereview", {"block": 1, "nonblock": 0, "question": 1}))
        self.assertEqual((run["opened"], run["fixed"], run["dismissed"], run["later"]), (["F5"], ["F1", "F4"], ["F3"], []))
        self.assertRegex(run["at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d$")

    def test_writes_state_from_the_bundle(self):
        self.write("run.json", {"route": "full", "listing": {"role": "author"}})
        state = self.data("state.json")
        state["gone"] = {"state": "MERGED", "date": None}
        self.write("state.json", state)
        self.run_main(str(self.folder))
        pr = self.data("bundle.json")["pr"]
        ids = sorted({str(m["id"]) for t in pr["threads"] for m in [t, *t["replies"]]})
        self.assertEqual(ids, ["9101", "9117", "9140", "9188"])
        self.assertEqual(self.data("state.json"), {
            "connector": "review-bitbucket-pr", "reviewed_commit": HEAD, "updated": pr["updated"],
            "comment_count": pr["comment_count"], "seen_comment_ids": ids, "role": "author",
            "gone": {"state": "MERGED", "date": None},
            # An old state.json's Bitbucket fields are carried, never rewritten (spec R7).
            "build": "SUCCESSFUL", "merge": "ok"})

    def test_renders_the_guide_and_prints_one_line(self):
        _, out, _ = self.run_main(str(self.folder))
        self.assertTrue((self.folder / "guide.html").exists())
        self.assertRegex(out.strip(), r"^FAC-roombook-412: .+ · 1 blocking, 0 non-blocking, 1 question · run 2 · "
                                      r"1 candidate · .+/FAC-roombook-412/guide\.html$")

    def test_a_second_finish_replaces_its_own_run_and_keeps_later_events(self):
        self.run_main(str(self.folder))
        history = self.data("history.json")
        history[-1]["later"] = [{"at": "2026-11-25T09:00", "text": "note"}]
        self.write("history.json", history)
        self.run_main(str(self.folder))
        history = self.data("history.json")
        self.assertEqual([h["run"] for h in history], [1, 2])
        self.assertEqual(history[-1]["later"], [{"at": "2026-11-25T09:00", "text": "note"}])
        self.assertEqual(history[-1]["opened"], ["F5"])

    def reopen_f3(self):
        review = self.data("review.json")
        next(f for f in review["findings"] if f["id"] == "F3")["reopened"] = "The helper it matched was removed."
        self.write("review.json", review)
        return self.run_main(str(self.folder))

    def test_a_reopened_finding_leaves_dismissed(self):
        self.reopen_f3()
        self.assertEqual(self.data("dismissed.json"), {})
        self.assertEqual(self.data("history.json")[-1]["reopened"], ["F3"])

    # A reopened finding counts as open even though the first
    # build still sees it in dismissed.json.
    def test_a_reopened_finding_counts_as_open(self):
        _, out, _ = self.reopen_f3()
        self.assertEqual(self.data("history.json")[-1]["counts"]["nonblock"], 1)
        self.assertIn("1 non-blocking", out)

    def test_comments_route_after_a_finished_review(self):
        self.write("run.json", {"route": "comments"})
        self.run_main(str(self.folder))
        self.assertEqual(self.data("history.json")[-1]["route"], "comments")


class CandidatesTest(Base):
    def candidate(self):
        return self.data("review.json")["candidates"][0]

    def test_merged_into_the_reviews_folder_once_per_pr(self):
        cand = self.candidate()
        self.run_main(str(self.folder))
        self.run_main(str(self.folder))
        data = json.loads((self.root / "candidates.json").read_text())
        entry = data[cand["id"]]
        self.assertEqual((entry["kind"], entry["text"], entry["prs"], entry["hits"], entry["decision"]),
                         (cand["kind"], cand["text"], ["FAC-roombook-412"], 1, None))
        self.assertEqual(entry["first_seen"], entry["last_seen"])

    def test_a_second_pr_adds_a_hit(self):
        other = support.copy_pr_fixture(self.root, as_name="FAC-roombook-500")
        self.run_main(str(self.folder))
        self.run_main(str(other))
        entry = json.loads((self.root / "candidates.json").read_text())[self.candidate()["id"]]
        self.assertEqual((entry["prs"], entry["hits"]), (["FAC-roombook-412", "FAC-roombook-500"], 2))

    def test_every_connector_shares_the_one_list(self):
        other = support.copy_pr_fixture(self.root.parent / "gh-pr-reviews", as_name="FAC-roombook-412")
        bundle = self.data("bundle.json", other)
        self.write("bundle.json", {**bundle, "connector": "review-bitbucket-pr"}, other)
        self.run_main(str(other))
        self.assertTrue((self.root / "candidates.json").exists())
        self.assertFalse((other.parent / "candidates.json").exists())


if __name__ == "__main__":
    unittest.main()
