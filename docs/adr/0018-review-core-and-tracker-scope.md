# 0018 · Shared review core with tracker scope files

**Status:** Accepted · **Date:** 2026-11-30

## Context
The review checks lived in one work skill that read Jira issues, took
Bitbucket pull requests, and loaded only team rules. A GitHub pickup
for personal repos needed the same checks against GitHub issues and
shared plus personal rules.

## Decision
- `review-checks` is a shared library skill and names no tracker. It
  holds how coverage and findings are judged, severity, candidates,
  re-reviews, and repo docs (`CHECKS.md`); the ruleset loader; the brief
  builder for local and pre-review briefs; and the validator for IDs,
  quotes, and locations.
- The orchestrating skill hands the core three things: an ordered list
  of ruleset names (`shared-ruleset` first, then its bucket's), a scope
  module, and a scope file.
- A tracker's scope lives in that tracker's formats skill, beside the
  writing format it reads: the Jira scope is
  `jira-formats/REVIEW-SCOPE.md` plus `scripts/jira_review_scope.py`;
  the GitHub scope goes in `github-formats`.
- The scope module does all issue parsing (summary, issue lines,
  criteria rows, guide layers, corpus). The core never parses an issue.
  The Jira parsing moved unchanged.
- Pull request intake stays with the reviewing skill that uses it: the
  Bitbucket PR brief lives in `review-pr`.

## Why
It is the same split as the planning loop and its connectors (0001):
one copy of the checks, so a check improved for one tracker improves
every review, with the tracker-specific parts kept concrete in the
tracker's own skills. The guard rule keeps a shared skill from naming
work files, so the tracker parts have to come in from the orchestrator.
Jira's parsing could not switch to the shared markdown section reader:
it drops Jira's `#` and `**` bullets, and on a sample Test criteria
block it found 1 row where the Jira code found 4.

## Rejected
- A personal copy of review-checks for GitHub (quicker, but the two
  copies drift).
- A new work library for the Jira scope (one more skill to link and
  disable for about 40 lines).
- Moving the review side to the shared markdown section reader now
  (it silently loses Jira criteria rows).
