"""
pickup_lib: what the pickup-issue scripts share. A module, not a command.

The record folder, state.json and its stages, PICKUP.md's script sections,
the libraries (atlassian-client, review-checks, jira-formats' review scope,
worktree-conventions) found by name from this file's real location, the
rulesets a pickup review loads, and the worktree plan that pickup_start
(dry run) and pickup_approve both use. Formats: RECORD.md.
"""

import json
import pathlib
import re
import subprocess
import sys

sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
HERE = pathlib.Path(__file__).resolve().parent
SKILLS_ROOT = HERE.parents[2]
# Libraries by name from this file's real location.
for _lib in ("atlassian-client", "review-checks", "jira-formats"):
    _path = str(next(SKILLS_ROOT.glob(f"*/{_lib}/scripts")))
    if _path not in sys.path:
        sys.path.insert(0, _path)
import firstmate_http  # noqa: E402
import jira_review_scope as scope  # noqa: E402  (the Jira scope module review-checks is handed)
import review_brief  # noqa: E402
import review_rules  # noqa: E402
import review_validate  # noqa: E402

worktree_path = firstmate_http.load_script(next(SKILLS_ROOT.glob("*/worktree-conventions/scripts/worktree_path")))

SECTIONS = ["issue", "approach", "implementation", "checks", "review", "gaps"]
MAX_ROUNDS = 3
# The rulesets a pickup review loads, in order (review-checks review_rules).
RULESETS = ("shared-ruleset", "team-ruleset")
_rules = None


def rules():
    """The loaded rulesets, read once per run."""
    global _rules
    if _rules is None:
        _rules = review_rules.Rules(RULESETS)
    return _rules


def candidates_file():
    """The running candidates list review-pr and pickups share."""
    return firstmate_http.reviews_dir() / "candidates.json"


class Stop(Exception):
    """A refusal: the message is printed to stderr and the script exits with code."""

    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


def run_main(main):
    """Call main(), turning Stop into a short stderr message and an exit code."""
    try:
        main()
    except Stop as e:
        print(str(e), file=sys.stderr)
        sys.exit(e.code)


def help_requested(doc):
    if sys.argv[1:] in (["-h"], ["--help"]):
        print(doc.strip())
        return True
    return False


def git(cwd, *args, check=False):
    done = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)
    if check and done.returncode != 0:
        raise Stop(f"git {' '.join(args)} failed: {done.stderr.strip()[:300]}")
    return done


def load(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text())
    except FileNotFoundError:
        return default
    except json.JSONDecodeError as e:
        raise Stop(f"{path}: not valid JSON ({e})", 2)


# ---------- the repo and the record ----------

def repo_info(cwd="."):
    """(repo name, main worktree path): the origin remote's repo name, else the main worktree's folder name."""
    trees = worktree_path.worktrees(cwd)
    real = [t for t in trees if not t["bare"] and not t["prunable"]]
    main = next((t for b in ("master", "main") for t in real if t["branch"] == b), real[0] if real else trees[0])
    url = git(cwd, "config", "--get", "remote.origin.url").stdout.strip()
    name = url.rstrip("/").removesuffix(".git").replace(":", "/").split("/")[-1] if url else ""
    if not name:
        name = trees[0]["path"].name if trees[0]["bare"] else main["path"].name
    return name, main["path"]


def pickups_root():
    return firstmate_http.output_dir("pickups")


def record_for(key, cwd=".", create=False):
    """The record folder for key: from the current repo, or (outside any repo) the one folder ending -{KEY}."""
    try:
        name, _ = repo_info(cwd)
        rec = pickups_root() / f"{name}-{key}"
        if create or rec.is_dir():
            return rec
    except worktree_path.Refused:
        if create:
            raise Stop("run pickup_start inside a checkout of the repo the issue changes")
    found = sorted(pickups_root().glob(f"*-{key}"))
    return found[0] if len(found) == 1 else None


def need_record(key):
    rec = record_for(key)
    if rec is None or not (rec / "state.json").exists():
        raise Stop(f"No pickup record for {key}. Run pickup_start {key} first.")
    return rec


def load_state(rec):
    return load(rec / "state.json")


def save_state(rec, state):
    firstmate_http.write_json(rec / "state.json", state)


def advance(rec, state, to, by):
    state["history"].append({"at": firstmate_http.now(), "from": state["stage"], "to": to, "by": by})
    state["stage"] = to
    save_state(rec, state)


