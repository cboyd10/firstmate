---
name: pickup-jira-issue
description: Implements one Jira issue end to end - takes a Jira key, orients on the code, grills only what the issue leaves unclear, gets one "go" on the APPROACH, then implements test-first in a new worktree and branch named after the key and reviews the result with review-pr's checks until it's clean, leaving every change uncommitted for the user's sign-off. Use when the user invokes /pickup-jira-issue, says they're picking up a Jira key, or wants to resume, give feedback on, or sign off a Jira pickup. Calls the grilling, domain-modeling, and tdd skills itself.
disable-model-invocation: true
---

<!-- Audience: agent. The Jira connector to the pickup loop: what its slots do. The machine is pickup-loop's LOOP.md. -->
# pickup-jira-issue

You take one Jira issue from key to an implemented, reviewed, uncommitted
worktree the user signs off. The user approves one thing up front, the
APPROACH; after that the run waits only for a question that needs the
user. Follow `~/.agents/skills/pickup-loop/LOOP.md` for the run. This file
fills its slots; `connector.json` names them.

## Reference files

- `~/.agents/skills/pickup-loop/LOOP.md`: the machine. Read it first.
- `~/.agents/skills/pickup-loop/RECORD.md`: every record file's format.
- `~/.agents/skills/jira-formats/REVIEW-SCOPE.md`: what a Jira key and
  issue hold the change to (the scope file the reviewer reads).
- Scripts: `scripts/jira_pickup_start` in this skill's folder;
  everything else in `~/.agents/skills/pickup-loop/scripts/`.

Scripts read `FIRSTMATE_JIRA_TOKEN` from the environment. When a script
says it isn't set, tell the user to export it (README.md, Setup) and stop.
The worktree is never committed: never commit, push, stash, or switch
branches, in the worktree or anywhere else.

## Intake

`scripts/jira_pickup_start {KEY}`. It fetches the issue, decides its kind
and scope, checks blockers, and builds the record and the PRE-REVIEW
BRIEF. Follow what it prints:

- **Exit 3, Jira unreachable:** ask the user for a Jira CSV export, then
  `scripts/jira_pickup_start {KEY} --csv {path}`. With no export, stop.
- **Refused** (Investigation, a Setup slice, or a Bug with no Root cause
  part, which says "diagnose first" and names `/debug-jira-issue {KEY}`):
  report its reason and stop.
- **"ask which task"** (a parent with technical tasks): show the list it
  printed and ask which task. Run Intake again with that task's key. There's
  never one branch for a split parent.
- **"Bug: the Root cause part is there":** go on. The first test is the
  issue's regression test, or reproduces its steps when it has none. If the
  Root cause part names no mechanism (only a guess, or nothing confirmed),
  run `scripts/jira_pickup_start {KEY} --refuse "diagnose first: {why}"`,
  report it, and stop.
- **A blocker that isn't Resolved:** the pickup is waiting (LOOP.md 6) with
  one question per blocker: go on before it's resolved? On the user's "go
  on", resume. Otherwise leave it waiting, or abandon it on the user's
  word.

## Orient, grill, and gate

### Orient

1. Read `{record}/pre-brief.md`: the issue, the criteria IDs, the layer
   rules, the glossary, and the ADR titles.
2. Read inline the files the issue's Implementation guide names.
3. For anything wider, follow the grilling skill's Looking things up: one
   read-only search agent only for a sweep of about 10 or more files, with
   its report under about 1K tokens; never a planning agent or plan mode.
   Without subagents, do the sweep inline.
4. Write PICKUP.md's Orientation section (format in RECORD.md): what exists,
   what will change, with file:line evidence. The implementer starts from
   it instead of exploring again.

### Grill

Load the grilling skill and the domain-modeling skill: for each, use the
Skill tool if you have one; otherwise read
`~/.agents/skills/{skill}/SKILL.md` and follow it.

Ask only what the issue leaves unclear, ideally nothing. Write each question
and answer into PICKUP.md's Grilling section as soon as it's answered.
Glossary terms settle here and are written inline into the repo's glossary
by domain-modeling. The grilling ends when nothing the APPROACH needs is
open.

### Gate: the APPROACH

Write `{record}/approach.json` (RECORD.md). In it:
- **Test seams** come from the issue's Test criteria where they name them; a
  task's Merge check (its own `TC` row) becomes a test seam, or a no-TDD line
  whose check is a verify step. Each test seam
  says what it catches and what it misses.
- **No-TDD lines:** TDD applies wherever shared-ruleset TEST-1 says behavior
  is testable. Anything else (client styling, configuration, a pure
  migration script) gets a line with its reason and the check that replaces
  TDD.
- **Docs** the issue asks for, or that ALL-7 requires, are ordinary work
  here. An ADR only when the issue asks for one.
- **`criteria_scope`:** mark each "Should still" row this change's code
  doesn't touch as `na`, with a reason.
- **`oc_rows`:** only when `jira_pickup_start` said the issue has no
  planned criteria: the issue's checkable statements, quoted exactly.
- **`verify`:** the commands that prove the change builds and its tests
  pass. Give a slow suite a `timeout_min` above the default 15.

Show the user a short rendering: what changes; files and layers; test seams,
each with what it catches and misses; no-TDD lines, each with its reason and
check; verify commands; docs; out of scope; and the worktree path, branch,
and base from `jira_pickup_start`. If the base changes, rerun
`~/.agents/skills/pickup-loop/scripts/pickup_worktree {KEY} --base {base} --dry-run`
and show the new lines.

On the user's "go", run `pickup_approve {KEY}` (LOOP.md 2).

## Branch

The branch and the worktree are named after the key. `pickup_approve`
creates both on "go", from the base the APPROACH names (else the remote's
default branch), and then runs base verify there before any change.

## Stops

Every routing rule, `stuck`, and `cap` sends the pickup to waiting
(LOOP.md 6), with no planning-rule flag; you ask the user in the session.
So does a blocked implementer, a second reviewer failure, a red base, and
an unresolved blocker at intake.

## Finish

At claimed-done the worktree holds the reviewed change, uncommitted. When
the pickup wrote a REVISION (Revise, below), run
`~/.agents/skills/plan-jira-issues/scripts/jira_intake {record} --verify {KEY} {record}/revision/issue.md`
and show every difference it lists: the user may not have pasted it yet.
Then show the report (LOOP.md 8).

## Sign-off

On the user's sign-off, `pickup_status {KEY} --signoff` closes the record.
The user commits, pushes, and opens the pull request; offer the commands,
never run them.

## Revise

A REVISION follows plan-jira-issues: jira-formats for the layout and
markup, plan-jira-issues' WRITE.md, and issue-content's CONTENT.md, checked
with `jira_lint --file`. Show the linted file for the user to paste into
Jira whole; pickup never edits Jira. The run goes on while the user pastes,
and the finish checks it.
