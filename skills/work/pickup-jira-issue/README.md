<!-- Audience: human. For teammates: what pickup-jira-issue does, how to set it up and run it, and how to read the record. -->
# pickup-jira-issue

pickup-jira-issue takes a Jira key and implements the issue: it reads the
issue and the code, asks you only what the issue leaves unclear, shows you
its APPROACH, and after your "go" writes the code test-first in a new
worktree and branch named after the key. It then reviews its own work with
the same checks review-pr uses, and fixes what the review finds, until the
review comes back clean.

It never commits or pushes. When it says claimed-done, you have an
uncommitted worktree and one file to read: PICKUP.md. Give feedback and it
fixes and re-reviews; sign off and the pickup is done.

The machine it runs is the pickup-loop library; this skill fills in the
Jira parts.

## Setup (once)

- Python 3 and git.
- Claude Code or Junie CLI, with the skills linked: from your clone, run
  `scripts/link-skills.sh --work`. That also links the two agents
  (`pickup-loop-implementer`, `pickup-loop-reviewer`).
- `FIRSTMATE_JIRA_TOKEN` and `FIRSTMATE_JIRA_BASE_URL` exported, as for
  review-pr (its README, Setup).

Optional: `FIRSTMATE_HOME` moves the record folder from `~/firstmate`.

## Running it

| You type | What happens |
|---|---|
| `/pickup-jira-issue FAC-413` | Starts the pickup, or resumes it where it left off. |
| `/pickup-jira-issue FAC-412` on a parent with tasks | Lists the tasks and asks which one. Each task gets its own branch. |
| `/pickup-jira-issue FAC-413` after claimed-done | Shows the report; tell it what to change, or sign off. |

It waits for you:
1. anything the issue leaves unclear (ideally nothing);
2. "go" on the APPROACH: what changes, which files, where the tests attach
   and what they catch and miss, what isn't test-driven and why, the verify
   commands, and the worktree, branch, and base;
3. a blocker that isn't Resolved, or verify failing on the base before any
   change;
4. any review finding it can't fix without you, each with the rule that sent
   it to you (behavior the issue doesn't state, a choice you'd notice, a
   question, and so on);
5. your feedback and your sign-off once it claims done.

Every wait is resumable: run the same command again, in a fresh session if
you like, and it asks the open questions. When an answer changes what the
issue says, it writes a revision of the issue for you to paste into Jira.

It refuses some issues at the start: an Investigation, a Setup slice, and a
Bug whose cause isn't confirmed yet.

At most three review rounds run before it asks you whether to go on; it
never claims done with a finding open.

## Reading PICKUP.md

`~/firstmate/pickups/{repo}-{KEY}/PICKUP.md`, top to bottom: the issue, what
it found in the code, your Q&A, the approved APPROACH, each changed file
with the criterion it serves and the test that proves it, the choices it
made (with ADR candidates), the verify results, every review round (each
finding, why it was fixed or sent to you, what caused it, and how it
ended), and anything it's waiting on. The other files in that folder are
the raw record; the scripts render PICKUP.md from them.

## Improving the skills

Every finding records a cause: the issue didn't say (`issue-gap`), the code
departed from the issue (`deviation`), a team rule was missed
(`rule-miss`), a fix broke something (`regression`), or the review was
wrong (`review-error`). `pickup_findings_report` (in pickup-loop's
`scripts/`) counts them across every pickup on your machine and prints the
first-round-clean rate, which points at what to improve: the issue writing
(plan-jira-issues) or the implementation (this skill and pickup-loop).

## Using it in Junie

- Turn off the library skills once (`/skills`) and decline `/import`.
- Decline Junie's offer to import `.claude/agents/`. The agent files are
  already linked for Junie.
- Don't run it in Plan mode, and don't use Junie's `/worktree`; the skill
  makes its own worktree.
- Junie hands implementation and review to the pickup-loop-implementer and
  pickup-loop-reviewer agents. With subagents turned off, it does both in
  the main session and asks you to `/compact` at two points.
- Sandbox: allow writes to `~/firstmate/` and, if your worktrees live beside
  the repo, to `../{repo}-worktrees/`, in `~/.junie/sandbox.json`
  (`allowWrite`).

## What's in this folder

| File | For |
|---|---|
| `SKILL.md` | The Jira parts of a pickup: intake, the APPROACH, stops, finish, sign-off, revisions. |
| `connector.json` | The slots it fills in pickup-loop's contract. |
| `scripts/jira_pickup_start` | Intake: fetch the issue, check it, build the record. |
