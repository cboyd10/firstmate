# 0017 · Base URLs are required variables, with no default hosts

**Status:** Accepted · **Date:** 2026-11-29

## Context
The Atlassian client used to fall back to hard-coded Jira and Bitbucket
hosts. Those hosts were the employer's, and the only work reference
that affected behavior.

## Decision
`FIRSTMATE_JIRA_BASE_URL` and `FIRSTMATE_BITBUCKET_BASE_URL` are
required, like the two tokens. A missing one stops the script with a
clear message naming the variable. The rename from the old `CLAUDECFG_*`
names was a hard cut: no fallback to the old names.

## Why
No employer host belongs in public code, and a guessed default would
quietly point at the wrong server. Teammates already export two tokens;
two URLs beside them cost one setup step. Nobody but the lead had ever
set the old names, so a fallback would be code and tests kept for no
one.

## Rejected
- Default hosts in the code.
- Falling back to `CLAUDECFG_*` with a deprecation warning.
