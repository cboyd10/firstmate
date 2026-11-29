# 0016 · v2 landed as one squashed commit

**Status:** Accepted · **Date:** 2026-11-29

## Context
The v2 rewrite built up about 140 unpushed commits. About 20 skill
files carried work references in some intermediate version, some commit
messages named work, and many cited effort decisions that are not
published (0015).

## Decision
The unpushed history became one commit on top of the pushed main, built
from the cleaned final tree. History already pushed was not rewritten.
Tests that pinned a pre-squash commit were deleted, since that commit
does not exist in a fresh clone.

## Why
A squash leaves nothing to leak and needs no text-replacement pass over
every intermediate version. Rewriting pushed main would force-push a
branch teammates had cloned, to remove example keys that are not
secrets.

## Rejected
- A filter-repo pass dropping effort folders and replacing text in every
  version.
- Rewriting already-pushed history.
- Keeping copies of the old files as fixtures so the pinned tests could
  still run.
