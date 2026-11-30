<!-- Audience: agent. The GitHub scope file: what a github-formats issue holds a change to. Read after review-checks' CHECKS.md by pickup-github-issue's reviewer. -->
# Review scope: GitHub issues

review-checks' `CHECKS.md` says how to judge a change; this file says what a
github-formats issue holds it to. `scripts/gh_review_scope.py` builds the
brief's Issue section and the criteria rows from these rules, so a brief
that gives rows with IDs already applies them.

## Scope

The whole issue: one issue is one pickup, with no tasks. The pickup's id
(`issue-41`) names it.

## Rows

- **Planned criteria sections** (CHECKS.md §1): Technical requirements,
  Acceptance criteria, and Test criteria.
- Rows keep the numbers a reader sees: `TR-1`, `AC-2`, `TC-1`. A "Should
  still" acceptance criterion keeps its `AC-n` ID with type `SS`. Nothing
  is renumbered, and every row is in scope.
- The checker matches a quote with or without its backticks, after
  stripping list markers and `*` and `_` emphasis.

## Binding sections

Required behavior, Technical requirements, Acceptance criteria, and Test
criteria. A criterion the code doesn't meet is `not_met` with a `block`
finding; behavior Required behavior states and the code lacks or changes is
a finding.

## Planned approach

Read first, Files to change, Test seams, No-TDD, Steps, and Verify are the
issue's planned approach (CHECKS.md §4), approved when the issue was
released. A departure is judged against the brief's choices (trace.json):
- recorded there with its reason and citation: fine, no finding;
- not recorded: a `nonblock` finding;
- crossing a stop line (github-formats' unattended contract: it contradicts
  a binding section or an ADR, touches a layer Files to change doesn't
  list, goes over a limit, or changes behavior Required behavior doesn't
  describe): a `block` finding, whether recorded or not.

A file outside Files to change, in a listed layer, is a departure like any
other, not a stop line.
