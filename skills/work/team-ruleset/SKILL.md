---
name: team-ruleset
description: Reference files only, never a task. The team's code and test rules by stack layer, read by plan-jira-issues when writing issues and by review-pr when reviewing. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# team-ruleset

A library skill: the team ruleset, no workflow. `README.md` is the index (the
rule format is shared-ruleset's); one file per stack layer, plus the
review-pr lists (`bot-authors.txt`, `generated-files.txt`, `ignored.md`,
`lint-candidates.md`, `categories.md`).

Used by: plan-jira-issues (WRITE loads rules; corrections
add draft rules), review-pr (rules and lists, through atlassian-client's
`skill_dir`).
