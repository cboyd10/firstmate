"""review_bundle: the PR BUNDLE every review-loop script reads (CONTRACT.md, The
PR bundle): load one with the aliases an archive written before review-loop
needs, walk a thread's messages, and check a bundle a connector's fetch
printed.

Nothing is rewritten on disk (spec R7): an old bundle.json or review.json is
read through load() or review_aliases() each time.

As a module only.
"""

import json
import pathlib

# The PR fields the loop reads; anything else an old bundle carries at the top
# of "pr" is the tracker's and moves under pr.tracker, where only the facts
# module reads it.
PR_FIELDS = ("id", "url", "title", "description", "repo", "repo_path", "author", "draft", "branches",
             "head_commit", "updated", "comment_count", "issue_keys", "reviewers", "files", "threads",
             "tracker", "clone", "diff_truncated", "role")
THREAD_STATES = ("open", "resolved")
THREAD_KINDS = ("inline", "general")
LINE_TYPES = ("ADDED", "REMOVED", "CONTEXT")


def read(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text())
    except (OSError, ValueError):
        return default


# ---------- threads ----------

def messages(thread):
    """Every message of a thread in reading order: each message, then its replies."""
    out = []

    def walk(m):
        out.append(m)
        for r in m.get("replies", []):
            walk(r)
    for m in thread.get("messages", []):
        walk(m)
    return out


def first(thread):
    """The message that opened the thread."""
    return (thread.get("messages") or [{}])[0]


def tid(value):
    """Thread and message ids compare as strings: an old state.json holds numbers."""
    return str(value)


# ---------- aliases for archives written before review-loop ----------

def _old_message(m):
    return {"id": tid(m["id"]), "author": {"name": m.get("author_name") or "", "display": m.get("author") or "Unknown"},
            "at": m.get("created"), "text": m.get("text") or "",
            "replies": [_old_message(r) for r in m.get("replies", [])]}


def _old_thread(t):
    return {"id": tid(t["id"]), "state": (t.get("state") or "OPEN").lower(),
            "kind": "inline" if t.get("file") else "general", "file": t.get("file"), "line": t.get("line"),
            "side": "old" if t.get("file_type") == "FROM" else "new", "orphaned": bool(t.get("orphaned")),
            "task": t.get("kind") == "task" or t.get("severity") == "BLOCKER",
            "messages": [_old_message(t)]}


def pr_aliases(pr):
    """An old PR part in the neutral shape: jira_keys as issue_keys, from_branch and
    to_branch as branches, project and repo as repo_path, threads as THREADs, and every
    other field the loop doesn't read under tracker."""
    if not pr or "branches" in pr:
        return pr
    out = {k: pr[k] for k in PR_FIELDS if k in pr}
    out["issue_keys"] = pr.get("jira_keys") or []
    out["branches"] = {"from": pr.get("from_branch"), "to": pr.get("to_branch")}
    if pr.get("project") and pr.get("repo"):
        out["repo_path"] = f"{pr['project']}/{pr['repo']}"
    out["threads"] = [t if "messages" in t else _old_thread(t) for t in pr.get("threads", [])]
    out["tracker"] = {k: v for k, v in pr.items()
                      if k not in PR_FIELDS and k not in ("jira_keys", "from_branch", "to_branch")}
    return out


def bundle_aliases(bundle):
    """An old bundle in the neutral shape: jira as issue, the PR part through pr_aliases."""
    if bundle is None:
        return None
    out = dict(bundle)
    if "issue" not in out and "jira" in out:
        out["issue"] = out.pop("jira")
    out.pop("source", None)
    out.pop("jira_base_url", None)
    out["pr"] = pr_aliases(out.get("pr"))
    return out


def review_aliases(review):
    """review.json with a criterion's old `jira` field read as `subtask` (D7)."""
    if not review:
        return review
    for c in review.get("criteria", []) if isinstance(review.get("criteria"), list) else []:
        if isinstance(c, dict) and "jira" in c and "subtask" not in c:
            c["subtask"] = c.pop("jira")
    return review


def load(folder):
    """A folder's bundle.json in the neutral shape, or None when it has none."""
    return bundle_aliases(read(pathlib.Path(folder) / "bundle.json"))


# ---------- checks on what a connector's fetch printed ----------

def problems(bundle):
    """What's wrong with a fetch's {"runner", "pr", "issue"} against CONTRACT.md."""
    p = []
    pr = (bundle or {}).get("pr")
    if not isinstance(pr, dict):
        return ["pr: missing"]
    for key in ("id", "url", "title", "repo", "repo_path", "author", "branches", "head_commit", "files", "threads"):
        if key not in pr:
            p.append(f"pr.{key}: missing")
    for key in ("issue_keys", "files", "threads"):
        if not isinstance(pr.get(key, []), list):
            p.append(f"pr.{key}: expected a list")
    if not isinstance(bundle.get("issue", []), list):
        p.append("issue: expected a list")
    if p:
        return p
    for i, f in enumerate(pr.get("files", [])):
        for j, h in enumerate(f.get("hunks", [])):
            for k, line in enumerate(h.get("lines", [])):
                if line.get("type") not in LINE_TYPES:
                    p.append(f"pr.files[{i}].hunks[{j}].lines[{k}].type: {line.get('type')!r} is not one of {', '.join(LINE_TYPES)}")
    for i, t in enumerate(pr.get("threads", [])):
        p += [f"pr.threads[{i}].{x}" for x in thread_problems(t)] if isinstance(t, dict) else [f"pr.threads[{i}]: expected an object"]
    return p


def thread_problems(t):
    p = []
    if not isinstance(t.get("id"), str):
        p.append("id: expected a string")
    if t.get("state") not in THREAD_STATES:
        p.append(f"state: {t.get('state')!r} is not one of {', '.join(THREAD_STATES)}")
    if t.get("kind") not in THREAD_KINDS:
        p.append(f"kind: {t.get('kind')!r} is not one of {', '.join(THREAD_KINDS)}")
    if t.get("kind") == "inline" and not t.get("file"):
        p.append("file: an inline thread names its file")
    if t.get("side", "new") not in ("old", "new"):
        p.append(f"side: {t.get('side')!r} is not old or new")
    if not t.get("messages"):
        p.append("messages: a thread has at least one message")
    for m in messages(t):
        if not isinstance(m.get("id"), str) or not isinstance(m.get("author"), dict):
            p.append(f"messages: {m.get('id')!r} needs a string id and an author object")
    return p
