"""gh_pickup_lib: what gh_pickup_start and gh_pickup_pr share: pickup-loop's
pickup_lib, github-formats' gh_cli, gh_tables, and gh_review_scope (all found
by name from this file's real location), the id and repo, one GraphQL read of
issues with their closing pull requests, pr.json, and the pull request body.
Imported by path, never run.
"""

import pathlib
import re
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
SKILLS_ROOT = HERE.parents[2]  # Paths rule 3
sys.path.insert(0, str(next(SKILLS_ROOT.glob("*/pickup-loop/scripts"))))
sys.path.insert(0, str(next(SKILLS_ROOT.glob("*/github-formats/scripts"))))
import pickup_lib as pl  # noqa: E402
import gh_cli  # noqa: E402
import gh_tables  # noqa: E402
import gh_review_scope as scope  # noqa: E402

CONNECTOR = "pickup-github-issue"
GIVEN = re.compile(r"^(?:([\w.-]+/[\w.-]+))?#?(?:issue-)?(\d+)$")
GhError = gh_cli.GhError


def gh(*args, **kw):
    try:
        return gh_cli.gh(*args, **kw)
    except GhError as e:
        raise pl.Stop(str(e), 1)


# ---------- the id and the repo ----------

def origin_repo(cwd="."):
    """owner/repo from the origin remote, or ''."""
    url = pl.git(cwd, "config", "--get", "remote.origin.url").stdout.strip()
    m = re.search(r"github\.com[:/]+([\w.-]+/[\w.-]+?)(?:\.git)?/?$", url)
    return m.group(1) if m else ""


def parse_given(given, cwd="."):
    """(owner/repo, number, id) for `41`, `#41`, `issue-41`, or `owner/repo#41`, in a checkout of that repo."""
    m = GIVEN.match(given.strip())
    if not m:
        raise pl.Stop(f"{given} isn't a GitHub issue (41, #41, issue-41, or owner/repo#41).", 2)
    here = origin_repo(cwd)
    repo = m.group(1) or here
    if not here:
        raise pl.Stop("run inside a checkout of the issue's repo (its origin remote must be on GitHub)", 2)
    if repo != here:
        raise pl.Stop(f"{repo}#{m.group(2)} is in another repo; run inside a checkout of {repo} (this is {here})", 2)
    return repo, int(m.group(2)), f"issue-{m.group(2)}"


def split_ref(ref, repo):
    """(owner/repo, number) for a Blocked by id (`#12` or `owner/repo#12`)."""
    m = re.match(r"^(?:([\w.-]+/[\w.-]+))?#(\d+)$", ref)
    return (m.group(1) or repo), int(m.group(2))


# ---------- GitHub reads ----------

FIELDS = """number title state stateReason body url
      labels(first: 20) { nodes { name } }
      closedByPullRequestsReferences(first: 10, includeClosedPrs: true) { nodes { number state isDraft headRefName } }"""


def read_issues(repo, numbers, cwd=None):
    """{number: issue dict or None}: one GraphQL query for issues in one repo."""
    owner, name = repo.split("/", 1)
    aliases = "\n".join(f"    i{n}: issue(number: {n}) {{ {FIELDS} }}" for n in sorted(set(numbers)))
    query = ("query($owner: String!, $name: String!) {\n  repository(owner: $owner, name: $name) {\n"
             f"{aliases}\n  }}\n}}")
    data = gh("api", "graphql", "-f", f"query={query}", "-F", f"owner={owner}", "-F", f"name={name}", cwd=cwd,
              json_out=True, not_found_ok=True)
    repository = (data or {}).get("data", {}).get("repository")
    if repository is None:
        raise pl.Stop(f"GitHub has no repo {repo} the signed-in user can read", 1)
    out = {}
    for n in numbers:
        node = repository.get(f"i{n}")
        out[n] = None if not node else {
            "repo": repo, "number": node["number"], "title": node["title"], "state": node["state"],
            "state_reason": node.get("stateReason") or "", "body": node.get("body") or "", "url": node.get("url", ""),
            "labels": [l["name"] for l in node["labels"]["nodes"]],
            "prs": node["closedByPullRequestsReferences"]["nodes"]}
    return out


# ---------- the record ----------

def pr_file(rec):
    return rec / "pr.json"


def pr_info(rec):
    return pl.load(pr_file(rec), {}) or {}


def save_pr(rec, info):
    pl.firstmate_http.write_json(pr_file(rec), info)


def issue_section(issue, crit, state, rec, notes=()):
    lines = ["## Issue", "",
             f"- **Issue:** [{issue['repo']}#{issue['number']}]({issue['url']}) · {state.get('kind', 'afk')} · {issue['title']}",
             f"- **Scope:** {crit['scope']} · {pl.plural(len(crit['rows']), 'criteria row')}",
             "- **Layers (the issue's):** " + (", ".join(scope.issue_layers(issue)) or "none"),
             "- **Base:** " + (f"{state['base']['ref']}" if state.get("base") else "none (assisted run)"),
             f"- **Record:** {rec}"]
    lines += [f"- {n}" for n in notes]
    return "\n".join(lines)


