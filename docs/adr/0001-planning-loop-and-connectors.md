# 0001 · Planning loop with tracker connectors

**Status:** Accepted · **Date:** 2026-11-29

## Context
Planning work into tickets was one tracker-specific skill. A second
tracker (GitHub for personal repos) needed the same loop: orient, chart,
grill, write, cold read, sign off, release, reconcile.

## Decision
- `planning-loop` (shared, not user-invocable) holds the loop, its rules,
  the effort files, and the generic half of `effort_map`. It names no
  tracker.
- A connector is an ordinary bucket skill named `plan-<target>`
  (`plan-jira-issues`, `plan-github-issues`). Its thin SKILL.md loads the
  loop and lists every slot file directly: one level deep, no file
  pointing on to a third.
- `connector.json` names the connector's commands and slot files; loop
  scripts call them through it and print the exact file and section to
  read next, so the model never resolves the indirection from memory.
- Mechanics live in the loop; judgment (breakdown, writing, examples)
  stays concrete in the connector.
- Invariants no connector bends: loop order and first-true-rule pick,
  states change only through `effort_map`, reconcile first, sign-off
  before any release, one question at a time, append-only decisions.
  Anything else a connector may waive, replace, or hook, declared in
  `connector.json` with a one-line reason; a test rejects a bend that
  touches an invariant or lacks a reason. A bend two connectors declare
  moves into the loop.
- Rules shared by both code connectors live in shared libraries
  (`issue-content`, `code-breakdown`) written against connector
  parameters (size limit, task granularity, layer order, kinds).

## Why
Two working connectors prove a contract; one leaves it a guess. Agents
read nested references partially and follow abstract wording weakly, so
dispatch is done by scripts and judgment stays concrete. Declared bends
let an outlier exist without forking the loop.

## Rejected
- A shared core that only charts an effort and hands off to bucket
  skills: the loop itself is what had to be shared.
- Connectors adding or skipping loop rules freely.
- Each connector copying the issue rules it needs from the other.
