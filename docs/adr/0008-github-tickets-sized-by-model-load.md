# 0008 · GitHub tickets are sized by model load

**Status:** Accepted · **Date:** 2026-11-29

## Context
GitHub tickets are picked up unattended by a mid-tier model. Success
depends on how much it must read, change, and decide, not on how long a
human takes to review the result.

## Decision
- A GitHub ticket is one behavior with zero open decisions, inside hard
  limits: read set 12 files, production files 6 across 3 layers, test
  seams 3, steps 6, each step ending green. `gh_lint` counts them from
  the ticket's tables. Over a limit the ticket is carved at seams; if
  none fits, it's a question for the lead, never a self-granted
  exception. The numbers change only by decision, from pickup records.
- The ticket is a pre-approved APPROACH: shared content sections, then
  tables (Read first, Files to change with a Change column, Test seams
  with the criteria each covers, No-TDD, Steps, Verify), Out of scope,
  and Planned against (the commit WRITE read). Pickup builds its plan
  from them by script, with no grill and no gate.
- Planning never runs Verify; a result at planning time is stale by
  pickup.

## Why
Small tickets fail cheaply and locally. A script can't check "about", and
a model reads hedged limits as soft. Tables let lint, the cold read, and
pickup check the same lists.

## Rejected
- A reviewable-PR line budget; hours; hedged limits.
- A planning-time Verify baseline.