# ---------- the pull request body (D9) ----------

def cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def latest_round(rec, state):
    for n in range(state.get("round", 0), 0, -1):
        findings, routing = pl.round_files(rec, n)
        if findings:
            return n, findings, routing or {}
    return 0, None, {}


def all_routing(rec, state):
    out = []
    for n in range(1, state.get("round", 0) + 1):
        findings, routing = pl.round_files(rec, n)
        by_id = {f["id"]: f for f in (findings or {}).get("findings", [])}
        out += [(n, fid, r, by_id.get(fid, {})) for fid, r in (routing or {}).items()]
    return out


def body(rec, state):
    """The pull request body, rebuilt from the record on every push (D9)."""
    issue, crit = pl.issue(rec), pl.criteria(rec)
    approach = pl.load(rec / "approach.json", {}) or {}
    trace = pl.load(rec / "trace.json", {}) or {}
    n, findings, routing = latest_round(rec, state)
    out = [f"Closes #{issue['number']}", "", "## Summary", ""]
    out += [f"- {s}" for s in approach.get("summary", [])] + [""]

    out += ["## Criteria", "", "| ID | Criterion | Status | Proving test |", "|---|---|---|---|"]
    statuses = (findings or {}).get("criteria", {})
    for r in crit["rows"]:
        claim = trace.get("criteria", {}).get(r["id"])
        test = "no TDD (Verify)" if claim == "no-tdd" else ", ".join(
            f"`{l['file']}:{l.get('line', '')}`" for l in (claim or {}).get("tests", []) if isinstance(l, dict))
        status = statuses.get(r["id"], {}).get("status", "not reviewed yet")
        out.append(f"| {r['id']} | {cell(r['quote'])} | {status} | {test} |")
    out.append("")

    deviations = [f"- {c.get('choice', '')}, instead of {c.get('alternative', '')}: {c.get('reason', '')} "
                  f"({c.get('cite', '')})" for c in trace.get("choices", [])]
    deviations += [f"- {fid} (round {i}, rule {r.get('rule')}): {r.get('choice', '')} ({r.get('cite', '')})"
                   for i, fid, r, _ in all_routing(rec, state) if r.get("route") in ("choice", "proceed")]
    out += ["## Deviations", ""] + (deviations or ["None."]) + [""]

    aside = [f"- {fid}: {f.get('title', '')}: {r.get('resolution_note', '')}"
             + (f" ({r['cite']})" if r.get("cite") else "")
             for _, fid, r, f in all_routing(rec, state) if r.get("resolution") == "review-error"]
    if aside:
        out += ["## Findings set aside", ""] + aside + [""]

    revised = pr_info(rec).get("revised", [])
    if revised:
        out += ["## Issue revised", ""] + [f"- {r['at'][:10]}: {r['why']}" for r in revised] + [""]

    if state["stage"] not in ("claimed-done", "signed-off") and findings:
        open_ = pl.live_findings(findings, routing, pl.closed_before(rec, n))
        if open_:
            out += ["## Open findings", ""] + [f"- {f['id']} ({f['severity']}): {f['title']}" for f in open_] + [""]

    if state["stage"] == "waiting":
        w = pl.load(rec / "waiting.json", {}) or {}
        out += ["## Waiting", "", f"Waiting on the user: {w.get('reason', '')}.", ""]
        out += [f"- Planning rule: {f['rule']}: {f['why']}" for f in pl.flags_of(w)]
        out += [f"- {q['id']}: {q['text']}" for q in w.get("questions", [])] + [""]

    eye = gh_tables.issue_sections.bullets(gh_tables.parse(issue["body"]).section("Review by eye"))
    if eye:
        reach = {e.get("bullet"): e.get("reach") for e in (pl.load(rec / "review-by-eye.json", []) or [])}
        out += ["## Review by eye", "", f"Run the branch: `git fetch origin {state['branch']} && git switch {state['branch']}`",
                ""]
        out += [f"- [ ] {b}" + (f" · {reach[b]}" if reach.get(b) else "") for b in eye] + [""]

    results = {v["name"]: v for v in state.get("last_verify", [])}
    out += ["## Verify", "", "| Name | Command | Result |", "|---|---|---|"]
    for v in approach.get("verify", []):
        res = results.get(v["name"])
        result = "not run yet" if not res else ("pass" if res["ok"] else "FAIL") + f" ({res['seconds']}s)"
        out.append(f"| {v['name']} | `{cell(v['cmd'])}` | {result} |")
    out.append("")

    adr = [f"- {c.get('choice', '')}: {c.get('reason', '')}" for c in trace.get("choices", []) if c.get("adr_candidate")]
    if adr:
        out += ["## ADR candidates", ""] + adr + [""]
    return "\n".join(out).rstrip() + "\n"
