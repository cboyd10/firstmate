"""A fake `gh` on PATH for the GitHub connectors' script tests: a small simulated GitHub kept in a JSON file, so gh_release's
writes are what gh_intake reads back, and a pickup's pull request is what its next command reads.

It answers only the commands gh_release, gh_intake, gh_pickup_start, and gh_pickup_pr run, records every call,
and fails (exit 99) on anything else, so a script that starts running a new
command fails its test until the fake learns it on purpose.

    fake = FakeGh(tmp_dir)
    fake.add_repo("lead/recipes")
    fake.add_issue("lead/recipes", 12, "Add the filter bar", milestone="004-archive")
    subprocess.run([...], env=fake.env)
    fake.calls      # every argv, in order
    fake.issue("lead/recipes", 41)
    fake.add_pr("lead/recipes", 57, head="issue-12")      # a pull request; .pr(repo, n) reads it back
"""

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
                  labels=(), prs=(), branches=(), blocked_by=()):
        def change(s):
            r = s["repos"][repo]
            s["next_id"] += 1
            r["issues"][str(number)] = {
                "id": s["next_id"], "number": number, "title": title, "body": body, "state": state,
                "stateReason": reason, "milestone": milestone, "labels": list(labels),
                "prs": [dict(p) for p in prs], "branches": list(branches), "blocked_by": list(blocked_by)}
            r["next"] = max(r["next"], number + 1)
            if milestone and not any(m["title"] == milestone for m in r["milestones"]):
                r["milestones"].append({"number": len(r["milestones"]) + 1, "title": milestone, "state": "open"})
        self.update(change)
        return self

    def add_pr(self, repo, number, head, base="main", title="", draft=False, state="OPEN", checks=None, threads=()):
        """checks: None (no checks reported) or [{"name", "state": pass|fail|pending, "url"}].
        threads: [{"id", "path", "line", "isResolved", "comments": [{"author", "body"}]}]."""
        def change(s):
            r = s["repos"][repo]
            r["prs"][str(number)] = {"number": number, "head": head, "base": base, "title": title, "body": "",
                                     "draft": draft, "state": state, "checks": checks, "threads": list(threads)}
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
        if issue is None or opts.get("--json") != "labels":
            raise Fail(f"GraphQL: Could not resolve to an issue or pull request with the number of {pos[0]}.")
        return json.dumps({"labels": [{"name": l} for l in issue["labels"]]})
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
                                 "state": "OPEN", "checks": None, "threads": []}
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
    if "pullRequest(number:" in query:
        pr = repo_of(f"{fields['owner']}/{fields['name']}")["prs"][fields["number"]]
        nodes = [{"id": t["id"], "isResolved": t["isResolved"], "path": t.get("path"), "line": t.get("line"),
                  "comments": {"nodes": [{"author": {"login": c["author"]}, "body": c["body"]} for c in t["comments"]]}}
                 for t in pr["threads"]]
        return json.dumps({"data": {"repository": {"pullRequest": {"reviewThreads": {"nodes": nodes}}}}})
    name = f"{fields['owner']}/{fields['name']}"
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


def main(argv):
    path = pathlib.Path(argv[1])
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
