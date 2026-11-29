<!-- Audience: human. For teammates: what review-checks is. -->
# review-checks

Shared checks, not a task: you never run it, and Junie users should disable
it in `/skills`.

review-pr (reviewing a pull request) and pickup-issue (reviewing its own
implementation before it says done) judge code the same way: the same
criteria rows, the same severity table, the same evidence bar. That shared
part lives here, so improving a check improves both.

| File | For |
|---|---|
| `CHECKS.md` | The checks: scope, issue checks, coverage, findings, candidates, re-reviews, repo docs. |
| `scripts/review_brief.py` | Builds the brief a review reads: from a PR, from a local worktree, or before any code exists. |
| `scripts/review_validate.py` | Refuses a review whose IDs, quotes, or locations don't resolve. |
