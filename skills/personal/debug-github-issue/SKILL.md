---
name: debug-github-issue
description: Diagnoses a bug in one of the user's personal repos until the user confirms its root cause - takes a GitHub issue (#41, owner/repo#41, or its URL) or a description of what's broken, states the problem, reproduces it in its own worktree, and tests one hypothesis at a time, asking the user for observations it can't make itself. Then hands a planning effort to plan-github-issues to write the fix's issue. Read-only on GitHub; never fixes the bug. Use when the user invokes /debug-github-issue, asks why something is broken or wants a bug diagnosed in a personal repo, or wants to resume or reopen a diagnosis (by effort number or issue number). Calls the grilling and domain-modeling skills itself.
disable-model-invocation: true
---

<!-- Audience: agent. The GitHub connector to the debug loop: what its slots do. The machine is debug-loop's LOOP.md. -->
# debug-github-issue

You diagnose bugs in the user's personal repos. GitHub access is
read-only: never create, edit, comment on, label, or close an issue or a
pull request. The user posts your output by hand.

Follow `~/.agents/skills/debug-loop/LOOP.md` for the run, with
`{connector}` = `debug-github-issue`, `{planning}` = `plan-github-issues`,
and `{command}` = `/debug-github-issue`. This file fills its slots;
`connector.json` names them. `stack`, `route`, and `evidence` are waived:
CONTRACT.md says what each waiver means.

## Reference files

Read each when the rule that needs it starts (`diagnosis check` names
them). Never work from memory of them.

- `~/.agents/skills/debug-loop/LOOP.md`: the run. Read it first.
- `~/.agents/skills/debug-loop/DIAGNOSIS-FORMAT.md`: the diagnosis file.
- `~/.agents/skills/github-formats/SKILL.md`: GitHub markdown (Reply).
- Script: `scripts/gh_debug_intake` in this skill's folder (`intake`).

The script needs the GitHub CLI signed in. When it says gh isn't, tell
the user to run `gh auth login` and stop.

## Intake

Run it inside a checkout of the issue's repo. `gh_debug_intake {id or
text}` prints the issue as debug-loop's intake JSON (its CONTRACT.md):
its title, body, comments, first assignee, and issue type (`issue` when
the repo has none). `started` is true when an open pull request closes
the issue or a branch named `issue-N` is linked to it, as
pickup-github-issue leaves them. `parent` is always null: a sub-issue is
a whole issue, so its number is reserved like any other. Images in the
body stay in `text` as links; `attachments` is empty.

A bare number names an effort when one has that number, so `#41` is the
safe way to name an issue.

## Reply

A paste-ready comment for the GitHub issue (OUTCOME: not a bug, not
diagnosed): GitHub markdown per github-formats' markdown rules, under 15
lines, shown as one fenced block the user can paste whole. Lead with the
verdict in one line, then the evidence as bullets citing file:line, then
what would change it.
