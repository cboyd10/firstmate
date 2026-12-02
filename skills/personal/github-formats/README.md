<!-- Audience: human. For the user: what github-formats is and what changed from v1. -->
# github-formats

The format of every GitHub issue planned for your personal repos, and the
rules a pickup session works under when it implements one.
plan-github-issues loads it before writing each issue; a pickup skill reads
the same sections.

This is version 2. Each issue is now a complete plan that pickup reads by
script: tables for the files to read and change, the test seams, the
steps, and the verify commands, with every criterion something the model
can check. An issue is `afk` unless pickup literally cannot do it. v1's
Summary, Context, and Implementation Notes sections, its `Depends on #n`
line, and its pickup-time downgrade are gone. Its branch, pull request,
and stacking conventions are pickup rules, now in pickup-github-issue.

| File | For |
|---|---|
| `SKILL.md` | The issue file and its sections, afk and hitl, deferred issues, the unattended contract, the markdown rules, and the review section. |
| `scripts/gh_tables.py` | Reads an issue's sections and plan tables, for plan-github-issues' scripts and the pickup skill. |
| `REVIEW-SCOPE.md`, `scripts/gh_review_scope.py` | For reviews: what an issue holds a change to (pickup-github-issue's reviewer, review-github-pr). |
| `scripts/gh_cli.py` | One way to run the GitHub CLI, for every GitHub skill's scripts. |
| `scripts/gh_threads.py` | A pull request's comment threads in review-loop's one shape, for review-github-pr and pickup-github-issue's review feedback. |
