<!-- Audience: agent. The Jira scope file: what a Jira key and issue hold a change to. Read after review-checks' CHECKS.md by review-pr's REVIEWING.md and by pickup-issue's reviewer. -->
# Review scope: Jira issues

review-checks' `CHECKS.md` says how to judge a change; this file says what a
Jira issue holds it to. `scripts/jira_review_scope.py` builds the brief's
Issue section and the criteria rows from these rules, so a brief that gives
rows with IDs already applies them.

## Scope

The Jira key (the PR title's, or the pickup's) picks the scope; the brief's
Issue section says which kind it found.

- **A technical task key:** that task's Criteria met and Merge check, the
  parent's Technical requirements, and the "Should still" bullets this
  change's code touches. Another task's criteria get status `elsewhere`
  ("delivered by {task}"), never `not_met`.
- **A parent key with no technical tasks:** the whole parent.
- **A Defect sub-task key:** the acceptance criterion the defect says
  is untrue, or the behavior it says broke, plus the parent's Technical
  requirements.
- **A key that matches no task** (the brief says so): the whole parent, plus
  an Issue gaps entry saying the key couldn't be matched. Don't ask.
- **No issue:** a no-issue review. Leave `purpose` and `criteria` empty and
  set every issue check to a gap saying there's no issue.

## Rows

- **Planned criteria sections** (CHECKS.md §1): Criteria met, Merge check,
  Technical requirements, Should still, and acceptance-criteria sub-tasks.
- Each row has exactly one of `quote` (the issue's exact words) or `jira` (a
  sub-task key).
- The checker strips Jira markup before matching a quote: headings like
  `h3.`, bullet markers (`*`, `#`, `-`, `1.`), `{{ }}`, and `*` and `_`
  emphasis.

## Planned approach

The issue's planned approach (CHECKS.md §4) is its Implementation guide, the
parent's and the task's. A developer may depart from it when every
requirement and criterion still holds (ALL-1): a departure is a `question`
only when the description doesn't explain it.
