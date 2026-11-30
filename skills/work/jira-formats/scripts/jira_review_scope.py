"""
jira_review_scope: the Jira scope module a review is handed (review-checks
CHECKS.md §1; the judging rules are REVIEW-SCOPE.md beside this folder).

It reads a Jira issue record (atlassian-client jira_fetch's parents list,
with sections and sub-tasks already parsed) and gives the shared review
core what it can't know itself:
  summary(issue, key)          the issue title for a brief's heading
  issue_lines(issue, keys)     the brief's Issue sections
  extract_criteria(issue, key) criteria.json rows with IDs and scope
  guide_layers(issue, key)     layer names from the Implementation guide's paths
  issue_corpus(issue)          the issue text quotes are matched against
  has_planned_criteria(issue)  whether rows come only from planned sections

As a module only: review-pr and pickup-issue hand it to review-checks.
"""

import pathlib
import re
import sys

sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
# The review-checks library by name from this file's real location (Paths rule 3).
sys.path.insert(0, str(next(pathlib.Path(__file__).resolve().parents[3].glob("*/review-checks/scripts"))))
from review_brief import layer_files  # noqa: E402
from review_validate import normalize  # noqa: E402

PLANNED_SECTIONS = ("criteria met", "merge check", "technical requirements", "should still")


def summary(parents, key):
    parent, _, _ = locate(parents, key)
    return parent["summary"] if parent else ""


def issue_lines(parents, keys, this="this PR"):
    """The brief's Issue sections for the reviewed keys (a PR title's, or the pickup's)."""
    if not parents:
        return ["## Issue", "", "No Jira issue: Purpose and Coverage are omitted. Write a no-issue review (REVIEW-SCOPE.md, Scope).", ""]
    out = []
    for parent in parents:
        out += [f"## Issue {parent['key']} ({parent['type']}, {parent['status']}): {parent['summary']}", ""]
        if parent.get("epic"):
            out += [f"Epic: {parent['epic']}", ""]
        for heading, text in parent["sections"].items():
            out += [f"### {'Description' if heading == '_intro' else heading}", "", text, ""]
        subs = parent["subtasks"]
        if subs["acceptance_criteria"]:
            out += ["### Acceptance criteria (sub-tasks)", ""]
            for c in subs["acceptance_criteria"]:
                out.append(f"- {c['key']} ({c['status']}): {c['summary']}")
                if c["description"].strip():
                    out.append("  " + c["description"].strip().replace("\n", "\n  "))
            out.append("")
        task_keys = [t["key"] for t in subs["technical_tasks"]]
        if subs["technical_tasks"]:
            out += [f"### Technical tasks (only {this}'s task in full; criteria of the others are `elsewhere`)", ""]
            for t in subs["technical_tasks"]:
                mine = t["key"] in keys
                out.append(f"- {t['key']} ({t['status']}): {t['summary']}{f'  ← {this}' if mine else ''}")
                if mine and t["description"].strip():
                    out.append("  " + t["description"].strip().replace("\n", "\n  "))
            out.append("")
        for group in ("defects", "other"):
            for s in subs[group]:
                out.append(f"- {s['type']} {s['key']} ({s['status']}): {s['summary']}")
        unmatched = [k for k in keys if k in parent["via"] and k != parent["key"] and k not in task_keys]
        if parent["key"] not in keys and not any(k in task_keys for k in keys):
            unmatched = unmatched or [k for k in keys if k in parent["via"]]
        if unmatched:
            out += ["", f"The PR title's key {', '.join(unmatched)} couldn't be matched to a technical task: review against the "
                        "whole parent and add an Issue gaps entry saying so (REVIEW-SCOPE.md, Scope)."]
        out.append("")
    return out


# ---------- criteria rows ----------

BULLET = re.compile(r"^\s*(?:[*#-]+|\d+\.)\s+(.*\S)\s*$")
CODE_PATH = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)+[\w.-]+\.(?:java|kt|ts|html|scss|css|sql|xml|ya?ml|properties|json))\b")


def bullets(text):
    return [m.group(1).strip() for line in (text or "").splitlines() if (m := BULLET.match(line))]


def lines_or_bullets(text):
    """Bullets when the text has any; otherwise its non-empty lines (a short Technical requirements part)."""
    found = bullets(text)
    return found or [l.strip() for l in (text or "").splitlines() if l.strip()]


def task_part(body, name):
    """The text of one `*{name}:*` (or `h3. {name}`) part of a technical task, or None."""
    m = re.search(rf"(?msi)^(?:\*{re.escape(name)}:\*|h3\.\s*{re.escape(name)}:?\s*$)(.*?)(?=^\*[A-Z][^*\n]*:\*|^h3\.|\Z)", body or "")
    return m.group(1) if m else None


