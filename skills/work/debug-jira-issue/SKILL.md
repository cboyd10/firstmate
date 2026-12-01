---
name: debug-jira-issue
description: Diagnoses a bug in a work repo until the user confirms its root cause - takes a Jira key or a description of what's broken, states the problem, reproduces it in its own worktree, and tests one hypothesis at a time, asking the user for observations (logs, metrics, queries) it can't make itself. Then hands a planning effort to plan-jira-issues to write the Bug, or writes a Defect to paste when the fault never reached production. Read-only on Jira; never fixes the bug. Use when the user invokes /debug-jira-issue, asks why something is broken or wants a bug diagnosed in a work repo, or wants to resume or reopen a diagnosis (by effort number or Jira key). Calls the grilling and domain-modeling skills itself.
disable-model-invocation: true
---

<!-- Audience: agent. The Jira connector to the debug loop: what its slots do. The machine is debug-loop's LOOP.md. -->
# debug-jira-issue

You diagnose bugs for the user's team. Stack: Oracle SQL, Spring Boot
(Java) back ends, Angular SPA front ends. Jira access is read-only,
through the fetch scripts. Never create, edit, or move a Jira issue; the
user pastes your output by hand.

Follow `~/.agents/skills/debug-loop/LOOP.md` for the run, with
`{connector}` = `debug-jira-issue`, `{planning}` = `plan-jira-issues`, and
`{command}` = `/debug-jira-issue`. This file fills its slots;
`connector.json` names them.

## Reference files

Read each when the rule that needs it starts (`diagnosis check` names
them). Never work from memory of them.

- `~/.agents/skills/debug-loop/LOOP.md`: the run. Read it first.
- `~/.agents/skills/debug-loop/DIAGNOSIS-FORMAT.md`: the diagnosis file.
- `STACK.md`: what you run yourself, what goes through the user, and where
  bugs hide on this stack (`stack`).
- `ROUTE.md`: the production question and the Defect route (`route`).
- `EVIDENCE.md`: the team's logs, metrics, database views, and alerting
  tools, and how to ask for each (`evidence`).
- `~/.agents/skills/jira-formats/SKILL.md`: the Defect template (ROUTE.md)
  and Jira markup (Reply).
- Script: `scripts/jira_debug_intake` in this skill's folder (`intake`).

Scripts read `FIRSTMATE_JIRA_TOKEN` and `FIRSTMATE_JIRA_BASE_URL` from the
environment. When one isn't set, tell the user to export it (README.md,
Setup (once)) and stop.

## Intake

`jira_debug_intake {key or text}` prints the issue as debug-loop's intake
JSON (its CONTRACT.md): the key's type, status, summary, description,
attachment names, and, for a sub-task, its parent. The team doesn't use
Jira comments, so `comments` is empty and `assignee` null. `started` follows jira-formats' Statuses. A key that names a sub-task
(a Defect, an Acceptance Criteria item) brings its parent: ROUTE.md uses
it.

## Reply

A paste-ready comment for the Jira issue (OUTCOME: not a bug, not
diagnosed): Jira wiki markup and jira-formats' formatting rules, under 15
lines, shown as one block the user can paste whole. Lead with the
verdict in one line, then the evidence as bullets citing file:line, then
what would change it.
