<!-- Audience: human + agent. The personal ruleset index. Rules are added only with the maintainer's approval, as draft; only the maintainer adopts. -->
# Personal ruleset

Rules for how code and tests are written and verified in the user's
personal repos, and nowhere else. A rule that holds in every repo belongs
in shared-ruleset instead; the personal skills load both. Repo-specific
patterns are not rules; sessions read them from the code.

Adopted rules here are the user's own expectations for personal repos;
nobody else is held to them.

## Files

One file per stack layer, created when its first rule exists, using the
file names and ID prefixes in shared-ruleset's README (a new layer takes a
prefix no ruleset uses). Consumers load the layers a ticket touches, plus
`all-layers.md` always. No rule files exist yet.

## Rule format

shared-ruleset's README (`~/.agents/skills/shared-ruleset/README.md`, Rule
format): the same format, status, and strength, and one ID space across
every ruleset.
