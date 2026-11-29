# 0009 · afk by default; hitl only when pickup cannot

**Status:** Accepted · **Date:** 2026-11-29

## Context
The earlier GitHub format let a ticket be marked hitl for risk or
judgment, and let pickup downgrade an afk ticket on its own.

## Decision
Every code change is afk. `hitl` is one line with two required parts,
`Cannot:` (the exact action and system) and `Because:` (why pickup
literally can't). "Risky", "unclear", or "needs judgment" is never a
reason: the grilling isn't finished. A hitl ticket has no code; it is a
setup slice whose steps are exact enough for the lead to follow, and code
that depends on it is its own afk ticket, blocked by it. Lint fails a
hitl ticket with code rows or a missing part; sign-off shows the hitl
line first. There is no pickup-time downgrade: a pickup that would need
one stops and flags the planning rule that let the ticket through.

## Why
A human should be needed rarely, and only with the exact action stated
before sign-off. A needed downgrade means the ticket was poorly written
or split; the fix belongs in the rule so the gap doesn't ship again.

## Rejected
- An afk justification line; pickup self-downgrade.
- Mixed code-and-human tickets.
- Destructive migrations as a hitl category (writing one is afk; running
  it against production is hitl).
