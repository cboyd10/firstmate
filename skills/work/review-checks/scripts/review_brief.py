#!/usr/bin/env python3
"""
review_brief: build the brief a review reads. Shared by review-pr and
pickup-issue (review-checks library).

Usage:
  review_brief.py --pre --issue ISSUE.json --layers L,... --repo PATH --out DIR
      PRE-REVIEW BRIEF: writes DIR/pre-brief.md and DIR/criteria.json
      (criteria rows with IDs; no diff).
  review_brief.py --local --worktree PATH --base COMMIT --tree SHA
                  --criteria criteria.json --approach approach.json
                  --trace trace.json [--previous DIR ...] [--since SHA] --out FILE
      REVIEW BRIEF for a local change: the diff from COMMIT to the snapshot
      tree SHA, plus the APPROACH, the choices, and earlier rounds.

As a module: review-pr's review_intake calls brief() with a fetched PR; the
pre and local modes above call it the same way. Read-only toward git.
"""

import argparse
import fnmatch
import json
import pathlib
import re
import subprocess
import sys

sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
# Find the atlassian-client library by name from this file's real location.
sys.path.insert(0, str(next(pathlib.Path(__file__).resolve().parents[3].glob("*/atlassian-client/scripts"))))
import firstmate_http  # noqa: E402
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from review_validate import has_planned_criteria, normalize  # noqa: E402

GLOSSARY_LIMIT = 20_000
GLOSSARY_PATHS = [".claude/context/GLOSSARY.md", ".claude/context/CONTEXT.md"]
ADR_DIRS = ["docs/adr", ".claude/context/adr"]


def load(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text())
    except (OSError, json.JSONDecodeError):
        return default


def git(clone, *args):
    return subprocess.run(["git", "-C", str(clone), *args], capture_output=True, text=True)


def is_generated(path, patterns):
    for pattern in patterns:
        rest = pattern[3:] if pattern.startswith("**/") else None
        if rest is not None and (fnmatch.fnmatch(path, rest) or fnmatch.fnmatch(path, "*/" + rest)):
            return True
        if rest is None and fnmatch.fnmatch(path, pattern):
            return True
    return False


def has_commit(clone, commit):
    return bool(commit) and git(clone, "cat-file", "-e", f"{commit}^{{commit}}").returncode == 0


def since_diff(clone, old, new):
    """(since dict, diff text) for a re-review; diff text is None on a fallback."""
    if not clone:
        return {"from_commit": old, "files": {}, "fallback": "no clone"}, None
    if not has_commit(clone, old) or git(clone, "merge-base", "--is-ancestor", old, new).returncode != 0:
        return {"from_commit": old, "files": {}, "fallback": "force-push"}, None
    if git(clone, "rev-list", "--merges", f"{old}..{new}").stdout.strip():
        return {"from_commit": old, "files": {}, "fallback": "target merged in"}, None
    text = git(clone, "diff", "-U3", "--no-color", old, new).stdout
    files, path, line = {}, None, 0
    for row in text.splitlines():
        if row.startswith("+++ "):
            path = None if row[4:] == "/dev/null" else row[6:]
        elif row.startswith("@@"):
            line = int(re.search(r"\+(\d+)", row).group(1))
        elif path and row.startswith("+") and not row.startswith("+++"):
            files.setdefault(path, []).append(line)
            line += 1
        elif path and not row.startswith("-"):
            line += 1
    return {"from_commit": old, "files": files, "fallback": None}, text


