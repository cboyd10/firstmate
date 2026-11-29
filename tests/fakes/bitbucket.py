"""A fake Bitbucket for script tests: stands in for firstmate_http's Bitbucket
client, with the same shape: get, pages, runner, summary,
calls, base_url, username.

It holds raw Bitbucket Server JSON built by the add_* helpers and answers the
GETs bitbucket_open_prs, bitbucket_pr_fetch, and review_intake send: the
inbox, one PR, its activities, changes, diff, and merge check, a commit's
build status, and whoami. `get` pages the way Bitbucket does (start, limit,
isLastPage, nextPageStart, with the server capping limit at `max_page`), and
`pages` is the real Client.pages, so paging is exercised, not faked.
Anything else, including any non-GET, fails the test.
"""

import re
import threading

import support  # noqa: F401
import firstmate_http

PR_PATH = re.compile(r"^rest/api/latest/projects/([^/]+)/repos/([^/]+)/pull-requests/(\d+)(?:/(\w+))?$")
BUILD_PATH = re.compile(r"^rest/build-status/1\.0/commits/(\w+)$")
DAY_MS = 24 * 3600 * 1000


def user(name, display=None):
    return {"name": name, "displayName": display or name.title()}


def lines(*rows):
    """Diff segments from (type, old, new, text) rows; consecutive rows of one type share a segment."""
    segments = []
    for kind, old, new, text in rows:
        if not segments or segments[-1]["type"] != kind:
            segments.append({"type": kind, "lines": []})
        segments[-1]["lines"].append({"source": old, "destination": new, "line": text})
    return segments


