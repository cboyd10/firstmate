#!/usr/bin/env python3
"""
review_brief: build the brief a review reads (review-checks library).

Usage (every mode also takes --scope FILE --rulesets NAME,... [--candidates FILE]):
  review_brief.py --pre --issue ISSUE.json --key KEY [--layers L,...] [--criteria FILE]
                  [--repo PATH] --out DIR
      PRE-REVIEW BRIEF: writes DIR/pre-brief.md and DIR/criteria.json
      (criteria rows with IDs; no diff).
  review_brief.py --local --issue ISSUE.json --key KEY --worktree PATH --base COMMIT
                  --tree SHA --criteria criteria.json --approach approach.json
                  --trace trace.json [--previous DIR ...] [--since SHA] --out FILE
      REVIEW BRIEF for a local change: the diff from COMMIT to the snapshot
      tree SHA, plus the APPROACH, the choices, and earlier rounds.

  --scope       the tracker's scope module (a .py file): it reads the issue
  --rulesets    the rulesets to load, in order (review_rules)
  --candidates  the running candidates list, for the slugs already on it

As a module: a pull request skill builds its own brief from the parts here
(rules_section, diff_lines, repo_docs_lines, since_diff); pre_brief() and
local_brief() take the scope module and a review_rules.Rules. The shared
core never parses an issue: the scope module does (CHECKS.md §1).
Read-only toward git.
"""

import argparse
import fnmatch
import json
import pathlib
import re
import subprocess
import sys

sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import review_rules  # noqa: E402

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
            out.append("      … hunk truncated by the server")
    return "\n".join(out)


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


def rules_section(rules, files, candidates=None, names=None):
    """Layer rules from every named ruleset (layers picked from the changed files, or the given file names),
    categories, and candidate slugs. candidates: the running list's path, or None."""
    out = ["## Rules", "", f"The rulesets ({', '.join(rules.names)}) for the layers this change touches, then the "
           "review categories. Severity follows CHECKS.md §4's table.", ""]
    for label, body in rules.sections((names or layer_files(files)) + ["categories.md"]):
        out += [f"### File: {label}", "", body, ""]
    ignored = rules.slugs("ignored.md") + rules.slugs("lint-candidates.md")
    existing = sorted((load(candidates, {}) or {}).keys()) if candidates else []
    out += ["### Candidate slugs", "",
            "Never offer these (ignored or sent to lint): " + (", ".join(f"`{s}`" for s in ignored) or "none yet."),
            "", "Already on the running list; reuse the slug for the same thing: " + (", ".join(f"`{s}`" for s in existing) or "none yet."), ""]
    return out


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


def pre_brief(scope, rules, issue, key, criteria, layers, repo, candidates=None):
    """The PRE-REVIEW BRIEF: issue, criteria rows, the layers' rules, repo docs; no diff."""
    lines = [f"# PRE-REVIEW BRIEF · {key}: {scope.summary(issue, key)}", "",
             "What the review will hold this change to, read before any code. Layers: "
             + (", ".join(layers) or "none named yet") + ".", ""]
    lines += criteria_lines(criteria)
    lines += scope.issue_lines(issue, [key], this="this pickup")
    lines += rules_section(rules, [], candidates, layer_names(layers))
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


def local_files(rules, worktree, old, new):
    text = git(worktree, "diff", "-U3", "--no-color", "-M", old, new).stdout
    return parse_diff(text, rules.read_list("generated-files.txt"))


def approach_lines(approach):
    out = ["## The APPROACH (approved by the user)", ""]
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
                    route += f" · user: {r['resolution']}" + (f", {r['resolution_note']}" if r.get("resolution_note") else "")
            out.append(f"- {f['id']} · {f['severity']} · {f['status']} · {loc} · {f['title']}{route}")
        out.append("")
    return out + [f"Highest finding ID so far: F{top}. New findings start at F{top + 1}.", ""]


