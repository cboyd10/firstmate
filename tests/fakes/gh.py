"""A fake `gh` on PATH for the GitHub connectors' script tests: a small simulated GitHub kept in a JSON file, so gh_release's
writes are what gh_intake reads back, and a pickup's pull request is what its next command reads.

It answers only the commands gh_release, gh_intake, gh_pickup_start, gh_pickup_pr, gh_debug_intake, and
review-github-pr's scripts run, records every call,
and fails (exit 99) on anything else, so a script that starts running a new
command fails its test until the fake learns it on purpose.

    fake = FakeGh(tmp_dir)
    fake.add_repo("lead/recipes")
    fake.add_issue("lead/recipes", 12, "Add the filter bar", milestone="004-archive")
    fake.add_issue("lead/recipes", 41, "Archive fails", assignees=["ann"], issue_type="Bug",
                   comments=[{"author": "ann", "at": "2026-11-30T10:02:00Z", "body": "Seen twice."}])
    subprocess.run([...], env=fake.env)
    fake.calls      # every argv, in order
    fake.issue("lead/recipes", 41)
    fake.add_pr("lead/recipes", 57, head="issue-12")      # a pull request; .pr(repo, n) reads it back
    fake.add_pr("ann/tools", 8, head="fix", author="ann", review_requests=["lead"], diff=DIFF)  # a PR to review
"""

import fcntl
import json
import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve()


class FakeGh:
    def __init__(self, folder, user="lead"):
        self.folder = pathlib.Path(folder)
        self.bin = self.folder / "bin"
        self.bin.mkdir(parents=True, exist_ok=True)
        self.path = self.folder / "gh-state.json"
        script = self.bin / "gh"
        script.write_text(f"#!/bin/sh\nexec {sys.executable} {HERE} {self.path} \"$@\"\n")
        script.chmod(0o755)
        self._save({"user": user, "signed_in": True, "repos": {}, "calls": [], "next_id": 9000})

    # -- setup

    def _load(self):
        return json.loads(self.path.read_text())

    def _save(self, state):
        self.path.write_text(json.dumps(state, indent=1))

    def update(self, change):
        state = self._load()
        change(state)
        self._save(state)

    def add_repo(self, name, owner=None, permission="ADMIN", native_blocking=True, labels=()):
        def change(s):
            s["repos"][name] = {"owner": owner or name.split("/")[0], "permission": permission,
                                "native_blocking": native_blocking, "labels": list(labels),
                                "milestones": [], "issues": {}, "prs": {}, "next": 1}
        self.update(change)
        return self

    def add_milestone(self, repo, title, state="open"):
        def change(s):
            ms = s["repos"][repo]["milestones"]
            ms.append({"number": len(ms) + 1, "title": title, "state": state})
        self.update(change)
        return self

    def add_issue(self, repo, number, title, body="", state="OPEN", reason=None, milestone=None,
                  labels=(), prs=(), branches=(), blocked_by=(), assignees=(), comments=(), issue_type=None):
        def change(s):
            r = s["repos"][repo]
            s["next_id"] += 1
            r["issues"][str(number)] = {
                "id": s["next_id"], "number": number, "title": title, "body": body, "state": state,
                "stateReason": reason, "milestone": milestone, "labels": list(labels),
                "prs": [dict(p) for p in prs], "branches": list(branches), "blocked_by": list(blocked_by),
                "assignees": list(assignees), "comments": [dict(c) for c in comments], "issue_type": issue_type}
            r["next"] = max(r["next"], number + 1)
            if milestone and not any(m["title"] == milestone for m in r["milestones"]):
                r["milestones"].append({"number": len(r["milestones"]) + 1, "title": milestone, "state": "open"})
        self.update(change)
        return self

    def add_pr(self, repo, number, head, base="main", title="", draft=False, state="OPEN", checks=None, threads=(),
               author=None, body="", head_oid=None, updated="2026-11-30T09:00:00Z", merge_state="CLEAN",
               review_decision=None, review_requests=(), reviews=(), comments=(), closing=(), diff="", files=(),
               closed_at=None):
        """checks: None (no checks reported) or [{"name", "state": pass|fail|pending, "url"}].
        threads: [{"id", "path", "line", "isResolved", "comments": [{"author", "body", "id"?, "at"?}],
        "isOutdated"?, "diffSide"?, "originalLine"?}]. author: a login (default the signed-in user);
        "app/name" is a bot. reviews: [{"author", "state", "body"?, "at"?}]; comments: [{"author", "body",
        "id"?, "at"?}]; closing: ["owner/repo#N"]; diff: what `gh pr diff` prints (None: too large);
        files: [{"path", "changeType"}]."""
        def change(s):
            r = s["repos"][repo]
            r["prs"][str(number)] = {"number": number, "head": head, "base": base, "title": title, "body": body,
                                     "draft": draft, "state": state, "checks": checks, "threads": list(threads),
                                     "author": author or s["user"], "head_oid": head_oid or f"{head}-oid",
                                     "updated": updated, "merge_state": merge_state, "review_decision": review_decision,
                                     "review_requests": list(review_requests), "reviews": list(reviews),
                                     "comments": list(comments), "closing": list(closing), "diff": diff,
                                     "files": list(files), "closed_at": closed_at}
            r["next"] = max(r["next"], number + 1)
        self.update(change)
        return self

    def pr(self, repo, number):
        return self._load()["repos"][repo]["prs"].get(str(number))

    def update_pr(self, repo, number, **fields):
        self.update(lambda s: s["repos"][repo]["prs"][str(number)].update(fields))

    # -- reading back

    @property
    def env(self):
        env = dict(os.environ)
        env["PATH"] = f"{self.bin}{os.pathsep}{env.get('PATH', '')}"
        return env

    @property
    def calls(self):
        return self._load()["calls"]

    def issue(self, repo, number):
        return self._load()["repos"][repo]["issues"].get(str(number))

    def repo(self, name):
        return self._load()["repos"][name]


