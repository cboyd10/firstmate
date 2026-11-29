"""issue_sections: the one heading-section parser for ticket text, plus the judgment-evidence check every connector's
lint shares.

A script finds a section by its heading alone; text inside a section is
never a parse target. A missing section yields nothing, never an
exception, so a ticket written by hand degrades gracefully.

    sections(text, syntax)       -> (opening, [(heading, body), ...])
    section(pairs, name)         -> body of the first section named `name`, or ""
    bullets(body), numbered(body)
    criteria_rows(pairs, separate_still=False) -> [(id, text), ...]
    subsections(body)            -> {### heading: body}
    table(body), headers(body)   -> the first markdown table's rows as [{header: cell}], its headers
    evidence_problems(...)       -> problems with a `### Judgment evidence` block

Imported by path, never run: connectors find it by name from their own real
location (Paths rule 3).
"""

import re

CRITERIA = (("Technical requirements", "TR"), ("Acceptance criteria", "AC"), ("Test criteria", "TC"))
_FENCE = re.compile(r"^\s*(```|~~~)")
_HEADING = {"##": re.compile(r"^## (?!#)\s*(.+?)\s*$"), "h3.": re.compile(r"^h3\.\s*(.+?)\s*$")}
_BULLET = re.compile(r"^[-*] +(.*)$")
_NUMBERED = re.compile(r"^(\d+)[.)] +(.*)$")


def sections(text, syntax):
    """The opening (everything before the first heading) and every `(heading, body)` in order.
    `syntax` is "##" (markdown: `## Heading`, a `###` stays inside its section) or "h3."
    (wiki markup). Headings inside fenced code blocks don't count. Unknown headings are kept."""
    pattern = _HEADING[syntax]
    opening, pairs, current, body, fenced = [], [], None, [], False
    for line in (text or "").splitlines():
        if _FENCE.match(line):
            fenced = not fenced
        match = None if fenced else pattern.match(line)
        if match:
            if current is not None:
                pairs.append((current, "\n".join(body).strip("\n")))
            current, body = match.group(1), []
        elif current is None:
            opening.append(line)
        else:
            body.append(line)
    if current is not None:
        pairs.append((current, "\n".join(body).strip("\n")))
    return "\n".join(opening).strip("\n"), pairs


def section(pairs, name):
    """The body of the first section whose heading is `name` (case-insensitive), or ""."""
    for heading, body in pairs:
        if heading.lower() == name.lower():
            return body
    return ""


def _items(body, marker):
    items = []
    for line in (body or "").splitlines():
        match = marker.match(line.strip()) if not line[:1].isspace() else None
        if match:
            items.append([match.group(match.lastindex)])
        elif items and line.strip() and line[:1].isspace():
            items[-1].append(line.strip())  # a wrapped continuation line
        elif line.strip():
            items.append(None)  # a line that isn't an item ends the list
    return [" ".join(i) for i in items if i is not None]


def bullets(body):
    """The text of each top-level `- ` or `* ` item, wrapped lines joined."""
    return _items(body, _BULLET)


def numbered(body):
    """The text of each top-level `1.` item, wrapped lines joined."""
    return _items(body, _NUMBERED)


def criteria_rows(pairs, separate_still=False):
    """[(id, text)] for Technical requirements (TR), Acceptance criteria (AC), and Test
    criteria (TC), each numbered by its place in the list as a reader sees it: TR-1, AC-2.
    A numbered list and a bullet list number the same way. With separate_still, acceptance
    criteria starting "Should still" are numbered on their own as SS-n; without it they are
    ACs like the rest. The format skill says which its tickets use."""
    rows = []
    for name, prefix in CRITERIA:
        body = section(pairs, name)
        items = numbered(body) or bullets(body)
        counts = {}
        for item in items:
            code = "SS" if separate_still and prefix == "AC" and item.startswith("Should still") else prefix
            counts[code] = counts.get(code, 0) + 1
            rows.append((f"{code}-{counts[code]}", item))
    return rows


def _cells(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)]


def headers(body):
    """The header cells of the first markdown table in a section body, or []."""
    lines = [l for l in (body or "").splitlines() if l.strip().startswith("|")]
    return _cells(lines[0]) if lines else []


