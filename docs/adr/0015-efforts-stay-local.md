# 0015 · Efforts stay local; ADRs are the committed record

**Status:** Accepted · **Date:** 2026-11-29

## Context
Each effort keeps a map, decisions, and session notes under
`.claude/efforts/`. Those files quote the team's real work: project
keys, hosts, product names, PR numbers. The repo is public on GitHub.

## Decision
`.claude/efforts/` is gitignored; effort folders live only on disk (and
in a local backup). When an effort closes, its decisions that pass the
ADR test (hard to reverse, surprising without context, a real
trade-off) become `docs/adr/NNNN-<slug>.md`, written with no work
references. The rest is already in skill text or mattered only to the
effort. Nothing committed names work: examples use the neutral
`PROJ-`/`FAC-` set and `com/example`, and committed text never cites
effort, decision, or batch numbers; it states the rule itself.

## Why
Scrubbing work content out of effort files in place would gut the
trial decisions they record; consolidating keeps what lasts and leaves
nothing to leak. A reference to an effort decision on GitHub points at
nothing.

## Rejected
- Committing effort folders after scrubbing them in place.
- Keeping effort and decision numbers in code comments and skill text.
- Neutralizing real team rules wholesale (only internal names go; public
  vendor products stay).
