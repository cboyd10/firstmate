<!-- Audience: human. For the user and teammates: what the team board is, how to set it up and run it, and how to read it. -->
# team-board

`/team-board` writes one HTML page of what the team is working on, from
In Progress through In Testing, with every issue that has sat in its
status too long at the top. It answers "what needs me, and what is
stuck"; it doesn't report.

It never changes Jira. The page stays on your machine, at
`~/firstmate/team-board/index.html`, overwritten each run. Open it in a
browser; it works offline and on a phone-sized window.

## Setup (once)

- Python 3 (tested on 3.12), and Claude Code or Junie CLI with the skills
  linked (`scripts/link-skills.sh --work` from your firstmate clone).
- Exported in your shell before you start Claude Code or Junie:

  | Variable | What |
  |---|---|
  | `FIRSTMATE_JIRA_TOKEN` | Jira personal access token (Jira → your avatar → Profile → Personal Access Tokens) |
  | `FIRSTMATE_JIRA_BASE_URL` | Your Jira server's address, e.g. `https://jira.example.com` |
  | `FIRSTMATE_HOME` | Optional: moves the output folder from `~/firstmate` |

- The board covers every Jira project whose lead is the token's user,
  found each run. To add or drop projects, edit `extra_jql` in
  `PARAMETERS.md`, where the per-status limits and the issue types shown
  also live.

The script runs on its own too: `scripts/team_board --help`.

## What the page shows

- **Counts:** issues needing attention, parents out of step, issues in
  flight, and how many reviewed tasks test on their own.
- **Needs attention:** every timed issue past its status's limit, most
  over first, with who moves it next (developer, reviewer, or tester).
- **Board:** a lane per status, cards sorted by time in the status, each
  with a bar toward the limit. An Other status lane appears when an issue
  sits in a status the board doesn't time (Deployment ready, for
  example); On Hold issues are hidden, like In Planning.
- **Parents out of step:** cleanup, not stuck work. A parent whose status
  lags its tasks, or that gained tasks after it started (those become a
  new issue).
- **Waiting on parent:** reviewed tasks that name no acceptance criterion
  they meet, so they're tested with their parent; not timed.

## How the clock works

- Each status gets 24 working hours by default (`PARAMETERS.md`). The
  clock counts weekday hours only, in your machine's time zone, from the
  latest move into the issue's current status; an issue moved back
  starts over.
- Times over 24 hours show as days and hours (1d = 24 weekday hours);
  time over the limit shows in whole days, rounded up.
- Technical tasks and defects are timed in In Progress and In Review. A
  task is timed through testing when its *Criteria met* names an
  acceptance criterion, and every defect is.
- A parent with tasks is timed in Ready For Testing and In Testing, and
  from the moment its last task passed In Review until it reaches Ready
  For Testing.
- Acceptance Criteria and Inquiry sub-tasks never appear.
