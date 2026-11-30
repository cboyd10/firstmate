"""
pickup_lib: what the pickup-loop scripts and every pickup connector's
scripts share. A module, not a command.

The record folder, state.json and its stages, waiting.json, PICKUP.md's
script sections, the libraries (atlassian-client's firstmate_http,
review-checks, worktree-conventions) found by name from this file's real
location, the connector a record names (its scope module and rulesets come
from its connector.json), the worktree plan, and base verify. Formats:
RECORD.md.
"""

import json
import pathlib
import subprocess
import sys
import time

sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
HERE = pathlib.Path(__file__).resolve().parent
SKILLS_ROOT = HERE.parents[2]
# Libraries by name from this file's real location (Paths rule 3).
for _lib in ("atlassian-client", "review-checks"):
    _path = str(next(SKILLS_ROOT.glob(f"*/{_lib}/scripts")))
    if _path not in sys.path:
        sys.path.insert(0, _path)
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import firstmate_http  # noqa: E402
import pickup_connector  # noqa: E402
import review_brief  # noqa: E402
import review_rules  # noqa: E402
import review_validate  # noqa: E402

worktree_path = firstmate_http.load_script(next(SKILLS_ROOT.glob("*/worktree-conventions/scripts/worktree_path")))

SECTIONS = ["issue", "approach", "implementation", "checks", "review", "gaps", "waiting", "revision"]
MAX_ROUNDS = 3
DEFAULT_TIMEOUT = 15
STAGES = ("approach", "implementing", "round-N", "claimed-done", "signed-off", "abandoned", "waiting")
TERMINAL = ("signed-off", "abandoned")
REASONS = ("base-red", "stale", "blockers", "hitl", "compact", "findings", "blocked", "reviewer-failed", "cap",
           "stuck", "feedback")
KINDS = ("choice", "revision", "scope")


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


def plural(n, one, many=None):
    return f"{n} {one if n == 1 else (many or one + 's')}"


# ---------- the connector a record names ----------

class Context:
    """One pickup's connector, scope module, and rulesets, read from its connector.json."""

    def __init__(self, connector):
        self.connector = connector
        self.scope = review_brief.load_scope(connector.scope_module())
        self.rulesets = connector.rulesets()
        self._rules = None

    def rules(self):
        if self._rules is None:
            self._rules = review_rules.Rules(self.rulesets)
        return self._rules


def pre_brief(ctx, issue, key, crit, layers, repo):
    """The PRE-REVIEW BRIEF, with the scope file the reviewer reads after CHECKS.md named under its title."""
    text = review_brief.pre_brief(ctx.scope, ctx.rules(), issue, key, crit, layers, repo, candidates_file())
    head, _, rest = text.partition("\n\n")
    return f"{head}\n\nScope file: `{ctx.connector.scope_file()}` (the reviewer reads it after CHECKS.md).\n\n{rest}"


def context(state):
    name = state.get("connector")
    if not name:
        raise Stop(f"{state['key']}'s record names no connector in state.json: it was written before pickup-loop. "
                   f"Finish it with the skill that started it.", 2)
    try:
        return Context(pickup_connector.Connector.named(name))
    except pickup_connector.ConnectorError as e:
        raise Stop(str(e), 2)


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
    """The record folder for key: from the current repo, or (outside any repo) the one folder ending -{key}."""
    try:
        name, _ = repo_info(cwd)
        rec = pickups_root() / f"{name}-{key}"
        if create or rec.is_dir():
            return rec
    except worktree_path.Refused:
        if create:
            raise Stop("run the intake inside a checkout of the repo the issue changes")
    found = [p for p in sorted(pickups_root().glob(f"*-{key}"))
             if (load(p / "state.json", {}) or {}).get("key") == key]  # `*-12` also matches `repo-EX-12`
    return found[0] if len(found) == 1 else None


