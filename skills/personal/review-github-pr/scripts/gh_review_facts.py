"""
gh_review_facts: the facts module review-github-pr's connector.json names
(review-loop CONTRACT.md, facts slot). It turns what GitHub reports into the
guide's header chips and issue line and the index page's groups, chips, and
rule table. It reads only the PR folder's files, already loaded by
review-loop; no network.

GitHub facts sit under the bundle's pr.tracker.listing, copied into
run.json's listing by review_intake: checks (the head commit's combined
state), merge_state (mergeStateStatus), review_decision, unresolved (open
review threads), approvals, and changes_requested.

As a module only.
"""

import pathlib
import sys

sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
# review-loop's text helpers by name from this file's real location (Paths rule 3).
sys.path.insert(0, str(next(pathlib.Path(__file__).resolve().parents[3].glob("*/review-loop/scripts"))))
from review_html import display_name, esc, plural  # noqa: E402

CHECKS_GREEN = ("SUCCESS", "none")
CHECKS_FAILING = ("FAILURE", "ERROR")
MERGE_CLEAN = ("CLEAN", "HAS_HOOKS")
REVIEW_OUTSTANDING = ("CHANGES_REQUESTED", "REVIEW_REQUIRED")

SKIP_REASONS = [("draft", "Draft", "Review by URL when you want an early look."),
                ("bot", "Bot authors", ""),
                ("no-key", "No linked issue", "Review by URL to get a guide without Purpose or Coverage.")]
GROUPS = [{"id": "attention", "cls": "attn", "title": "Needs your attention", "color": "var(--block)", "count": "need attention",
           "hint": "New commits since your review, a new message in a thread you started, replied in, or were mentioned in, or blocking findings you haven't dismissed."},
          {"id": "ready", "cls": "ready", "title": "Ready to merge", "color": "var(--met)", "count": "ready",
           "hint": "Checks green, GitHub says it merges cleanly, no changes requested or required review outstanding, no unresolved review threads, and a finished review of the latest commit with no blocking findings you haven't dismissed."},
          {"id": "waiting", "cls": "wait", "title": "Waiting", "color": "var(--nonblock)", "count": "waiting",
           "hint": "Something changed, but nothing is waiting on you.", "after_mine": True},
          {"id": "noissue", "cls": "unchanged", "title": "No linked issue", "color": "var(--other)", "count": "with no linked issue",
           "hint": "No closing reference and no issue-N branch, so the batch lists it without reviewing it. Review by URL to get a guide without Purpose or Coverage."}]
RULE_ROWS = [
    ("Needs your attention", "A new message from someone else in a thread you started, replied in, or were mentioned in. As reviewer: new commits since your review, or blocking findings you haven't dismissed. As author: changes requested, unresolved review threads, failing checks, or conflicts."),
    ("No linked issue", "The PR has no closing reference and no issue-N branch: listed, not reviewed."),
    ("Ready to merge", "Checks green (or none reported), GitHub's merge state is clean, no changes requested and no required review outstanding, no unresolved review threads, and the latest commit has a finished review with no blocking findings you haven't dismissed. A PR whose review failed or hasn't run waits."),
    ("No change", "Nothing above changed since the last run."),
    ("Waiting", "Everything else: waiting on other reviewers or on the author."),
]
GONE = {"words": {"MERGED": "Merged", "CLOSED": "Closed", "OPEN": "No longer asks for your review",
                  "DELETED": "Deleted"},
        "hint": "Merged, closed, or no longer asking for or showing your review."}


def facts(pr):
    """The GitHub listing for a bundle's pr part."""
    return (pr.get("tracker") or {}).get("listing") or {}


def target(pr):
    return (pr.get("branches") or {}).get("to") or "the base branch"


# ---------- the guide ----------

