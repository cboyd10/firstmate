# 0002 · The effort map is local files

**Status:** Accepted · **Date:** 2026-11-29

## Context
An effort (candidates, drafts, questions, decisions) needs a home. The
tracker could hold it (a map issue with sub-issues) or the repo could.

## Decision
Every connector uses the same files in the home repo's
`.claude/efforts/NNN-slug/` (MAP.md, DECISIONS.md, SESSION.md,
ORIENTATION.md, drafts). The tracker receives only released tickets. A
connector may mirror map state on the target through a hook; the files
stay the source of truth. Effort folders are local and not committed;
when an effort closes, the decisions that must outlive it are written up
here in `docs/adr/`.

## Why
One file format serves the loop's scripts, invariants, and tests for
every connector. A tracker-based map would be a per-connector fork, and
planning noise would reach the tracker. Keeping efforts uncommitted keeps
work-specific planning out of a public repo; the ADR step keeps what
lasts.

## Rejected
- A map issue with sub-issues on GitHub.
- Committing effort folders and scrubbing them.
