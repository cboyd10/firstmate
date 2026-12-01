"""
bitbucket_review_facts: the facts module review-bitbucket-pr's connector.json
names (review-loop CONTRACT.md, facts slot). It turns what Bitbucket and Jira
report into the guide's header chips and issue line and the index page's
groups, chips, and rule table. It reads only the PR folder's files, already
loaded by review-loop; no network.

Bitbucket facts sit under the bundle's pr.tracker: build, merge,
open_task_count, and listing (approvals, needs_work, open_tasks), the last
copied into run.json's listing by review_intake.

As a module only.
"""

import pathlib
import sys

sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
# review-loop's text helpers by name from this file's real location (Paths rule 3).
sys.path.insert(0, str(next(pathlib.Path(__file__).resolve().parents[3].glob("*/review-loop/scripts"))))
from review_html import display_name, esc, plural, when, when_long  # noqa: E402

SKIP_REASONS = [("draft", "Draft", "Review by URL when you want an early look."),
                ("bot", "Bot authors", ""),
                ("no-key", "No Jira key in the title", "Review by URL to get a guide without Purpose or Coverage.")]
GROUPS = [{"id": "attention", "cls": "attn", "title": "Needs your attention", "color": "var(--block)", "count": "need attention",
           "hint": "New commits since your review, a new message in a thread you started, replied in, or were mentioned in, or blocking findings you haven't dismissed."},
          {"id": "ready", "cls": "ready", "title": "Ready to merge", "color": "var(--met)", "count": "ready",
           "hint": "Build green, at least one approval and no Needs work, no open tasks, Bitbucket says it can merge (no conflicts, merge checks pass), and a finished review of the latest commit with no blocking findings you haven't dismissed."},
          {"id": "waiting", "cls": "wait", "title": "Waiting", "color": "var(--nonblock)", "count": "waiting",
           "hint": "Something changed, but nothing is waiting on you.", "after_mine": True}]
RULE_ROWS = [
    ("Needs your attention", "A new message from someone else in a thread you started, replied in, or were mentioned in. As reviewer: new commits since your review, or blocking findings you haven't dismissed. As author: Needs work, open tasks, failing build, or conflicts."),
    ("Ready to merge", "Build green, at least one approval and no Needs work, no open tasks, Bitbucket's merge check passes (no conflicts, no vetoes), and the latest commit has a finished review with no blocking findings you haven't dismissed. A PR whose review failed or hasn't run waits."),
    ("No change", "Nothing above changed since the last run."),
    ("Waiting", "Everything else: waiting on other reviewers or on the author."),
]
GONE = {"words": {"MERGED": "Merged", "DECLINED": "Declined", "OPEN": "You were removed as a reviewer"},
        "hint": "Merged, declined, or you were removed as reviewer."}


def tracker(pr):
    return pr.get("tracker") or {}


def build(pr):
    return tracker(pr).get("build") or {"state": "unknown"}


def merge(pr):
    return tracker(pr).get("merge") or {"state": "unknown"}


# ---------- the guide ----------

def chips(bundle):
    """(tone, text) pills for the guide header: build, merge, Needs work, open tasks, approvals."""
    pr, out = bundle["pr"], []
    b = build(pr)
    count = f' · {b["successful"]} of {b["total"]}' if b.get("total") else ""
    out.append({"SUCCESSFUL": ("met", f"Build passed{count}"), "FAILED": ("block", f"Build failing since {when(b.get('since'))}"),
                "INPROGRESS": ("other", "Build running"), "none": ("other", "No build reported")}.get(b["state"], ("other", "Build state unknown")))
    m = merge(pr)
    if m.get("state") != "ok":
        out.append(("other", "Merge check unknown"))
    elif m.get("conflicted"):
        out.append(("block", f"Conflicts with {pr['branches']['to']}"))
    elif m.get("can_merge"):
        out.append(("met", "No conflicts · can merge"))
    else:
        out.append(("nonblock", "Can't merge yet: " + "; ".join(m.get("vetoes") or ["vetoed"])))
    approved = [display_name(r["display"]) for r in pr.get("reviewers", []) if r.get("status") == "APPROVED"]
    needs = [display_name(r["display"]) for r in pr.get("reviewers", []) if r.get("status") == "NEEDS_WORK"]
    runner = bundle.get("runner")
    you = next((r for r in pr.get("reviewers", []) if r.get("name") == runner), None)
    tail = "" if not you else (" · you approved" if you.get("status") == "APPROVED" else " · you haven't approved")
    if needs:
        out.append(("block", "Needs work from " + ", ".join(needs)))
    tasks = tracker(pr).get("open_task_count") or 0
    if tasks:
        out.append(("nonblock", f"{tasks} open {plural(tasks, 'task')}"))
    out.append(("other", ("Approved by " + ", ".join(approved) if approved else "No approvals yet") + tail))
    return out


