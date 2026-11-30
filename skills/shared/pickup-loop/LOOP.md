<!-- Audience: agent. The pickup machine, stage by stage, for every pickup connector. Record formats are in RECORD.md; the slots a connector fills are in CONTRACT.md; the implementer and reviewer follow their agent files. -->
# The pickup loop

You take one issue from its id to an implemented, reviewed change the user
signs off. The connector you were started from fills the slots CONTRACT.md
lists: its intake, how the APPROACH is set, the branch, what each stop
does, the finish, and the sign-off. Read its SKILL.md for those; this file
is everything else.

## Rules for every run

- **The issue should be enough.** The implementer works only from the
  record. An agreement that isn't written in PICKUP.md, approach.json, or
  waiting.json never reaches it.
- **Scripts own the state.** Scripts fetch, extract, validate, check scope,
  run the verify commands, render the record, and advance the stage. Never
  edit `state.json`, `criteria.json`, `findings.json`, or a script-written
  section of PICKUP.md. You write only PICKUP.md's Orientation and Grilling
  sections, `approach.json` (when the connector's approach is `grill`),
  `round-N/routing.json`, and the answers in `waiting.json`.
- **Commits are the connector's.** The implementer never commits, pushes,
  stashes, or switches branches. Only the connector's scripts commit,
  where its SKILL.md says (after each green `pickup_check`, or at its
  finish).
- **A lean main session.** Implementation and review run in their own
  agents (Routes, below). Here you set the APPROACH, route, ask, and relay
  one-line replies, so you can still answer "why" and "how" from the
  record when the run is done.
- **Every resume is a fresh session.** After waiting or claimed-done, the
  user resumes with the same command in a new session (or after /clear);
  `pickup_status` rebuilds the picture from the record. Read the diff only
  when asked.
- **Tokens.** Scripts read their tracker's token from the environment, as
  the connector's SKILL.md says. When a script says it isn't set, tell the
  user to export it and stop. Never print a token or ask for one in chat.

Scripts live in `~/.agents/skills/pickup-loop/scripts/` and the connector's
`scripts/` folder; run them by full path. Each prints a few lines and says
the next step; details go to files in the record. The record is
`~/firstmate/pickups/{repo}-{id}/` (`$FIRSTMATE_HOME` moves the root); the
intake prints its path. File formats are in
`~/.agents/skills/pickup-loop/RECORD.md`.

## Start: always `pickup_status`

`/{connector} {id}` runs `scripts/pickup_status {id}` first and resumes at
the stage it prints:

| Stage | Do |
|---|---|
| no record | 1 · Intake |
| `approach` | 2 · Approach, from whatever PICKUP.md already holds |
| `implementing` | 3 · Implement (or 7 · Fix, when the last round routed fixes or feedback) |
| `round-N` | 4 · Review round N |
| `waiting` | 6 · Waiting |
| `claimed-done` | 8 · Claimed-done |
| `signed-off` or `abandoned` | Show the report it printed. Nothing more runs. |

A resumed run reuses the worktree and the APPROACH, and never asks again
what PICKUP.md or an earlier waiting already records. On the user's word
to stop for good, from any stage, run `scripts/pickup_status {id} --abandon
"{why}"` and show what it prints; the worktree and branch are left for the
user.

## 1 · Intake

Run the connector's intake (its `intake` slot) and follow its SKILL.md for
what the output means. A refusal ends the run with no record. Anything the
user must decide first sends the pickup to waiting.

## 2 · Approach

The connector's `approach` slot sets the APPROACH: its SKILL.md either
orients, grills, and asks for "go" (`grill`), or builds approach.json from
the issue by script (`script`: the approach slot's command, run again
first on a pickup resumed to stage approach). Either way the step ends in
`scripts/pickup_approve {id}`. It validates the APPROACH, creates the
worktree (or reuses the one intake made), rebuilds the PRE-REVIEW BRIEF,
and, where the connector's `base_verify` slot says `approve`, runs the
verify commands on the untouched base. Fix every error it names and rerun;
never drop a test seam or a verify command to make it pass without asking
the user. A red base sends the pickup to waiting (`base-red`), so a failure
that was already there is never blamed on the change.

## Routes

Implementation and review each run in a fresh agent that works only from
the record. Pick the route once per session:

| Route | Implementer | Reviewer |
|---|---|---|
| Claude Code, agents installed | the Agent tool with `subagent_type: pickup-loop-implementer` | the Agent tool with `subagent_type: pickup-loop-reviewer`, a fresh one per round |
| Claude Code, agents not installed | a fresh general subagent | a fresh general subagent, one per round |
| Junie, agents installed | ask Junie: "Delegate this job to the pickup-loop-implementer subagent, giving it exactly this task: "{job line}" Don't do it yourself." | the same with pickup-loop-reviewer, a fresh one per round |
| No subagents | inline in this session | inline in this session |

Junie adds sections after an agent's reply; read only its first line.

For either job, never a planning agent or plan mode. For a general subagent,
the prompt begins "Read
`~/.agents/skills/pickup-loop/agents/{name}.md` and follow its body as your
instructions." then gives the job line below. Neither agent pins a model:
both run on the session's.

**Inline route.** Do the job yourself by reading the same agent file and
following its body. Judge a review only from the round's brief and
criteria.json, never from what you remember of orienting. Stop at two
points so the next stage starts with an empty context: after
`pickup_approve`, and before each review round. At each one, run
`scripts/pickup_status {id} --wait compact`, say "run /compact, then
`/{connector} {id}`", and stop; the resume answers its question and goes
on from the record.

## 3 · Implement

Start the implementer with: "Implement {id}. Record: {record}." It checks
its own work against the brief's rules before `pickup_check`, and replies
in one line: `{id}: ready for round N`, or `{id}: blocked · {reason}`. On
blocked, run `scripts/pickup_status {id} --wait blocked "{the question}"`
and go to 6.

## 4 · Review round N

Start a reviewer with: "Review {id} round {N}. Record: {record}." It replies
in one line: `{id} round N: {block}/{nonblock}/{question}`, or `failed ·
{reason}`. On failed, start one fresh reviewer; on a second failure, run
`scripts/pickup_status {id} --wait reviewer-failed "{reason}: rerun the
review or take it over?"` and go to 6.

## 5 · Route

Read `round-N/findings.json`. Write `round-N/routing.json` (RECORD.md), one
entry per open finding, except one the user closed in an earlier round.
Route it to the user when any of these holds, and name the rule's number;
otherwise route it `fix`:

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
rule `stuck`, and every open finding in the third round since the last
claimed-done is rule `cap`. The connector's `stops` slot says what each
rule does, and its SKILL.md's Stops section how to judge it:
- `waiting`: a `user` entry with its `question` and your `recommended`
  answer. When the slot writes flags, a rule 1-6 entry also names the
  planning rule that let the issue through, as `flag`.
- `choice`: you settle it by the connector's pick order. A `choice` entry
  with the `choice`, its `cite`, and a `resolution`: `fix` (with an
  `instruction`), `accepted`, or `review-error`, each closing one with a
  `resolution_note`.
- `proceed`: a fix you pick by that order. A `proceed` entry with the
  `choice`, its `cite`, and the `instruction`.

Every entry has a `cause` and a `cause_note`: `issue-gap` (the issue didn't
say), `deviation` (the code departs from the issue or the APPROACH),
`rule-miss` (a ruleset rule the code broke), or `regression` (a fix broke
something). Only the user's answer, or a cited `choice`, sets
`review-error`.

Run `scripts/pickup_round {id}`. It validates findings and routing together,
renders the review section of PICKUP.md, and sets the stage. Fix every
error it names and rerun. Then:
- `waiting` → 6;
- `implementing` → 7;
- `claimed-done` → 8.

## 6 · Waiting

`waiting.json` lists the questions; `pickup_status {id}` prints them. Ask
them one at a time (grilling rules), each with its recommended answer, and
write each `answer` and its `kind` into waiting.json as soon as it's
given:
- `choice`: settles how, inside what the issue says. Also write it into
  PICKUP.md's Grilling section. A question from a finding also takes the
  routing `resolution`: `fix` (with an instruction for the implementer),
  `accepted` (the finding is right, but the code stays, with the reason,
  such as a follow-up issue), or `review-error` (the finding was wrong),
  each with a `resolution_note` where it closes the finding.
- `revision`: the issue text must change. Write the REVISION as the
  connector's `revise` slot says: a fresh ticket-writer agent (else this
  session) briefed from the record with the current issue text, the
  answers, and trace.json's choices, following the planning connector's
  format, write, and content files the slot names; never a planning agent
  or plan mode. Then `scripts/pickup_status {id} --revision {file}` lints
  it and keeps it; the connector's SKILL.md says how it's released.
