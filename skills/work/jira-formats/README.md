<!-- Audience: human. For teammates: what jira-formats is and when it's used. -->
# jira-formats

The team's Jira issue formats: issue types, the parent issue layout and its
sections, acceptance and test criteria, technical task and defect sub-tasks,
setup and investigation variants, epics, estimates, and the Jira wiki markup
rules (ASCII only, no Markdown).

Every issue is written so a junior developer can implement it from the issue
and the repo, and the user can check every technical detail at review.

## When it's used

- plan-jira-issues loads it before writing every issue. You don't need to.
- `/jira-formats` on its own when you're writing or fixing an issue by hand
  and want Claude to hold it to the team format.

No setup. Everything is in `SKILL.md`, which is also readable as a plain
reference. `REVIEW-SCOPE.md` and `scripts/jira_review_scope.py` are for
reviews: they tell review-pr and pickup-issue what a Jira issue holds a
change to.
