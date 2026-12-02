"""A fake Jira for script tests: stands in for firstmate_http's Jira client.

It answers the search POST jira_fetch sends, evaluating the three JQL shapes
jira_fetch builds (`key in (...)`, `parent in (...)`, `"Epic Link" = E`), each
with an optional `AND updated >= "-Nm"`, and jira_intake's deferred search
(`project = P AND labels = L AND status not in ("S", ...)`). The updated filter is ignored, so a
delta search returns every match: a superset, which a correct sync handles.
For team_board it also answers `rest/api/2/myself`, `rest/api/2/project`
(lead expanded), the open-work search (`(project in (P, ...)[ AND project
!= X]) AND issuetype in ("T", ...) AND status != Resolved`), and a search's
`expand: ["changelog"]`; every served issue carries Jira's `subtasks` field.
Anything else fails the test.
"""

import copy
import re

import support  # noqa: F401
import firstmate_http

EPIC_LINK_FIELD = "customfield_10606"
SUBTASK_TYPES = {"Acceptance Criteria", "Technical Task", "Defect", "Sub-task"}
_JQL = re.compile(
    r'^(?:(?P<field>key|parent) in \((?P<keys>[^)]*)\)|"Epic Link" = (?P<epic>\S+))'
    r'(?: AND updated >= "-\d+m")? ORDER BY key$')
_LABEL_JQL = re.compile(
    r'^project = (?P<project>[A-Z][A-Z0-9]*) AND labels = (?P<label>\S+)'
    r' AND status not in \((?P<statuses>[^)]*)\) ORDER BY key$')
_OPEN_WORK_JQL = re.compile(
    r'^\(project in \((?P<projects>[^)]*)\)(?: AND project != (?P<not_project>[A-Z][A-Z0-9]*))?\)'
    r' AND issuetype in \((?P<types>[^)]*)\) AND status != Resolved ORDER BY key$')


class FakeJira:
    def __init__(self, base_url="https://jira.test"):
        self.base_url = base_url
        self.calls = 0
        self.issues = {}
        self.searches = []
        self.fail = None  # set to an exception to make every call raise it
        self.me = "me"
        self.projects = []  # [{"key": K, "lead": {"name": N}}]

    def add(self, key, type="User Story", status="Ready For Development", summary="", epic=None,
            parent=None, estimate_hours=None, description="", attachments=(), labels=(),
            assignee=None, created="2026-11-02T09:00:00.000+0000", history=()):
        """history: (when, from status, to status) changes, oldest first."""
        self.issues[key] = {
            "key": key,
            "fields": {
                "summary": summary or key,
                "issuetype": {"name": type, "subtask": type in SUBTASK_TYPES},
                "status": {"name": status},
                "parent": {"key": parent} if parent else None,
                "description": description,
                "issuelinks": [],
                "timeoriginalestimate": None if estimate_hours is None else int(estimate_hours * 3600),
                "attachment": [{"filename": name} for name in attachments],
                "labels": list(labels),
                EPIC_LINK_FIELD: epic,
                "assignee": {"displayName": assignee, "name": assignee.lower()} if assignee else None,
                "created": created,
            },
            "changelog": {"histories": [
                {"created": when, "items": [{"field": "status", "fromString": old, "toString": new}]}
                for when, old, new in history]},
        }
        return self

    def lead(self, project, name):
        self.projects.append({"key": project, "lead": {"name": name}})
        return self

    def _served(self, issue, changelog):
        """A copy of the stored issue as Jira returns it: with `subtasks`, and the changelog only when asked."""
        out = copy.deepcopy(issue)
        out["fields"]["subtasks"] = [
            {"key": i["key"], "fields": {k: i["fields"][k] for k in ("summary", "status", "issuetype")}}
            for i in sorted(self.issues.values(), key=lambda i: int(i["key"].split("-")[1]))
            if i["fields"]["parent"] and i["fields"]["parent"]["key"] == issue["key"]]
        if not changelog:
            out.pop("changelog", None)
        return out

    def post(self, path, body):
        self.calls += 1
        if self.fail:
            raise self.fail
        if path != "rest/api/2/search":
            raise AssertionError(f"FakeJira got an unexpected POST {path}")
        jql = body["jql"]
        self.searches.append(jql)
        match = _JQL.match(jql)
        label_match = _LABEL_JQL.match(jql)
        open_match = _OPEN_WORK_JQL.match(jql)
        if not match and not label_match and not open_match:
            raise AssertionError(f"FakeJira can't evaluate JQL: {jql}")
        if open_match:
            projects = {p.strip().strip('"') for p in open_match["projects"].split(",")} - {open_match["not_project"]}
            types = {t.strip().strip('"').lower() for t in open_match["types"].split(",")}
            found = [i for i in self.issues.values()
                     if i["key"].split("-")[0] in projects
                     and i["fields"]["issuetype"]["name"].lower() in types
                     and i["fields"]["status"]["name"] != "Resolved"]
        elif label_match:
            skip = {s.strip().strip('"') for s in label_match["statuses"].split(",")}
            found = [i for i in self.issues.values()
                     if i["key"].split("-")[0] == label_match["project"]
                     and label_match["label"] in i["fields"]["labels"]
                     and i["fields"]["status"]["name"] not in skip]
        elif match["epic"]:
            found = [i for i in self.issues.values() if i["fields"][EPIC_LINK_FIELD] == match["epic"]]
        else:
            keys = {k.strip() for k in match["keys"].split(",")}
            if match["field"] == "key":
                found = [i for i in self.issues.values() if i["key"] in keys]
            else:
                found = [i for i in self.issues.values()
                         if i["fields"]["parent"] and i["fields"]["parent"]["key"] in keys]
        found.sort(key=lambda i: (i["key"].split("-")[0], int(i["key"].split("-")[1])))
        start, size = body.get("startAt", 0), body.get("maxResults", 50)
        changelog = "changelog" in (body.get("expand") or [])
        return {"issues": [self._served(i, changelog) for i in found[start:start + size]], "total": len(found)}

    def get(self, path, params=None, raw=False):
        self.calls += 1
        if self.fail:
            raise self.fail
        if path == "rest/api/2/myself":
            return {"name": self.me, "key": self.me}
        if path == "rest/api/2/project" and (params or {}).get("expand") == "lead":
            return copy.deepcopy(self.projects)
        raise AssertionError(f"FakeJira got an unexpected GET {path}")

    def summary(self):
        return f"{self.calls} jira calls in 0.0s"


def unreachable():
    """An error the scripts treat as Jira being unreachable."""
    return firstmate_http.HttpError(503, "https://jira.test/rest/api/2/search")