def need_stage(state, *stages):
    if not any(state["stage"] == s or (s == "round-N" and state["stage"].startswith("round-")) for s in stages):
        raise Stop(f"{state['key']} is at stage {state['stage']}; run pickup_status {state['key']} for the next step.")


# ---------- PICKUP.md ----------

def skeleton(key, summary):
    def block(name):
        return f"<!-- pickup:{name} -->\n<!-- /pickup:{name} -->"
    return "\n\n".join([
        f"# {key}: {summary}", block("issue"),
        "## Orientation\n\n### What exists\n\n### What will change\n\n### Open points",
        "## Grilling", *(block(n) for n in SECTIONS[1:])]) + "\n"


def render_section(rec, name, body):
    """Rewrite one script section of PICKUP.md in place; append it when its markers are missing."""
    path = rec / "PICKUP.md"
    text = path.read_text() if path.exists() else ""
    start, end = f"<!-- pickup:{name} -->", f"<!-- /pickup:{name} -->"
    new = f"{start}\n{body.strip()}\n{end}"
    if start in text and end in text:
        text = text[:text.index(start)] + new + text[text.index(end) + len(end):]
    else:
        text = text.rstrip() + "\n\n" + new + "\n"
    path.write_text(text)


# ---------- the issue ----------

def issue(rec):
    return load(rec / "issue.json")


def criteria(rec):
    return load(rec / "criteria.json")


def in_scope(crit):
    return [r for r in crit["rows"] if r.get("scope", "in") == "in"]


# ---------- the worktree ----------

def default_base(repo):
    head = git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").stdout.strip()
    if head:
        return head
    for name in ("master", "main"):
        if git(repo, "rev-parse", "--verify", "-q", f"refs/heads/{name}").returncode == 0:
            return name
    return "main"


def worktree_plan(key, base=None, cwd=".", create=False):
    """{path, status, branch, base, commit, note}. With create, fetches the base and adds the worktree."""
    try:
        path, status = worktree_path.locate(key, cwd)
    except worktree_path.Refused as e:
        raise Stop(f"worktree: {e}")
    base = base or default_base(cwd)
    note = ""
    commit = git(cwd, "rev-parse", "--verify", "-q", f"{base}^{{commit}}").stdout.strip()
    if create and status == "new":
        branch_name = base.removeprefix("origin/")
        if git(cwd, "fetch", "-q", "origin", branch_name).returncode == 0:
            commit = git(cwd, "rev-parse", "FETCH_HEAD").stdout.strip()
        elif commit:
            note = f"fetch failed; using the local {base}"
        if not commit:
            raise Stop(f"worktree: no commit for base {base}")
        if git(cwd, "rev-parse", "--verify", "-q", f"refs/heads/{key}").returncode == 0:
            raise Stop(f"worktree: branch {key} already exists with no worktree at {path}; check it, then remove it or "
                       f"add its worktree yourself")
        git(cwd, "worktree", "add", "-q", "-b", key, str(path), commit, check=True)
    elif status == "reuse":
        note = "existing worktree reused"
    if not commit:
        raise Stop(f"worktree: no commit for base {base}; give one with --base")
    return {"path": str(path), "status": status, "branch": key, "base": base, "commit": commit, "note": note}


def plan_line(plan, dry_run):
    tail = " (dry run)" if dry_run else ""
    note = f" · {plan['note']}" if plan["note"] else ""
    return f"worktree: {plan['path']} · branch {plan['branch']} · base {plan['base']} {plan['commit'][:12]}{tail}{note}"


# ---------- rounds ----------

def round_dir(rec, n):
    return rec / f"round-{n}"


def round_files(rec, n):
    d = round_dir(rec, n)
    return load(d / "findings.json"), load(d / "routing.json")


def open_findings(findings):
    return [f for f in (findings or {}).get("findings", []) if f.get("status") == "open"]


def plural(n, one, many=None):
    return f"{n} {one if n == 1 else (many or one + 's')}"


CLOSING = ("accepted", "review-error")


def closed_before(rec, n):
    """{finding ID: (round, resolution)} for findings the user closed (accepted, review-error) before round n."""
    out = {}
    for i in range(1, n):
        _, routing = round_files(rec, i)
        for fid, r in (routing or {}).items():
            if r.get("resolution") in CLOSING:
                out[fid] = (i, r["resolution"])
    return out


def live_findings(findings, routing, closed):
    """Open findings that still need routing this round: not closed by the user earlier (unless re-routed)."""
    return [f for f in open_findings(findings) if f["id"] in (routing or {}) or f["id"] not in closed]
