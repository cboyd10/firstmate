#!/usr/bin/env python3
"""
review_validate: format checks, issue-quote checks, and the candidates merge
shared by review-pr and pickup-issue (review-checks library).

As a module only. review-pr's render_guide validates review.json with these
helpers; pickup-issue's pickup_round calls validate_findings() and
validate_routing(). Every error names the file and the path inside it.
"""

import json
import pathlib
import re
import sys

sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
# Find the atlassian-client library by name from this file's real location.
sys.path.insert(0, str(next(pathlib.Path(__file__).resolve().parents[3].glob("*/atlassian-client/scripts"))))
import firstmate_http  # noqa: E402

PLANNED_SECTIONS = ("criteria met", "merge check", "technical requirements", "should still")


class Errors(list):
    def add(self, file, path, message):
        self.append(f"{file}: {path}: {message}" if path else f"{file}: {message}")


def need(errs, file, path, obj, key, types, required=True, choices=None):
    if key not in obj or obj[key] is None:
        if required:
            errs.add(file, f"{path}.{key}" if path else key, "missing")
        return None
    value = obj[key]
    if not isinstance(value, types):
        errs.add(file, f"{path}.{key}" if path else key, f"expected {types if isinstance(types, type) else types[0]}")
        return None
    if choices and value not in choices:
        errs.add(file, f"{path}.{key}" if path else key, f"{value!r} is not one of {', '.join(choices)}")
    return value


def check_loc(errs, file, path, loc):
    if not isinstance(loc, dict):
        errs.add(file, path, "expected a location object")
        return
    if "ref" in loc:
        need(errs, file, path, loc, "ref", str)
        return
    need(errs, file, path, loc, "file", str)
    need(errs, file, path, loc, "line", int, required=False)
    need(errs, file, path, loc, "end", int, required=False)
    need(errs, file, path, loc, "side", str, required=False, choices=["old", "new"])


