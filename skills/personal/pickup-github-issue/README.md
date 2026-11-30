<!-- Audience: human. For the user: what pickup-github-issue does, how to set it up and run it, and how to read the record. -->
# pickup-github-issue

pickup-github-issue takes a GitHub issue planned by plan-github-issues and
implements it unattended. The issue is the whole plan, so there's no
interview and no "go": it builds its APPROACH from the issue's tables,
writes the code test-first in a worktree on a branch named `issue-N`
(linked to the issue, so the issue shows started), reviews its own work
with the same checks every pickup uses, and fixes what the review finds
until it's clean. Then it marks its draft pull request ready once the
checks pass.

It decides small things itself by the issue's unattended contract, and
lists each one in the pull request's Deviations section. It waits for you
only where the contract says: new behavior, a contradiction, a layer the
issue doesn't list, a stale issue, verify failing on the base, or a blocker
it can't stack on. Each wait names the planning rule that let the gap
through, as input for the retro.

The machine it runs is the pickup-loop library; this skill fills in the
GitHub parts.

## Setup (once)

- Python 3, git, and the GitHub CLI signed in (`gh auth login`).
- The skills linked: from your clone, run `scripts/link-skills.sh
  --all`. That also links the two agents.
- Optional, per repo: `scripts/install_issue_status <checkout>` writes a
  GitHub Actions workflow that labels an issue in-progress and in-review
  as its pickup goes. Commit it yourself. The pickup itself never sets
  labels.

Optional: `FIRSTMATE_HOME` moves the record folder from `~/firstmate`.

## Running it

In a checkout of the issue's repo:

| You type | What happens |
|---|---|
| `/pickup-github-issue 41` | Starts the pickup, or resumes it where it left off. |
| `/pickup-github-issue 41` after it waited | Asks the open questions; answer, and it goes on. |
| `/pickup-github-issue 41` after claimed-done | Shows the report; give feedback here or as review comments on the pull request, or sign off and it merges. |

It refuses an issue that's closed, on hold, or missing its plan sections.
A hitl issue gets an assisted run: it shows what you must do, helps
without doing the step, checks what it can when you're done, and closes
the issue on your sign-off.

An approving review on the pull request isn't a sign-off; say so in the
session. On sign-off it squash-merges once the checks pass, deletes the
branch, and removes the worktree.

## Reading the record

`~/firstmate/pickups/{repo}-issue-41/PICKUP.md` is the record, as for every
pickup: the issue, the APPROACH, each changed file with the criterion it
serves and the test that proves it, the choices, the verify results, every
review round, and anything it's waiting on. The pull request body is
rebuilt from the same record on every push.

## What's in this folder

| File | For |
|---|---|
| `SKILL.md` | The GitHub parts of a pickup: intake, the assisted run, the branch, stops, finish, sign-off, revisions. |
| `connector.json` | The slots it fills in pickup-loop's contract. |
| `scripts/gh_pickup_start` | Intake and the APPROACH by script. |
| `scripts/gh_pickup_pr` | Push, the pull request body, ready, review threads, revisions, merge, and the hitl close. |
| `scripts/gh_pickup_lib.py` | What the two share. |
| `workflows/issue-status.yml`, `scripts/install_issue_status` | The labeling workflow and its installer. |
