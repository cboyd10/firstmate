"""render_guide against the copied sample PR: one case per
validator rule (the error names the file and the path inside it), and
behavior checks on the rendered HTML (test_parity_output holds the golden
pages). The sample is an archive written before review-loop, copied under a
pr-reviews/ folder, so review-bitbucket-pr renders it."""

import contextlib
import io
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import support

rg = support.load_script("shared/review-loop/scripts/render_guide")
FIXTURE = support.REPO / "tests" / "fixtures" / "review-pr" / "FAC-roombook-412"
SERVICE = "booking-service/src/main/java/edu/example/roombook/booking/BookingService.java"


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = pathlib.Path(tmp.name) / "pr-reviews" / FIXTURE.name
        shutil.copytree(FIXTURE, self.folder)
        env = mock.patch.dict(os.environ, {"FIRSTMATE_JIRA_BASE_URL": "https://jira.example.edu"})
        env.start()
        self.addCleanup(env.stop)

    def data(self, name):
        return json.loads((self.folder / name).read_text())

    def edit(self, name, change):
        """Apply change(data) to one JSON file; a dict or list it returns replaces the data."""
        data = self.data(name)
        result = change(data)
        (self.folder / name).write_text(json.dumps(result if isinstance(result, (dict, list)) else data))

    def finding(self, review, fid):
        return next(f for f in review["findings"] if f["id"] == fid)

    def build(self):
        page, errs, ctx = rg.build(self.folder)
        return page, list(errs)

    def render(self):
        page, errs = self.build()
        self.assertEqual(errs, [])
        return page


def set_key(obj, key, value):
    obj[key] = value


def drop(obj, key):
    del obj[key]