def repo_docs(clone, commit):
    """Glossary text (cut at 20 KB) and ADR titles with paths, at the head commit."""
    glossary, source = None, None
    for rel in GLOSSARY_PATHS:
        shown = git(clone, "show", f"{commit}:{rel}")
        if shown.returncode == 0:
            glossary, source = shown.stdout, f"committed at the head commit ({rel})"
            break
    if glossary is None:
        common = git(clone, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip()
        candidates = [pathlib.Path(common).parent] if common else []
        candidates.append(pathlib.Path(clone))
        for base in candidates:
            for rel in GLOSSARY_PATHS:
                if (base / rel).is_file():
                    glossary, source = (base / rel).read_text(), f"working copy {base / rel}"
                    break
            if glossary is not None:
                break
    if glossary is not None and len(glossary.encode()) > GLOSSARY_LIMIT:
        glossary = glossary.encode()[:GLOSSARY_LIMIT].decode("utf-8", "ignore") + \
            f"\n\n[Cut at 20 KB; read the rest with `git -C {clone} show {commit}:{GLOSSARY_PATHS[0]}` if needed.]"
    adrs = []
    for folder in ADR_DIRS:
        listed = git(clone, "ls-tree", "--name-only", f"{commit}:{folder}")
        for name in sorted(listed.stdout.split()) if listed.returncode == 0 else []:
            if not name.endswith(".md") or name.lower() == "readme.md":
                continue
            head = git(clone, "show", f"{commit}:{folder}/{name}").stdout.splitlines()
            title = next((l.lstrip("# ").strip() for l in head if l.startswith("#")), name)
            adrs.append((f"{folder}/{name}", title))
    return glossary, source, adrs


def trim_hunks(hunks, context):
    """Hunks with at most `context` unchanged lines around each change."""
    out = []
    for h in hunks:
        lines = h["lines"]
        keep = set()
        for i, l in enumerate(lines):
            if l["type"] != "CONTEXT":
                keep.update(range(max(0, i - context), min(len(lines), i + context + 1)))
        if not keep:
            continue
        run = []
        for i in sorted(keep):
            if run and i != run[-1] + 1:
                out.append({"lines": [lines[j] for j in run], "truncated": False})
                run = []
            run.append(i)
        out.append({"lines": [lines[j] for j in run], "truncated": h.get("truncated", False)})
    return out


def diff_text(hunks):
    out = []
    for h in hunks:
        first = h["lines"][0]
        out.append(f"@@ near line {first['new'] if first['new'] is not None else first['old']} @@")
        for line in h["lines"]:
            sign = {"ADDED": "+", "REMOVED": "-"}.get(line["type"], " ")
            number = line["old"] if line["type"] == "REMOVED" else line["new"]
            out.append(f"{number if number is not None else '':>5} {sign} {line['text']}")
        if h.get("truncated"):
            out.append("      … hunk truncated by Bitbucket")
    return "\n".join(out)


def thread_lines(message, depth=0):
    indent = "  " * depth
    text = (message.get("text") or "").strip().replace("\n", f"\n{indent}  ")
    lines = [f"{indent}- **{message['author']}** ({message.get('created') or ''}, id {message['id']}): {text}"]
    for reply in message.get("replies", []):
        lines.extend(thread_lines(reply, depth + 1))
    return lines


def thread_header(n, t):
    where = f"{t['file']}:{t['line']}" if t.get("file") else "PR-level"
    orphaned = " (orphaned: the line changed since)" if t.get("orphaned") else ""
    return f"### C{n} · Bitbucket id {t['id']} · {t['state']} {t['kind']} · {where}{orphaned}"


def layer_files(files):
    names = ["all-layers.md"]
    for f in files:
        if f.get("generated"):
            continue
        path = f["path"]
        test = re.search(r"(^|/)(test|tests|e2e)/|\.spec\.|Test\.java$|IT\.java$", path)
        if test:
            names.append("testing.md")
        if path.endswith(".java"):
            names.append("spring-boot.md")
        elif re.search(r"\.(ts|html|scss|css)$", path):
            names.append("angular.md")
        elif path.endswith(".sql"):
            names.append("oracle-sql.md")
    return list(dict.fromkeys(names))


def slugs_in(name):
    path = firstmate_http.ruleset_file(name)
    return re.findall(r"`?((?:rule|lint):[a-z0-9-]+:[a-z0-9-]+)`?", path.read_text()) if path.exists() else []


def rules_section(files, reviews_root, names=None):
    """Layer rules (picked from the changed files, or the given file names), categories, and candidate slugs."""
    out = ["## Rules", "", "The team ruleset for the layers this change touches, then the review categories. "
           "Severity follows CHECKS.md §4's table.", ""]
    for name in (names or layer_files(files)) + ["categories.md"]:
        path = firstmate_http.ruleset_file(name)
        if path.exists():
            body = re.sub(r"^<!--.*?-->\n", "", path.read_text(), flags=re.S)
            out += [f"### File: {name}", "", body.strip(), ""]
    ignored = slugs_in("ignored.md") + slugs_in("lint-candidates.md")
    existing = sorted((load(reviews_root / "candidates.json", {}) or {}).keys())
    out += ["### Candidate slugs", "",
            "Never offer these (ignored or sent to lint): " + (", ".join(f"`{s}`" for s in ignored) or "none yet."),
            "", "Already on the running list; reuse the slug for the same thing: " + (", ".join(f"`{s}`" for s in existing) or "none yet."), ""]
    return out


def header_lines(pr, role, clone_note, run_no):
    author = pr["author"]["display"] if isinstance(pr["author"], dict) else pr["author"]
    return [f"# {pr['title']}", "",
            f"- PR: {pr['url']}",
            f"- Author: {author}",
            f"- Your role: {'author (your own PR)' if role == 'author' else 'reviewer'}",
            f"- Branches: `{pr['from_branch']}` → `{pr['to_branch']}`",
            f"- Head commit: `{pr['head_commit']}`",
            f"- Code context: {clone_note}",
            f"- Run: {run_no}", ""]


def issue_lines(pr, parents, this="this PR"):
    if not parents:
        return ["## Issue", "", "No Jira issue: Purpose and Coverage are omitted. Write a no-issue review (CHECKS.md §1).", ""]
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
                mine = t["key"] in pr["jira_keys"]
                out.append(f"- {t['key']} ({t['status']}): {t['summary']}{f'  ← {this}' if mine else ''}")
                if mine and t["description"].strip():
                    out.append("  " + t["description"].strip().replace("\n", "\n  "))
            out.append("")
        for group in ("defects", "other"):
            for s in subs[group]:
                out.append(f"- {s['type']} {s['key']} ({s['status']}): {s['summary']}")
        unmatched = [k for k in pr["jira_keys"] if k in parent["via"] and k != parent["key"] and k not in task_keys]
        if parent["key"] not in pr["jira_keys"] and not any(k in task_keys for k in pr["jira_keys"]):
            unmatched = unmatched or [k for k in pr["jira_keys"] if k in parent["via"]]
        if unmatched:
            out += ["", f"The PR title's key {', '.join(unmatched)} couldn't be matched to a technical task: review against the "
                        "whole parent and add an Issue gaps entry saying so (CHECKS.md §1)."]
        out.append("")
    return out


def previous_review_lines(previous, dismissed, since):
    if not previous:
        return []
    out = ["## Previous review", "", f"Reviewed at commit `{previous.get('commit', '')[:12]}`. Keep every ID; re-check each open finding.", ""]
    top = 0
    for f in previous.get("findings", []):
        top = max(top, int(f["id"][1:]))
        loc = ", ".join(f"{l['file']}:{l.get('line', '')}" for l in f.get("locations", []))
        state = "dismissed" if f["id"] in dismissed else f["status"]
        out.append(f"- {f['id']} · {f['severity']} · {state} · {loc} · {f['title']}")
    changed_files = (since or {}).get("files") or {}
    if dismissed:
        out += ["", "Dismissed by the reader (don't raise again unless marked “code changed since”):"]
        for fid, d in dismissed.items():
            touched = any(set(changed_files.get(l["file"], [])) & set(range(l.get("line") or 0, (l.get("end") or l.get("line") or 0) + 1))
                          for l in d.get("locations", []))
            out.append(f"- {fid}: {d['reason']}" + ("  ← code changed since" if touched else ""))
    out += ["", f"Highest finding ID so far: F{top}. New findings start at F{top + 1}.", ""]
    return out


def brief(pr, parents, role, clone, clone_note, run_no, previous, dismissed, since, since_text, reviews_root):
    lines = header_lines(pr, role, clone_note, run_no)
    lines += ["## PR description", "", pr["description"].strip() or "_No description._", ""]
    lines += issue_lines(pr, parents)
    lines += rules_section(pr["files"], reviews_root)
    if clone:
        lines += repo_docs_lines(clone, pr["head_commit"])
    lines += previous_review_lines(previous, dismissed, since)
    if since_text is not None:
        lines += ["## Since your last review", "", f"`git diff {since['from_commit'][:12]} {pr['head_commit'][:12]}` (3 context lines):", "",
                  "```diff", since_text.strip() or "(no changes)", "```", ""]
    elif since:
        lines += ["## Since your last review", "", f"No since-diff ({since['fallback']}): do a full review that keeps the IDs.", ""]
    lines += [f"## Existing threads ({len(pr['threads'])})", ""]
    for n, t in enumerate(pr["threads"], 1):
        lines += [thread_header(n, t), ""] + thread_lines(t) + [""]
    lines += diff_lines(pr["files"], 3 if clone else 10)
    return "\n".join(lines)


def repo_docs_lines(clone, commit):
    glossary, source, adrs = repo_docs(clone, commit)
    lines = ["## Repo docs", ""]
    lines += [f"### Glossary ({source})", "", glossary.strip(), ""] if glossary else ["No glossary in this repo.", ""]
    if adrs:
        lines += ["### ADRs (titles; open one with `git -C " + str(clone) + f" show {commit[:12]}:PATH` only if relevant)", ""]
        lines += [f"- {title} · `{path}`" for path, title in adrs] + [""]
    return lines


def diff_lines(files, context):
    generated = [f["path"] for f in files if f["generated"]]
    lines = ["## Diff", "", f"Columns: line number (old for removed lines, new otherwise), +/-, text. {context} context lines.", ""]
    if generated:
        lines += ["Generated files, not shown (give each a one-line explain): " + ", ".join(f"`{p}`" for p in generated), ""]
    for f in files:
        if f["generated"]:
            continue
        moved = f" (from {f['old_path']})" if f.get("old_path") and f["old_path"] != f["path"] else ""
        lines += [f"### {f['path']} ({f['change']}){moved}", ""]
        if f["binary"]:
            lines += ["_Binary file._", ""]
            continue
        lines += ["```diff", diff_text(trim_hunks(f["hunks"], context)), "```", ""]
    return lines


# ---------- criteria rows (pre mode) ----------

BULLET = re.compile(r"^\s*(?:[*#-]+|\d+\.)\s+(.*\S)\s*$")
CODE_PATH = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)+[\w.-]+\.(?:java|kt|ts|html|scss|css|sql|xml|ya?ml|properties|json))\b")
NOT_LAYERS = {"README", "all-layers", "categories", "ignored", "lint-candidates"}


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
    """criteria.json for the key: rows with IDs and scope, numbered per type in issue order (CHECKS.md §1)."""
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


