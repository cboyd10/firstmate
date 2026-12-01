"""gh_review_lib: what gh_open_prs and gh_pr_fetch share: github-formats'
gh_cli and gh_threads (found by name from this file's real location), the
GraphQL fields both read on a pull request, its linked issue, and the
inbox item (review-loop CONTRACT.md, The inbox item).

Imported by path, never run.
"""

import pathlib
import re
import sys

sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
SKILLS_ROOT = pathlib.Path(__file__).resolve().parents[3]  # Paths rule 3
sys.path.insert(0, str(next(SKILLS_ROOT.glob("*/github-formats/scripts"))))
import gh_cli  # noqa: E402
import gh_threads  # noqa: E402

GhError = gh_cli.GhError
ISSUE_BRANCH = re.compile(r"issue-(\d+)")
_AUTHOR = "author { __typename login ... on User { name } }"
PR_FIELDS = f"""
      number url title isDraft state updatedAt totalCommentsCount headRefName baseRefName headRefOid
      repository {{ nameWithOwner name }}
      {_AUTHOR}
      reviewDecision mergeStateStatus
      commits(last: 1) {{ nodes {{ commit {{ statusCheckRollup {{ state }} }} }} }}
      closingIssuesReferences(first: 10) {{ nodes {{ number repository {{ nameWithOwner }} }} }}
      reviewRequests(first: 20) {{ nodes {{ requestedReviewer {{ ... on User {{ login name }} }} }} }}
      latestReviews(first: 20) {{ nodes {{ author {{ login ... on User {{ name }} }} state }} }}
      reviewThreads(first: 100) {{ nodes {{ isResolved }} }}"""
person = gh_threads.person


def is_bot(author):
    """GitHub Apps: a Bot author, or a login GitHub writes as name[bot] or app/name."""
    author = author or {}
    login = author.get("login", "")
    return author.get("__typename") == "Bot" or login.endswith("[bot]") or login.startswith("app/")


def linked(node):
    """The linked issues' keys (owner/repo#N), with how they're linked: the closing references,
    else the issue an issue-N head branch names; ([], None) when there's neither."""
    refs = [f'{n["repository"]["nameWithOwner"]}#{n["number"]}'
            for n in (node.get("closingIssuesReferences") or {}).get("nodes") or []]
    if refs:
        return list(dict.fromkeys(refs)), "closing reference"
    m = ISSUE_BRANCH.fullmatch(node.get("headRefName") or "")
    if m:
        return [f'{node["repository"]["nameWithOwner"]}#{m.group(1)}'], "issue-N branch"
    return [], None


def reviewers(node):
    """Requested reviewers (status REQUESTED) and everyone whose latest review counts
    (APPROVED, CHANGES_REQUESTED, COMMENTED, DISMISSED), once each."""
    out = {}
    for n in (node.get("reviewRequests") or {}).get("nodes") or []:
        who = n.get("requestedReviewer") or {}
        if who.get("login"):
            out[who["login"]] = {**person(who), "status": "REQUESTED"}
    for n in (node.get("latestReviews") or {}).get("nodes") or []:
        who = person(n.get("author"))
        out[who["name"]] = {**who, "status": n.get("state")}
    return list(out.values())


def checks(node):
    """The head commit's combined check state: SUCCESS, FAILURE, ERROR, PENDING, EXPECTED, or none."""
    commits = (node.get("commits") or {}).get("nodes") or [{}]
    rollup = (commits[-1].get("commit") or {}).get("statusCheckRollup")
    return (rollup or {}).get("state") or "none"


def listing(node, unresolved=None):
    """The facts gh_review_facts reads for the guide header and the index (run.json listing)."""
    people = reviewers(node)
    if unresolved is None:
        unresolved = sum(1 for t in (node.get("reviewThreads") or {}).get("nodes") or [] if not t.get("isResolved"))
    return {"checks": checks(node), "merge_state": node.get("mergeStateStatus") or "UNKNOWN",
            "review_decision": node.get("reviewDecision"), "unresolved": unresolved,
            "approvals": sum(1 for r in people if r["status"] == "APPROVED"),
            "changes_requested": any(r["status"] == "CHANGES_REQUESTED" for r in people)}


def item(node, role, unresolved=None):
    """One inbox item, the fields a PR bundle's pr part shares with it."""
    repo = node["repository"]
    keys, _ = linked(node)
    return {
        "role": role,
        "url": node["url"],
        "repo": repo["name"],
        "repo_path": repo["nameWithOwner"],
        "id": node["number"],
        "title": node["title"],
        "issue_keys": keys,
        "author": person(node.get("author")),
        "bot": is_bot(node.get("author")),
        "draft": bool(node.get("isDraft")),
        "branches": {"from": node["headRefName"], "to": node["baseRefName"]},
        "head_commit": node.get("headRefOid") or "",
        "updated": node.get("updatedAt"),
        "comment_count": node.get("totalCommentsCount") or 0,
        "reviewers": reviewers(node),
        "tracker": {"state": node.get("state"), "listing": listing(node, unresolved)},
    }
