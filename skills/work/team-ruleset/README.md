<!-- Audience: human + agent. The team ruleset index. Rules are added only with the maintainer's approval, as draft; only the maintainer adopts. -->
# Team ruleset

**Only adopted rules are team expectations**, here and in shared-ruleset
(`~/.agents/skills/shared-ruleset/`), whose rules apply in every repo. Draft
rules are the maintainer's working set: planning follows them when writing issues,
but nobody is held to them until the maintainer adopts them, rule by rule. In review-pr, breaking an
adopted rule can block a PR; breaking a draft rule is only ever a non-blocking
finding labeled "draft rule".

The ruleset holds team-wide rules for how code is written and verified in
work repos. A rule that holds in every repo belongs in shared-ruleset instead.
Repo-specific patterns are not rules; sessions read them from the code.
Issue-writing rules live in `jira-formats`, not here.

## Files

One file per stack layer, created when its first rule exists. Consumers load
the layers they touch, plus `all-layers.md` always, from shared-ruleset and
from here. File names and ID prefixes follow shared-ruleset's list, so a
rule keeps its ID when it moves. Here today: `all-layers.md` (ALL),
`oracle-sql.md` (SQL), `angular.md` (NG).

Other files in this folder are not rules:

| File | Holds | Used by |
|---|---|---|
| `ignored.md` | Rule and lint candidates the maintainer decided not to pursue, for rules that would have joined this ruleset, one slug and reason per line. Reviews never offer them again. | review-checks, for review-pr and pickup-issue |
| `lint-candidates.md` | Candidates the maintainer decided belong in a linter, not this ruleset. | review-checks, for review-pr and pickup-issue |

The review categories and the generated-files list are shared-ruleset's;
the Bitbucket bot accounts batch reviews skip are review-pr's
`bot-authors.txt`.

## Rule format

The rule format, with its ID, status, and strength rules, is in
shared-ruleset's README (`~/.agents/skills/shared-ruleset/README.md`), one
format and one ID space for every ruleset. Here, a rule whose source is a
standard the team is already held to (the team PR expectations, the IT
security standards, the dbdeploy guidelines) is adopted when the maintainer
approves it.
