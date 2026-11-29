"""render_index over a temp reviews folder of PR folders built from the
sample PR: the grouping rules checked top to bottom, the
gone, stale, and skipped sections, and the page it writes."""

import contextlib
import io
import json
import pathlib
import re
import sys
import tempfile
import unittest
from unittest import mock

import support

ri = support.load_script("work/review-pr/scripts/render_index")
HEAD = "9f8e7d6c0b1a2938475665aa01bc23de45f67890"
RUN_AT = "2026-11-25T09:00"
READY_LISTING = {"role": "reviewer", "approvals": 1, "needs_work": False, "open_tasks": 0}


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name) / "pr-reviews"
        self.root.mkdir()

    def pr_folder(self, name="FAC-roombook-412", route="full", changes=None, listing=None, at=RUN_AT,
                  state=None, blocking=True, title=None, run=True, build=None, merge=None):
        """A PR folder from the fixture, finished at the head commit; blocking=False dismisses F5."""
        folder = support.copy_pr_fixture(self.root, as_name=name)
        bundle = json.loads((folder / "bundle.json").read_text())
        if title:
            bundle["pr"]["title"] = title
        if build:
            bundle["pr"]["build"] = build
        if merge:
            bundle["pr"]["merge"] = merge
        (folder / "bundle.json").write_text(json.dumps(bundle))
        (folder / "state.json").write_text(json.dumps({"reviewed_commit": HEAD, "updated": bundle["pr"]["updated"],
                                                       "role": "reviewer", "gone": None, **(state or {})}))
        if not blocking:
            dismissed = json.loads((folder / "dismissed.json").read_text())
            dismissed["F5"] = {"reason": "x", "at": "2026-11-24T10:00"}
            (folder / "dismissed.json").write_text(json.dumps(dismissed))
        if run:
            (folder / "run.json").write_text(json.dumps({
                "at": at, "route": route,
                "changes": {"new_commits": False, "new_messages_for_you": [], "new_tasks": 0, **(changes or {})},
                "listing": {**READY_LISTING, "updated": bundle["pr"]["updated"], **(listing or {})}}))
        return folder

    def group(self, **kw):
        return ri.Pr(self.pr_folder(**kw)).group()

    def last_run(self, **fields):
        (self.root / "last-run.json").write_text(json.dumps({"at": RUN_AT, "previous_at": None, "inbox": 0,
                                                             "skipped": [], **fields}))

    def run_main(self, *args):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["render_index", *(args or [str(self.root)])]), contextlib.redirect_stdout(out):
            ri.main()
        return (self.root / "index.html").read_text(), out.getvalue()


class GroupTest(Base):
    def test_reviewer_rules_top_to_bottom(self):
        cases = [
            ("blocking finding not dismissed", {}, "attention"),
            ("new commits", {"blocking": False, "changes": {"new_commits": True}}, "attention"),
            ("new message for you", {"blocking": False, "changes": {"new_messages_for_you": [5]}}, "attention"),
            ("everything green", {"blocking": False}, "ready"),
            ("ready beats unchanged", {"blocking": False, "route": "skip"}, "ready"),
            ("no approval", {"blocking": False, "listing": {"approvals": 0}}, "waiting"),
            ("needs work", {"blocking": False, "listing": {"needs_work": True}}, "waiting"),
            ("open task", {"blocking": False, "listing": {"open_tasks": 1}}, "waiting"),
            ("build running", {"blocking": False, "build": {"state": "INPROGRESS"}}, "waiting"),
            ("merge veto", {"blocking": False, "merge": {"state": "ok", "can_merge": False, "conflicted": False, "vetoes": ["2 approvals"]}}, "waiting"),
            ("merge unknown", {"blocking": False, "merge": {"state": "unknown"}}, "waiting"),
            ("review of an older commit", {"blocking": False, "state": {"reviewed_commit": "a1b2c3d"}}, "waiting"),
            ("nothing changed, not ready", {"blocking": False, "route": "skip", "listing": {"approvals": 0}}, "unchanged"),
        ]
        for n, (name, kw, expected) in enumerate(cases):
            with self.subTest(case=name):
                self.assertEqual(self.group(name=f"FAC-roombook-{n}", **kw), expected)

    def test_author_rules(self):
        author = {"role": "author"}
        cases = [
            # Blocking findings don't flag the author's own PR, but ready still needs none.
            ("blocking findings: waiting, not attention", {}, "waiting"),
            ("new commits alone don't flag", {"changes": {"new_commits": True}, "blocking": False}, "ready"),
            ("needs work", {"listing": {**author, "needs_work": True}}, "attention"),
            ("open task", {"listing": {**author, "open_tasks": 2}}, "attention"),
            ("failing build", {"build": {"state": "FAILED"}}, "attention"),
            ("conflicts", {"merge": {"state": "ok", "can_merge": False, "conflicted": True}}, "attention"),
        ]
        for n, (name, kw, expected) in enumerate(cases):
            kw.setdefault("listing", author)
            with self.subTest(case=name):
                self.assertEqual(self.group(name=f"FAC-roombook-{n}", **kw), expected)

    def test_status_text(self):
        self.assertEqual(ri.Pr(self.pr_folder(name="a-b-1")).status(), "1 thing in the way")
        self.assertEqual(ri.Pr(self.pr_folder(name="a-b-2", blocking=False)).status(), "Nothing blocks approval")
        folder = self.pr_folder(name="a-b-3")
        (folder / "review.json").unlink()
        self.assertEqual(ri.Pr(folder).status(), "Not reviewed yet")

    def test_a_fetched_run_without_a_finish_is_a_failed_review(self):
        pr = ri.Pr(self.pr_folder(state={"updated": 1}))
        self.assertTrue(pr.failed())
        self.assertIn(("c-fail", "Review failed this run; retried next run"), pr.chips())