# (name, file, change(data) on that file, expected error: "file: path: message" prefix or substring)
RULES = [
    ("commit required", "review.json", lambda r: drop(r, "commit"), "review.json: commit: missing"),
    ("mode is a choice", "review.json", lambda r: set_key(r, "mode", "quick"),
     "review.json: mode: 'quick' is not one of full, rereview, diff-only"),
    ("purpose text is a string", "review.json", lambda r: set_key(r["purpose"][0], "text", 3),
     "review.json: purpose[0].text: expected"),
    ("a passing check quotes", "review.json", lambda r: drop(r["issue_checks"]["what"], "quote"),
     "review.json: issue_checks.what.quote: missing"),
    ("a failing check names its gap", "review.json", lambda r: set_key(r["issue_checks"], "why", {"pass": False}),
     "review.json: issue_checks.why.gap: missing"),
    ("criterion type is a group", "review.json", lambda r: set_key(r["criteria"][0], "type", "XX"),
     "review.json: criteria[0].type: 'XX' is not one of AC, TC, TR, SS, OC"),
    ("criterion status is a choice", "review.json", lambda r: set_key(r["criteria"][0], "status", "maybe"),
     "review.json: criteria[0].status:"),
    ("criterion has quote or subtask, not both", "review.json", lambda r: set_key(r["criteria"][0], "subtask", "FAC-302"),
     "review.json: criteria[0]: needs exactly one of quote or subtask"),
    ("an old criterion's jira reads as subtask", "review.json", lambda r: set_key(r["criteria"][0], "jira", "FAC-302"),
     "review.json: criteria[0]: needs exactly one of quote or subtask"),
    ("a location is an object", "review.json", lambda r: set_key(r["criteria"][0], "code", ["Foo.java:3"]),
     "review.json: criteria[0].code[0]: expected a location object"),
    ("a location side is old or new", "review.json",
     lambda r: set_key(r["findings"][0]["locations"][0], "side", "left"),
     "review.json: findings[0].locations[0].side: 'left' is not one of old, new"),
    ("a file has an explanation", "review.json", lambda r: drop(r["files"][SERVICE], "explain"),
     f"review.json: files[{SERVICE!r}].explain: missing"),
    ("a file kind is prod or test", "review.json", lambda r: set_key(r["files"][SERVICE], "kind", "docs"),
     f"review.json: files[{SERVICE!r}].kind:"),
    ("finding IDs look like F1", "review.json", lambda r: set_key(r["findings"][4], "id", "X5"),
     "review.json: findings[4].id: 'X5' should look like F1"),
    ("finding IDs are unique", "review.json", lambda r: set_key(r["findings"][4], "id", "F4"),
     "review.json: findings[4].id: F4 is used twice"),
    ("a fixed finding says why", "review.json", lambda r: drop(r["findings"][0], "fixed_reason"),
     "review.json: findings[0]: a fixed finding needs fixed_reason citing the new code"),
    ("talk needs points and a PR note", "review.json", lambda r: drop(r["findings"][1], "pr_note"),
     "review.json: findings[1]: talk: true needs talking_points and pr_note"),
    ("talk has no suggested comment", "review.json", lambda r: set_key(r["findings"][1], "suggested_comment", "x"),
     "review.json: findings[1]: talk: true has no suggested_comment"),
    ("an open blocking finding suggests a comment", "review.json", lambda r: drop(r["findings"][4], "suggested_comment"),
     "review.json: findings[4]: a blocking finding needs suggested_comment (or talk: true)"),
    ("a note has text", "review.json", lambda r: drop(r["notes"][0], "text"), "review.json: notes[0].text: missing"),
    ("a hygiene line has ok", "review.json", lambda r: drop(r["hygiene"][0], "ok"), "review.json: hygiene[0].ok: missing"),
    ("candidate IDs are slugs", "review.json", lambda r: set_key(r["candidates"][0], "id", "Rule One"),
     "review.json: candidates[0].id: 'Rule One' should look like rule:spring-boot:kebab-words"),
    ("thread verdict is a choice", "threads.json", lambda t: set_key(t["threads"]["9101"], "verdict", "done"),
     "threads.json: threads['9101'].verdict: 'done' is not one of"),
    ("thread label required", "threads.json", lambda t: drop(t["threads"]["9101"], "label"),
     "threads.json: threads['9101'].label: missing"),
    ("a dismissal has a reason", "dismissed.json", lambda d: drop(d["F3"], "reason"), "dismissed.json: F3.reason: missing"),
    ("history is a list", "history.json", lambda h: {"run": 1}, "history.json: expected a list"),
    ("history run is a number", "history.json", lambda h: set_key(h[0], "run", "1"), "history.json: [0].run: expected"),
    # Cross-file checks (prepare) and checks made while rendering.
    ("a trigger resolves", "review.json", lambda r: set_key(r["findings"][4]["triggers"][0], "ref", "NOPE-RULE"),
     "review.json: findings[4].triggers[0]: unknown ID 'NOPE-RULE'"),
    ("a {ID} in text resolves", "review.json", lambda r: set_key(r["findings"][4], "body", "See {Q9}."),
     "review.json: F5: unknown ID 'Q9'"),
    ("a location's file is in the PR", "review.json",
     lambda r: set_key(r["findings"][4]["locations"][0], "file", "src/Gone.java"),
     "review.json: F5: file not in this PR: src/Gone.java"),
    ("a thread analysis is for a thread on the PR", "threads.json",
     lambda t: set_key(t["threads"], "777", {"verdict": "open", "label": "x", "landed": "x"}),
     "threads.json: threads['777']: not a thread on this PR"),
    ("a thread concern resolves", "threads.json", lambda t: set_key(t["threads"]["9101"], "concerns", ["ZZ-1"]),
     "threads.json: threads['9101'].concerns: unknown ID 'ZZ-1'"),
    ("every thread has an analysis", "threads.json", lambda t: drop(t["threads"], "9140"),
     "threads.json: threads: no entry for thread 9140 (C2)"),
    ("a dismissal is for a finding", "dismissed.json",
     lambda d: set_key(d, "F9", {"reason": "x", "at": "2026-11-21T10:15"}),
     "dismissed.json: F9: not a finding in review.json"),
    ("quotes are the issue's words", "review.json",
     lambda r: set_key(r["issue_checks"]["what"], "quote", "Words nobody wrote"),
     "review.json: issue_checks.what.quote: quote not found in the issue text: 'Words nobody wrote'"),
    ("no criteria rows after a failed criteria check", "review.json",
     lambda r: set_key(r["issue_checks"], "criteria", {"pass": False, "gap": "none stated"}),
     "review.json: criteria: the criteria check failed, so there are no criteria rows"),
    ("a file explanation is for a file in the PR", "review.json",
     lambda r: set_key(r["files"], "src/Gone.java", {"explain": "x"}),
     "review.json: files['src/Gone.java']: not a file in this PR"),
    ("every PR file is explained", "review.json", lambda r: drop(r["files"], SERVICE),
     f"review.json: files: no explanation for {SERVICE}"),
    ("an earlier finding is kept", "review.json",
     lambda r: set_key(r, "findings", [f for f in r["findings"] if f["id"] != "F4"]),
     "review.json: findings: F4 was in an earlier review; keep it (open, fixed, or dismissed)"),
    ("a criterion's sub-task is in the issue", "review.json",
     lambda r: (drop(r["criteria"][0], "quote"), set_key(r["criteria"][0], "subtask", "FAC-999")),
     "review.json: criteria: sub-task FAC-999 is not in the issue"),
]


