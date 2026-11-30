---
name: shared-ruleset
description: Reference files only, never a task. The code and test rules for every repo, by stack layer, the rule format every ruleset uses, and the review categories. Read by planning connectors when writing tickets and by review-checks when reviewing. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# shared-ruleset

A library skill: the ruleset for every repo, whatever the bucket.
`README.md` is the index, the layer files and ID prefixes every ruleset
uses, and the rule format. One file per stack layer, created with its
first rule, plus `categories.md`, the candidate lists, and
`generated-files.txt`.

Used by: planning connectors in any bucket (WRITE loads its rules;
correction row 1 adds draft rules scoped to every repo), review-checks
(`review_rules` loads it first, before the bucket's ruleset the
orchestrating skill names).