def local_brief(scope, rules, worktree, base, tree, issue, key, criteria, approach, trace, round_no, previous=(), since=None,
                candidates=None):
    """The REVIEW BRIEF for one pickup round: the diff base → snapshot tree, plus the local sections."""
    lines = [f"# REVIEW BRIEF · {key} round {round_no}: {scope.summary(issue, key)}", "",
             f"- Worktree: {worktree}", f"- Base commit: `{base}`", f"- Snapshot tree: `{tree}` (copy it into findings.json `tree`)",
             f"- Mode: {'full' if round_no == 1 else 'rereview'}", "- Code context: local mode; read files in the worktree directly, read-only (CHECKS.md §7).", ""]
    lines += approach_lines(approach)
    lines += choices_lines(trace)
    lines += criteria_lines(criteria)
    lines += scope.issue_lines(issue, [key], this="this pickup")
    lines += rules_section(rules, [], candidates, layer_names(approach.get("layers", [])))
    lines += repo_docs_lines(worktree, tree)
    lines += previous_rounds_lines(previous)
    if since:
        if has_tree(worktree, since):
            text = git(worktree, "diff", "-U3", "--no-color", "-M", since, tree).stdout
            lines += ["## Since last round", "", f"`git diff {since[:12]} {tree[:12]}` (3 context lines):", "",
                      "```diff", text.strip() or "(no changes)", "```", ""]
        else:
            lines += ["## Since last round", "", "No since-diff (the last round's snapshot is gone): do a full re-review that keeps the IDs.", ""]
    lines += diff_lines(local_files(rules, worktree, base, tree), 3)
    return "\n".join(lines)


def previous_from(dirs):
    out = []
    for d in dirs:
        d = pathlib.Path(d)
        n = int(re.sub(r"\D", "", d.name) or 0)
        out.append((n, load(d / "findings.json", {}) or {}, load(d / "routing.json", {}) or {}))
    return sorted(out, key=lambda x: x[0])


def load_scope(path):
    """The tracker's scope module from its file (CHECKS.md §1)."""
    import importlib.util
    path = pathlib.Path(path).resolve()
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_json(path, data):
    path = pathlib.Path(path)
    tmp = path.with_name(path.name + ".tmp")  # atomic: an interrupted run never leaves half a file
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    tmp.replace(path)


def main():
    if sys.argv[1:] in (["-h"], ["--help"]):
        print(__doc__.strip())
        return
    ap = argparse.ArgumentParser(prog="review_brief.py", add_help=False)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pre", action="store_true")
    mode.add_argument("--local", action="store_true")
    for name in ("--issue", "--key", "--layers", "--repo", "--out", "--worktree", "--base", "--tree", "--criteria",
                 "--approach", "--trace", "--since", "--round", "--scope", "--rulesets", "--candidates"):
        ap.add_argument(name)
    ap.add_argument("--previous", nargs="*", default=[])
    a = ap.parse_args()
    issue = load(a.issue) if a.issue else None
    if issue is None or not a.key or not a.out or not a.scope or not a.rulesets:
        sys.exit("review_brief.py: --issue, --key, --out, --scope, and --rulesets are required (see --help)")
    scope = load_scope(a.scope)
    rules = review_rules.Rules(a.rulesets.split(","))
    if a.pre:
        out = pathlib.Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        criteria = load(a.criteria) if a.criteria else scope.extract_criteria(issue, a.key)
        layers = a.layers.split(",") if a.layers else scope.guide_layers(issue, a.key)
        if not a.criteria:
            write_json(out / "criteria.json", criteria)
        (out / "pre-brief.md").write_text(pre_brief(scope, rules, issue, a.key, criteria, layers, a.repo, a.candidates))
        print(f"{out / 'pre-brief.md'} · {len(criteria['rows'])} criteria rows · layers: {', '.join(layers) or 'none'}")
        return
    need = [a.worktree, a.base, a.tree, a.criteria, a.approach, a.trace]
    if not all(need):
        sys.exit("review_brief.py --local needs --worktree, --base, --tree, --criteria, --approach, and --trace")
    text = local_brief(scope, rules, a.worktree, a.base, a.tree, issue, a.key, load(a.criteria), load(a.approach),
                       load(a.trace, {}), int(a.round or 1), previous_from(a.previous), a.since, a.candidates)
    pathlib.Path(a.out).write_text(text)
    print(a.out)


if __name__ == "__main__":
    main()
