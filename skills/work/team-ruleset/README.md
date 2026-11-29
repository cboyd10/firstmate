<!-- Audience: human + agent. The team ruleset index. Rules are added only with the lead's approval, as draft; only the lead adopts. -->
# Team ruleset

**Only adopted rules are team expectations**, here and in shared-ruleset
(`~/.agents/skills/shared-ruleset/`), whose rules apply in every repo. Draft
rules are the lead's working set: planning follows them when writing issues,
but nobody is held to them until the lead adopts them, rule by rule. In review-pr, breaking an
adopted rule can block a PR; breaking a draft rule is only ever a non-blocking
finding labeled "draft rule".

The ruleset holds team-wide rules for how code is written and verified in
work repos. A rule that holds in every repo belongs in shared-ruleset instead.
Repo-specific patterns are not rules; sessions read them from the code.
Issue-writing rules live in `jira-formats`, not here.

## Files

One file per stack layer, created when its first rule exists. Consumers load
the layers they touch, plus `all-layers.md` always. File names and ID prefixes
follow shared-ruleset's list, so a rule keeps its ID when it moves.

| File | Prefix | Covers |
|---|---|---|
| `oracle-sql.md` | SQL | schema, migrations, queries, DB access |
| `spring-boot.md` | SB | back-end code |
| `angular.md` | NG | front-end code |
| `testing.md` | TEST | automated tests |
| `all-layers.md` | ALL | naming, security, logging, error handling, process rules spanning layers |

Other files in this folder are not rules:

| File | Holds | Used by |
|---|---|---|
| `categories.md` | The team PR expectations' review categories (blocking and non-blocking) and review lenses, in the rule format. A finding citing a category needs concrete evidence. | review-pr |
| `ignored.md` | Rule and lint candidates the lead decided not to pursue, one slug and reason per line. Reviews never offer them again. | review-pr (ruleset-candidates, planned) |
| `lint-candidates.md` | Candidates the lead decided belong in a linter, not the ruleset. | review-pr (ruleset-candidates, planned) |
| `generated-files.txt` | Globs for generated and lock files; reviews show them collapsed and skip them in the model's diff. | review-pr scripts |
| `bot-authors.txt` | Bitbucket usernames whose PRs batch reviews skip. | review-pr scripts |

To add a generated-file pattern or a bot account, add a line; no code changes.

## Rule format

The rule format, with its ID, status, and strength rules, is in
shared-ruleset's README (`~/.agents/skills/shared-ruleset/README.md`), one
format and one ID space for every ruleset. Here, a rule whose source is a
standard the team is already held to (the team PR expectations, the IT
security standards, the dbdeploy guidelines) is adopted when the lead
approves it.