class ValidatorTest(Base):
    def test_the_fixture_is_valid(self):
        self.render()

    def test_each_rule_names_file_and_path(self):
        for name, file, change, expected in RULES:
            with self.subTest(rule=name):
                self.setUp()
                self.edit(file, change)
                page, errs = self.build()
                self.assertIsNone(page)
                self.assertTrue(any(e.startswith(expected) for e in errs), f"{expected!r} not in {errs}")

    def test_new_findings_continue_after_the_highest_earlier_id(self):
        self.edit("history.json", lambda h: h[0]["opened"].append("F7"))
        _, errs = self.build()
        self.assertIn("review.json: findings[F5]: new findings continue after F7", errs)

    def test_oc_is_only_for_issues_without_planned_criteria(self):
        self.edit("bundle.json", lambda b: b["jira"][0]["subtasks"]["acceptance_criteria"].append(
            {"key": "FAC-310", "summary": "AC", "status": "Open", "description": ""}))
        _, errs = self.build()
        self.assertIn("review.json: criteria: type OC is only for issues with no planned criteria section", errs)

    def test_missing_bundle_and_bad_json(self):
        (self.folder / "bundle.json").unlink()
        (self.folder / "review.json").write_text("{nope")
        _, errs = self.build()
        self.assertIn("bundle.json: not found", errs)
        self.assertTrue(any(e.startswith("review.json: not valid JSON") for e in errs))

    def test_quotes_match_across_jira_markup_and_whitespace(self):
        self.edit("bundle.json", lambda b: b["jira"][0]["sections"].update(
            {"Extra": "h3. Heading\n* *Bold*  {{code}}\n# second"}))
        self.edit("review.json", lambda r: set_key(r["issue_checks"]["what"], "quote", "Heading Bold code second"))
        self.render()


def groups(page):
    """{group id: its HTML} within the findings section."""
    findings = re.search(r'<section id="findings">(.*?)</section>', page, re.S).group(1)
    return {m.group(1): m.group(2) for m in re.finditer(r'<div class="group" id="([\w-]+)"(.*?)(?=<div class="group" id=|$)', findings, re.S)}