def known_layers():
    return sorted(p.stem for p in firstmate_http.RULESET_DIR.glob("*.md") if p.stem not in NOT_LAYERS)


def layer_names(layers):
    return ["all-layers.md"] + [f"{l}.md" for l in layers if l != "all-layers"]


def criteria_lines(criteria):
    out = ["## Criteria rows", "",
           f"Scope: {criteria['scope']}. Use these IDs as given; never add, drop, merge, or renumber a row (CHECKS.md §1).", ""]
    if not criteria["rows"]:
        out += ["No criteria rows: the issue has no planned criteria section." if not criteria.get("planned")
                else "No criteria rows.", ""]
    for r in criteria["rows"]:
        note = "" if r["scope"] == "in" else f" · {r['scope']}: {r.get('reason', '')}"
        out.append(f"- **{r['id']}** ({r['source']}{note}): {r['quote']}")
    return out + [""]


def pre_brief(parents, key, criteria, layers, repo):
    """The PRE-REVIEW BRIEF: issue, criteria rows, the layers' rules, repo docs; no diff."""
    parent, _, _ = locate(parents, key)
    lines = [f"# PRE-REVIEW BRIEF · {key}: {parent['summary'] if parent else ''}", "",
             "What the review will hold this change to, read before any code. Layers: "
             + (", ".join(layers) or "none named yet") + ".", ""]
    lines += criteria_lines(criteria)
    lines += issue_lines({"jira_keys": [key]}, parents, this="this pickup")
    lines += rules_section([], firstmate_http.reviews_dir(), layer_names(layers))
    if repo:
        lines += repo_docs_lines(repo, "HEAD")
    return "\n".join(lines)