# ---------------------------------------------------------------- the fake command

def _opts(args, multi=("--label", "--add-label", "--remove-label", "-F", "-f")):
    """(positionals, {flag: value or [values]}) for gh-style args."""
    pos, opts, i = [], {}, 0
    while i < len(args):
        a = args[i]
        if a.startswith("-") and i + 1 < len(args) and a not in ("--paginate", "--draft", "--squash", "--delete-branch",
                                                                  "--watch"):
            if a in multi:
                opts.setdefault(a, []).append(args[i + 1])
            else:
                opts[a] = args[i + 1]
            i += 2
        else:
            pos.append(a)
            i += 1
    return pos, opts


class Fail(Exception):
    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


def _issue_node(repo_name, issue, fields=True):
    return {
        "number": issue["number"], "title": issue["title"], "state": issue["state"],
        "stateReason": issue["stateReason"], "body": issue["body"],
        "url": f"https://github.com/{repo_name}/issues/{issue['number']}",
        "milestone": {"title": issue["milestone"]} if issue["milestone"] else None,
        "labels": {"nodes": [{"name": l} for l in issue["labels"]]},
        "closedByPullRequestsReferences": {"nodes": issue["prs"]},
        "linkedBranches": {"nodes": [{"ref": {"name": b}} for b in issue["branches"]]},
        "issueType": {"name": issue["issue_type"]} if issue.get("issue_type") else None,
        "assignees": {"nodes": [{"login": a, "name": a.title()} for a in issue.get("assignees", [])]},
        "comments": {"nodes": [{"author": {"login": c["author"]}, "createdAt": c["at"], "body": c["body"]}
                               for c in issue.get("comments", [])]},
        "blockedBy": {"nodes": [{"number": int(b.split("#")[1]),
                                 "repository": {"nameWithOwner": b.split("#")[0]}} for b in issue["blocked_by"]]},
    }