def table(body):
    """The first markdown table in a section body, as [{header: cell}]; [] when there's none
    (a section saying "None." has none). Cells keep their backticks."""
    lines = [l for l in (body or "").splitlines() if l.strip().startswith("|")]
    if len(lines) < 2:
        return []
    names = _cells(lines[0])
    rows = []
    for line in lines[1:]:
        cells = _cells(line)
        if set("".join(cells)) <= set("-: "):
            continue
        rows.append({h: (cells[i] if i < len(cells) else "") for i, h in enumerate(names)})
    return rows


def subsections(body):
    """{heading: body} for each `### heading` in a section body; text before the first is ''."""
    out, current, lines = {}, "", []
    for line in (body or "").splitlines():
        match = re.match(r"^### (.+?)\s*$", line)
        if match:
            out[current] = "\n".join(lines).strip("\n")
            current, lines = match.group(1), []
        else:
            lines.append(line)
    out[current] = "\n".join(lines).strip("\n")
    return out


def evidence_problems(review, wanted, known, rules, repo, ticket_text, keys=(), tables="the judgment tables"):
    """Problems with the `### Judgment evidence` block of a `## Review` body (WRITE.md step 8).

    wanted: every J number the connector's judgment tables define (one ID space).
    known: the R, Q, and D ids on the map and in DECISIONS.md. rules: the ruleset IDs.
    repo: the repo root a cited path must exist in. ticket_text: the ticket without Review,
    which a quote must appear in word for word. keys: ids on the map a `PREFIX-n` token may
    also name. tables: how the problem names the tables a stray J number isn't in.
    Each line is `J{n}: evidence`, or `J{n}: n/a: why`; every wanted J appears exactly once."""
    if not review:
        return []
    block = subsections(review).get("Judgment evidence")
    if block is None:
        return ["Judgment evidence: ## Review has no ### Judgment evidence."]
    squashed = " ".join((ticket_text or "").split())
    p, seen = [], {}
    for line in bullets(block):
        match = re.match(r"^J(\d+):\s*(.*)$", line)
        if not match:
            p.append(f"Judgment evidence: line isn't `J{{n}}: evidence`: {line}")
            continue
        n, evidence = int(match.group(1)), match.group(2).strip()
        seen[n] = seen.get(n, 0) + 1
        if n not in wanted:
            p.append(f"Judgment evidence: J{n} isn't in {tables}.")
        if evidence.lower().startswith("n/a"):
            if not evidence[3:].lstrip(":").strip():
                p.append(f"Judgment evidence: J{n} n/a needs a reason.")
            continue
        cited = 0
        for quote in re.findall(r"\"([^\"]+)\"", evidence):
            cited += 1
            if " ".join(quote.split()) not in squashed:
                p.append(f"Judgment evidence: J{n} quote isn't in the issue word for word: \"{quote}\"")
        rest = re.sub(r"\"[^\"]+\"", "", evidence)
        for token in re.findall(r"\b[DRQ]\d+\b", rest):
            cited += 1
            if token not in known:
                p.append(f"Judgment evidence: J{n} cites {token}, which isn't on the map or in DECISIONS.md.")
        for token in re.findall(r"\b[A-Z]+-\d+\b", rest):
            cited += 1
            if token not in rules and token not in keys:
                p.append(f"Judgment evidence: J{n} cites {token}, which isn't a ruleset ID or a key on the map.")
        for token in re.findall(r"`?([\w.@-]+(?:/[\w.@-]+)+)(?::\d+(?:-\d+)?)?`?", rest):
            cited += 1
            if not (repo / token).exists():
                p.append(f"Judgment evidence: J{n} cites {token}, which doesn't exist in the repo.")
        if not cited:
            p.append(f"Judgment evidence: J{n} cites nothing (a quote, a path, or a D/R/Q/ruleset ID).")
    for n in wanted:
        if n not in seen:
            p.append(f"Judgment evidence: J{n} is missing.")
        elif seen[n] > 1:
            p.append(f"Judgment evidence: J{n} appears {seen[n]} times.")
    return p
