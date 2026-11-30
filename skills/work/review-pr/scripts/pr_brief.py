"""
pr_brief: the REVIEW BRIEF for one Bitbucket pull request, and what review-pr
hands the review-checks library: its rulesets and the Jira scope module.

As a module only: review_intake builds briefs with brief(); render_guide and
the comments brief load the same rules with rules(). The shared parts (the
diff, the rules section, repo docs, since diffs) live in review-checks'
review_brief.py and are re-exported here.
"""

import pathlib
import sys

sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
_SKILLS_ROOT = pathlib.Path(__file__).resolve().parents[3]
# The review-checks library and jira-formats' scope module by name from this file's real location.
for _lib in ("review-checks", "jira-formats"):
    _path = str(next(_SKILLS_ROOT.glob(f"*/{_lib}/scripts")))
    if _path not in sys.path:
        sys.path.insert(0, _path)
import jira_review_scope as scope  # noqa: E402
import review_rules  # noqa: E402
from review_brief import (  # noqa: E402,F401  (re-exported: review_intake and tests use these names here)
    diff_lines, diff_text, git, has_commit, is_generated, layer_files, load, repo_docs_lines, rules_section,
    since_diff, trim_hunks)

# The rulesets a PR review loads, in order (review-checks review_rules).
RULESETS = ("shared-ruleset", "team-ruleset")
BOT_AUTHORS = pathlib.Path(__file__).resolve().parents[1] / "bot-authors.txt"
_rules = None


def rules():
    """The loaded rulesets, read once per run."""
    global _rules
    if _rules is None:
        _rules = review_rules.Rules(RULESETS)
    return _rules


def bot_authors():
    """Bitbucket usernames from bot-authors.txt, without blank lines and # comments."""
    if not BOT_AUTHORS.exists():
        return []
    return [line.strip() for line in BOT_AUTHORS.read_text().splitlines()
            if line.strip() and not line.strip().startswith("#")]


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
    lines += scope.issue_lines(parents, pr["jira_keys"])
    lines += rules_section(rules(), pr["files"], reviews_root / "candidates.json")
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
