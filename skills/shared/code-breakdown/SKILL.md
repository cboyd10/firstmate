---
name: code-breakdown
description: Reference files only, never a task. How a code connector of the planning loop breaks requirements into tickets - the breakdown terms, the nine rules, WRITE's full check, what GRILL may ask, and the code check script. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# code-breakdown

A library skill: breakdown judgment for tickets that change code, no
workflow. Each code connector reads `BREAKDOWN.md` with its own parameters
(size limit, task granularity, layer order) and keeps its own worked cases,
so a fix to a rule improves every code connector.

- `BREAKDOWN.md`: the terms (behavior, state, seam, slice, place, feature),
  the nine rules, WRITE's full check, what GRILL asks, and the code check.
- `scripts/effort_code_check`: the code check, files the effort's tickets
  cite that changed on the default branch.

Used by: planning connectors whose tickets change code, in any bucket.
