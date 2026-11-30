---
name: team-ruleset
description: Reference files only, never a task. The team's code and test rules by stack layer, for work repos only, read with shared-ruleset by plan-jira-issues when writing issues and by review-pr and pickup-issue when reviewing. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# team-ruleset

A library skill: the team ruleset, no workflow. `README.md` is the index (the
rule format is shared-ruleset's); one file per stack layer, plus the
candidate lists (`ignored.md`, `lint-candidates.md`).

Used by: plan-jira-issues (WRITE loads rules; corrections
add draft rules), review-pr and pickup-issue (rules and lists, loaded after
shared-ruleset by review-checks' `review_rules`).
