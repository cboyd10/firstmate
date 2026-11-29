# 0007 · Writers are fresh runs, not forks

**Status:** Accepted · **Date:** 2026-11-29

## Context
A writer forked from the planning session inherits the grilling. It also
inherits the whole context, so every turn is expensive.

## Decision
Every draft and every revision, in every tool, goes to a fresh
`ticket-writer` run briefed from `effort_map gather <n>` plus any
feedback. The agent holds no writing rules: it reads the loop's and the
connector's write files. A stopped writer is never resumed; it keeps its
files, and a new run with the answer revises them in place. Before
starting a writer on sign-off feedback, the planner asks the lead any
choice the feedback leaves open, so one run gets everything. The mockup
renders only when its HTML changes. If the agent can't start, the main
session writes by the same rules and the ticket says so.

## Why
In trials the fork ran at 200-245K context per turn and was about half
the total cost, plus re-caching on every resume. A fresh run starts from
the gathered record and the rule files. What a writer needs and the map
lacks is a recording gap to fix on the map, and the writer stops and asks
rather than guesses. One dispatch path also means one copy of the rules.

## Rejected
- A forked writer in Claude Code.
- Resuming a stopped writer.
- Deleting a stopped writer's files.
