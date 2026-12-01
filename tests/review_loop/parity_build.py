"""The inputs test_parity_output.py renders: the sample PR folder as a full
guide and as a comments-only guide, and a reviews folder that fills every
index section. Built the same way each time, so the expected pages in
parity/ (rendered once by review-pr's scripts at the pinned commit) stay
byte-for-byte comparable."""

import datetime
import json
import shutil

import support

HEAD = "9f8e7d6c0b1a2938475665aa01bc23de45f67890"
RUN_AT = "2026-11-25T09:00"
FIXTURE = support.FIXTURES / "review-pr" / "FAC-roombook-412"
JIRA_BASE_URL = "https://jira.example.edu"
TODAY = "{TODAY}"


def guide_folder(root, comments_only=False):
    folder = root / FIXTURE.name
    shutil.copytree(FIXTURE, folder)
    if comments_only:
        (folder / "review.json").unlink()
    return folder


def pr_folder(root, name, route="full", changes=None, listing=None, at=RUN_AT, state=None, blocking=True,
              title=None, run=True, build=None, merge=None):
    """A PR folder from the fixture, finished at the head commit (test_render_index's builder)."""
    folder = root / name
    shutil.copytree(FIXTURE, folder)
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
            "listing": {"role": "reviewer", "approvals": 1, "needs_work": False, "open_tasks": 0,
                        "updated": bundle["pr"]["updated"], **(listing or {})}}))
    return folder


def index_root(root):
    """Every index section filled: each group, yours, gone, stale, and every skip reason."""
    pr_folder(root, "FAC-roombook-1", changes={"new_messages_for_you": ["9117"], "new_tasks": 1})
    pr_folder(root, "FAC-roombook-2", blocking=False)
    pr_folder(root, "FAC-roombook-3", blocking=False, listing={"approvals": 0}, build={"state": "INPROGRESS"})
    pr_folder(root, "FAC-roombook-4", route="skip", blocking=False, listing={"approvals": 0})
    pr_folder(root, "FAC-roombook-5", listing={"role": "author", "needs_work": True, "open_tasks": 2},
              merge={"state": "ok", "can_merge": False, "conflicted": True})
    pr_folder(root, "FAC-roombook-6", listing={"role": "author"}, blocking=False, title="<b>bold</b> & more")
    pr_folder(root, "FAC-roombook-7", state={"gone": {"state": "MERGED", "date": "2026-11-24T10:00"}})
    pr_folder(root, "FAC-roombook-8", state={"gone": {"state": "OPEN", "date": None}})
    pr_folder(root, "FAC-roombook-9", at="2026-11-01T09:00", build={"state": "FAILED", "since": "2026-11-20T08:00"})
    pr_folder(root, "FAC-roombook-10", run=False)
    pr_folder(root, "FAC-roombook-11", state={"updated": 1}, changes={"new_commits": True})
    (root / "last-run.json").write_text(json.dumps({"at": RUN_AT, "previous_at": "2026-11-24T09:00", "inbox": 9, "skipped": [
        {"project": "FAC", "repo": "roombook", "id": 70, "url": "https://bb.test/70", "title": "WIP", "role": "author", "reason": "draft"},
        {"project": "FAC", "repo": "roombook", "id": 80, "url": "https://bb.test/80", "title": "Bump", "role": "reviewer", "reason": "bot"},
        {"project": "FAC", "repo": "roombook", "id": 90, "url": "https://bb.test/90", "title": "Tidy", "role": "reviewer", "reason": "no-key"}]}))
    return root


def stamp(page):
    """A guide rendered today with today's date replaced, so the expected page never ages."""
    return page.replace(datetime.date.today().isoformat(), TODAY)
