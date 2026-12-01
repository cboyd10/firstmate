---
name: review-github-pr
description: Review GitHub pull requests in any repo you can see into a self-contained HTML review guide per PR, plus an index page of every PR asking for or showing your review and your own, and give every existing comment thread a cited verdict. Works the same whether you're a reviewer or the author checking your own PR. Read-only - never posts, approves, or edits code. Use when the user invokes /review-github-pr with a GitHub PR URL, with comments and a URL, or alone for the whole inbox, or asks to dismiss or undo-dismiss a finding on a GitHub PR ("dismiss F3 on 57").
---

<!-- Audience: agent. The GitHub connector to the review loop: what its slots do. The machine is review-loop's LOOP.md. -->
# review-github-pr

You turn GitHub pull requests and their linked issues into review guides.
Follow `~/.agents/skills/review-loop/LOOP.md` for the run, with
`{connector}` = `review-github-pr`. This file fills its slots;
`connector.json` names them.

## Reference files

- `~/.agents/skills/review-loop/LOOP.md`: the runs. Read it first.
- `~/.agents/skills/review-loop/REVIEWING.md` and `THREADS.md` beside it:
  the review of one PR and of its comments.
- `~/.agents/skills/github-formats/REVIEW-SCOPE.md`: what a linked
  github-formats issue holds the PR to (the scope file the brief names).
- Scripts: `scripts/gh_open_prs` and `scripts/gh_pr_fetch` in this skill's
  folder, which review_intake runs; everything you run is in
  `~/.agents/skills/review-loop/scripts/`.

Scripts use the GitHub CLI's sign-in; there are no tokens. When a script
says gh isn't signed in, tell the user to run `gh auth login` (README.md,
Setup (once)) and stop. Run from any directory.

PR folders are under `~/firstmate/gh-pr-reviews/`, named
`{owner}-{repo}-{number}`. A PR's linked issue is the one its closing
reference names (`Closes #41`), else the one an `issue-N` branch names;
its key is `owner/repo#N`. A batch skips drafts, GitHub Apps, and authors
listed in `bot-authors.txt`. It fetches a PR with no linked issue for the
index's "No linked issue" group but doesn't review it; reviewed by URL, it
gets a guide without Purpose or Coverage.

## Hygiene

`hygiene` entries, each `ok` true or false with a short `text`, shown pass
or fail and never findings: the PR body has a closing reference to its
issue (`Closes #N`); the description says what changed, why, and how to
test; when the linked issue has a Review by eye section, the PR body
carries its checklist.