def find_record(given):
    """(id, record or None): the id as typed, upper-cased (an upper-case id typed in lower case), or as a
    connector's id alias makes it (`12` for `EX-12`)."""
    aliased = [c.canonical(given) for c in map(pickup_connector.Connector, (p.parent for p in pickup_connector.every()))]
    for key in dict.fromkeys([given, given.upper(), *filter(None, aliased)]):
        rec = record_for(key)
        if rec is not None and (rec / "state.json").exists():
            return key, rec
    return given, None


def need_record(given):
    key, rec = find_record(given)
    if rec is None:
        raise Stop(f"No pickup record for {given}. Run your pickup connector's intake first.")
    return key, rec


def load_state(rec):
    return load(rec / "state.json")


def save_state(rec, state):
    firstmate_http.write_json(rec / "state.json", state)


def new_state(key, connector, **fields):
    """A fresh state.json body; the connector's intake fills the rest and calls advance()."""
    state = {"key": key, "connector": connector, "stage": "none", "round": 0, "cycle_start": 0,
             "check_failures": 0, "check_runs": 0, "snapshots": {}, "fix_attempts": {}, "waiting": None,
             "abandoned": None, "base_red_accepted": False, "stale_accepted": False, "blockers_accepted": False, "candidates_merged": [], "history": []}
    state.update(fields)
    return state


def advance(rec, state, to, by):
    state["history"].append({"at": firstmate_http.now(), "from": state["stage"], "to": to, "by": by})
    state["stage"] = to
    save_state(rec, state)


def stage_matches(stage, wanted):
    return stage == wanted or (wanted == "round-N" and stage.startswith("round-"))


def need_stage(state, *stages):
    if not any(stage_matches(state["stage"], s) for s in stages):
        raise Stop(f"{state['key']} is at stage {state['stage']}; run pickup_status {state['key']} for the next step.")


def cycle_round(state, n=None):
    """Round n counted from the last claimed-done: the round cap applies to this number."""
    return (state["round"] if n is None else n) - state.get("cycle_start", 0)


# ---------- waiting ----------

def wait(rec, state, reason, resume_to, questions, by, flag=None):
    """Send the pickup to waiting: write waiting.json, note it in state.json, render PICKUP.md's Waiting section.
    questions: [{"text", "recommended", "source", optional "flag"}], numbered W1, W2, ... here. With no flag
    given, the first question's flag is the waiting's."""
    if reason not in REASONS:
        raise ValueError(f"unknown waiting reason {reason}")
    items = [{"id": f"W{i}", "text": q["text"], "recommended": q.get("recommended", ""),
              "source": q.get("source", "intake"), "answer": None, "kind": None, **({"flag": q["flag"]} if q.get("flag") else {})}
             for i, q in enumerate(questions, 1)]
    flag = flag or next((q["flag"] for q in items if q.get("flag")), None)
    body = {"reason": reason, "resume_to": resume_to, "questions": items, "flag": flag}
    firstmate_http.write_json(rec / "waiting.json", body)
    state["waiting"] = {"reason": reason, "resume_to": resume_to, "since": firstmate_http.now(), "flag": flag}
    render_section(rec, "waiting", waiting_section(body))
    advance(rec, state, "waiting", by)
    return body


def waiting_section(body, resumed=False):
    lines = ["## Waiting", ""]
    if resumed:
        lines.append(f"Resumed to {body['resume_to']} after: {body['reason']}.")
    else:
        lines.append(f"**Waiting:** {body['reason']} · resumes to {body['resume_to']}")
    if body.get("flag"):
        lines.append(f"- **Planning rule:** {body['flag']['rule']}: {body['flag']['why']}")
    for q in body["questions"]:
        answer = f" **A.** {q['answer']} ({q['kind']})" if q.get("answer") else ""
        flag = f" (planning rule: {q['flag']['rule']})" if q.get("flag") and q["flag"] != body.get("flag") else ""
        lines.append(f"- **{q['id']}** ({q['source']}) {q['text']}{flag}{answer}")
    return "\n".join(lines)


