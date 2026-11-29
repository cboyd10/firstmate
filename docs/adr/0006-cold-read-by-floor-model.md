# 0006 · Cold read at the pickup floor

**Status:** Accepted · **Date:** 2026-11-29

## Context
A ticket can look complete to the writer and the lead, who both know the
grilling, and still leave a pickup guessing.

## Decision
- After the writer's checks pass and before the ticket becomes a DRAFT,
  a fresh `cold-reader` agent reads it: never the writer, never the
  effort folder. It is pinned at the pickup floor (the weakest model a
  ticket must work for; `model: sonnet`, `effort: medium`) and is
  read-only by its tools. It reports questions, assumptions, and the
  plan it would follow, as JSON, and names the model it ran on.
- An assumption counts only if a competent developer could reasonably
  decide it differently and that choice would break a requirement or
  criterion. Restatements, repo conventions, verified facts, and
  test-environment limits don't count.
- One round per write and per sign-off rewrite. Failures go out
  together: questions to the planner, the rest to one writer run for a
  minimal fix that changes only what the failure names. No reader checks
  the fix; the fix and its reason are shown at sign-off.
- Pass rules belong to the connector: any question, or any counted
  assumption in a binding section, fails. GitHub also matches the plan's
  files and seams to the ticket's tables; Jira's implementation guide is
  advisory, so differences there are flags.

## Why
The only direct test that the weakest model can work from a ticket is to
have that model try. In trials, recording every assumption "however
small" made each round find three to five, the fixes grew the ticket,
and the next round found more; a multi-round loop cost about 2.7x the
old skill. One thorough round under the stricter bar still caught the
one real flaw.

## Rejected
- The writer as reader; instruction-only read-only.
- Multi-round loops with a round cap.
- New writer rules for whatever a cold read once caught.
