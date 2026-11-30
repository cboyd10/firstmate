<!-- Audience: human. For teammates: what atlassian-client is; setup lives in the skills that use it. -->
# atlassian-client

Shared, read-only Jira and Bitbucket client code for plan-jira-issues,
review-pr, and pickup-issue. It isn't a task: you never run it, and Junie users should disable
it in `/skills` (see the repo README).

The tokens and settings it reads are listed in full in each skill that uses
it: plan-jira-issues' README (Jira only) and review-pr's README (Jira and
Bitbucket).

| File | For |
|---|---|
| `scripts/firstmate_http.py` | Read-only HTTP clients. They refuse any write: only GET, plus a few read-only search POSTs. |
| `scripts/jira_fetch` | Fetches and caches Jira issues. Runs on its own: `jira_fetch --help`. |
| `scripts/firstmate_issue.py` | Reads the Jira parts of plan-jira-issues' issue files (fields, technical tasks, estimate lines); holds the Jira status names. |

The Jira cache (`~/.cache/firstmate/jira`, or `FIRSTMATE_JIRA_CACHE_DIR`) is
shared by every skill that uses it. Deleting it is always safe.
