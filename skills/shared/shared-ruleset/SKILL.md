---
name: shared-ruleset
description: Reference files only, never a task. The code and test rules for every repo, by stack layer, and the rule format every ruleset uses. Read by planning connectors when writing tickets. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# shared-ruleset

A library skill: the ruleset for every repo, whatever the bucket.
`README.md` is the index, the layer files and ID prefixes every ruleset
uses, and the rule format. One file per stack layer, created with its
first rule; none exist yet.

Used by: planning connectors in any bucket (WRITE loads its rules;
correction row 1 adds draft rules scoped to every repo).