def section_ids(page, sid):
    """Folder names linked from one section."""
    body = re.search(rf'<section id="{sid}"[^>]*>(.*?)</section>', page, re.S).group(1)
    return re.findall(r'href="([\w-]+)/guide\.html"', body)


class PageTest(Base):
    def test_each_current_pr_lands_in_exactly_one_section(self):
        self.pr_folder(name="FAC-roombook-1")                                   # attention
        self.pr_folder(name="FAC-roombook-2", blocking=False)                   # ready
        self.pr_folder(name="FAC-roombook-3", blocking=False, listing={"approvals": 0})  # waiting
        self.pr_folder(name="FAC-roombook-4", route="skip", blocking=False, listing={"approvals": 0})  # unchanged
        self.pr_folder(name="FAC-roombook-5", listing={"role": "author", "needs_work": True})  # yours
        self.last_run(inbox=5)
        page, out = self.run_main()
        placed = {sid: section_ids(page, sid) for sid in ("attention", "ready", "waiting", "unchanged", "mine")}
        self.assertEqual(placed, {"attention": ["FAC-roombook-1"], "ready": ["FAC-roombook-2"], "waiting": ["FAC-roombook-3"],
                                  "unchanged": ["FAC-roombook-4"], "mine": ["FAC-roombook-5"]})
        self.assertIn('class="row t-attn"', page)
        self.assertIn("Index: 1 need attention, 1 ready, 1 waiting, 1 unchanged, 1 yours, 0 gone, 0 skipped", out)

    def test_gone_stale_and_skipped_sections(self):
        self.pr_folder(name="FAC-roombook-1", state={"gone": {"state": "MERGED", "date": "2026-11-24T10:00"}})
        self.pr_folder(name="FAC-roombook-2", at="2026-11-01T09:00")
        self.pr_folder(name="FAC-roombook-3", run=False)
        self.last_run(skipped=[
            {"project": "FAC", "repo": "roombook", "id": 7, "url": "https://bb.test/7", "title": "WIP", "role": "author", "reason": "draft"},
            {"project": "FAC", "repo": "roombook", "id": 8, "url": "https://bb.test/8", "title": "Bump", "role": "reviewer", "reason": "bot"},
            {"project": "FAC", "repo": "roombook", "id": 9, "url": "https://bb.test/9", "title": "Tidy", "role": "reviewer", "reason": "no-key"}])
        page, out = self.run_main()
        self.assertEqual(section_ids(page, "gone"), ["FAC-roombook-1"])
        self.assertIn("Merged Tue Nov 24", page)
        self.assertEqual(section_ids(page, "stale"), ["FAC-roombook-2", "FAC-roombook-3"])
        skipped = re.search(r'<section id="skipped">(.*?)</section>', page, re.S).group(1)
        self.assertEqual(re.findall(r"<h3>(.*?)</h3>", skipped), ["Draft", "Bot authors", "No Jira key in the title"])
        self.assertIn("WIP (yours)", skipped)
        self.assertIn("1 gone, 3 skipped", out)

    def test_sections_without_entries_are_left_out_or_say_none(self):
        self.last_run()
        page, _ = self.run_main()
        for sid in ("gone", "stale", "skipped"):
            self.assertNotIn(f'<section id="{sid}"', page)
        self.assertEqual(page.count('<p class="empty">None.</p>'), 4)

    def test_header_meta_escaping_and_external_links(self):
        self.pr_folder(title="<b>bold</b> & more")
        self.last_run(previous_at="2026-11-24T09:00", inbox=3)
        page, _ = self.run_main()
        self.assertIn("This run: Wed Nov 25, 9:00 AM", page)
        self.assertIn("Previous run: Tue Nov 24, 9:00 AM", page)
        self.assertIn("3 PRs in your inbox · 0 skipped", page)
        self.assertIn("&lt;b&gt;bold&lt;/b&gt; &amp; more", page)
        self.assertNotIn("<b>bold</b>", page)
        self.assertIn('<a target="_blank" rel="noopener" href="https://bitbucket.example.edu/', page)

    def test_writes_index_html_only_and_reads_the_env_default(self):
        self.pr_folder()
        before = sorted(p.name for p in self.root.iterdir())
        with mock.patch.dict("os.environ", {"FIRSTMATE_HOME": str(self.root.parent)}):
            out = io.StringIO()
            with mock.patch.object(sys, "argv", ["render_index"]), contextlib.redirect_stdout(out):
                ri.main()
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), sorted(before + ["index.html"]))
        self.assertIn("No batch run yet", (self.root / "index.html").read_text())

    def test_missing_folder_exits(self):
        with mock.patch.object(sys, "argv", ["render_index", str(self.root / "nope")]):
            with self.assertRaises(SystemExit) as caught:
                ri.main()
        self.assertIn("No reviews folder at", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
