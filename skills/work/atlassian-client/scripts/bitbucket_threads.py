"""
bitbucket_threads: a Bitbucket pull request's comment threads in the one
thread shape every review tracker writes (review-loop CONTRACT.md, The PR
bundle: THREAD), read from its activities.

  threads(activities)   [THREAD], oldest first: one per comment that opened
                        a thread, its replies nested under its one message
  message(comment)      one MESSAGE with its replies
  count(threads)        every message across the threads
  open_tasks(threads)   open threads marked as tasks

A BLOCKER comment (a Bitbucket task) is `task: true`; the anchor's file type
FROM (the old side of the diff) is `side: "old"`; an orphaned anchor (the
line changed since) keeps `orphaned: true`. Ids are strings.

As a module only: review-bitbucket-pr's bitbucket_pr_fetch calls it.
Standard library only; no network (the caller fetched the activities).
"""

import datetime


def iso(millis):
    if not millis:
        return None
    return datetime.datetime.fromtimestamp(millis / 1000).isoformat(timespec="minutes")


def person(user):
    user = user or {}
    return {"name": user.get("name") or user.get("slug") or "", "display": user.get("displayName") or ""}


def message(comment):
    author = person(comment.get("author"))
    return {
        "id": str(comment["id"]),
        "author": {"name": author["name"], "display": author["display"] or "Unknown"},
        "at": iso(comment.get("createdDate")),
        "text": comment.get("text") or "",
        "replies": [message(reply) for reply in comment.get("comments") or []],
    }


def threads(activities):
    out = []
    for activity in activities:
        if activity.get("action") != "COMMENTED" or activity.get("commentAction") not in (None, "ADDED"):
            continue
        comment = activity.get("comment") or {}
        anchor = activity.get("commentAnchor") or comment.get("anchor") or {}
        out.append((comment.get("createdDate") or 0, {
            "id": str(comment["id"]),
            "state": (comment.get("state") or "OPEN").lower(),
            "kind": "inline" if anchor.get("path") else "general",
            "file": anchor.get("path"),
            "line": anchor.get("line"),
            "side": "old" if anchor.get("fileType") == "FROM" else "new",
            "orphaned": bool(anchor.get("orphaned", False)),
            "task": (comment.get("severity") or "NORMAL") == "BLOCKER",
            "messages": [message(comment)],
        }))
    out.sort(key=lambda pair: pair[0])
    return [t for _, t in out]


def _count(m):
    return 1 + sum(_count(r) for r in m.get("replies", []))


def count(found):
    return sum(_count(m) for t in found for m in t["messages"])


def open_tasks(found):
    return sum(1 for t in found if t["task"] and t["state"] == "open")