def run(state, args):
    repos = state["repos"]

    def repo_of(name):
        if name not in repos:
            raise Fail(f"GraphQL: Could not resolve to a Repository with the name '{name}'.")
        return repos[name]

    if args[:2] == ["auth", "status"]:
        if not state["signed_in"]:
            raise Fail("You are not logged into any GitHub hosts. To log in, run: gh auth login")
        return f"github.com\n  ✓ Logged in to github.com account {state['user']}\n"
    if args == ["api", "user", "--jq", ".login"]:
        return state["user"] + "\n"
    if args[:2] == ["repo", "view"]:
        pos, opts = _opts(args[2:])
        r = repo_of(pos[0])
        if opts.get("--json") != "owner,viewerPermission":
            raise Fail("fake gh: unexpected repo view fields", 99)
        return json.dumps({"owner": {"login": r["owner"]}, "viewerPermission": r["permission"]})
    if args[:2] == ["label", "list"]:
        _, opts = _opts(args[2:])
        return json.dumps([{"name": l} for l in repo_of(opts["--repo"])["labels"]])
    if args[:2] == ["label", "create"]:
        pos, opts = _opts(args[2:])
        r = repo_of(opts["--repo"])
        if pos[0] in r["labels"]:
            raise Fail(f"label with name \"{pos[0]}\" already exists")
        r["labels"].append(pos[0])
        return ""
    if args[:2] == ["issue", "create"]:
        _, opts = _opts(args[2:])
        name = opts["--repo"]
        r = repo_of(name)
        for label in opts.get("--label", []):
            if label not in r["labels"]:
                raise Fail(f"could not add label: '{label}' not found")
        milestone = opts.get("--milestone")
        if milestone and not any(m["title"] == milestone for m in r["milestones"]):
            raise Fail(f"could not add to milestone '{milestone}': not found")
        number = r["next"]
        r["next"] += 1
        state["next_id"] += 1
        r["issues"][str(number)] = {
            "id": state["next_id"], "number": number, "title": opts["--title"],
            "body": pathlib.Path(opts["--body-file"]).read_text(), "state": "OPEN", "stateReason": None,
            "milestone": milestone, "labels": opts.get("--label", []), "prs": [], "branches": [], "blocked_by": []}
        return f"https://github.com/{name}/issues/{number}\n"
    if args[:2] == ["issue", "view"]:
        pos, opts = _opts(args[2:])
        issue = repo_of(opts["--repo"])["issues"].get(pos[0])
        if issue is None or opts.get("--json") not in ("labels", "number,title,body,url,state,labels"):
            raise Fail(f"GraphQL: Could not resolve to an issue or pull request with the number of {pos[0]}.")
        full = {"number": issue["number"], "title": issue["title"], "body": issue["body"], "state": issue["state"],
                "url": f"https://github.com/{opts['--repo']}/issues/{issue['number']}",
                "labels": [{"name": l} for l in issue["labels"]]}
        return json.dumps({k: full[k] for k in opts["--json"].split(",")})
    if args[:2] == ["issue", "list"]:
        _, opts = _opts(args[2:])
        wanted = opts.get("--label", [])
        state_ = {"open": ["OPEN"], "closed": ["CLOSED"], "all": ["OPEN", "CLOSED"]}[opts.get("--state", "open")]
        found = [i for i in repo_of(opts["--repo"])["issues"].values()
                 if i["state"] in state_ and all(l in i["labels"] for l in wanted)]
        found = sorted(found, key=lambda i: -i["number"])[:int(opts.get("--limit", 30))]
        full = lambda i: {"number": i["number"], "title": i["title"], "body": i["body"], "state": i["state"],
                          "labels": [{"name": l} for l in i["labels"]]}
        return json.dumps([{k: full(i)[k] for k in opts["--json"].split(",")} for i in found])
    if args[:2] == ["issue", "edit"]:
        pos, opts = _opts(args[2:])
        r = repo_of(opts["--repo"])
        issue = r["issues"].get(pos[0])
        if issue is None:
            raise Fail(f"GraphQL: Could not resolve to an issue or pull request with the number of {pos[0]}.")
        if "--title" in opts:
            issue["title"] = opts["--title"]
        if "--body-file" in opts:
            issue["body"] = pathlib.Path(opts["--body-file"]).read_text()
        if "--milestone" in opts:
            issue["milestone"] = opts["--milestone"]
        for label in opts.get("--add-label", []):
            if label not in r["labels"]:
                raise Fail(f"'{label}' not found")
            if label not in issue["labels"]:
                issue["labels"].append(label)
        for label in opts.get("--remove-label", []):
            if label in issue["labels"]:
                issue["labels"].remove(label)
        return f"https://github.com/{opts['--repo']}/issues/{pos[0]}\n"
    if args[:2] == ["issue", "develop"]:
        pos, opts = _opts(args[2:])
        issue = repo_of(opts["--repo"])["issues"].get(pos[0])
        if issue is None:
            raise Fail(f"GraphQL: Could not resolve to an issue with the number of {pos[0]}.")
        if opts["--name"] not in issue["branches"]:
            issue["branches"].append(opts["--name"])
        return f"github.com/{opts['--repo']}/tree/{opts['--name']}\n"
    if args[:2] == ["issue", "close"]:
        pos, opts = _opts(args[2:])
        issue = repo_of(opts["--repo"])["issues"][pos[0]]
        issue.update(state="CLOSED", stateReason=opts.get("--reason", "completed").upper(),
                     comments=issue.get("comments", []) + [opts.get("--comment", "")])
        return ""
    if args[:1] == ["pr"]:
        return pr_command(state, args[1:], repo_of)
    if args[:1] == ["api"]:
        return api(state, args[1:], repo_of)
    raise Fail(f"fake gh: unexpected command: gh {' '.join(args)}", 99)