# ---------- local mode ----------

def snapshot_tree(worktree):
    """The working tree, untracked files included and gitignored ones left out, as a git tree object.
    Goes through a temporary index file, so the real index, branch, and stash are untouched."""
    import os
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": str(pathlib.Path(tmp) / "index")}
        run = lambda *a: subprocess.run(["git", "-C", str(worktree), *a], capture_output=True, text=True, env=env, check=True)
        run("read-tree", "HEAD")
        run("add", "-A")
        return run("write-tree").stdout.strip()


def has_tree(worktree, sha):
    return bool(sha) and git(worktree, "cat-file", "-e", f"{sha}^{{tree}}").returncode == 0


def parse_diff(text, patterns=()):
    """git diff text → bundle-shaped files: path, change, old_path, binary, generated, hunks."""
    files, f, hunk, old, new = [], None, None, 0, 0
    for row in text.splitlines():
        if row.startswith("diff --git "):
            m = re.match(r"diff --git a/(.*) b/(.*)$", row)
            f = {"path": m.group(2), "old_path": m.group(1), "change": "MODIFY", "binary": False, "hunks": []}
            files.append(f)
            hunk = None
        elif f is None:
            continue
        elif row.startswith("new file mode"):
            f["change"] = "ADD"
        elif row.startswith("deleted file mode"):
            f["change"] = "DELETE"
        elif row.startswith("rename from "):
            f["change"] = "MOVE"
        elif row.startswith("Binary files "):
            f["binary"] = True
        elif row.startswith("@@"):
            m = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)", row)
            old, new = int(m.group(1)), int(m.group(2))
            hunk = {"lines": [], "truncated": False}
            f["hunks"].append(hunk)
        elif hunk is not None and row[:1] in ("+", "-", " ") and not row.startswith(("+++ ", "--- ")):
            kind = {"+": "ADDED", "-": "REMOVED", " ": "CONTEXT"}[row[0]]
            hunk["lines"].append({"type": kind, "old": None if kind == "ADDED" else old,
                                  "new": None if kind == "REMOVED" else new, "text": row[1:]})
            old += kind != "ADDED"
            new += kind != "REMOVED"
    for f in files:
        f["generated"] = is_generated(f["path"], patterns)
    return files


