---
name: review-checks
description: Reference files only, never a task. The review checks review-pr and pickup-issue share - scope and criteria rows, issue checks, coverage, findings and severity, candidates, re-reviews, repo docs - plus the brief builder and the validator their scripts import. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# review-checks

A library skill: the checks one review applies, no workflow. A review-pr
review and a pickup-issue review round both read `CHECKS.md` first, so a
check improved here improves both.

- `CHECKS.md`: what a change is held to, how coverage and findings are
  judged, and how a re-review works.
- `scripts/review_brief.py`: builds a REVIEW BRIEF from a PR, from a local
  worktree (`--local`), or a PRE-REVIEW BRIEF with no diff (`--pre`).
- `scripts/review_validate.py`: checks IDs, quotes, and locations in a
  review's output, and merges candidates into the running list.

Used by: review-pr (REVIEWING.md, review_intake, render_guide,
review_finish), pickup-issue (pickup-reviewer, pickup_start, pickup_approve,
pickup_check, pickup_round).
