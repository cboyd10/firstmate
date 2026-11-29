# 0003 · The ticket description is the only source

**Status:** Accepted · **Date:** 2026-11-29

## Context
A model picking up a ticket needs structure (criteria, binding sections,
files). Teams also edit tickets by hand in planning meetings, and not
every ticket is planned with these skills.

## Decision
- The tracker description is the only source of truth for a ticket.
  Anything a model needs is in it or derived from the live description
  by script at pickup; never a separate model-only artifact.
- Scripts parse only by section headings. Text inside a section is free
  prose; no script depends on a phrase in it.
- One heading-section parser, in `issue-content`, takes the description
  and the connector's heading syntax. `github-formats` adds table
  parsing. Each connector ships a complete fixture ticket with a parser
  test.
- A ticket missing known sections degrades to reading the whole text and
  asking, never a hard failure.
- New sections are added only when pickups show the need.
- Jira issue text stays human-first, with no visible criterion IDs;
  GitHub tickets, read by an unattended model, may be more structured.

## Why
A side artifact drifts the first time someone edits the issue. Headings
survive edits that would break a prose marker. One parser keeps the
writer and every reader on the same contract, so a format change fails
a test, not a real pickup.

## Rejected
- A model-facing attachment per issue.
- Prose markers ("You're done when ...") as parse targets.
- Visible criterion-ID prefixes in Jira issues.
