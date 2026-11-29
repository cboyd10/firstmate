"""
firstmate_issue: the plan-jira-issues issue file parser and the Jira status names,
shared by effort_jira_intake and effort_map. Standard
library only.

An issue file is the jira-formats "The issue file" layout: a title and fields
above the first `## ` heading, then Description, Acceptance Criteria,
Sub-tasks, Attachments, and (DRAFT only) Review.
"""

import re

# Jira status names. Runtime home: jira-formats SKILL.md "Statuses"; glossary:
# skills/work/GLOSSARY.md "Work planning: Jira statuses".
# Change all three together.
IN_PLANNING = "In Planning"
READY = "Ready For Development"
STARTED = {"In Progress", "In Review", "Ready For Testing", "Resolved"}
DONE = {"Resolved"}

ESTIMATE_PARTS = ("orient", "implement", "tests", "verify", "manual")
_HOURS = r"(\d+(?:\.\d+)?)h?"
_ESTIMATE_RE = re.compile(
    rf"Orient {_HOURS} \+ Implement {_HOURS}\s*(?:\((?P<reason>[^)]*)\))? \+ Tests {_HOURS}"
    rf" \+ Verify {_HOURS} \+ Manual {_HOURS} = {_HOURS}, rounded {_HOURS}")


def file_sections(text):
    """{'## heading': body} for the issue file, plus '_top' for the lines above the first one."""
    sections, current, lines = {}, "_top", []
    for line in text.splitlines():
        if line.startswith("## "):
            sections[current] = "\n".join(lines)
            current, lines = line[3:].strip(), []
        else:
            lines.append(line)
    sections[current] = "\n".join(lines)
    return sections


def field(text, name):
    match = re.search(rf"\*\*{name}:\*\*\s*(.+)", text)
    return match.group(1).strip() if match else None


def number(text):
    match = re.search(r"\d+(?:\.\d+)?", text or "")
    return float(match.group(0)) if match else None


def bullets(text):
    return [line.strip()[2:].strip() for line in text.splitlines() if line.strip().startswith("* ")]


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


def subsections(text, marker="### "):
    """{'### heading': body} inside one section; text above the first heading is dropped."""
    out = {}
    for block in re.split(rf"(?m)^{re.escape(marker)}", text)[1:]:
        heading, _, body = block.partition("\n")
        out[heading.strip()] = body
    return out


def description_part(description, heading):
    """The body of one `h3. {heading}` part of the Description, or ''."""
    match = re.search(rf"(?ms)^h3\.\s*{re.escape(heading)}\s*$(.*?)(?=^h3\.|\Z)", description or "")
    return match.group(1) if match else ""


def criteria(sections):
    """(acceptance criteria, test criteria) as lists of bullet texts."""
    acceptance = bullets(sections.get("Acceptance Criteria", ""))
    test = bullets(description_part(sections.get("Description", ""), "Test criteria"))
    return acceptance, test


def review_estimates(sections):
    """One dict per `### Estimate` line in `## Review`.

    Keys: label ('Task 2', 'Parent'), task (int or None), orient, implement,
    reason, tests, verify, manual, raw, rounded (floats; all None with reason ''
    when the line doesn't parse), and line (the bullet text).
    """
    out = []
    for line in bullets(subsections(sections.get("Review", "")).get("Estimate", "")):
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