def pr_command(state, args, repo_of):
    pos, opts = _opts(args[1:])
    r = repo_of(opts["--repo"])
    if args[0] == "create":
        number = r["next"]
        r["next"] += 1
        r["prs"][str(number)] = {"number": number, "head": opts["--head"], "base": opts["--base"], "title": opts["--title"],
                                 "body": pathlib.Path(opts["--body-file"]).read_text(), "draft": "--draft" in args,
                                 "state": "OPEN", "checks": None, "threads": [], "author": state["user"]}
        return f"https://github.com/{opts['--repo']}/pull/{number}\n"
    pr = r["prs"].get(pos[0]) if pos else None
    if pr is None:
        raise Fail(f"no pull requests found for {pos[:1]}")
    if args[0] == "edit":
        pr["body"] = pathlib.Path(opts["--body-file"]).read_text()
        return f"https://github.com/{opts['--repo']}/pull/{pos[0]}\n"
    if args[0] == "ready":
        pr["draft"] = False
        return ""
    if args[0] == "view":
        if opts.get("--json") != "state,closedAt,mergedAt":
            raise Fail("fake gh: unexpected pr view fields", 99)
        closed = pr.get("closed_at")
        return json.dumps({"state": pr["state"], "closedAt": closed, "mergedAt": closed if pr["state"] == "MERGED" else None})
    if args[0] == "diff":
        if pr.get("diff") is None:
            raise Fail("could not find pull request diff: HTTP 406: Sorry, the diff exceeded the maximum number of "
                       "files (300). Consider using 'List pull requests files' API or locally cloning the repository instead.")
        return pr.get("diff", "")
    if args[0] == "checks":
        if pr["checks"] is None:
            raise Fail(f"no checks reported on the '{pr['head']}' branch")
        out = "".join(f"{c['name']}\t{c['state']}\t1m\t{c.get('url', '')}\n" for c in pr["checks"])
        states = {c["state"] for c in pr["checks"]}
        return (out, 1) if "fail" in states else (out, 8) if "pending" in states else out
    if args[0] == "merge":
        if "--squash" not in args:
            raise Fail("fake gh: pickups squash-merge", 99)
        pr.update(state="MERGED", merged_with=[a for a in args if a.startswith("--")])
        return ""
    raise Fail(f"fake gh: unexpected command: gh pr {' '.join(args)}", 99)


def api(state, args, repo_of):
    pos, opts = _opts(args)
    method = opts.get("-X", "POST" if ("-f" in opts or "-F" in opts) and pos[0] != "graphql" else "GET")
    path = pos[0]
    if path == "graphql":
        return graphql(state, opts, repo_of)
    match = re.fullmatch(r"repos/([\w.-]+/[\w.-]+)/milestones(\?state=all&per_page=100)?", path)
    if match and method == "GET":
        return json.dumps(repo_of(match.group(1))["milestones"])
    if match and method == "POST":
        r = repo_of(match.group(1))
        title = dict(f.split("=", 1) for f in opts["-f"])["title"]
        if any(m["title"] == title for m in r["milestones"]):
            raise Fail("Validation Failed: already_exists")
        r["milestones"].append({"number": len(r["milestones"]) + 1, "title": title, "state": "open"})
        return json.dumps(r["milestones"][-1])
    match = re.fullmatch(r"repos/([\w.-]+/[\w.-]+)/issues/(\d+)", path)
    if match and method == "GET" and opts.get("--jq") == ".id":
        issue = repo_of(match.group(1))["issues"].get(match.group(2))
        if issue is None:
            raise Fail("Not Found (HTTP 404)")
        return f"{issue['id']}\n"
    match = re.fullmatch(r"repos/([\w.-]+/[\w.-]+)/issues/(\d+)/dependencies/blocked_by", path)
    if match and method == "POST":
        name = match.group(1)
        r = repo_of(name)
        if not r["native_blocking"]:
            raise Fail("Not Found (HTTP 404)")
        blocker_id = int(dict(f.split("=", 1) for f in opts["-F"])["issue_id"])
        for other_name, other in state["repos"].items():
            for issue in other["issues"].values():
                if issue["id"] == blocker_id:
                    ref = f"{other_name}#{issue['number']}"
                    target = r["issues"][match.group(2)]
                    if ref not in target["blocked_by"]:
                        target["blocked_by"].append(ref)
                    return "{}"
        raise Fail("Validation Failed: issue_id")
    raise Fail(f"fake gh: unexpected api call: {method} {path}", 99)


