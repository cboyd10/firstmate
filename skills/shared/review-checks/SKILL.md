---
name: review-checks
description: Reference files only, never a task. The review checks every reviewing skill shares - scope and criteria rows, issue checks, coverage, findings and severity, candidates, re-reviews, repo docs - plus the ruleset loader, the brief builder, and the validator their scripts import. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# review-checks

A library skill: the checks one review applies, no workflow. A reviewing
skill's reviewer reads `CHECKS.md` first, then the scope file the skill
names, so a check improved here improves every review.

- `CHECKS.md`: how coverage and findings are judged, and how a re-review
  works. What a tracker's issue holds a change to is its scope file.
- `scripts/review_rules.py`: loads the rulesets the orchestrating skill
  names, in order: layer rules, categories, candidate lists, generated
  files. Stops on an ID two rulesets both define.
- `scripts/review_brief.py`: builds a REVIEW BRIEF for a local worktree
  (`--local`), a PRE-REVIEW BRIEF with no diff (`--pre`), and the shared
  parts of a pull request's brief.
- `scripts/review_validate.py`: checks IDs, quotes, and locations in a
  review's output, and merges candidates into the running list.

## What the orchestrating skill hands it

- **Rulesets:** an ordered list of ruleset names, `shared-ruleset` first,
  then its bucket's.
- **A scope module:** a Python file that reads the tracker's issue record
  and provides `summary(issue, key)`, `issue_lines(issue, keys, this)`,
  `extract_criteria(issue, key)`, `guide_layers(issue, key)`, and
  `issue_corpus(issue)`. The core never parses an issue itself.
- **A scope file:** the markdown the reviewer reads after `CHECKS.md`,
  named in the skill's own reviewer instructions.
- **The candidates list:** the running list's path, when the skill keeps
  one.
