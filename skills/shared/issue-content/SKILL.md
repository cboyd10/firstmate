---
name: issue-content
description: Reference files only, never a task. What a code ticket's description says whatever its target - the opening, Blocked by, current and required behavior, technical requirements, acceptance and test criteria, the shared judgment checks, the UI mockup spec, the deferred issue's fields, and the cold read - plus the mockup renderer, the cold-read check, the section parser, and the cold-reader agent. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# issue-content

A library skill: the content rules for a ticket that changes code, with no
target or markup. A format skill points here, then adds its own layout and
markup, so a sharper content rule improves every format.

- `CONTENT.md`: the section set, what each section says, the criteria
  rules, and the shared judgment checks.
- `UI-SPEC.md`: the mockup for a screen or layout change, and its check.
- `COLD-READ.md`: the cold read's brief, what the reader does, its JSON
  report, and the base pass rule.
- `DEFERRED.md`: what a deferred issue says, its fields and their order.
- `agents/cold-reader.md`: the cold reader. Its `model` and `effort` are
  the pickup floor, set only here.
- `scripts/mockup_render`: renders a mockup to PNG and lists broken CSS
  and references.
- `scripts/cold_read_check`: writes the cold read's ticket copy and brief,
  then checks the reader's report and writes the Cold read line.
- `scripts/deferred_lint`: checks a deferred issue file against
  DEFERRED.md; prints `Deferred OK`.
- `scripts/issue_sections.py`: the one heading-section parser for ticket
  text, the criteria rows, and the shared judgment-evidence check;
  connectors' scripts import it.

Used by: format skills and planning connectors in any bucket.