def local_files(worktree, old, new):
    text = git(worktree, "diff", "-U3", "--no-color", "-M", old, new).stdout
    return parse_diff(text, firstmate_http.read_list("generated-files.txt"))


def approach_lines(approach):
    out = ["## The APPROACH (approved by the lead)", ""]
    out += [f"- {s}" for s in approach.get("summary", [])] + [""]
    out += ["Paths: " + ", ".join(f"`{p}`" for p in approach.get("paths", [])),
            "Layers: " + ", ".join(approach.get("layers", [])), ""]
    if approach.get("test_seams"):
        out += ["Test seams:"] + [f"- {t['seam']} · catches: {t['catches']} · misses: {t['misses']}" for t in approach["test_seams"]] + [""]
    if approach.get("no_tdd"):
        out += ["No-TDD lines (no test expected; the check replaces it):"]
        out += [f"- {', '.join(n['criteria'])} · {n['reason']} · check: {n['check']}" for n in approach["no_tdd"]] + [""]
    if approach.get("docs"):
        out += ["Docs: " + ", ".join(f"`{d['path']}` ({d['for']})" for d in approach["docs"]), ""]
    if approach.get("out_of_scope"):
        out += ["Out of scope:"] + [f"- {o}" for o in approach["out_of_scope"]] + [""]
    return out


def choices_lines(trace):
    out = ["## The implementer's choices (the description, for CHECKS.md)", ""]
    for c in trace.get("choices", []):
        out.append(f"- {c['choice']} · instead of: {c.get('alternative', '')} · why: {c.get('reason', '')} · {c.get('cite', '')}")
    return out + (["None."] if not trace.get("choices") else []) + [""]


def previous_rounds_lines(previous):
    """Earlier rounds' findings with their routing; previous is [(n, findings, routing)]."""
    if not previous:
        return []
    out = ["## Previous rounds", "", "Keep every ID; re-check each open finding (CHECKS.md §6).", ""]
    top = 0
    for n, findings, routing in previous:
        out += [f"### Round {n}", ""]
        for f in findings.get("findings", []):
            top = max(top, int(f["id"][1:]))
            loc = ", ".join(f"{l['file']}:{l.get('line', '')}" for l in f.get("locations", []) if "file" in l)
            r = routing.get(f["id"], {})
            route = ""
            if r:
                route = f" · routed {r['route']}" + (f" (rule {r['rule']})" if r.get("rule") else "")
                if r.get("resolution"):
                    route += f" · lead: {r['resolution']}" + (f", {r['resolution_note']}" if r.get("resolution_note") else "")
            out.append(f"- {f['id']} · {f['severity']} · {f['status']} · {loc} · {f['title']}{route}")
        out.append("")
    return out + [f"Highest finding ID so far: F{top}. New findings start at F{top + 1}.", ""]


