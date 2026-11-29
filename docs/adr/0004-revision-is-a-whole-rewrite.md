# 0004 · A revision is a whole rewrite

**Status:** Accepted · **Date:** 2026-11-29

## Context
Released tickets change: a decision moves, or pickup finds a gap. The
change could be a patch to one section or a new description.

## Decision
A REVISION rewrites the released ticket's whole description, written as
if planned that way from the start, and is released whole. The
connector's write slot owns it, with the same rules, lint, cold read, and
verify as a draft. A change to work already started becomes a new
candidate instead.

## Why
The person updating the tracker pastes one block and needn't know where a
patch goes; the issue still reads as one piece; one writer keeps repaired
tickets at the planned bar.

## Rejected
- Section patches.
- A separate small-plan skill or a separate repair step.
