<!-- Audience: human. For the user: what debug-github-issue does, how to set it up and run it, and what it leaves behind. -->
# debug-github-issue

debug-github-issue finds the root cause of a bug in a personal repo. Give
it a GitHub issue or a line saying what's broken. It works out the
problem statement with you, reproduces the bug in its own worktree, and
tests one hypothesis at a time. When it can't see something itself (a
deployed app's logs, the running app), it asks you for one observation,
with what each answer would mean. It never says it found the cause: you
confirm it.

It never fixes the bug, and it reads GitHub but never changes it. The
machine it runs is the debug-loop library; this skill fills in the
GitHub parts. It has no stack or evidence notes of its own: it reads
each repo's build files and logging setup instead.

## Setup (once)

- Python 3, git, and the GitHub CLI signed in (`gh auth login`).
- The skills linked: from your clone, run `scripts/link-skills.sh --all`.
- Run it from inside a checkout of the repo the bug is in.

## From a bug to a fix

| You type | What happens |
|---|---|
| `/debug-github-issue #41` or `/debug-github-issue the archive drops the shopping items` | Starts a diagnosis: a planning effort in DIAGNOSING status, with the diagnosis file in it. |
| `/debug-github-issue 014` or `/debug-github-issue #41` again | Resumes where it stopped, in a fresh session if you like. |
| `/plan-github-issues 014`, after it says so | Planning writes the fix's issue from the confirmed cause and releases it as usual. An existing issue is rewritten in place. |
| `/pickup-github-issue 41` | Fixes it test-first, starting from the diagnosis's reproduction test. |

Write `#41`, not `41`: a bare number resumes the effort with that number
when there is one.

It waits for you:
1. to agree the problem statement;
2. for each observation it asks for, one at a time;
3. to confirm the cause (or say no, and it keeps going);
4. at the end, to choose how it ends.

## How it ends

- **A fix** (one cause or several): it hands the effort to
  plan-github-issues and tells you the command.
- **Not a bug**: a reply explaining the design, ready to paste as a
  comment, or, if you want the behavior changed, a change request through
  planning.
- **Not diagnosed**: a comment ready to paste saying what was ruled out
  and what evidence would settle it. The same command reopens it later.

If the issue is already started (an open pull request, or an `issue-N`
branch from a pickup), it asks before diagnosing, and the fix becomes a
new issue.

## What it leaves behind

In the repo's `.claude/efforts/{NNN-name}/`: the effort map, and
`attachments/DIAGNOSIS.md` with the problem statement, every hypothesis
tried and how it was ruled out, your observations, and the confirmation.
Its worktree and `debug-{NNN}` branch are removed when it hands off or
closes; the branch is never pushed.