class FakeBitbucket:
    def __init__(self, base_url="https://bitbucket.test", username="me", max_page=1000):
        self.base_url = base_url
        self.header_user = username  # what X-AUSERNAME carries on every response
        self.username = None
        self.max_page = max_page
        self.calls = 0
        self.requests = []           # (path, params) of every GET
        self.prs = {}                # (project, repo, id) -> raw PR
        self.inbox = {"REVIEWER": [], "AUTHOR": []}
        self.activities, self.changes, self.diffs, self.merges = {}, {}, {}, {}
        self.builds = {}             # commit -> [build]
        self.errors = {}             # path -> HTTP status to raise
        self._lock = threading.Lock()

    # ---------- building ----------

    def add_pr(self, project="FAC", repo="roombook", id=412, title="FAC-100 Room holds", author="pat",
               role="REVIEWER", head="a1b2c3d4e5f6", draft=False, state="OPEN", description="",
               from_branch="feature/FAC-100", to_branch="develop", reviewers=(), updated=1_700_000_000_000,
               comment_count=None, open_task_count=None, closed=None):
        """One PR; role REVIEWER or AUTHOR puts it in that inbox (None: in neither).
        reviewers: (name, status) pairs. Counts left None are absent from properties."""
        key = (project, repo, id)
        props = {}
        if comment_count is not None:
            props["commentCount"] = comment_count
        if open_task_count is not None:
            props["openTaskCount"] = open_task_count
        repository = {"slug": repo, "project": {"key": project}}
        self.prs[key] = {
            "id": id, "title": title, "description": description, "state": state, "draft": draft,
            "updatedDate": updated, "closedDate": closed,
            "author": {"user": user(author)},
            "fromRef": {"displayId": from_branch, "latestCommit": head, "repository": repository},
            "toRef": {"displayId": to_branch, "repository": repository},
            "reviewers": [{"user": user(name), "status": status} for name, status in reviewers],
            "properties": props,
            "links": {"self": [{"href": self.url(project, repo, id)}]},
        }
        if role:
            self.inbox[role].append(key)
        self.activities.setdefault(key, [])
        self.changes.setdefault(key, [])
        self.diffs.setdefault(key, {"diffs": [], "truncated": False})
        self.merges.setdefault(key, {"canMerge": True, "conflicted": False, "vetoes": []})
        return key

    def url(self, project="FAC", repo="roombook", id=412):
        return f"{self.base_url}/projects/{project}/repos/{repo}/pull-requests/{id}"

    def comment(self, id, text, author="sam", created=1_700_000_000_000, severity="NORMAL", state="OPEN",
                replies=()):
        """A raw comment; replies are other comment() results."""
        return {"id": id, "text": text, "author": user(author), "createdDate": created,
                "severity": severity, "state": state, "comments": list(replies)}

    def add_thread(self, pr, comment, path=None, line=None, line_type="ADDED", file_type="TO",
                   orphaned=False, action="COMMENTED", comment_action="ADDED"):
        activity = {"action": action, "commentAction": comment_action, "comment": comment}
        if path:
            activity["commentAnchor"] = {"path": path, "line": line, "lineType": line_type,
                                         "fileType": file_type, "orphaned": orphaned}
        self.activities[pr].append(activity)
        return comment

    def add_file(self, pr, path, type="MODIFY", src_path=None, hunks=(), binary=False, truncated=False):
        """A changed file; hunks are (old_start, new_start, segments) or dicts of raw hunk fields."""
        self.changes[pr].append({"path": {"toString": path},
                                 "srcPath": {"toString": src_path} if src_path else None, "type": type})
        raw = []
        for hunk in hunks:
            if isinstance(hunk, dict):
                raw.append(hunk)
                continue
            old_start, new_start, segments = hunk
            rows = [l for s in segments for l in s["lines"]]
            raw.append({"sourceLine": old_start, "destinationLine": new_start,
                        "sourceSpan": sum(1 for l in rows if l["source"] is not None),
                        "destinationSpan": sum(1 for l in rows if l["destination"] is not None),
                        "truncated": False, "segments": segments})
        self.diffs[pr]["diffs"].append({
            "source": None if type == "ADD" else {"toString": src_path or path},
            "destination": None if type == "DELETE" else {"toString": path},
            "binary": binary, "truncated": truncated, "hunks": raw})

    def add_build(self, commit, state, added=1_700_000_000_000, url="https://ci.test/1"):
        self.builds.setdefault(commit, []).append({"state": state, "dateAdded": added, "url": url})

    def fail(self, path, status):
        """Make GETs of this path (no leading slash, no query) raise HttpError(status)."""
        self.errors[path] = status

    def pr_path(self, pr, part=None):
        project, repo, id = pr
        return f"rest/api/latest/projects/{project}/repos/{repo}/pull-requests/{id}" + (f"/{part}" if part else "")

    # ---------- the Client shape ----------

    def get(self, path, params=None, raw=False):
        path = path.lstrip("/")
        if path.startswith("http"):
            if not path.startswith(self.base_url + "/"):
                raise AssertionError(f"FakeBitbucket got a GET for another host: {path}")
            path = path[len(self.base_url) + 1:]
        params = dict(params or {})
        with self._lock:
            self.calls += 1
            self.requests.append((path, params))
        if path in self.errors:
            raise firstmate_http.HttpError(self.errors[path], f"{self.base_url}/{path}")
        result = self._answer(path, params, raw)
        if self.username is None:
            self.username = self.header_user
        return result

    pages = firstmate_http.Client.pages

    def post(self, path, body):
        raise AssertionError(f"FakeBitbucket got a POST {path}")

    def runner(self):
        if self.username is None:
            self.username = self.get("plugins/servlet/applinks/whoami", raw=True).strip() or None
        return self.username

    def summary(self):
        return f"{self.calls} bitbucket calls in 0.0s"

    # ---------- routes ----------

    def _page(self, values, params):
        start = int(params.get("start", 0))
        size = min(int(params.get("limit", 25)), self.max_page)
        page = {"values": values[start:start + size], "start": start, "isLastPage": start + size >= len(values)}
        if not page["isLastPage"]:
            page["nextPageStart"] = start + size
        return page

    def _answer(self, path, params, raw):
        if path == "plugins/servlet/applinks/whoami":
            return (self.header_user or "") + "\n"
        if path == "rest/api/latest/inbox/pull-requests":
            role = params.get("role")
            if role not in self.inbox:
                raise AssertionError(f"FakeBitbucket inbox needs role REVIEWER or AUTHOR, got {role!r}")
            return self._page([self.prs[k] for k in self.inbox[role]], params)
        build = BUILD_PATH.match(path)
        if build:
            return self._page(self.builds.get(build.group(1), []), params)
        match = PR_PATH.match(path)
        if not match:
            raise AssertionError(f"FakeBitbucket has no route for GET {path}")
        key = (match.group(1), match.group(2), int(match.group(3)))
        if key not in self.prs:
            raise firstmate_http.HttpError(404, f"{self.base_url}/{path}")
        part = match.group(4)
        if part is None:
            return self.prs[key]
        if part == "activities":
            return self._page(self.activities[key], params)
        if part == "changes":
            return self._page(self.changes[key], params)
        if part == "diff":
            return self.diffs[key]
        if part == "merge":
            return self.merges[key]
        raise AssertionError(f"FakeBitbucket has no route for GET {path}")
