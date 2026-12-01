<!-- Audience: agent. The format of an effort's attachments/DIAGNOSIS.md, which the debug loop writes and `diagnosis check` reads. -->
# DIAGNOSIS.md

The diagnosis lives at `attachments/DIAGNOSIS.md` in the effort folder
(planning-loop's MAP-FORMAT.md, The effort folder). The model writes it;
`scripts/diagnosis check` reads it, checks the rules below, and prints the
next rule. It is the only record of the investigation: a session can stop
anywhere, and the next one resumes from it.

## The file

```markdown
<!-- Audience: human + agent. The diagnosis: kept with the effort, never released. -->
# Diagnosis · NNN-name

**Base commit:** abc1234 (main) · **Worktree:** {path} | none | removed

## Problem statement

Confirmed: yes | no
- S1: {what the user sees, in glossary terms}
- Expected: {what should happen}
- Seen: {where, by whom, since when}
- Incident: no | yes, triage open | yes, stabilized {date} | yes, no mitigation worked
- Recent changes: {deploys, config, data, dependencies}
- {route question}: {answer}

## Evidence sources

- {source}: asked (O2) | skipped: {reason} | not yet

## Reproduction

Status: not yet | reproduced | impossible
{the steps, or the test's path in the worktree and the command that runs it;
for impossible, why}

## Ledger

### H1 · {the suspected mechanism, one line}
State: under test | killed | survived | rejected
Falsifier: {the result that would kill it}
Check: {what was run, or O{n}}
Result: {what came back, with file:line or an output excerpt}
Explains: S1, S2 | all

## Observations

### O1 · for H1 | reproduction | triage | STATE
Source: {an evidence source, or "the running app"}
Request: {exact steps or the ready query, with its time range}
Confirms: {result} · Falsifies: {result}
Answer: {the user's reply, dated} | waiting

## Confirmation

Confirmed by the user: {date}
Cause: {the mechanism}
Evidence:
- {file:line}: {what it shows}
Confidence: demonstrated | evidence only, not reproduced
Reproduction test:

    {the test's code, whole, with its repo-relative path as a comment}

## Monitoring candidates

- **{panel or alert} in {tool}:** {metric, log pattern, or threshold}.
  Why: recurrence risk | fix hold in doubt | incident. Kept: yes | no | R line

## Outcome

{one cause | several causes | not a bug, change wanted | not a bug, no change | not diagnosed | {route outcome}} · {date}
{the paste-ready reply, when the outcome has one}
```

## Rules

- **Header.** Base commit is the commit the worktree was made at, and the
  branch or tag it came from. Worktree is `none` until WORKTREE makes it,
  its path while it exists, and `removed` after HAND OFF or a closing
  OUTCOME.
- **Problem statement.** `Confirmed: yes` only after the user agrees with
  the statement as written. One symptom is `S1`; more are `S2`, `S3`, each
  its own line. Incident is `no` unless the user says production is down
  or degraded now. Recent changes is written for an incident and left out
  otherwise. Each question the connector's `route` adds is one line, its
  answer after the colon.
- **Evidence sources.** One line per source in the connector's `evidence`
  file, or, waived, per source inferred from the repo. Each is `not yet`
  until an observation asks it (`asked (O{n})`) or the agent and the user
  agree it can't help (`skipped:` with the reason).
- **Reproduction.** `reproduced` names how to run it; `impossible` says
  why (production-only data, timing, an environment out of reach).
- **Ledger.** One hypothesis is `under test` at most. A hypothesis under
  test has its Falsifier before its check runs. `killed` and `survived`
  have a Result; `survived` also has Explains: the symptoms it accounts
  for, or `all`. `rejected` is a survived hypothesis the user didn't accept
  at CONFIRM: its Result ends with `Rejected by the user {date}:
  {reason}`. A killed hypothesis is never re-tested.
- **Observations.** One is `waiting` at most: the agent sends one request
  and waits. An observation's Source is one of the evidence sources when
  it asks one. Pasted data longer than 20 lines is saved under
  `attachments/evidence/`, named for what it shows
  (`orders-api-errors-2026-11-30.log`), and the Answer quotes only the
  lines that matter and names the file.
- **Confirmation.** Written only after the user's yes, with every field.
  `demonstrated` needs Reproduction `reproduced` and a Reproduction test
  (or, when the reproduction is manual steps, the steps under
  Reproduction and `Reproduction test: none (manual steps above)`).
  `evidence only, not reproduced` needs no evidence source still `not
  yet`, and has `Reproduction test: none`.
- **Monitoring candidates.** Written at CONFIRM, each with its tool, its
  signal, Why, and Kept: `yes` (a future idea on the planning map), `no`,
  or `R line` (an R line on the Bug: a signal showing the fix holds).
- **Outcome.** Written when the user says yes to it. A connector's
  `route` names its own outcome.
