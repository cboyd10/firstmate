---
name: personal-ruleset
description: Reference files only, never a task. The lead's code and test rules for personal repos only, by stack layer, in the shared rule format. Read by plan-github-issues when writing issues. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# personal-ruleset

A library skill: the rules that hold only in the lead's personal repos.
`README.md` is the index; the layer files, ID prefixes, and rule format are
shared-ruleset's (`~/.agents/skills/shared-ruleset/README.md`). One file
per stack layer, created with its first rule; none exist yet.

Used by: plan-github-issues (WRITE loads its rules; correction row 1 adds
draft rules scoped to personal repos).