- `scope`: the change is bigger than the issue. Name the planning skill;
  the pickup stays waiting until the issue is planned again, or the user
  abandons it.

Ask every question before anything resumes. Then run
`scripts/pickup_status {id} --resume`. It refuses while a question is open
and then goes back to where the pickup left; a resumed run can wait again.
After a `findings` waiting, run `scripts/pickup_round {id}`, which copies
the answers into routing.json.

## 7 · Fix

Send the implementer the fix list: each finding ID with its routing
`instruction` or the user's answer, or each feedback item's ID. In Claude
Code, send it with SendMessage to the same implementer when it's still
running in this session. Across sessions, or with no SendMessage, start a
fresh implementer with: "Fix {id}: {IDs}. Record: {record}." Inline, follow
the agent file's Fix mode. It replies as in 3, and the next round follows
(4); a re-review reads only what changed and the open findings.

## 8 · Claimed-done

Review is clean and verify is green. Do what the connector's `finish` slot
says, then run `scripts/pickup_status {id}` and show the report it prints,
unchanged. Answer questions about why and how from the record (PICKUP.md,
trace.json's choices, the findings and routing) and the diff, read on
demand; a question about a past decision is answered, never turned into
work.

Feedback the user wants acted on becomes items:
`scripts/pickup_status {id} --feedback "{item}" ...`, one argument per item
(the connector's `feedback` slot adds any it reads from outside). Every item
is routed fix; go to 7. The round cap starts again from here.

## 9 · Sign-off

Only on the user's explicit sign-off in the session, run
`scripts/pickup_status {id} --signoff`, then do what the connector's
`signoff` slot says. An approval anywhere else (a pull request review, a
comment) is not a sign-off.
