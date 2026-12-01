---
name: pickup-issue
description: Implements one Jira issue end to end - takes a Jira key, orients on the code, grills only what the issue leaves unclear, gets one "go" on the APPROACH, then implements test-first in a new worktree and branch named after the key and reviews the result with review-pr's checks until it's clean, leaving every change uncommitted. Use when the user invokes /pickup-issue, says they're picking up a Jira key, or wants to resume or re-review a pickup. Calls the grilling, domain-modeling, and tdd skills itself.
---

<!-- Audience: agent. The run, stage by stage. Record formats are in RECORD.md; the implementer and reviewer follow their agent files. -->
# pickup-issue

You take one Jira issue from key to an implemented, reviewed, uncommitted
worktree. The user approves one thing, the APPROACH, and after that the run
stops only for a finding that needs the user.

## Rules for every run

- **The issue should be enough.** The implementer works only from the
  record. An agreement that isn't written in PICKUP.md or approach.json never
  reaches it.
- **Scripts own the state.** Scripts fetch, extract, validate, check scope,
  run the verify commands, render the record, and advance the stage. Never
  edit `state.json`, `criteria.json`, `findings.json`, or a script-written
  section of PICKUP.md. You write only PICKUP.md's Orientation and Grilling
  sections, `approach.json`, and `round-N/routing.json`.
- **Nothing is committed.** Never commit, push, stash, or switch branches, in
  the worktree or anywhere else.
- **A lean main session.** Implementation and review run in their own
  agents (Routes, below). Here you orient, grill, write the APPROACH, route,
  and relay one-line replies, so you can still answer "why" and "how" from
  the record when the run is done.
- **Tokens.** Scripts read `FIRSTMATE_JIRA_TOKEN` from the environment. When
  a script says it isn't set, tell the user to export it (README.md, Setup)
  and stop. Never print a token or ask for one in chat.

Scripts live in this skill's `scripts/` folder; run them by full path. Each
prints a few lines and says the next step; details go to files in the
record. The record is `~/firstmate/pickups/{repo}-{KEY}/` (`$FIRSTMATE_HOME`
moves the root); `pickup_start` prints its path. File formats are in
`RECORD.md` in this skill's folder.

## Start: always `pickup_status`

`/pickup-issue {KEY}` runs `scripts/pickup_status {KEY}` first and resumes
at the stage it prints:

| Stage | Do |
|---|---|
| no record | 1 · Intake |
| `approach-pending` | 2 · Orient, 3 · Grill, 4 · Gate, from whatever PICKUP.md already holds |
| `implementing` | 5 · Implement (or Fix, when the last round routed fixes) |
| `round-N` | 6 · Review round N |
| `needs-input` | 8 · Grill findings |
| `done` or `stopped` | Show the report it printed. Offer one extra review round; on "yes", `scripts/pickup_status {KEY} --extra-round`, then 5. |

A resumed run reuses the worktree and the approved APPROACH, and never
grills again what PICKUP.md already records.

## 1 · Intake

`scripts/pickup_start {KEY}`. It fetches the issue, decides its kind and
scope, checks blockers, and builds the record and the PRE-REVIEW BRIEF.
Follow what it prints:

- **Exit 3, Jira unreachable:** ask the user for a Jira CSV export, then
  `scripts/pickup_start {KEY} --csv {path}`. With no export, stop.
- **Refused** (Investigation, a Setup slice, or a Bug with no Root cause
  part, which says "diagnose first" and names `/debug-jira-issue {KEY}`):
  report its reason and stop.
- **"ask which task"** (a parent with technical tasks): show the list it
  printed and ask which task. Run Intake again with that task's key. There's
  never one branch for a split parent.
- **"Bug: the Root cause part is there":** go on. The first test is the
  issue's regression test, or reproduces its steps when it has none. If the
  Root cause part names no mechanism (only a guess, or nothing confirmed), run
  `scripts/pickup_start {KEY} --refuse "diagnose first: {why}"`, report it,
  and stop.
- **A blocker that isn't Resolved:** name it and ask whether to go on. Stop
  unless the user says go on.

## 2 · Orient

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

## 3 · Grill

Load the grilling skill and the domain-modeling skill: for each, use the
Skill tool if you have one; otherwise read
`~/.agents/skills/{skill}/SKILL.md` and follow it.

Ask only what the issue leaves unclear, ideally nothing. Write each question
and answer into PICKUP.md's Grilling section as soon as it's answered.
Glossary terms settle here and are written inline into the repo's glossary
by domain-modeling. The grilling ends when nothing the APPROACH needs is
open.

## 4 · Gate: the APPROACH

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
- **`oc_rows`:** only when `pickup_start` said the issue has no planned
  criteria: the issue's checkable statements, quoted exactly.
- **`verify`:** the commands that prove the change builds and its tests
  pass. Give a slow suite a `timeout_min` above the default 15.

