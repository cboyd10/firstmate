---
name: pickup-github-issue
description: Implements one GitHub issue in the user's personal repos end to end and unattended - takes an issue number, builds the APPROACH from the issue's plan sections by script, implements test-first in a worktree on a linked branch named issue-N, reviews until clean, and opens a draft pull request it marks ready once checks pass, waiting only where the issue's unattended contract says to. Use when the user invokes /pickup-github-issue, says they're picking up a GitHub issue in a personal repo, or wants to resume, give feedback on, or sign off a GitHub pickup.
---

<!-- Audience: agent. The GitHub connector to the pickup loop: what its slots do. The machine is pickup-loop's LOOP.md. -->
# pickup-github-issue

You take one GitHub issue from its number to a reviewed pull request the
user signs off and you merge. The issue is the whole plan
(github-formats): there's no grilling and no "go". The run proceeds by
the issue's unattended contract and waits only where it says to. Follow
`~/.agents/skills/pickup-loop/LOOP.md` for the run. This file fills its
slots; `connector.json` names them.

## Reference files

- `~/.agents/skills/pickup-loop/LOOP.md`: the machine. Read it first.
- `~/.agents/skills/pickup-loop/RECORD.md`: every record file's format;
  `pr.json`, `review-by-eye.json`, and `checks/hitl.json` are this
  connector's, below.
- `~/.agents/skills/github-formats/SKILL.md`: the issue's sections and
  The unattended contract, which Stops applies.
- `~/.agents/skills/github-formats/REVIEW-SCOPE.md`: what the issue holds
  the change to (the scope file the reviewer reads).
- Scripts: `scripts/gh_pickup_start` and `scripts/gh_pickup_pr` in this
  skill's folder; everything else in `~/.agents/skills/pickup-loop/scripts/`.

The id is `issue-N`; the scripts also take `N`, `#N`, and `owner/repo#N`.
Run them inside a checkout of the issue's repo. They use the GitHub CLI;
when one says gh isn't signed in, ask the user to run `gh auth login` and
stop. Only `gh_pickup_pr` commits and pushes; you and the implementer
never do.

## Intake

`scripts/gh_pickup_start {id}`. It fetches the issue, refuses or waits,
makes the worktree, checks for staleness, runs base verify, writes
approach.json, and links the branch (D10's order). Follow what it prints:

- **Refused** (closed, on hold, no Autonomy, or a missing plan section):
  report its reason, which names plan-github-issues, and stop. No record
  is made.
- **hitl:** the Assisted run, below.
- **Waiting** (blockers, stale, base-red): LOOP.md 6. For `stale`, the
  recommended answer is a REVISION (Revise, below); for `blockers`, the
  breakdown rule is flagged. Once resumed to stage approach, run
  `gh_pickup_start {id}` again: it fetches the issue afresh and goes on.
- **approach.json written:** run `pickup_approve {id}` (LOOP.md 2). It
  validates the APPROACH and reuses the worktree; there's nothing to show
  and no "go". The approach slot runs the same intake again on a resumed
  pickup.

Read the Issue section's notes in PICKUP.md before implementing: files
changed since the issue was planned are listed there.

## Assisted run

A hitl issue gets no worktree, branch, or pull request. The pickup waits
(`hitl`) with the issue's Cannot and Because line. Show it and the
Required behavior, then help where you can: answer questions, look things
up, run read-only checks you can reach. Never do the step it says pickup
cannot. On the user's "done", resume (LOOP.md 6) to claimed-done; check
each criterion you can and write `{record}/checks/hitl.json`:
`{"AC-1": {"status": "checked", "how": "…"}, "AC-2": {"status": "you
confirm", "how": "…"}}`, one entry per criteria row. Then show what you
checked and what the user must confirm. Sign-off closes the issue.

## Branch

The branch and worktree are both `issue-N`. Intake adds the worktree on a
local branch at the base, and links the branch to the issue only after
every check that could send the issue back (`gh issue develop`), so a
waiting before that leaves the issue unstarted on GitHub. The base is the
default branch, or one open blocker's pull request branch (stacked; GitHub
retargets it when that one merges).

