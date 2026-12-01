---
name: review-bitbucket-pr
description: Review Bitbucket pull requests into a self-contained HTML review guide per PR, plus an index page of every PR in your inbox, and give every existing comment thread a cited verdict. Works the same whether you're a reviewer or the author checking your own PR. Read-only - never posts, approves, or edits code. Use when the user invokes /review-bitbucket-pr with a Bitbucket PR URL, with comments and a URL, or alone for the whole inbox, or asks to dismiss or undo-dismiss a finding ("dismiss F3 on 1283").
disable-model-invocation: true
---

<!-- Audience: agent. The Bitbucket connector to the review loop: what its slots do. The machine is review-loop's LOOP.md. -->
# review-bitbucket-pr

You turn Bitbucket pull requests and their Jira issues into review guides.
Follow `~/.agents/skills/review-loop/LOOP.md` for the run, with
`{connector}` = `review-bitbucket-pr`. This file fills its slots;
`connector.json` names them.

## Reference files

- `~/.agents/skills/review-loop/LOOP.md`: the runs. Read it first.
- `~/.agents/skills/review-loop/REVIEWING.md` and `THREADS.md` beside it:
  the review of one PR and of its comments.
- `~/.agents/skills/jira-formats/REVIEW-SCOPE.md`: what a Jira key and
  issue hold the PR to (the scope file the brief names).
- Scripts: `scripts/bitbucket_open_prs` and `scripts/bitbucket_pr_fetch`
  in this skill's folder, which review_intake runs; everything you run is
  in `~/.agents/skills/review-loop/scripts/`.

Scripts read `FIRSTMATE_BITBUCKET_TOKEN`, `FIRSTMATE_JIRA_TOKEN`, and
their `_BASE_URL` pair from the environment. When a script says one isn't
set, tell the user to export it (README.md, Setup (once)) and stop.

PR folders are under `~/firstmate/pr-reviews/`, named
`{PROJECT}-{repo}-{id}`. A batch skips drafts, authors listed in
`bot-authors.txt`, and PRs with no Jira key in the title ("no-key").

## Hygiene

`hygiene` entries, each `ok` true or false with a short `text`: the title
has the Jira key (ALL-12); the description says what changed, why, and how
to test (ALL-13); a UI change has mockup screenshots (ALL-8); a deploy hold
is stated (ALL-11).
