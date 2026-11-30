<!-- Audience: human + agent. The shared ruleset index and the rule format every ruleset uses. Rules are added only with the maintainer's approval, as draft; only the maintainer adopts. -->
# Shared ruleset

Rules for how code and tests are written and verified in every repo,
whichever bucket's skill reads them: mostly technology rules (a language,
a framework, a database). A bucket may keep its own ruleset beside this one
for rules that hold only in its repos, and its skills load both.
Repo-specific patterns are not rules; sessions read them from the code.
Ticket-writing rules live in the format skills, not here.

**Only adopted rules are expectations.** Draft rules are the maintainer's working
set: planning follows them when writing tickets, but nobody is held to them
until the maintainer adopts them, rule by rule. Each bucket's ruleset README says
what an adopted rule means in its repos.

## Files

One file per stack layer, created when its first rule exists. Consumers
load the layers a ticket or change touches, plus `all-layers.md` always.

A layer's file name and ID prefix are the same in every ruleset, so a rule
keeps its ID when it moves between rulesets. A new layer takes a prefix no
ruleset uses. In use:

| File | Prefix | Covers |
|---|---|---|
| `oracle-sql.md` | SQL | schema, migrations, queries, DB access |
| `spring-boot.md` | SB | back-end code |
| `angular.md` | NG | front-end code |
| `testing.md` | TEST | automated tests |
| `all-layers.md` | ALL | naming, security, logging, error handling, process rules spanning layers |

Other files in this folder are not rules. Any ruleset may keep its own
`ignored.md`, `lint-candidates.md`, or `generated-files.txt`; a review uses
every loaded ruleset's.

| File | Holds |
|---|---|
| `categories.md` | The review categories (blocking and non-blocking) and review lenses, in the rule format. A finding citing a category needs concrete evidence. |
| `ignored.md` | Rule and lint candidates the maintainer decided not to pursue, for rules that would have joined this ruleset. Reviews never offer them again. |
| `lint-candidates.md` | Candidates the maintainer decided belong in a linter, not this ruleset. |
| `generated-files.txt` | Globs for generated and lock files; reviews show them collapsed and skip them in the model's diff. To add one, add a line; no code changes. |

## Rule format

Every ruleset writes its rules this way:

```markdown
### {PREFIX}-{n} · {the rule in one line}

{draft | adopted} · {always | justify} · added {date} · from: {source}

Why: {one or two lines}

Instead: {optional; what to do, a short snippet allowed}
```

- **IDs** are a file prefix plus a number, unique across every ruleset and
  never reused, so reviews and tickets can cite them while the wording
  changes. A rule that moves to another ruleset keeps its ID.
- **Status:** `draft` (being refined) or `adopted` (an expectation wherever
  its ruleset applies). Only the maintainer adopts. A rule whose source is a
  standard already in force where its ruleset applies is adopted when the
  maintainer approves it.
- **Strength:** `always` applies without exception; planning never directs a
  violation, and a requirement that can only be met by breaking one is an
  architectural decision for the user. `justify` is discouraged but
  sometimes necessary; a deviating ticket states the reason plainly, and
  review flags it.
- **Source:** where the rule came from (a standard, a best practice, a
  review verdict). It informs adoption.
- No tags, links between rules, or revision history; git versions the files.