def flags_of(body):
    """Every planning-rule flag a waiting wrote: its own and its questions', once each."""
    out = [body["flag"]] if (body or {}).get("flag") else []
    out += [q["flag"] for q in (body or {}).get("questions", []) if q.get("flag") and q["flag"] not in out]
    return out


def add_feedback(rec, state, items, by):
    """Write round-{N+1}/feedback.json from items ({"text", "source", optional thread_id, path, line}),
    numbered U1, U2, ...; start a new cycle and send the pickup to implementing. Returns the items."""
    n = state["round"] + 1
    items = [{"id": f"U{i}", "source": it.get("source", "user"), "text": it["text"], "thread_id": it.get("thread_id"),
              "path": it.get("path"), "line": it.get("line")} for i, it in enumerate(items, 1)]
    round_dir(rec, n).mkdir(exist_ok=True)
    firstmate_http.write_json(round_dir(rec, n) / "feedback.json", {"items": items})
    state["cycle_start"] = state["round"]
    advance(rec, state, "implementing", by)
    return items


def unanswered(body):
    return [q["id"] for q in body.get("questions", []) if not q.get("answer") or q.get("kind") not in KINDS]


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


def worktree_plan(name, base=None, cwd=".", create=False):
    """{path, status, branch, base, commit, note} for worktree and branch `name`. With create, fetches the base
    and adds the worktree."""
    try:
        path, status = worktree_path.locate(name, cwd)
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
        if git(cwd, "rev-parse", "--verify", "-q", f"refs/heads/{name}").returncode == 0:
            raise Stop(f"worktree: branch {name} already exists with no worktree at {path}; check it, then remove it or "
                       f"add its worktree yourself")
        git(cwd, "worktree", "add", "-q", "-b", name, str(path), commit, check=True)
    elif status == "reuse":
        note = "existing worktree reused"
    if not commit:
        raise Stop(f"worktree: no commit for base {base}; give one with --base")
    return {"path": str(path), "status": status, "branch": name, "base": base, "commit": commit, "note": note}


def plan_line(plan, dry_run):
    tail = " (dry run)" if dry_run else ""
    note = f" · {plan['note']}" if plan["note"] else ""
    return f"worktree: {plan['path']} · branch {plan['branch']} · base {plan['base']} {plan['commit'][:12]}{tail}{note}"


# ---------- verify ----------

def run_commands(wt, log_for, verify):
    """[(name, ok, seconds, log path, note)] for each verify command, each under its timeout_min ceiling."""
    out = []
    for v in verify:
        log = log_for(v)
        log.parent.mkdir(parents=True, exist_ok=True)
        limit = v.get("timeout_min", DEFAULT_TIMEOUT)
        start = time.monotonic()
        with open(log, "a") as fh:
            fh.write(f"$ {v['cmd']}\n")
            fh.flush()
            try:
                done = subprocess.run(["bash", "-c", v["cmd"]], cwd=wt, stdout=fh, stderr=subprocess.STDOUT,
                                      stdin=subprocess.DEVNULL, timeout=limit * 60)
                ok, note = done.returncode == 0, ("" if done.returncode == 0 else f"exit {done.returncode}")
            except subprocess.TimeoutExpired:
                ok, note = False, f"timed out after {limit} min; raise timeout_min if the suite is just slow"
        out.append((v["name"], ok, round(time.monotonic() - start), log, note))
    return out


def base_verify(rec, wt, verify):
    """Run the verify commands on the untouched base (D10). All output goes to checks/base-1.log (P9).
    Returns (ok, [failing command lines])."""
    log = rec / "checks" / "base-1.log"
    if log.exists():
        log.unlink()
    results = run_commands(wt, lambda v: log, verify)
    failed = [f"{name}: {note}" for name, ok, _, _, note in results if not ok]
    return not failed, failed


# ---------- rounds ----------

def round_dir(rec, n):
    return rec / f"round-{n}"


def round_files(rec, n):
    d = round_dir(rec, n)
    return load(d / "findings.json"), load(d / "routing.json")


def open_findings(findings):
    return [f for f in (findings or {}).get("findings", []) if f.get("status") == "open"]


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
