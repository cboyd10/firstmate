"""gh_threads: a GitHub pull request's comments as review-loop's THREADs (its
CONTRACT.md, The PR bundle), read once for every personal skill that needs
them (review-github-pr's fetch, pickup-github-issue's feedback).

    FIELDS                        the GraphQL selection on a pullRequest that parse() reads
    fetch(repo, number, cwd=None, run=gh_cli.gh) -> [THREAD], one GraphQL call
    parse(pull_request)           -> [THREAD] from a pullRequest node that selected FIELDS
    person(author)                -> {"name": login, "display": name or login}
    iso(text)                     -> "YYYY-MM-DDTHH:MM" local time from GitHub's UTC time
    count(threads), unresolved(threads)

A review thread is an `inline` THREAD: resolved or open as GitHub marks it,
`orphaned` when GitHub calls it outdated, `side` old on the diff's LEFT,
its first comment with the rest as replies. A top-level PR comment, and a
submitted review's body when it has text, is a `general` THREAD of one
message, always open (GitHub can't resolve them). No THREAD is a `task`.
Oldest first. Reads the first 100 threads, 100 comments each, 100 PR
comments, and 100 reviews.

Imported by path, never run.
"""

import datetime
import pathlib
import sys

sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import gh_cli  # noqa: E402

_AUTHOR = "author { login ... on User { name } }"
FIELDS = f"""
      reviewThreads(first: 100) {{ nodes {{ id isResolved isOutdated path line originalLine diffSide
        comments(first: 100) {{ nodes {{ id {_AUTHOR} createdAt body }} }} }} }}
      comments(first: 100) {{ nodes {{ id {_AUTHOR} createdAt body }} }}
      reviews(first: 100) {{ nodes {{ id {_AUTHOR} submittedAt body state }} }}"""
QUERY = ("query($owner: String!, $name: String!, $number: Int!) {\n"
         "  repository(owner: $owner, name: $name) {\n    pullRequest(number: $number) {" + FIELDS + "\n    }\n  }\n}")


def person(author):
    """A deleted account comes back as null: GitHub shows it as ghost."""
    author = author or {"login": "ghost"}
    return {"name": author.get("login", ""), "display": author.get("name") or author.get("login", "")}


def iso(text):
    if not text:
        return None
    moment = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
    return moment.astimezone().strftime("%Y-%m-%dT%H:%M")


def message(node, at="createdAt"):
    return {"id": str(node["id"]), "author": person(node.get("author")), "at": iso(node.get(at)),
            "text": node.get("body") or "", "replies": []}


def review_thread(node):
    comments = [message(c) for c in (node.get("comments") or {}).get("nodes") or []]
    if not comments:
        return None
    first = {**comments[0], "replies": comments[1:]}
    return {"id": str(node["id"]), "state": "resolved" if node.get("isResolved") else "open",
            "kind": "inline" if node.get("path") else "general", "file": node.get("path"),
            "line": node.get("line") or node.get("originalLine"),
            "side": "old" if node.get("diffSide") == "LEFT" else "new",
            "orphaned": bool(node.get("isOutdated")), "task": False, "messages": [first]}


def general_thread(msg):
    return {"id": msg["id"], "state": "open", "kind": "general", "file": None, "line": None, "side": "new",
            "orphaned": False, "task": False, "messages": [msg]}


def parse(pull_request):
    """Every thread on one pullRequest node, oldest first."""
    pr = pull_request or {}
    found = [t for t in (review_thread(n) for n in (pr.get("reviewThreads") or {}).get("nodes") or []) if t]
    found += [general_thread(message(c)) for c in (pr.get("comments") or {}).get("nodes") or []]
    found += [general_thread(message(r, at="submittedAt")) for r in (pr.get("reviews") or {}).get("nodes") or []
              if (r.get("body") or "").strip()]
    return sorted(found, key=lambda t: t["messages"][0]["at"] or "")


def fetch(repo, number, cwd=None, run=None):
    """[THREAD] for owner/repo's pull request number, from one GraphQL call."""
    owner, name = repo.split("/", 1)
    data = (run or gh_cli.gh)("api", "graphql", "-f", f"query={QUERY}", "-F", f"owner={owner}", "-F", f"name={name}",
                              "-F", f"number={number}", cwd=cwd, json_out=True)
    return parse(((data.get("data") or {}).get("repository") or {}).get("pullRequest"))


def walk(thread):
    """A thread's messages in reading order, replies included."""
    out = []

    def go(m):
        out.append(m)
        for r in m.get("replies", []):
            go(r)
    for m in thread.get("messages", []):
        go(m)
    return out


def count(threads):
    return sum(len(walk(t)) for t in threads)


def unresolved(threads):
    """Open review threads: what GitHub counts as unresolved conversations."""
    return sum(1 for t in threads if t["kind"] == "inline" and t["state"] == "open")
