# 0014 · Jira guides name tests; GitHub tickets run them

**Status:** Accepted · **Date:** 2026-11-29

## Context
The team's issues are worked by developers, mostly junior, who write
their own tests from the IDE, with CI running the full suite on every
push. GitHub tickets are worked by an unattended model.

## Decision
A Jira implementation guide names each new or changed test by the
behavior it proves, plus the existing test whose setup to copy. Comment
pseudo-code is added only where a junior would otherwise stop and ask: a
tricky test, or a new kind with no pattern in the repo. No runnable test
bodies and no run commands. GitHub tickets keep Test seams, No-TDD, and
runnable Verify commands; the Jira rule is not copied there.

## Why
The issue's detail exists to keep a junior from blocking on the lead.
Spelling out an obvious test is noise and leaves nothing to think about.
"Pseudo-code per layer" alone led models to write complete tests. An
unattended pickup needs runnable checks to prove it's done.

## Rejected
- All tests as pseudo-code; no test guidance at all.
- Lighter production pseudo-code (the guide is already advisory).
- One tests rule for both connectors.