def local_brief(worktree, base, tree, parents, key, criteria, approach, trace, round_no, previous=(), since=None):
    """The REVIEW BRIEF for one pickup round: the diff base → snapshot tree, plus the local sections."""
    parent, _, _ = locate(parents, key)
    lines = [f"# REVIEW BRIEF · {key} round {round_no}: {parent['summary'] if parent else ''}", "",
             f"- Worktree: {worktree}", f"- Base commit: `{base}`", f"- Snapshot tree: `{tree}` (copy it into findings.json `tree`)",
             f"- Mode: {'full' if round_no == 1 else 'rereview'}", "- Code context: local mode; read files in the worktree directly, read-only (CHECKS.md §7).", ""]
    lines += approach_lines(approach)
    lines += choices_lines(trace)
    lines += criteria_lines(criteria)
    lines += issue_lines({"jira_keys": [key]}, parents, this="this pickup")
    lines += rules_section([], firstmate_http.reviews_dir(), layer_names(approach.get("layers", [])))
    lines += repo_docs_lines(worktree, tree)
    lines += previous_rounds_lines(previous)
    if since:
        if has_tree(worktree, since):
            text = git(worktree, "diff", "-U3", "--no-color", "-M", since, tree).stdout
            lines += ["## Since last round", "", f"`git diff {since[:12]} {tree[:12]}` (3 context lines):", "",
                      "```diff", text.strip() or "(no changes)", "```", ""]
        else:
            lines += ["## Since last round", "", "No since-diff (the last round's snapshot is gone): do a full re-review that keeps the IDs.", ""]
    lines += diff_lines(local_files(worktree, base, tree), 3)
    return "\n".join(lines)


def previous_from(dirs):
    out = []
    for d in dirs:
        d = pathlib.Path(d)
        n = int(re.sub(r"\D", "", d.name) or 0)
        out.append((n, load(d / "findings.json", {}) or {}, load(d / "routing.json", {}) or {}))
    return sorted(out, key=lambda x: x[0])


def main():
    if sys.argv[1:] in (["-h"], ["--help"]):
        print(__doc__.strip())
        return
    ap = argparse.ArgumentParser(prog="review_brief.py", add_help=False)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pre", action="store_true")
    mode.add_argument("--local", action="store_true")
    for name in ("--issue", "--key", "--layers", "--repo", "--out", "--worktree", "--base", "--tree", "--criteria",
                 "--approach", "--trace", "--since", "--round"):
        ap.add_argument(name)
    ap.add_argument("--previous", nargs="*", default=[])
    a = ap.parse_args()
    parents = load(a.issue) if a.issue else None
    if parents is None or not a.key or not a.out:
        sys.exit("review_brief.py: --issue, --key, and --out are required (see --help)")
    if a.pre:
        out = pathlib.Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        criteria = load(a.criteria) if a.criteria else extract_criteria(parents, a.key)
        layers = a.layers.split(",") if a.layers else guide_layers(parents, a.key)
        if not a.criteria:
            firstmate_http.write_json(out / "criteria.json", criteria)
        (out / "pre-brief.md").write_text(pre_brief(parents, a.key, criteria, layers, a.repo))
        print(f"{out / 'pre-brief.md'} · {len(criteria['rows'])} criteria rows · layers: {', '.join(layers) or 'none'}")
        return
    need = [a.worktree, a.base, a.tree, a.criteria, a.approach, a.trace]
    if not all(need):
        sys.exit("review_brief.py --local needs --worktree, --base, --tree, --criteria, --approach, and --trace")
    text = local_brief(a.worktree, a.base, a.tree, parents, a.key, load(a.criteria), load(a.approach), load(a.trace, {}),
                       int(a.round or 1), previous_from(a.previous), a.since)
    pathlib.Path(a.out).write_text(text)
    print(a.out)


if __name__ == "__main__":
    main()