def chips(bundle):
    """(tone, text) pills for the guide header: checks, merge state, review decision, unresolved threads, approvals."""
    pr = bundle["pr"]
    f = facts(pr)
    checks = f.get("checks")
    out = [("met", "Checks passed") if checks == "SUCCESS" else
           ("block", "Checks failing") if checks in CHECKS_FAILING else
           ("other", "Checks running") if checks in ("PENDING", "EXPECTED") else
           ("other", "No checks reported") if checks == "none" else ("other", "Check state unknown")]
    merge = f.get("merge_state")
    out.append({"CLEAN": ("met", "No conflicts · can merge"), "HAS_HOOKS": ("met", "No conflicts · can merge"),
                "DIRTY": ("block", f"Conflicts with {target(pr)}"), "BEHIND": ("nonblock", f"Behind {target(pr)}"),
                "BLOCKED": ("nonblock", "Can't merge yet: branch protection"),
                "UNSTABLE": ("nonblock", "Can merge, but checks aren't green"),
                "DRAFT": ("other", "Draft")}.get(merge, ("other", "Merge state unknown")))
    people = pr.get("reviewers", [])
    approved = [display_name(r["display"]) for r in people if r.get("status") == "APPROVED"]
    changes = [display_name(r["display"]) for r in people if r.get("status") == "CHANGES_REQUESTED"]
    if changes:
        out.append(("block", "Changes requested by " + ", ".join(changes)))
    elif f.get("review_decision") == "REVIEW_REQUIRED":
        out.append(("nonblock", "Review required"))
    unresolved = f.get("unresolved") or 0
    if unresolved:
        out.append(("nonblock", f"{unresolved} unresolved review {plural(unresolved, 'thread')}"))
    you = next((r for r in people if r.get("name") == bundle.get("runner")), None)
    tail = "" if not you else (" · you approved" if you.get("status") == "APPROVED" else " · you haven't approved")
    out.append(("other", ("Approved by " + ", ".join(approved) if approved else "No approvals yet") + tail))
    return out


def issue_header(bundle, issue_url):
    """The header's issue line (HTML): the linked issue and its title; empty without one."""
    keys = bundle["pr"].get("issue_keys") or []
    issues = bundle.get("issue") or []
    if not keys or not issues:
        return ""
    issue = issues[0]
    link = f'<a href="{esc(issue_url(keys[0]))}" class="issue">{esc(keys[0])}</a>'
    return f'<span>Issue {link} {esc(issue.get("title", ""))}</span>'


def subtask_label(bundle, key):
    """GitHub issues have no sub-tasks (spec R14)."""
    return None


# ---------- the index ----------

def index_issue(pr):
    """The index row's issue words: 'issue lead/recipes#41'."""
    keys = pr.pr.get("issue_keys") or []
    return f"issue {keys[0]}" if keys else ""


def ready(pr):
    l = pr.listing
    return (not pr.pr.get("draft") and l.get("checks") in CHECKS_GREEN and l.get("merge_state") in MERGE_CLEAN
            and l.get("review_decision") not in REVIEW_OUTSTANDING and not l.get("unresolved")
            and pr.reviewed() and not pr.blocking)


def index_group(pr):
    """The index group for one PR in the latest run, checked top to bottom (RULE_ROWS)."""
    c, l = pr.changes, pr.listing
    attention = bool(c.get("new_messages_for_you"))
    if pr.role == "reviewer":
        attention = attention or c.get("new_commits") or bool(pr.blocking)
    else:
        attention = attention or l.get("changes_requested") or l.get("review_decision") == "CHANGES_REQUESTED" \
            or (l.get("unresolved") or 0) > 0 or l.get("checks") in CHECKS_FAILING or l.get("merge_state") == "DIRTY"
    if attention:
        return "attention"
    if not pr.pr.get("issue_keys"):
        return "noissue"
    if ready(pr):
        return "ready"
    if (pr.run or {}).get("route") == "skip":
        return "unchanged"
    return "waiting"


def index_chips(pr):
    """(class, text) chips for one index row, in reading order."""
    out, l = pr.change_chips(), pr.listing
    unresolved = l.get("unresolved") or 0
    if unresolved:
        out.append(("c-nb", f"{unresolved} unresolved {plural(unresolved, 'thread')}"))
    out += pr.review_chips()
    if l.get("changes_requested"):
        out.append(("c-block", "Changes requested"))
    if l.get("approvals"):
        out.append(("c-met", f'Approved by {l["approvals"]}'))
    checks = l.get("checks")
    out.append(("c-build", "Checks passed") if checks == "SUCCESS" else ("c-fail", "Checks failing") if checks in CHECKS_FAILING
               else ("c-other", "Checks running") if checks in ("PENDING", "EXPECTED") else ("c-other", "No checks"))
    merge = l.get("merge_state")
    if merge in MERGE_CLEAN:
        out.append(("c-build", "Can merge"))
    elif merge == "DIRTY":
        out.append(("c-fail", f"Conflicts with {target(pr.pr)}"))
    elif merge == "BEHIND":
        out.append(("c-other", f"Behind {target(pr.pr)}"))
    elif merge in ("BLOCKED", "UNSTABLE"):
        out.append(("c-other", "Can't merge yet"))
    return out + pr.size_chips()
