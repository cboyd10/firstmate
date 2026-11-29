# 0013 · Three rulesets, one ID space

**Status:** Accepted · **Date:** 2026-11-29

## Context
Team rules lived in one ruleset, but most of them are about technologies
that personal repos use too.

## Decision
Three rulesets with the same format and file-per-layer layout:
`shared-ruleset` (every repo), `team-ruleset` (work repos),
`personal-ruleset` (personal repos). Consumers load shared plus their
bucket's, named by the orchestrating skill. One ID space across all
three: a moved rule keeps its ID, and a test fails on duplicates. The
lead adopts rules in all three; an adopted shared rule is a team
expectation in work repos, a personal rule never is. All three live in
one repo for review together; teammates link only work and shared.

## Why
Shared rules then apply everywhere without copies. Stable IDs let a rule
move between rulesets without breaking references to it.

## Rejected
- Personal cross-repo rules in each repo's AGENTS.md/CLAUDE.md.
- `~/.claude/CLAUDE.md` (other tools don't read it).
- Renaming team-ruleset.
