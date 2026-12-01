"""
review_brief_pr: the REVIEW BRIEF and the comments brief for one pull request,
from its PR BUNDLE, with the scope module, rulesets, and hygiene file the
connector names.

As a module only: review_intake builds briefs with brief() and
comments_brief(); render_guide loads the same rules with rules(). The shared
parts (the diff, the rules section, repo docs, since diffs) live in
review-checks' review_brief.py and are re-exported here.
"""

import pathlib
import re
import sys

sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
_HERE = pathlib.Path(__file__).resolve().parent
_SKILLS_ROOT = _HERE.parents[2]
# The review-checks library by name from this file's real location (Paths rule 3).
for _path in (str(_HERE), str(next(_SKILLS_ROOT.glob("*/review-checks/scripts")))):
    if _path not in sys.path:
        sys.path.insert(0, _path)
import review_rules  # noqa: E402
from review_brief import (  # noqa: E402,F401  (re-exported: review_intake and tests use these names here)
    diff_lines, diff_text, git, has_commit, is_generated, layer_files, load, repo_docs_lines, rules_section,
    since_diff, trim_hunks)
from review_bundle import messages  # noqa: E402

_rules = {}


def rules(connector):
    """The connector's rulesets, loaded once per run."""
    key = connector.rulesets()
    if key not in _rules:
        _rules[key] = review_rules.Rules(key)
    return _rules[key]


def thread_lines(message, depth=0):
    indent = "  " * depth
    text = (message.get("text") or "").strip().replace("\n", f"\n{indent}  ")
    lines = [f"{indent}- **{message['author']['display']}** ({message.get('at') or ''}, id {message['id']}): {text}"]
    for reply in message.get("replies", []):
        lines.extend(thread_lines(reply, depth + 1))
    return lines


def thread_block(n, t, tracker):
    where = f"{t['file']}:{t['line']}" if t.get("file") else "PR-level"
    orphaned = " (orphaned: the line changed since)" if t.get("orphaned") else ""
    kind = "task" if t.get("task") else "comment"
    lines = [f"### C{n} · {tracker} id {t['id']} · {t['state'].upper()} {kind} · {where}{orphaned}", ""]
    for m in t.get("messages", []):
        lines += thread_lines(m)
    return lines + [""]


def header_lines(pr, role, clone_note, run_no):
    return [f"# {pr['title']}", "",
            f"- PR: {pr['url']}",
            f"- Author: {pr['author']['display']}",
            f"- Your role: {'author (your own PR)' if role == 'author' else 'reviewer'}",
            f"- Branches: `{pr['branches']['from']}` → `{pr['branches']['to']}`",
            f"- Head commit: `{pr['head_commit']}`",
            f"- Code context: {clone_note}",
            f"- Run: {run_no}", ""]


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


def hygiene_lines(connector):
    return ["## Hygiene checks", "", f"Read `{connector.hygiene_file()}`: the checks for the review's `hygiene` entries.", ""]


def brief(connector, pr, issue, role, clone, clone_note, run_no, previous, dismissed, since, since_text):
    tracker = connector.wording("tracker")
    lines = header_lines(pr, role, clone_note, run_no)
    lines[-1:-1] = [f"- Scope file: `{connector.scope_file()}`"]
    lines += ["## PR description", "", (pr.get("description") or "").strip() or "_No description._", ""]
    lines += connector.scope_module().issue_lines(issue, pr["issue_keys"], this="this PR")
    lines += rules_section(rules(connector), pr["files"], connector.candidates_file())
    if clone:
        lines += repo_docs_lines(clone, pr["head_commit"])
    lines += hygiene_lines(connector)
    lines += previous_review_lines(previous, dismissed, since)
    if since_text is not None:
        lines += ["## Since your last review", "", f"`git diff {since['from_commit'][:12]} {pr['head_commit'][:12]}` (3 context lines):", "",
                  "```diff", since_text.strip() or "(no changes)", "```", ""]
    elif since:
        lines += ["## Since your last review", "", f"No since-diff ({since['fallback']}): do a full review that keeps the IDs.", ""]
    lines += [f"## Existing threads ({len(pr['threads'])})", ""]
    for n, t in enumerate(pr["threads"], 1):
        lines += thread_block(n, t, tracker)
    lines += diff_lines(pr["files"], 3 if clone else 10)
    return "\n".join(lines)


def comments_brief(connector, pr, role, clone_note, run_no, previous_threads):
    tracker = connector.wording("tracker")
    lines = header_lines(pr, role, clone_note, run_no)
    verdicts = (previous_threads or {}).get("threads", {})
    cited = sorted({c for v in verdicts.values() for c in v.get("concerns", [])})
    lines += ["## Previous verdicts", ""]
    lines += [f"- {tid}: {v['verdict']} · {v.get('label', '')} · {v.get('landed', '')}" for tid, v in verdicts.items()] or ["None yet."]
    lines.append("")
    rule_text = []
    loaded = rules(connector)
    for _, body in loaded.sections([f"{layer}.md" for layer in loaded.layers()] + ["categories.md"]):
        for block in re.split(r"(?=^### )", body, flags=re.M):
            m = re.match(r"### (\S+) ·", block)
            if m and m.group(1) in cited:
                rule_text.append(block.strip())
    if rule_text:
        lines += ["## Rules the previous verdicts cite", ""] + rule_text + [""]
    files = {f["path"]: f for f in pr["files"]}
    lines += [f"## Threads ({len(pr['threads'])})", ""]
    for n, t in enumerate(pr["threads"], 1):
        lines += thread_block(n, t, tracker)
        f = files.get(t.get("file"))
        if f and t.get("line"):
            side = t.get("side", "new")
            near = [h for h in f["hunks"] if any(l[side] == t["line"] for l in h["lines"])]
            if near:
                lines += ["```diff", diff_text(trim_hunks(near, 5)), "```", ""]
    return "\n".join(lines)


def thread_count(pr):
    """Messages across every thread: the neutral comment count when a tracker gives none."""
    return sum(len(messages(t)) for t in pr.get("threads", []))
