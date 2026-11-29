# 0011 · GitHub status comes from GitHub's records

**Status:** Accepted · **Date:** 2026-11-29

## Context
Reconcile treats started work differently from unstarted work, so intake
must know each ticket's status.

## Decision
`gh_intake` derives status from GitHub's own records, never labels:
started is a linked branch or a pull request that closes the issue; in
review is that pull request open and not a draft; done is closed as
completed. Each effort gets one milestone per target repo, named after
its slug. No cache: one query per intake.

## Why
Labels set by a session go stale when it crashes or work happens by
hand. Links and close state can't drift. GitHub's API is cheap enough
that a cache buys nothing.

## Rejected
- Labels as the status source.
- A cache.
- Project-board workflows per repo.