def graphql(state, opts, repo_of):
    fields = dict(f.split("=", 1) for f in opts.get("-F", []))
    strings = dict(f.split("=", 1) for f in opts.get("-f", []))
    query = strings["query"]
    if query.lstrip().startswith("mutation"):
        for r in state["repos"].values():
            for pr in r["prs"].values():
                for t in pr["threads"]:
                    if t["id"] == fields["thread"]:
                        if "addPullRequestReviewThreadReply" in query:
                            t["comments"].append({"author": state["user"], "body": strings["body"]})
                        else:
                            t["isResolved"] = True
                        return json.dumps({"data": {}})
        raise Fail(f"Could not resolve to a node with the global id of '{fields['thread']}'")
    if "search(query:" in query:
        nodes = [_pr_node(state, name, pr) for name, r in state["repos"].items() for pr in r["prs"].values()
                 if _matches(state, name, pr, strings.get("q") or fields.get("q", ""))]
        return json.dumps({"data": {"search": {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": nodes}}})
    if "pullRequest(number:" in query:
        name = f"{fields['owner']}/{fields['name']}"
        pr = repo_of(name)["prs"].get(fields["number"])
        if pr is None:
            return json.dumps({"data": {"repository": {"pullRequest": None}},
                               "errors": [{"type": "NOT_FOUND", "message": "Could not resolve to a PullRequest"}]}), 1
        return json.dumps({"data": {"repository": {"pullRequest": _pr_node(state, name, pr)}}})
    name = f"{fields['owner']}/{fields['name']}"
    if "issue(number: $number)" in query:
        issue = repo_of(name)["issues"].get(fields["number"])
        if issue is None:
            return json.dumps({"data": {"repository": {"issue": None}},
                               "errors": [{"type": "NOT_FOUND", "message": "Could not resolve to an Issue"}]}), 1
        return json.dumps({"data": {"repository": {"issue": _issue_node(name, issue)}}})
    if name not in state["repos"]:
        return json.dumps({"data": {"repository": None},
                           "errors": [{"type": "NOT_FOUND", "message": f"Could not resolve {name}"}]}), 1
    r = state["repos"][name]
    data, errors = {}, []
    for alias, number in re.findall(r"(\w+): issue\(number: (\d+)\)", query):
        issue = r["issues"].get(number)
        data[alias] = _issue_node(name, issue) if issue else None
        if not issue:
            errors.append({"type": "NOT_FOUND", "path": ["repository", alias],
                           "message": f"Could not resolve to an Issue with the number of {number}."})
    wanted = fields.get("milestone", "")
    nodes = []
    for m in r["milestones"]:
        if wanted.lower() in m["title"].lower():
            issues = [_issue_node(name, i) for i in r["issues"].values() if i["milestone"] == m["title"]]
            nodes.append({"title": m["title"], "issues": {"nodes": issues}})
    data["milestones"] = {"nodes": nodes}
    out = {"data": {"repository": data}}
    if errors:
        out["errors"] = errors
        return json.dumps(out), 1
    return json.dumps(out)


def _author(login):
    if login is None:
        return None
    if login.startswith("app/"):
        return {"__typename": "Bot", "login": login[4:]}
    return {"__typename": "User", "login": login, "name": login.title()}


def _pr_node(state, repo_name, pr):
    """Every field any GitHub script selects on a pull request: callers read what they asked for."""
    n = [0]

    def nid(prefix, given):
        n[0] += 1
        return given or f"{prefix}_{pr['number']}_{n[0]}"
    checks = pr.get("checks")
    rollup = None if checks is None else {"state": "FAILURE" if any(c["state"] == "fail" for c in checks) else
                                          "PENDING" if any(c["state"] == "pending" for c in checks) else "SUCCESS"}
    threads = [{"id": t["id"], "isResolved": t["isResolved"], "isOutdated": t.get("isOutdated", False),
                "path": t.get("path"), "line": t.get("line"), "originalLine": t.get("originalLine", t.get("line")),
                "diffSide": t.get("diffSide", "RIGHT"),
                "comments": {"nodes": [{"id": nid("PRRC", c.get("id")), "author": _author(c["author"]),
                                        "createdAt": c.get("at", "2026-11-30T10:00:00Z"), "body": c["body"]}
                                       for c in t["comments"]]}} for t in pr.get("threads", [])]
    comments = [{"id": nid("IC", c.get("id")), "author": _author(c["author"]), "createdAt": c.get("at", "2026-11-30T10:00:00Z"),
                 "body": c["body"]} for c in pr.get("comments", [])]
    reviews = [{"id": nid("PRR", r.get("id")), "author": _author(r["author"]), "submittedAt": r.get("at", "2026-11-30T10:00:00Z"),
                "body": r.get("body", ""), "state": r["state"]} for r in pr.get("reviews", [])]
    latest = {}
    for r in pr.get("reviews", []):
        latest[r["author"]] = r
    total = len(comments) + sum(len(t["comments"]["nodes"]) for t in threads) + sum(1 for r in reviews if r["body"])
    return {
        "number": pr["number"], "url": f"https://github.com/{repo_name}/pull/{pr['number']}", "title": pr["title"],
        "body": pr.get("body", ""), "isDraft": pr["draft"], "state": pr["state"], "updatedAt": pr.get("updated"),
        "totalCommentsCount": total, "headRefName": pr["head"], "baseRefName": pr["base"],
        "headRefOid": pr.get("head_oid") or f"{pr['head']}-oid",
        "repository": {"nameWithOwner": repo_name, "name": repo_name.split("/")[1]},
        "author": _author(pr.get("author", state["user"])), "reviewDecision": pr.get("review_decision"),
        "mergeStateStatus": pr.get("merge_state", "CLEAN"),
        "commits": {"nodes": [{"commit": {"statusCheckRollup": rollup}}]},
        "closingIssuesReferences": {"nodes": [{"number": int(ref.split("#")[1]),
                                               "repository": {"nameWithOwner": ref.split("#")[0]}}
                                              for ref in pr.get("closing", [])]},
        "reviewRequests": {"nodes": [{"requestedReviewer": {"login": l, "name": l.title()}}
                                     for l in pr.get("review_requests", [])]},
        "latestReviews": {"nodes": [{"author": _author(a), "state": r["state"]} for a, r in latest.items()]},
        "files": {"nodes": [dict(f) for f in pr.get("files", [])]},
        "reviewThreads": {"nodes": threads}, "comments": {"nodes": comments}, "reviews": {"nodes": reviews},
    }


def _matches(state, repo_name, pr, q):
    """The search qualifiers GitHub scripts use: is:pr is:open archived:false, author:, -author:,
    review-requested:, reviewed-by:."""
    for term in q.split():
        key, _, value = term.partition(":")
        if term in ("is:pr", "archived:false"):
            continue
        if term == "is:open":
            if pr["state"] != "OPEN":
                return False
        elif key == "author":
            if pr.get("author", state["user"]) != value:
                return False
        elif key == "-author":
            if pr.get("author", state["user"]) == value:
                return False
        elif key == "review-requested":
            if value not in pr.get("review_requests", []):
                return False
        elif key == "reviewed-by":
            if not any(r["author"] == value for r in pr.get("reviews", [])):
                return False
        else:
            raise Fail(f"fake gh: unexpected search term {term!r}", 99)
    return True


def main(argv):
    path = pathlib.Path(argv[1])
    # review_intake fetches in parallel: one call at a time reads and writes the state file.
    lock = open(path.with_suffix(".lock"), "w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    state = json.loads(path.read_text())
    args = argv[2:]
    state["calls"].append(args)
    code = 0
    try:
        out = run(state, args)
        if isinstance(out, tuple):
            out, code = out
        sys.stdout.write(out)
    except Fail as fail:
        sys.stderr.write(str(fail) + "\n")
        code = fail.code
    path.write_text(json.dumps(state, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
