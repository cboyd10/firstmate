<!-- Audience: human. For teammates: what review-checks is. -->
# review-checks

Shared checks, not a task: you never run it, and Junie users should disable
it in `/skills`.

Every skill that reviews code (a pull request review, or a pickup reviewing
its own implementation before it says done) judges code the same way: the
same criteria rows, the same severity table, the same evidence bar. That
shared part lives here, so improving a check improves all of them. What an
issue holds a change to differs by tracker; each tracker's format skill
keeps that in its own scope file and module, and the reviewing skill passes
them in with the rulesets to load.

| File | For |
|---|---|
| `CHECKS.md` | The checks: scope, issue checks, coverage, findings, candidates, re-reviews, repo docs. |
| `scripts/review_rules.py` | Loads the named rulesets: rules, categories, candidate lists, generated files. |
| `scripts/review_brief.py` | Builds the brief a review reads: for a local worktree, before any code exists, or the shared parts of a pull request's. |
| `scripts/review_validate.py` | Refuses a review whose IDs, quotes, or locations don't resolve. |
