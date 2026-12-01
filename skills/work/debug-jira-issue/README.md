<!-- Audience: human. For teammates: what debug-jira-issue does, how to set it up and run it, and what it leaves behind. -->
# debug-jira-issue

debug-jira-issue finds the root cause of a bug. Give it a Jira key or a
line saying what's broken. It works out the problem statement with you,
reproduces the bug in its own worktree, and tests one hypothesis at a
time. When it can't see something itself (production logs, a shared
database, the running app), it asks you for one observation, with the
query ready to run and what each answer would mean. It never says it
found the cause: you confirm it.

It never fixes the bug, and it reads Jira but never changes it. The
machine it runs is the debug-loop library; this skill fills in the Jira
parts.

## Setup (once)

- Python 3 and git.
- Claude Code or Junie CLI, with the skills linked: from your clone, run
  `scripts/link-skills.sh --work`.
- `FIRSTMATE_JIRA_TOKEN` and `FIRSTMATE_JIRA_BASE_URL` exported, as for
  plan-jira-issues (its README, Setup (once)).
- Run it from inside the work repo the bug is in.

## From a bug to a fix

| You type | What happens |
|---|---|
| `/debug-jira-issue SEC-12` or `/debug-jira-issue the export drops rows after 1000` | Starts a diagnosis: a planning effort in DIAGNOSING status, with the diagnosis file in it. |
| `/debug-jira-issue 014` or `/debug-jira-issue SEC-12` again | Resumes where it stopped, in a fresh session if you like. |
| `/plan-jira-issues 014`, after it says so | Planning writes the Bug from the confirmed cause; you paste it as usual. An existing Bug is rewritten in place. |
| `/pickup-jira-issue SEC-12` | Fixes the Bug test-first, starting from the diagnosis's reproduction test. |

It waits for you:
1. to agree the problem statement, and to say whether it shows in
   production;
2. for each observation it asks for, one at a time;
3. to confirm the cause (or say no, and it keeps going);
4. at the end, to choose how it ends.

## How it ends

- **A Bug** (the bug is in production): it hands the effort to
  plan-jira-issues and tells you the command.
- **A Defect** (the fault is in a parent issue that hasn't been deployed):
  it shows you a Defect to paste as a sub-task under that parent.
- **Not a bug**: a reply explaining the design, ready to paste as a
  comment, or, if you want the behavior changed, a change request through
  planning.
- **Not diagnosed**: a comment ready to paste saying what was ruled out
  and what evidence would settle it. The same command reopens it later.

During a production incident it helps you stabilize first: it ranks
reversible mitigations (a rollback, a config revert) by how much each
also tells you about the cause. You apply them; it never touches
production.

## What it leaves behind

In the repo's `.claude/efforts/{NNN-name}/`: the effort map, and
`attachments/DIAGNOSIS.md` with the problem statement, every hypothesis
tried and how it was ruled out, your observations, and the confirmation.
Its worktree and `debug-{NNN}` branch are removed when it hands off or
closes; the branch is never pushed.