def normalize(text):
    lines = []
    for line in (text or "").splitlines():
        line = re.sub(r"^\s*h\d\.\s*", "", line)
        line = re.sub(r"^\s*(?:[*#-]+|\d+\.)\s+", "", line)
        lines.append(line)
    text = " ".join(lines).replace("{{", "").replace("}}", "")
    text = re.sub(r"[*_]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def issue_corpus(jira):
    parts = []
    for parent in jira:
        parts.append(parent.get("summary", ""))
        parts.extend(parent.get("sections", {}).values())
        for group in parent.get("subtasks", {}).values():
            for sub in group:
                parts += [sub.get("summary", ""), sub.get("description", "")]
    return " \u0000 ".join(normalize(p) for p in parts)


def has_planned_criteria(jira):
    for parent in jira:
        names = [n.lower() for n in parent.get("sections", {})]
        subs = parent.get("subtasks", {})
        if subs.get("acceptance_criteria"):
            return True
        texts = [s.get("description", "") for s in subs.get("technical_tasks", [])]
        if any(any(n.startswith(p) for p in PLANNED_SECTIONS) for n in names):
            return True
        # A task part is `*Criteria met:*` (jira-formats) or, in older issues, `h3. Criteria met`.
        if any(re.search(r"^\s*(?:h3\.\s*|\*)(" + "|".join(PLANNED_SECTIONS) + ")", t, re.I | re.M) for t in texts):
            return True
    return False


def load_entries():
    """{id: entry} from the ruleset's layer files and categories.md."""
    entries = {}
    folder = firstmate_http.RULESET_DIR
    files = [p for p in sorted(folder.glob("*.md")) if p.name not in ("README.md", "categories.md", "ignored.md", "lint-candidates.md")]
    files.append(folder / "categories.md")
    for path in files:
        if not path.exists():
            continue
        current, key = None, None
        for line in path.read_text().splitlines():
            m = re.match(r"^### (\S+) · (.+)$", line)
            if m:
                current = {"id": m.group(1), "text": m.group(2), "meta": "", "why": "", "instead": "", "body": "", "file": path.stem}
                entries[current["id"]] = current
                key = None
                continue
            if not current or not line.strip():
                continue
            if not current["meta"]:
                current["meta"] = line.strip()
            elif line.startswith("Why:"):
                current["why"], key = line[4:].strip(), "why"
            elif line.startswith("Instead:"):
                current["instead"], key = line[8:].strip(), "instead"
            elif key:
                current[key] += " " + line.strip()
            else:
                current["body"] += (" " if current["body"] else "") + line.strip()
    for e in entries.values():
        meta = [m.strip() for m in e["meta"].split("·")]
        e["kind"] = "category" if ("category" in meta[0] or "lens" in meta[0]) else "rule"
        src = next((m[5:].strip() for m in meta if m.startswith("from:")), "")
        if e["kind"] == "rule":
            e["status"], e["mode"] = meta[0], (meta[1] if len(meta) > 1 else "")
            e["source"], e["name"] = f"{e['file']} · {src}", e["id"]
        else:
            e["status"], e["mode"], e["source"] = meta[0], "", src
            e["name"], e["text"] = e["text"], e["body"]
    return entries


def merge_candidates(path, cands, source):
    """Add candidates to the running list at path; source names the PR folder or pickup. Returns the count."""
    if not cands:
        return 0
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.loads(path.read_text()) if path.exists() else {}
    today = firstmate_http.now()[:10]
    for c in cands:
        entry = data.setdefault(c["id"], {"kind": c["kind"], "text": c["text"], "draft": c.get("draft"),
                                          "prs": [], "examples": [], "first_seen": today, "decision": None})
        if source not in entry["prs"]:
            entry["prs"].append(source)
            if c.get("example"):
                entry["examples"].append({"pr": source, **c["example"]})
        entry["hits"] = len(entry["prs"])
        entry["last_seen"] = today
    firstmate_http.write_json(path, data)
    return len(cands)


# ---------- pickup-issue round files ----------

SEVERITIES = ("block", "nonblock", "question")
STATUSES = ("met", "not_met", "cant_tell", "elsewhere", "na")
COMMENT_FIELDS = ("suggested_comment", "post_as", "talk", "talking_points", "pr_note")
CAUSES = ("issue-gap", "deviation", "rule-miss", "regression")
LEAD_RULES = ("1", "2", "3", "4", "5", "6", "stuck", "cap")
RESOLUTIONS = ("fix", "accepted", "review-error")


def validate_findings(f, errs, *, round_no, tree, criteria, previous_ids, corpus, entries, file="findings.json"):
    """One pickup round's findings.json, checked against the round, criteria.json rows, earlier rounds'
    finding IDs, the issue text, and the ruleset's rule and category IDs."""
    if not isinstance(f, dict):
        errs.add(file, "", "expected a JSON object")
        return
    if need(errs, file, "", f, "round", int) not in (None, round_no):
        errs.add(file, "round", f"this is round {round_no}")
    mode = need(errs, file, "", f, "mode", str, choices=["full", "rereview"])
    if mode and mode != ("full" if round_no == 1 else "rereview"):
        errs.add(file, "mode", f"round {round_no} is {'full' if round_no == 1 else 'rereview'} (CHECKS.md §6)")
    if need(errs, file, "", f, "tree", str) not in (None, tree):
        errs.add(file, "tree", f"copy the snapshot tree from the brief: {tree}")
    checks = f.get("issue_checks")
    if round_no == 1:
        checks = need(errs, file, "", f, "issue_checks", dict) or {}
        for key in ("what", "why", "criteria"):
            ch = need(errs, file, "issue_checks", checks, key, dict)
            if ch is None:
                continue
            if need(errs, file, f"issue_checks.{key}", ch, "pass", bool):
                quote = need(errs, file, f"issue_checks.{key}", ch, "quote", str)
                need(errs, file, f"issue_checks.{key}", ch, "source", str)
                if quote and normalize(quote) not in corpus:
                    errs.add(file, f"issue_checks.{key}.quote", f"quote not found in the issue text: {quote[:80]!r}")
            else:
                need(errs, file, f"issue_checks.{key}", ch, "gap", str)
    elif checks is not None:
        errs.add(file, "issue_checks", "issue checks run in round 1 only")
    rows = {r["id"]: r for r in criteria.get("rows", [])}
    statuses = need(errs, file, "", f, "criteria", dict) or {}
    for cid, c in statuses.items():
        p = f"criteria[{cid!r}]"
        if cid not in rows:
            errs.add(file, p, "not a row in criteria.json; never add or renumber a row")
            continue
        status = need(errs, file, p, c, "status", str, choices=list(STATUSES))
        fixed_scope = rows[cid].get("scope", "in")
        if fixed_scope != "in" and status and status != fixed_scope:
            errs.add(file, f"{p}.status", f"criteria.json marks {cid} {fixed_scope}; keep it")
        for key in ("code", "tests"):
            for j, loc in enumerate(need(errs, file, p, c, key, list, required=False) or []):
                check_loc(errs, file, f"{p}.{key}[{j}]", loc)
    for cid, row in rows.items():
        if row.get("scope", "in") == "in" and cid not in statuses:
            errs.add(file, "criteria", f"no status for in-scope row {cid}")
    seen, findings = set(), need(errs, file, "", f, "findings", list) or []
    for i, x in enumerate(findings):
        p = f"findings[{i}]"
        if not isinstance(x, dict):
            errs.add(file, p, "expected an object")
            continue
        fid = need(errs, file, p, x, "id", str)
        if fid and not re.fullmatch(r"F\d+", fid):
            errs.add(file, f"{p}.id", f"{fid!r} should look like F1")
            fid = None
        if fid in seen:
            errs.add(file, f"{p}.id", f"{fid} is used twice")
        seen.add(fid)
        need(errs, file, p, x, "severity", str, choices=list(SEVERITIES))
        status = need(errs, file, p, x, "status", str, choices=["open", "fixed"])
        need(errs, file, p, x, "title", str)
        for j, t in enumerate(need(errs, file, p, x, "triggers", list) or []):
            ref = need(errs, file, f"{p}.triggers[{j}]", t, "ref", str)
            if ref and ref not in rows and ref not in entries:
                errs.add(file, f"{p}.triggers[{j}]", f"unknown ID {ref!r}: a criteria row, rule, or category")
        for j, loc in enumerate(need(errs, file, p, x, "locations", list) or []):
            check_loc(errs, file, f"{p}.locations[{j}]", loc)
        need(errs, file, p, x, "body", str)
        if status == "fixed" and not x.get("fixed_reason"):
            errs.add(file, p, "a fixed finding needs fixed_reason citing the new code")
        for key in COMMENT_FIELDS:
            if key in x:
                errs.add(file, f"{p}.{key}", "a pickup finding has no comment fields")
    for cid, c in statuses.items():
        if isinstance(c, dict) and c.get("status") == "not_met" and not any(
                isinstance(x, dict) and x.get("severity") == "block" and x.get("status") == "open"
                and any(t.get("ref") == cid for t in x.get("triggers", []) if isinstance(t, dict)) for x in findings):
            errs.add(file, f"criteria[{cid!r}]", "not_met needs an open block finding it triggers")
    previous_ids = set(previous_ids)
    for fid in sorted(previous_ids - seen, key=lambda s: int(s[1:])):
        errs.add(file, "findings", f"{fid} was in an earlier round; keep it (open or fixed)")
    top = max((int(s[1:]) for s in previous_ids), default=0)
    for fid in sorted(seen - previous_ids - {None}, key=lambda s: int(s[1:])):
        if int(fid[1:]) <= top:
            errs.add(file, f"findings[{fid}]", f"new findings continue after F{top}")
    for i, c in enumerate(need(errs, file, "", f, "candidates", list, required=False) or []):
        p = f"candidates[{i}]"
        cid = need(errs, file, p, c, "id", str)
        if cid and not re.fullmatch(r"(rule|lint):[a-z0-9-]+:[a-z0-9-]+", cid):
            errs.add(file, f"{p}.id", f"{cid!r} should look like rule:spring-boot:kebab-words")
        need(errs, file, p, c, "kind", str, choices=["rule", "lint"])
        need(errs, file, p, c, "text", str)


def validate_routing(routing, errs, *, findings, round_no, fix_attempts, closed=(), file="routing.json"):
    """One round's routing.json against its findings: one entry per open finding, a cause on each,
    the six-rule route, and the lead's resolution. Refuses `fix` past a fix attempt or in round 3.
    closed: IDs the lead already resolved accepted or review-error in an earlier round; they need no entry."""
    if not isinstance(routing, dict):
        errs.add(file, "", "expected a JSON object keyed by finding ID")
        return
    open_ids = [x["id"] for x in findings.get("findings", []) if x.get("status") == "open"]
    for fid in open_ids:
        if fid not in routing and fid not in closed:
            errs.add(file, "", f"no entry for open finding {fid}")
    for fid, r in routing.items():
        p = fid
        if fid not in open_ids:
            errs.add(file, p, "not an open finding in findings.json")
            continue
        route = need(errs, file, p, r, "route", str, choices=["fix", "lead"])
        cause = need(errs, file, p, r, "cause", str, choices=list(CAUSES) + ["review-error"])
        need(errs, file, p, r, "cause_note", str)
        if route == "fix":
            if fix_attempts.get(fid, 0) >= 1:
                errs.add(file, f"{p}.route", "already had its fix attempt; route it to the lead with rule stuck")
            if round_no >= 3:
                errs.add(file, f"{p}.route", "round 3 makes no more fixes; route it to the lead with rule cap")
            need(errs, file, p, r, "instruction", str, required=False)
        elif route == "lead":
            need(errs, file, p, r, "rule", str, choices=list(LEAD_RULES))
            need(errs, file, p, r, "question", str, required=False)
            answer = need(errs, file, p, r, "answer", str, required=False)
            resolution = need(errs, file, p, r, "resolution", str, required=False, choices=list(RESOLUTIONS))
            if resolution and not answer:
                errs.add(file, p, "a resolution needs the lead's answer")
            if resolution in ("accepted", "review-error"):
                need(errs, file, p, r, "resolution_note", str)
            if (cause == "review-error") != (resolution == "review-error"):
                errs.add(file, f"{p}.cause", "review-error is the cause exactly when the lead's resolution is review-error")
        if cause == "review-error" and route != "lead":
            errs.add(file, f"{p}.cause", "only the lead's answer sets review-error")


def routing_outcome(routing, findings, round_no, closed=()):
    """The stage a valid routing leads to: needs-input, implementing, done, or stopped."""
    open_ids = [x["id"] for x in findings.get("findings", [])
                if x.get("status") == "open" and (x["id"] in routing or x["id"] not in closed)]
    entries = [routing[fid] for fid in open_ids]
    if any(e["route"] == "lead" and not e.get("resolution") for e in entries):
        return "needs-input"
    fixes = [e for e in entries if e["route"] == "fix" or e.get("resolution") == "fix"]
    if not fixes:
        return "done"
    return "stopped" if round_no >= 3 else "implementing"