def section(parent, name):
    for heading, text in parent.get("sections", {}).items():
        if heading.strip().lower().rstrip(":") == name.lower():
            return text
    return ""


def locate(parents, key):
    """(parent, kind, sub-task) for a key: kind is parent, bug, task, defect, or other."""
    for parent in parents:
        if parent["key"] == key:
            return parent, ("bug" if parent.get("type") == "Bug" else "parent"), None
        for group, kind in (("technical_tasks", "task"), ("defects", "defect"), ("acceptance_criteria", "other"), ("other", "other")):
            for sub in parent.get("subtasks", {}).get(group, []):
                if sub["key"] == key:
                    return parent, kind, sub
    return None, None, None


def strip_test(text):
    return re.sub(r"^Test:\s*", "", text.strip(), flags=re.I)


def parent_rows(parent):
    """[(type, quote, source)] from the parent's planned sections, in issue order."""
    k = parent["key"]
    rows = [("TR", t, f"{k} · Technical requirements") for t in lines_or_bullets(section(parent, "Technical requirements"))]
    rows += [("TC", t, f"{k} · Test criteria") for t in bullets(section(parent, "Test criteria"))]
    acs = [(s["summary"].strip(), f"{k} · Acceptance criterion {s['key']}") for s in parent.get("subtasks", {}).get("acceptance_criteria", [])]
    acs = acs or [(t, f"{k} · Acceptance Criteria") for t in bullets(section(parent, "Acceptance Criteria"))]
    rows += [("SS" if t.lower().startswith("should still") else "AC", t, src) for t, src in acs]
    return rows


def extract_criteria(parents, key):
    """criteria.json for the key: rows with IDs and scope, numbered per type in issue order (REVIEW-SCOPE.md, Rows)."""
    parent, kind, sub = locate(parents, key)
    if parent is None:
        raise ValueError(f"{key} isn't in the issue record")
    of = f" of {parent['key']}" if sub else ""
    scope_text = f"{kind} {key}{of}"
    planned = has_planned_criteria([parent])
    if not planned:
        return {"scope": scope_text, "kind": kind, "planned": False, "rows": []}
    rows = [{"type": t, "quote": q, "source": s, "scope": "in"} for t, q, s in parent_rows(parent)]
    if kind == "task":
        tasks = parent.get("subtasks", {}).get("technical_tasks", [])
        met = {t["key"]: [strip_test(b) for b in bullets(task_part(t.get("description"), "Criteria met"))] for t in tasks}
        mine = {normalize(b) for b in met.get(key, [])}
        for r in rows:
            if r["type"] not in ("AC", "TC"):
                continue
            n = normalize(r["quote"])
            if n in mine:
                mine.discard(n)
                continue
            owner = next((t for t, bs in met.items() if t != key and n in {normalize(b) for b in bs}), None)
            r["scope"], r["reason"] = "elsewhere", (f"delivered by {owner}" if owner else "in no task's Criteria met")
        for b in bullets(task_part(sub.get("description"), "Criteria met")):
            if normalize(strip_test(b)) in mine:
                rows.append({"type": "TC" if re.match(r"Test:", b.strip(), re.I) else "AC", "quote": strip_test(b),
                             "source": f"{key} · Criteria met", "scope": "in"})
        merge = (task_part(sub.get("description"), "Merge check") or "").strip()
        if merge:
            rows.append({"type": "TC", "quote": " ".join(merge.split()), "source": f"{key} · Merge check", "scope": "in"})
    elif kind == "defect":
        told = normalize(f"{sub.get('summary', '')} {sub.get('description', '')}")
        named = [r for r in rows if r["type"] in ("AC", "TC") and normalize(r["quote"]) in told]
        for r in rows:
            if r["type"] == "SS" or (r["type"] in ("AC", "TC") and r not in named):
                r["scope"], r["reason"] = "na", f"not the behavior {key} says broke"
        if not named:
            rows.append({"type": "AC", "quote": sub["summary"].strip(), "source": f"{key} · Defect", "scope": "in"})
    counts = {}
    for r in rows:
        counts[r["type"]] = counts.get(r["type"], 0) + 1
        r["id"] = f"{r['type']}-{counts[r['type']]}"
    rows = [{"id": r["id"], **{k: v for k, v in r.items() if k != "id"}} for r in rows]
    return {"scope": scope_text, "kind": kind, "planned": True, "rows": rows}


def guide_layers(parents, key):
    """Layer names picked from the paths the Implementation guide names."""
    parent, _, sub = locate(parents, key)
    text = section(parent, "Implementation guide") if parent else ""
    if sub:
        text += "\n" + (task_part(sub.get("description"), "Implementation guide") or "")
    paths = [{"path": p} for p in CODE_PATH.findall(text)]
    return [n.removesuffix(".md") for n in layer_files(paths) if n != "all-layers.md"]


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