def issue_header(bundle, issue_url):
    """The header's issue line (HTML): the Jira task, its place among the parent's
    technical tasks, and the parent; empty without a Jira issue."""
    keys = bundle["pr"].get("issue_keys") or []
    parents = bundle.get("issue") or []
    task_key, parent = (keys[0] if keys else None), (parents[0] if parents else None)
    if not parent:
        return ""
    tasks = parent["subtasks"].get("technical_tasks", [])
    idx = next((i for i, t in enumerate(tasks, 1) if t["key"] == task_key), None)
    p_link = f'<a href="{esc(issue_url(parent["key"]))}" class="jira">{esc(parent["key"])}</a>'
    if idx:
        return (f'<span>Task <a href="{esc(issue_url(task_key))}" class="jira">{esc(task_key)}</a> ({idx} of {len(tasks)}) '
                f'of {esc(parent["type"].lower())} {p_link} {esc(parent["summary"])}</span>')
    return f'<span>{esc(parent["type"])} {p_link} {esc(parent["summary"])}</span>'


def subtask_label(bundle, key):
    """A sub-task's summary for a criterion row that names it, or None when it isn't in the issue."""
    for parent in bundle.get("issue") or []:
        for group in parent.get("subtasks", {}).values():
            for s in group:
                if s["key"] == key:
                    return s["summary"]
    return None


# ---------- the index ----------

def index_issue(pr):
    """The index row's issue words: 'task FAC-318 of story FAC-301'."""
    keys, parents = pr.pr.get("issue_keys") or [], pr.bundle.get("issue") or []
    if not keys or not parents:
        return ""
    parent = parents[0]
    if keys[0] == parent["key"]:
        return f'{parent.get("type", "issue").lower()} {parent["key"]}'
    return f'task {keys[0]} of {parent.get("type", "issue").lower()} {parent["key"]}'


def index_group(pr):
    """The index group for one PR in the latest run, checked top to bottom (RULE_ROWS)."""
    c, l = pr.changes, pr.listing
    attention = bool(c.get("new_messages_for_you"))
    if pr.role == "reviewer":
        attention = attention or c.get("new_commits") or bool(pr.blocking)
    else:
        attention = attention or l.get("needs_work") or l.get("open_tasks", 0) > 0 \
            or build(pr.pr)["state"] == "FAILED" or merge(pr.pr).get("conflicted")
    if attention:
        return "attention"
    m = merge(pr.pr)
    if (m.get("state") == "ok" and m.get("can_merge") and not m.get("conflicted") and not m.get("vetoes")
            and l.get("approvals", 0) >= 1 and not l.get("needs_work") and build(pr.pr)["state"] == "SUCCESSFUL"
            and not l.get("open_tasks") and pr.reviewed() and not pr.blocking):
        return "ready"
    if (pr.run or {}).get("route") == "skip":
        return "unchanged"
    return "waiting"


def index_chips(pr):
    """(class, text) chips for one index row, in reading order."""
    out, c, l = pr.change_chips(), pr.changes, pr.listing
    if c.get("new_tasks"):
        out.append(("c-block", f'{c["new_tasks"]} new {plural(c["new_tasks"], "task")}'))
    open_tasks = l.get("open_tasks", 0)
    if open_tasks:
        out.append(("c-nb", f"{open_tasks} open {plural(open_tasks, 'task')}"))
    out += pr.review_chips()
    if l.get("needs_work"):
        out.append(("c-block", "Needs work"))
    if l.get("approvals"):
        out.append(("c-met", f'Approved by {l["approvals"]}'))
    b = build(pr.pr)
    out.append({"SUCCESSFUL": ("c-build", "Build passed"), "FAILED": ("c-fail", f"Build failing since {when_long(b.get('since'))}"),
                "INPROGRESS": ("c-other", "Build running"), "none": ("c-other", "No build")}.get(b.get("state"), ("c-other", "Build unknown")))
    m = merge(pr.pr)
    if m.get("state") == "ok":
        out.append(("c-fail", f'Conflicts with {pr.pr.get("branches", {}).get("to") or "target"}') if m.get("conflicted") else
                   ("c-build", "Can merge") if m.get("can_merge") else ("c-other", "Can't merge yet"))
    return out + pr.size_chips()
