"""
firstmate_issue: the Jira parts of a plan-jira-issues issue file (field lines,
technical tasks, Review estimate lines) and the Jira status names, shared by
jira_intake and jira_lint. Standard library only.

An issue file is the jira-formats "The issue file" layout: a title and fields
above the first `## ` heading, then Description, Acceptance Criteria,
Sub-tasks, Attachments, and (DRAFT only) Review. Its sections come from
issue-content's issue_sections, as every caller reads them; the functions
here take one section's body, or a {heading: body} dict of the file.
"""

import pathlib
import re
import sys

# issue-content's section parser, by name from this file's real location (Paths rule 3).
sys.path.insert(0, str(next(pathlib.Path(__file__).resolve().parents[3].glob("*/issue-content/scripts"))))
import issue_sections  # noqa: E402

# Jira status names. Runtime home: jira-formats SKILL.md "Statuses"; glossary:
# skills/work/GLOSSARY.md "Work planning: Jira statuses".
# Change all three together.
IN_PLANNING = "In Planning"
READY = "Ready For Development"
# The board order, first started status to done; the team board times each
# status before Resolved.
BOARD_ORDER = ("In Progress", "In Review", "Ready For Testing", "In Testing", "Resolved")
STARTED = set(BOARD_ORDER)
DONE = {"Resolved"}

ESTIMATE_PARTS = ("orient", "implement", "tests", "verify", "manual")
_HOURS = r"(\d+(?:\.\d+)?)h?"
_ESTIMATE_RE = re.compile(
    rf"Orient {_HOURS} \+ Implement {_HOURS}\s*(?:\((?P<reason>[^)]*)\))? \+ Tests {_HOURS}"
    rf" \+ Verify {_HOURS} \+ Manual {_HOURS} = {_HOURS}, rounded {_HOURS}")



def field(text, name):
    match = re.search(rf"\*\*{name}:\*\*\s*(.+)", text)
    return match.group(1).strip() if match else None


def number(text):
    match = re.search(r"\d+(?:\.\d+)?", text or "")
    return float(match.group(0)) if match else None


def tasks(text):
    """[(title, estimate or None, body)] from the file's ## Sub-tasks."""
    out = []
    for block in re.split(r"(?m)^### ", text)[1:]:
        title_line, _, body = block.partition("\n")
        title = re.sub(r"^\d+\.\s*", "", title_line).strip()
        estimate = number(field(body, "Original Estimate"))
        body = re.sub(r"(?m)^\*\*Original Estimate:\*\*.*$", "", body)
        out.append((title, estimate, body))
    return out


def review_estimates(sections):
    """One dict per `### Estimate` line in `## Review`.

    Keys: label ('Task 2', 'Parent'), task (int or None), orient, implement,
    reason, tests, verify, manual, raw, rounded (floats; all None with reason ''
    when the line doesn't parse), and line (the bullet text).
    """
    out = []
    for line in issue_sections.bullets(issue_sections.subsections(sections.get("Review", "")).get("Estimate", "")):
        label, _, rest = line.partition(":")
        task = re.fullmatch(r"Task (\d+)", label.strip())
        entry = {"label": label.strip(), "task": int(task.group(1)) if task else None}
        match = _ESTIMATE_RE.search(rest)
        values = [float(v) for v in match.groups()[:2] + match.groups()[3:]] if match else [None] * 7
        entry.update(zip(("orient", "implement", "tests", "verify", "manual", "raw", "rounded"), values))
        entry["reason"] = ((match.group("reason") or "").strip()) if match else ""
        entry["line"] = line
        out.append(entry)
    return out
