# Architecture decisions

Decisions that are hard to reverse, surprising without context, and a
real trade-off. A later ADR that reverses one marks the old file
`**Status:** Superseded by NNNN`; old text is never rewritten.

- [0001](0001-planning-loop-and-connectors.md) · Planning loop with tracker connectors
- [0002](0002-effort-map-is-local-files.md) · The effort map is local files
- [0003](0003-description-is-the-only-source.md) · The ticket description is the only source
- [0004](0004-revision-is-a-whole-rewrite.md) · A revision is a whole rewrite
- [0005](0005-fingerprint-released-tickets.md) · Released tickets are fingerprinted
- [0006](0006-cold-read-by-floor-model.md) · Cold read at the pickup floor
- [0007](0007-writers-are-cold-runs.md) · Writers are fresh runs, not forks
- [0008](0008-github-tickets-sized-by-model-load.md) · GitHub tickets are sized by model load
- [0009](0009-afk-default-hitl-only-when-impossible.md) · afk by default; hitl only when pickup cannot
- [0010](0010-ui-design-as-text-spec.md) · UI design is a text spec
- [0011](0011-github-status-from-records.md) · GitHub status comes from GitHub's records
- [0012](0012-no-source-choices-and-source-order.md) · No-source choices are visible; rulesets come first
- [0013](0013-three-rulesets-one-id-space.md) · Three rulesets, one ID space
- [0014](0014-team-tests-named-not-written.md) · Jira guides name tests; GitHub tickets run them
- [0015](0015-efforts-stay-local.md) · Efforts stay local; ADRs are the committed record
- [0016](0016-v2-landed-as-one-commit.md) · v2 landed as one squashed commit
- [0017](0017-base-urls-required.md) · Base URLs are required variables, with no default hosts
- [0018](0018-review-core-and-tracker-scope.md) · Shared review core with tracker scope files