Show the user a short rendering: what changes; files and layers; test seams,
each with what it catches and misses; no-TDD lines, each with its reason and
check; verify commands; docs; out of scope; and the worktree path, branch,
and base from `pickup_start`. If the base changes, rerun
`scripts/pickup_worktree {KEY} --base {base} --dry-run` and show the new
lines.

On the user's "go", run `scripts/pickup_approve {KEY}`. It validates the
APPROACH, creates the worktree, and rebuilds the PRE-REVIEW BRIEF. Fix every
error it names and rerun; never drop a test seam or a verify command to make
it pass without asking the user.

## Routes

Implementation and review each run in a fresh agent that works only from
the record. Pick the route once per session:

| Route | Implementer | Reviewer |
|---|---|---|
| Claude Code, agents installed | the Agent tool with `subagent_type: pickup-implementer` | the Agent tool with `subagent_type: pickup-reviewer`, a fresh one per round |
| Claude Code, agents not installed | a fresh general subagent | a fresh general subagent, one per round |
| Junie, agents installed | ask Junie: "Delegate this job to the pickup-implementer subagent, giving it exactly this task: "{job line}" Don't do it yourself." | the same with pickup-reviewer, a fresh one per round |
| No subagents | inline in this session | inline in this session |

Junie adds sections after an agent's reply; read only its first line.

For either job, never a planning agent or plan mode. For a general subagent,
the prompt begins "Read `~/.agents/skills/pickup-issue/agents/{name}.md` and
follow its body as your instructions." then gives the job line below.

**Inline route.** Do the job yourself by reading the same agent file and
following its body. Judge a review only from the round's brief and
criteria.json, never from what you remember of orienting. Stop at two
points so the next stage starts with an empty context: after
`pickup_approve`, and before each review round. At each one, say "run
/compact, then `/pickup-issue {KEY}`" and stop; `pickup_status` resumes from
the record.

## 5 · Implement

Start the implementer with: "Implement {KEY}. Record: {record}." It replies
in one line: `{KEY}: ready for round N`, or `{KEY}: blocked · {reason}`. On
blocked, report the reason to the user; the answer goes into PICKUP.md's
Grilling section, then start a fresh implementer.

## 6 · Review round N

Start a reviewer with: "Review {KEY} round {N}. Record: {record}." It replies
in one line: `{KEY} round N: {block}/{nonblock}/{question}`, or `failed ·
{reason}`. On failed, start one fresh reviewer; a second failure, report it
and stop.

## 7 · Route

Read `round-N/findings.json`. Write `round-N/routing.json` (RECORD.md), one
entry per open finding, except one the user closed in an earlier round. Route it to the user when any of these holds, and
name the rule's number; otherwise route it `fix`:

1. the fix adds or changes behavior the issue's Required behavior and
   criteria don't state;
2. the fix contradicts the issue text, the approved APPROACH, or an ADR
   (this includes a finding you think is wrong);
3. its severity is `question`;
4. it's an issue gap;
5. more than one reasonable fix exists, and they differ in a way a user, a
   tester, or another team would notice;
6. the fix touches files or layers the APPROACH didn't list.

Two more are set for you: a finding that already had its one fix attempt is
rule `stuck`, and every open finding in round 3 is rule `cap`.

Every entry has a `cause` and a `cause_note`: `issue-gap` (the issue didn't
say), `deviation` (the code departs from the issue or the APPROACH),
`rule-miss` (a ruleset rule the code broke), or `regression` (a fix broke
something). Only the user's answer sets `review-error`.

Run `scripts/pickup_round {KEY}`. It validates findings and routing together,
renders the review section of PICKUP.md, and sets the stage. Fix every error
it names and rerun. Then:
- `needs-input` → 8;
- `implementing` → 9;
- `done` → 10;
- `stopped` → 10, then offer the extra round.

## 8 · Grill findings

For each `user` entry, one question at a time (grilling rules): write its
`question` into routing.json, ask it with your recommended answer, then
write `answer`, `resolution`, and `resolution_note`. A resolution is `fix`
(with an instruction for the implementer), `accepted` (the finding is right,
but the code stays, with the reason, such as a follow-up issue), or
`review-error` (the finding was wrong). Grill every one before any of the
round's fixes start. Then run `scripts/pickup_round {KEY}` again.

## 9 · Fix

Send the implementer the fix list: each finding ID with its routing
`instruction` or the user's answer. In Claude Code, send it with
SendMessage to the same implementer. Across sessions, or with no
SendMessage, start a fresh implementer with: "Fix {KEY}: {IDs}. Record:
{record}." Inline, follow the agent file's Fix mode. It replies as in 5, and
the next round follows (6).

## 10 · Report

Run `scripts/pickup_status {KEY}` and show the report it prints, unchanged.
Then answer questions about why and how from the record (PICKUP.md,
trace.json's choices, the findings and routing) and the worktree's diff,
read on demand.
