<!-- Audience: human. For teammates: what pickup-issue does, how to set it up and run it, and how to read the record. -->
# pickup-issue

pickup-issue takes a Jira key and implements the issue: it reads the issue
and the code, asks you only what the issue leaves unclear, shows you its
APPROACH, and after your "go" writes the code test-first in a new worktree
and branch named after the key. It then reviews its own work with the same
checks review-pr uses, and fixes what the review finds, until the review
comes back clean.

It never commits or pushes. When it says done, you have an uncommitted
worktree and one file to read: PICKUP.md.

## Setup (once)

- Python 3 and git.
- Claude Code or Junie CLI, with the skills linked: from your clone, run
  `scripts/link-skills.sh --work`. That also links the two agents
  (`pickup-implementer`, `pickup-reviewer`).
- `FIRSTMATE_JIRA_TOKEN` and `FIRSTMATE_JIRA_BASE_URL` exported, as for
  review-pr (its README, Setup).

Optional: `FIRSTMATE_HOME` moves the record folder from `~/firstmate`.

## Running it

| You type | What happens |
|---|---|
| `/pickup-issue FAC-413` | Starts the pickup, or resumes it where it left off. |
| `/pickup-issue FAC-412` on a parent with tasks | Lists the tasks and asks which one. Each task gets its own branch. |
| `/pickup-issue FAC-413` after it's done | Shows the done report and offers one more review round. |

It stops to ask you:
1. anything the issue leaves unclear (ideally nothing);
2. "go" on the APPROACH: what changes, which files, where the tests attach
   and what they catch and miss, what isn't test-driven and why, the verify
   commands, and the worktree, branch, and base;
3. any review finding it can't fix without you, each with the rule that sent
   it to you (behavior the issue doesn't state, a choice you'd notice, a
   question, and so on).

It refuses some issues at the start: an Investigation, a Setup slice, and a
Bug whose cause isn't confirmed yet.

At most three review rounds run. A finding still open after one fix
attempt, or after round 3, comes to you; it never reports done with a
finding open.

## Reading PICKUP.md

`~/firstmate/pickups/{repo}-{KEY}/PICKUP.md`, top to bottom: the issue, what
it found in the code, your Q&A, the approved APPROACH, each changed file
with the criterion it serves and the test that proves it, the choices it
made (with ADR candidates), the verify results, and every review round:
each finding, why it was fixed or sent to you, what caused it, and how it
ended. The other files in that folder are the raw record; the scripts
render PICKUP.md from them.

## Improving the skills

Every finding records a cause: the issue didn't say (`issue-gap`), the code
departed from the issue (`deviation`), a team rule was missed
(`rule-miss`), a fix broke something (`regression`), or the review was
wrong (`review-error`). `scripts/pickup_findings_report` counts them across
every pickup on your machine and prints the first-round-clean rate, which
points at what to improve: the issue writing (plan-jira-issues) or the
implementation (this skill).

## Using it in Junie

- Turn off the library skills once (`/skills`) and decline `/import`.
- Decline Junie's offer to import `.claude/agents/`. The agent files are
  already linked for Junie.
- Don't run it in Plan mode, and don't use Junie's `/worktree`; the skill
  makes its own worktree.
- Junie hands implementation and review to the pickup-implementer and
  pickup-reviewer agents. With subagents turned off, it does both in the
  main session and asks you to `/compact` at two points.
- Sandbox: allow writes to `~/firstmate/` and, if your worktrees live beside
  the repo, to `../{repo}-worktrees/`, in `~/.junie/sandbox.json`
  (`allowWrite`).

## What's in this folder

| File | For |
|---|---|
| `SKILL.md` | How Claude runs a pickup. |
| `RECORD.md` | The format of every record file. |
| `agents/` | The implementer and reviewer agents. |
| `scripts/` | Intake, worktree, approval, checks, rounds, status, and the findings report. |