class RenderTest(Base):
    def test_full_guide_has_every_section_in_order(self):
        page = self.render()
        ids = re.findall(r'<section id="(\w+)">', page)
        self.assertEqual(ids, ["summary", "purpose", "coverage", "changes", "tests", "findings", "comments",
                               "rules", "hygiene", "candidates", "history"])
        self.assertIn('<header class="head">', page)
        for title in ("Summary", "What this PR is for", "Criteria coverage", "Changes", "Tests", "Findings", "Existing comments",
                      "Rules and categories cited", "PR hygiene", "Candidates", "Run history"):
            self.assertRegex(page, rf'<h2><span class="n">\d+</span>{title}</h2>')

    def test_each_finding_lands_in_its_group(self):
        found = groups(self.render())
        self.assertEqual(set(found), {"g-block", "g-question", "g-fixed", "g-dismissed"})
        in_group = {gid: re.findall(r'<article class="finding [\w ]+" id="(F\d+)"', body) for gid, body in found.items()}
        self.assertEqual(in_group, {"g-block": ["F5"], "g-question": ["F2"], "g-fixed": ["F1", "F4"], "g-dismissed": ["F3"]})
        self.assertIn("data-start-closed", found["g-fixed"].split(">")[0])
        self.assertIn("data-start-closed", found["g-dismissed"].split(">")[0])
        self.assertIn("matches the existing doCreate and doUpdate helpers", found["g-dismissed"])

    def test_threads_by_label_and_links_resolve(self):
        page = self.render()
        self.assertIn('<article class="thread" id="C1"', page)
        self.assertIn('<article class="thread" id="C2"', page)
        anchors = set(re.findall(r' id="([^"]+)"', page))
        for target in re.findall(r'<a class="ref" href="#([^"]+)"', page):
            self.assertIn(target, anchors)

    def test_text_is_escaped(self):
        self.edit("bundle.json", lambda b: set_key(b["pr"], "title", "<script>alert(1)</script> & co"))
        self.edit("review.json", lambda r: set_key(r["findings"][4], "title", '<img src=x onerror="y">'))
        page = self.render()
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("<img src=x", page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; &amp; co", page)

    def test_without_review_json_header_comments_and_history_only(self):
        (self.folder / "review.json").unlink()
        page = self.render()
        self.assertEqual(re.findall(r'<section id="(\w+)">', page), ["comments", "history"])
        self.assertIn('<header class="head">', page)
        self.assertNotIn('href="#summary"', page)

    def test_without_a_jira_issue_purpose_and_coverage_are_left_out(self):
        self.edit("bundle.json", lambda b: set_key(b, "jira", []))
        self.edit("review.json", lambda r: (set_key(r, "criteria", []), set_key(r, "purpose", []),
                                            set_key(r, "issue_checks", {k: {"pass": False, "gap": "no issue"} for k in ("what", "why", "criteria")}),
                                            [set_key(f, "triggers", [t for t in f["triggers"] if not t["ref"].startswith("OC-")]) for f in r["findings"]]))
        self.edit("threads.json", lambda t: set_key(t["threads"]["9101"], "concerns", []))
        page = self.render()
        ids = re.findall(r'<section id="(\w+)">', page)
        self.assertNotIn("purpose", ids)
        self.assertNotIn("coverage", ids)


class ConnectorTest(Base):
    def test_a_named_connector_wins_over_the_folder(self):
        moved = self.folder.parent.parent / "elsewhere" / self.folder.name
        shutil.move(str(self.folder), moved)
        self.folder = moved
        _, errs = self.build()
        self.assertTrue(any("can't tell which review connector made" in e for e in errs), errs)
        self.edit("bundle.json", lambda b: set_key(b, "connector", "review-bitbucket-pr"))
        self.render()

    def test_a_sub_task_criterion_links_the_issue(self):
        self.edit("review.json", lambda r: (drop(r["criteria"][0], "quote"), set_key(r["criteria"][0], "subtask", "FAC-318")))
        page = self.render()
        self.assertIn('<a target="_blank" rel="noopener" class="jira" href="https://jira.example.edu/browse/FAC-318">FAC-318</a>', page)

    def test_the_issue_url_needs_its_variable(self):
        with mock.patch.dict(os.environ, {"FIRSTMATE_JIRA_BASE_URL": ""}):
            with self.assertRaises(SystemExit) as caught:
                self.build()
        self.assertIn("FIRSTMATE_JIRA_BASE_URL is not set", str(caught.exception))

    def test_a_bundle_in_the_neutral_shape_renders_the_same(self):
        old = self.render()
        bundle = self.data("bundle.json")
        neutral = rg.review_bundle.bundle_aliases(bundle) | {"connector": "review-bitbucket-pr"}
        (self.folder / "bundle.json").write_text(json.dumps(neutral))
        self.assertEqual(self.render(), old)


class CliTest(Base):
    def run_main(self, *args):
        err = io.StringIO()
        with mock.patch.object(sys, "argv", ["render_guide", *args]), contextlib.redirect_stderr(err):
            try:
                rg.main()
                code = 0
            except SystemExit as stop:
                code = stop.code
        return code, err.getvalue()

    def names(self):
        return sorted(p.name for p in self.folder.iterdir())

    def test_writes_guide_html_and_nothing_else(self):
        before = self.names()
        code, err = self.run_main(str(self.folder))
        self.assertEqual(code, 0)
        self.assertEqual(self.names(), sorted(before + ["guide.html"]))
        self.assertTrue((self.folder / "guide.html").read_text().startswith("<!doctype html>"))

    def test_check_writes_nothing(self):
        before = self.names()
        code, err = self.run_main("--check", str(self.folder))
        self.assertEqual((code, self.names()), (0, before))
        self.assertIn("is ready to render", err)

    def test_errors_exit_2_list_each_and_write_nothing(self):
        self.edit("review.json", lambda r: drop(r, "commit"))
        before = self.names()
        code, err = self.run_main(str(self.folder))
        self.assertEqual((code, self.names()), (2, before))
        self.assertIn("Not rendered. Fix these and run again:\n  review.json: commit: missing", err)

    def test_usage(self):
        code, _ = self.run_main()
        self.assertEqual(code, "Usage: render_guide [--check] PR-FOLDER")


if __name__ == "__main__":
    unittest.main()
