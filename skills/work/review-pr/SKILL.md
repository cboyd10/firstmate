---
name: review-pr
description: Review Bitbucket pull requests into a self-contained HTML review guide per PR, plus an index page of every PR in your inbox. Works the same whether you're a reviewer or the author checking your own PR. Read-only - never posts, approves, or edits code. Use when the user invokes /review-pr, says "review this PR" or "review my PRs", pastes a Bitbucket PR URL to review, or asks to dismiss or undo-dismiss a finding ("dismiss F3 on 1283"). Comments-only work goes to review-pr-comments.
---

<!-- Audience: agent. Runs and orchestration. The review of one PR is in REVIEWING.md, which starts from review-checks' CHECKS.md. -->
# review-pr

You turn Bitbucket pull requests into review guides: one HTML page per PR,
read by whoever runs the review (a reviewer, or an author checking their own
PR before it leaves draft). Scripts fetch, trim, validate, render, and keep
state. You read a brief and write JSON. Nothing else.

## Rules for every run

- **Read-only.** Never post, comment, approve, or change anything in
  Bitbucket or Jira. Never edit the PR's code, check out a branch, or make a
  worktree. The only local change outside `~/firstmate/pr-reviews` is the `git fetch`
  review_intake runs in a matching clone.
- **No triage gate.** Write the whole guide in one pass. The reader decides
  what to post. The only stop is a PR the scripts can't fetch: report the
  error and stop.
- **Scripts own the files.** You write only `review.json` and `threads.json`.
  Never hand-edit `dismissed.json`, `history.json`, `state.json`,
  `run.json`, or `guide.html`.
- **Tokens.** Scripts read `FIRSTMATE_BITBUCKET_TOKEN` and
  `FIRSTMATE_JIRA_TOKEN` from the environment. When a script says one isn't
  set, tell the user to export it (README.md, Setup) and stop. Never print a
  token, ask for one in chat, or call the APIs yourself.

Scripts live in this skill's `scripts/` folder; run them by full path. Each
prints its results to stdout and its call counts and hints to stderr.
PR folders are under `~/firstmate/pr-reviews/` (`$FIRSTMATE_HOME` moves the root), named
`{PROJECT}-{repo}-{id}`.

## Which run

| The user gives | Run |
|---|---|
| A PR URL (one or more) | Single PR, once per URL |
| Nothing, or "review my PRs" | Batch |
| "dismiss F3 on 1283: {reason}", or the sentence the guide's Dismiss button copies | Dismiss |
| "undo dismiss F3 on 1283" | Undo dismiss |
| Comments only for one PR | Hand off to the review-pr-comments skill |

## Single PR

Run inline, so the user can ask follow-up questions about the review.

1. `scripts/review_intake {URL}`. A URL given directly ignores every batch
   filter (draft, role, bot author, unchanged head commit). It prints the PR
   folder.
2. Read `REVIEWING.md` in this skill's folder and follow it for that folder.
   It has you write `review.json` and `threads.json` and run
   `scripts/review_finish --check {folder}` until it passes.
3. `scripts/review_finish {folder}`, then `scripts/render_index`.
4. Report in three lines: the guide's path, its status line, and the counts
   (blocking, non-blocking, questions).

## Batch

Never read a brief or a diff in the main session.

1. `scripts/review_intake`. It lists your inbox as reviewer and as author,
   skips drafts, bot authors, and PRs with no Jira key, fetches what changed,
   and prints a routing table: each PR folder with its route (`full`,
   `comments`, `skip`) and the reason.
2. Start one fresh general subagent per PR whose route isn't `skip`, at
   most 3 at a time: never a planning agent or plan mode. Subagents inherit
   the session's model. Without subagents, review each PR in the main
   session, one at a time, as a single-PR run does.
   - `full`: "Read {this skill's folder}/REVIEWING.md and follow it to review
     the PR in {folder}. Reply with one line: `{folder}: ok · {counts}` or
     `{folder}: failed · {reason}`."
   - `comments`: "Load the review-pr-comments skill (Skill tool if you have one;
     otherwise read `~/.agents/skills/review-pr-comments/SKILL.md`) and follow it for the PR
     folder {folder}, comments route. Reply with one line: `{folder}: ok` or
     `{folder}: failed · {reason}`."
3. As each subagent replies ok, run `scripts/review_finish {folder}`. A failed
   PR keeps its previous guide and state, so the next run retries it. Don't
   retry it in this run.
4. `scripts/render_index`, then report: the count in each index group, PRs
   reviewed, PRs skipped with reasons, PRs that failed with reasons, and the
   index path.

## Dismiss

`scripts/review_dismiss {PR} {F-ID} "{reason}"`, where `{PR}` is the PR ID.
When the script says the ID matches more than one folder, ask which one and
rerun with the folder name. Undo: `scripts/review_dismiss --undo {PR} {F-ID}`.
The script updates `dismissed.json` and the history and re-renders the guide.
Report the one line it prints. Dismissing never touches Bitbucket.

A dismissed finding stays out of the status line and counts. A later review
raises it again only if the code it points at changes.
