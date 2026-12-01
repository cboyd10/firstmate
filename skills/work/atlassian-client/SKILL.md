---
name: atlassian-client
description: Reference files only, never a task. Read-only Jira and Bitbucket client scripts (jira_fetch, firstmate_http, firstmate_issue, bitbucket_threads) that plan-jira-issues, review-pr, review-bitbucket-pr, pickup-issue, and debug-jira-issue scripts import. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# atlassian-client

A library skill: shared code, no workflow. Other skills' scripts find it by
name from their own real location; nothing loads this file as a task.

- `scripts/firstmate_http.py`: read-only HTTP clients for Jira and
  Bitbucket (tokens from `FIRSTMATE_JIRA_TOKEN`, `FIRSTMATE_BITBUCKET_TOKEN`)
  and `reviews_dir()`. It re-exports firstmate-core's helpers
  (`skill_dir`, `load_script`, `output_dir`, `write_json`, `now`), so work
  scripts import one module.
- `scripts/jira_fetch`: fetch and cache Jira issues; runnable on its own
  (`jira_fetch --help`).
- `scripts/firstmate_issue.py`: the Jira parts of a plan-jira-issues issue
  file (field lines, technical tasks, Review estimate lines) and the Jira
  status names. Sections come from issue-content's issue_sections.
- `scripts/bitbucket_threads.py`: a Bitbucket pull request's comment
  activities as review-loop's THREADs (its CONTRACT.md, The PR bundle),
  open or resolved, with tasks and nested replies.

Used by: plan-jira-issues (jira_intake, jira_lint),
review-pr (every script), review-bitbucket-pr (bitbucket_open_prs,
bitbucket_pr_fetch), pickup-issue
(pickup_start and the scripts that read its record), pickup-jira-issue
(jira_pickup_start), debug-jira-issue (jira_debug_intake).
