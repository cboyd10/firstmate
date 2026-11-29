# 0012 · No-source choices are visible; rulesets come first

**Status:** Accepted · **Date:** 2026-11-29

## Context
The writer must cite a source for every technical detail, and grilling
asks only behavior and ADR-test questions. A detail no source settles was
picked silently. New apps hit this at once.

## Decision
The writer derives every technical detail from the connector's sources in
order. A detail no source settles and that fails the ADR test is chosen
by the writer (the simplest option meeting the criteria) and listed in
the ticket's review section as "No precedent: chose X over Y because Z"
for the lead to veto at sign-off. A choice that passes the ADR test is a
grilling question. Source order is a connector parameter, rulesets first
in both: Jira uses shared and team rulesets, then the repo's docs and
ADRs, then code precedent; GitHub uses shared and personal rulesets,
then the repo's CLAUDE.md/AGENTS.md, then ADRs, then precedent.

## Why
Listing choices beats asking each one, and nothing is left to pickup.
The same order in both connectors means conflicts resolve the same way.

## Rejected
- A repo's CLAUDE.md before the rulesets, so a repo overrides a general
  rule: the connectors would resolve conflicts differently.