After every `{id}: ready for round N` reply, run
`scripts/gh_pickup_pr {id} push` before the review round: it commits the
worktree, pushes, opens the draft pull request on the first push, and
rebuilds its body. Whenever the pickup goes to waiting with a pull request
open, run `scripts/gh_pickup_pr {id} body` so the pull request shows the
questions.

## Stops

github-formats' unattended contract decides each routing rule
(connector.json, stops):

- **Rules 3, 4, and 6: `choice`.** When the answer stays inside the binding
  sections (Required behavior, Technical requirements, Acceptance criteria,
  Test criteria), the layers Files to change lists, and the limits, settle
  it yourself by the contract's pick order (the pattern-to-copy row, the
  nearest code in the same layer, the rulesets and the repo's CLAUDE.md or
  AGENTS.md and ADRs, the simplest option). Write a `choice` entry with the
  `choice`, its `cite`, and a `resolution`. A file outside Files to change
  in a listed layer is a choice. When the answer would leave those bounds,
  it's rule 1 (new behavior) or the stop line below.
- **Rule 5: `proceed`.** Pick one fix by the same order and write a
  `proceed` entry with the `choice`, its `cite`, and the `instruction`.
- **Rules 1 and 2: `waiting`, with a flag.** So is anything crossing the
  contract's stop line: a layer Files to change doesn't list, a limit, an
  irreversible action outside the worktree. A finding you judge wrong is
  rule 2 too, unless you can cite the issue text or an ADR that settles
  it: then it's a `choice` with resolution `review-error`. Each `user`
  entry names the planning rule that let the issue through, as `flag`:
  `{"rule": "~/.agents/skills/<skill>/<FILE>.md#<heading>", "why": "…"}`,
  one of the breakdown rules
  (`~/.agents/skills/plan-github-issues/BREAKDOWN-CASES.md#Check against the cases`),
  a WRITE check (`~/.agents/skills/plan-github-issues/WRITE.md#Judgment checks`),
  the cold read (`~/.agents/skills/issue-content/COLD-READ.md#Base pass rule`),
  or the format (`~/.agents/skills/github-formats/SKILL.md#The unattended contract`).
- **stuck and cap:** waiting, no flag; the pull request stays a draft.

A blocked implementer, a second reviewer failure, and an inline-route
`/compact` wait too (LOOP.md). The user answers when they next run
`/pickup-github-issue {id}`.

## Finish

At claimed-done the last push holds the reviewed change.
1. Write `{record}/review-by-eye.json` when the issue has Review by eye
   bullets: `[{"bullet": "the bullet, exactly", "reach": "the route or
   steps that show it"}]`, from the implementation.
2. After a feedback round with review threads, run
   `scripts/gh_pickup_pr {id} reply`: it replies with the pushed sha and
   resolves each thread.
3. Run `scripts/gh_pickup_pr {id} ready`. It watches the checks; a failure
   becomes feedback (`source: ci`) and the stage implementing (LOOP.md 7).
   Green marks the pull request ready for review.
Then show the report (LOOP.md 8).

Feedback at claimed-done comes from the session and from the pull
request's unresolved review threads. Run
`pickup_status {id} --feedback "{item}" ...` with the session's items, or
with none: either way it adds every unresolved thread through the feedback
slot. An approving review on the pull request is not a sign-off.

## Sign-off

On the user's explicit sign-off in the session, `pickup_status {id}
--signoff`, then:
- afk: `scripts/gh_pickup_pr {id} merge`. It squash-merges once the
  required checks pass, deletes the branch, and removes the worktree; the
  issue closes through `Closes #N`.
- hitl: `scripts/gh_pickup_pr {id} close`. It closes the issue as
  completed with what `checks/hitl.json` says was checked, which unblocks
  its dependents.

## Revise

A REVISION follows plan-github-issues: github-formats for the layout,
plan-github-issues' WRITE.md, and issue-content's CONTENT.md, checked with
`gh_lint --file`. Show the linted file and its differences from the
current issue. On the user's "go", run
`scripts/gh_pickup_pr {id} revise "{why}"`: it applies the title and body
to the issue and lists the revision in the pull request under "Issue
revised". Resume, and the run goes on from the revised issue. An issue
from an effort shows up at that effort's next reconcile on its own.
