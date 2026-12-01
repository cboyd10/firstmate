"""
gh_review_scope: the GitHub scope module a review is handed (review-checks
CHECKS.md §1; the judging rules are REVIEW-SCOPE.md beside this folder).

It reads a GitHub issue record and gives the shared review core what it
can't know itself:
  summary(issue, key)          the issue title for a brief's heading
  issue_lines(issue, keys)     the brief's Issue section
  extract_criteria(issue, key) criteria.json rows with the issue's visible IDs
  guide_layers(issue, key)     ruleset layer names from Files to change's paths
  issue_corpus(issue)          the issue text quotes are matched against
  has_planned_criteria(issue)  whether the issue has a criteria section
  issue_layers(issue)          the Layer column's names (the issue's own layers)

An issue record is one dict: {"repo": "owner/repo", "number": 41, "title",
"body" (the posted body, github-formats' sections), "url", "state",
"labels"}, and from review-github-pr's fetch also "linked" (closing
reference, or issue-N branch). A pull request review hands issue_lines,
issue_corpus, and has_planned_criteria a list of them, empty without a
linked issue. Sections are parsed with github-formats' gh_tables, so a
missing section gives nothing, never an exception.

As a module only: pickup-github-issue hands it to review-checks, and
review-github-pr to review-loop.
"""

import pathlib
import sys

sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
_SKILLS_ROOT = pathlib.Path(__file__).resolve().parents[3]  # Paths rule 3
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(next(_SKILLS_ROOT.glob("*/review-checks/scripts"))))
import gh_tables  # noqa: E402
from review_brief import layer_files  # noqa: E402
from review_validate import normalize  # noqa: E402

CRITERIA_SECTIONS = ("Technical requirements", "Acceptance criteria", "Test criteria")
BINDING = ("Required behavior",) + CRITERIA_SECTIONS


def parsed(issue):
    return gh_tables.parse((issue or {}).get("body", ""))


def ref(issue):
    return f"#{issue['number']}"


def summary(issue, key):
    return (issue or {}).get("title", "")


def issue_lines(issue, keys, this="this pickup"):
    """The brief's Issue section: the whole posted body, which is the plan (REVIEW-SCOPE.md, Scope). A pull
    request review hands a list, its linked issues: none gives the no-issue section."""
    if isinstance(issue, list):
        if not issue:
            return ["## Issue", "", "No linked issue: Purpose and Coverage are omitted. Write a no-issue review "
                    "(REVIEW-SCOPE.md, Scope).", ""]
        return [line for i in issue for line in issue_lines(i, keys, this)]
    labels = ", ".join(issue.get("labels", [])) or "no labels"
    linked = f" Linked by its {issue['linked']}." if issue.get("linked") else ""
    return [f"## Issue {issue['repo']}{ref(issue)} ({issue.get('state', 'OPEN')}, {labels}): {issue['title']}", "",
            f"The whole issue holds {this}.{linked} Binding: {', '.join(BINDING)}. The rest is the planned approach "
            "(REVIEW-SCOPE.md).", "", issue.get("body", "").strip(), ""]


def extract_criteria(issue, key):
    """criteria.json: TR, AC, and TC rows with the IDs a reader sees; a "Should still" acceptance criterion
    keeps its AC-n ID with type SS. Every row is in scope (REVIEW-SCOPE.md, Rows)."""
    rows = []
    for cid, text in parsed(issue).criteria:
        kind = cid.split("-")[0]
        if kind == "AC" and text.startswith("Should still"):
            kind = "SS"
        section = dict(zip(("TR", "AC", "TC"), CRITERIA_SECTIONS))[cid.split("-")[0]]
        rows.append({"id": cid, "type": kind, "quote": text, "source": f"{ref(issue)} · {section}", "scope": "in"})
    return {"scope": f"issue {ref(issue)}", "kind": "issue", "planned": bool(rows), "rows": rows}


def guide_layers(issue, key):
    """Ruleset layer names picked from the paths Files to change lists (review_brief.layer_files)."""
    paths = [{"path": p} for p in parsed(issue).column("Files to change", "Path") if p]
    return [n.removesuffix(".md") for n in layer_files(paths) if n != "all-layers.md"]


def issue_layers(issue):
    """The issue's own layer names from Files to change's prod rows: the layers a change may touch."""
    rows = parsed(issue).rows("Files to change")
    return list(dict.fromkeys(gh_tables.plain(r.get("Layer", "")) for r in rows
                              if gh_tables.plain(r.get("Kind", "")) == "prod" and r.get("Layer")))


def issue_corpus(issue):
    """The title and body, normalized as quotes are; a second copy without backticks, so a quote of
    `code` matches with or without them."""
    issues = issue if isinstance(issue, list) else [issue]
    parts = []
    for i in issues:
        text = f"{i.get('title', '')}\n{i.get('body', '')}"
        parts += [normalize(text), normalize(text.replace("`", ""))]
    return " \u0000 ".join(parts)


def has_planned_criteria(issue):
    return any(parsed(i).criteria for i in (issue if isinstance(issue, list) else [issue]))

