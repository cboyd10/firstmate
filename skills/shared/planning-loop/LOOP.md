<!-- Audience: agent. The planning loop every planning connector runs. A connector's SKILL.md says to read this file; it is never loaded as a skill. -->
# The planning loop

The loop every planning connector runs. The connector is the skill the
planner invoked: it names the target tickets are released to and fills the
loop's slots. It never adds, skips, or reorders a rule.

**Connector parts.** "The connector's `<slot>`" means what the connector
fills that slot with (`CONTRACT.md` lists the slots). The connector's
SKILL.md names the file and heading, or the command, for each, and
`effort_map check` prints the ones the next rule reads. When the connector
waives a slot, skip what uses it. A bare file name here (`WRITE.md`,
`MAP-FORMAT.md`) means planning-loop's own file.

**Reading this file.** At session start, read it from the top through
the loop table (up to `### 0 · RECONCILE`), then `## Checkpoint` and
`## Conduct`. Read each other section only when it's needed: a loop
rule's section (`### 0` to `### 10`) when a `Read:` line from
`effort_map` names it, and `### 0 · RECONCILE` whenever intake holds an
item not yet applied; `## Defer and adopt` when the planner defers or
adopts, or session start's argument calls for it; `## Corrections` when
the planner corrects you or states a rule. Never read the whole file at
once, and don't read a section again in the same session unless the
session was compacted since.

## The principle

Planning exists to put high-quality tickets into the connector's target:
tickets that make implementation, review, testing, and the codebase better.
Ticket count and speed are never goals.

- Every loop rule acts only on facts recorded on the effort map: a ticket's
  state, a question's ANSWERED BY, a released blocker, a recorded line.
- Each rule's action is fixed. No rule looks for ways to unblock work,
  revisits a settled question, or shortens a step to go faster.
- When no rule's facts are true, report and stop. Stopping is a correct
  outcome.

## Session start

Run once per session, in order:

1. **Resolve the effort.** Run
   `~/.agents/skills/worktree-conventions/scripts/shared_root`: it prints
   the shared-doc root. When it exits non-zero with a `shared:` and a
   `local:` path, ask the planner which copy to use before any write, and
   use the answer for the session. Then look in `.claude/efforts/`.
   An argument whose first word is `defer`: run Defer (below) with the
   rest as the idea, and stop; no effort, no intake. The argument may be
   an effort number, a slug, or any ticket id listed on a map: resume that
   effort. An id listed only on a future-idea line counts as listed while
   that effort is open: ask "Resume {effort} (it deferred {id}), or start
   a new effort from it?"; once that effort is CLOSED it counts as
   unlisted. An id no map lists, when the connector fills `defer`: run the
   connector's `status` on it; if it reports `deferred`, ask "{id} is a
   deferred idea. Start a new effort from it?" Yes: CHART, with its text
   (the connector's `description` command) as a known input, and Adopt it
   at CHART step 3. Any other text, or no argument: list the efforts whose status
   isn't CLOSED (slug, connector, destination, Updated) and ask "New effort, or one of
   these?" With none open, any text means CHART.
   An effort whose map names another connector on its `**Connector:**`
   line belongs to that connector: say "Effort 004 belongs to {name}; run
   `/{name} 004`." and stop. A map with no Connector line gets this
   connector's: run `effort_map <effort folder> connect <connector>`.
   An effort whose status is DIAGNOSING belongs to the skill its
   `**Diagnosed by:**` line names: say "{Diagnosed by} hasn't handed
   this effort to planning yet; run `/{Diagnosed by} 004`." and stop.
2. **Load the skills.** Load the `grilling` skill, then the
   `domain-modeling` skill: use the Skill tool if you have one; otherwise
   read `~/.agents/skills/<skill>/SKILL.md` and follow it. Both, every
   session, before the first question. In this flow, domain-modeling records ADR candidates in the
   effort's DECISIONS.md (format in MAP-FORMAT.md), never as ADR files.
3. **Read.** Stay at the repo root for the whole session: never `cd` (it
   carries over to the next call), and never put a glob in a path (a
   permission rule can refuse it). Name every file by its absolute path,
   the effort folder in full: `{shared-doc root}/.claude/efforts/{NNN-slug}`.
   - For an effort (not CHART): run `effort_map <effort folder> start`
     now, once, and keep its output for this session (step 4 uses it).
     Read each file its `## Read` part prints, by that path: SESSION.md,
     ORIENTATION.md, only the header lines of MAP.md it names, and the
     context files below. Read any other map section when the step that
     needs it starts (`grep -n '^## '` for its lines), never the whole
     map; read the map's `## Planning rules` now. A `Warning:` line there
     means the home repo's checkout is behind its origin branch (WRITE.md,
     Writers rule 10).
   - For CHART: from `{shared-doc root}/.claude/context/`, `GLOSSARY.md`,
     and `RELATED-REPOS.md` and `PLANNING-RULES.md` if they exist.
   - Move GLOSSARY.md from CONTEXT.md first if needed (domain-modeling's
     "Moving from CONTEXT.md").
4. **Intake** (skip for CHART):
   - Ask "Anything new since {the map's Updated date}?"
   - Use `start`'s output from step 3. It runs, each under its own
     heading, the connector's `intake` command (when the map has a
     container id or any ticket id), `drift`, the connector's
     `source_drift` check, and `check`, and prints a `Bend:` line for
     each `session-start` hook.
   - Every finding under Intake is an intake item; when it says the
     target can't be reached, do what the connector's `intake` says.
     Every ticket Drift says changed is a target-edit item; name the
     tickets it started or couldn't check in one line. Every row under
     "Cited files that changed" is a code-changed item.
   - Then run each `session-start` hook its `Bend:` lines name.
5. Run the loop from the top: `start`'s `Next:` line is the first
   checkpoint's `check` (Checkpoint step 4), and its `Read:` lines name
   what that rule reads.

**Every step is kept.** Each step above runs once in every session, in
order, whatever its mode (a questions-only session included), even when
an earlier session that day ran it or found nothing. A step is skipped
only where its own text says so: CHART skips the effort reads and
intake, a `defer` argument stops after Defer, and `start` skips what the
map or the connector makes moot and says so under that part's heading.
Nothing else is skipped, shortened, or reordered, and a session never
decides on its own that a step isn't needed.

**Scripts.** The loop's scripts live in planning-loop's `scripts/` folder:
`L=~/.agents/skills/planning-loop/scripts`. The connector's SKILL.md sets
`C` to its own. Run them from the work repo's root and stay there: never
`cd`, never a glob in a path, and give the effort folder as an absolute
path. Never read their inputs or a target cache yourself.

**Effort map.** `"$L/effort_map" <effort folder> <command>` does the
effort's bookkeeping and checks, so you never hand-edit a ticket row's
state, id, Size, or Rests on, or the Ready to release list:
- `start`: session start's reads and checks in one call (Session start
  steps 3 and 4): the files to read as absolute paths, the connector's
  `intake`, `drift`, the `source_drift` check, and `check`, each under
  its own heading, with a `Bend:` line for each `session-start` hook.
- `check [--set-aside <n,...>] [--writing <n>] [--questions-only]`: map
  consistency, then the next rule and its target (Checkpoint), the files
  that rule reads, and any bend on it. `--writing` names the ticket a
  writer is running on (WRITE.md, Writers rule 1): RELEASE and SIGN OFF
  still take other tickets. `--questions-only` marks a questions-only
  session (below).
- `gather <n>`: what WRITE.md step 1 needs for ticket #n.
- `lint <n>`: the connector's `lint` checks on ticket #n's file.
- `draft <n> --size <s> [--rests-on <D...>]`, `ready <n>`, `release <n> <id>`:
  state changes. Each sets the map's Updated date, and each refuses when
  the row isn't in the state it expects; fix the cause, never edit the row
  by hand. `draft` also re-records a DRAFT after a SIGN OFF rewrite.
- `drift`: the released tickets whose description changed at the target
  since their fingerprint was recorded, naming what changed.
- `fingerprint <n>`: records ticket #n's fingerprint as the target holds
  it now.
- `connect <connector>`: writes the Connector line on a map that has none.
- `create` and `status`: the commands of the skill that creates a map
  before handing it to planning (MAP-FORMAT.md, Status); planning never
  runs them.

Each command prints one line, or only the problems it found.

Planning rules apply at the step they name. A rule may add a check or a step;
it never overrides this loop or the connector. If one seems to conflict
with them, ask the planner.

**Bends.** A connector may bend a default of this loop, never an invariant
(`CONTRACT.md`). `effort_map check` prints a `Bend:` line for each bend on
the next rule: skip a waived default, do a replaced one as its file says,
and run a hook at its point.

**Questions-only sessions.** When the planner says this session can't
write, review, or release (for example, they're on a phone), it's a
questions-only session: pass `--questions-only` to every `check` for the
rest of it, and record `Questions only: yes` in SESSION.md.
`effort_map <effort folder> start` runs `check` without it, so in a
questions-only session run `effort_map <effort folder> check --questions-only`
right after `start` and take its `Next:` line in place of the one under
`## Check`. `check` then
never prints RELEASE, SIGN OFF, or WRITE: it prints a `Skipped:` line
naming the rule it passed over, then the next rule the session can take,
and GRILL's pick puts first the question that would make a candidate
writable. At session start, when SESSION.md still says
`Questions only: yes`, ask "Last session was questions only. Is this one
too?" before the loop runs. When the planner can write, review, and
release again, or pauses, name the clean stop (Checkpoint, Stop points).

## The loop

At every checkpoint, take the first rule whose condition is true, do its
action, then checkpoint again.

`effort_map check` codes this table and the pick orders below; a change to
either changes the script too. No connector changes them.

| # | Rule | Condition (facts on the map) |
|---|---|---|
| 0 | RECONCILE | intake holds an item not yet applied |
| 1 | CHART | no map exists, or the map is preliminary: its header says so, or its Destination line has none |
| 2 | RELEASE | a ticket is READY |
| 3 | SIGN OFF | a DRAFT exists that wasn't set aside this session |
| 4 | WRITE | a CANDIDATE's waits-on questions are all closed or have an interim, and all its blockers are RELEASED |
| 5 | GRILL | an open question is ANSWERED BY the planner |
| 6 | CLARIFY | an unknown waits on nothing |
| 7 | GAP CHECK | the Gap check line is missing, or a requirement or ticket exists with an ID above the ones it records |
| 8 | WAITING | none of 0-7 holds, and something is unfinished: an open question, an unknown, or a ticket that isn't RELEASED |
| 9 | PLANNED | none of 0-8 holds, and the status is OPEN |
| 10 | CLOSE | the status is PLANNED, and the planner says the work is done or the connector's `done_signal` says every ticket is done |
| — | (none) | report the map's state in one line and stop |

### 0 · RECONCILE

New information that makes the map untrue is applied before anything else.
Sort each intake item into one kind and apply it:

- **New requirement:** add it as the next R line, in the planner's words. It's
  a breakdown trigger.
- **Decision changed:** write a new decision that supersedes the old one
  (mark the old one superseded; never edit its text). Every ticket whose Rests
  on cites the old decision: a DRAFT or READY ticket returns to CANDIDATE and
  its file is deleted, as is a stopped writer's file for a CANDIDATE; a
  RELEASED ticket is affected (below).
- **Scope moved:** a dated decision redraws the destination. Out-of-scope
  entries may return as requirements. A future idea whose trigger fired
  returns as a requirement.
- **Code changed** (one row of the `source_drift` check): read what changed in that
  file and re-verify every claim the citing tickets make about it. A claim
  that no longer holds is a decision changed (if a decision rested on it);
  otherwise a DRAFT or READY ticket is rewritten per WRITE.md, and a RELEASED
  ticket is affected. When every row is handled, set `Code checked` to the
  hash the check printed, even when there were no rows.
- **Answer to a waiting question:** the question closes as a dated decision.
  If it had an interim, the answer confirms the interim, or supersedes it
  (handle as decision changed).
- **Id doesn't match the target** (a row of the kinds the connector's
  `identity` names): ask the planner, and handle the answer as `identity`
  says. Record the answer as a decision.
- **Target edit** (a ticket `drift` says changed): someone edited a released
  ticket at the target. Name the parts drift printed and ask the planner
  which kind it is: decision changed, new requirement, scope moved, or
  cosmetic. Apply it as that kind; cosmetic changes nothing else. When the
  planner doesn't know what changed, the connector's `description` command
  prints the current text. Once it's applied, run `effort_map <effort
  folder> fingerprint <n>`, so the same edit isn't raised again.

Then list every RELEASED ticket the changes affect, with one line each on
what changed, and run the connector's `status` command on them. A started
ticket gets a new CANDIDATE for the difference. For
each unstarted one, hold it as the connector's `reopen` says. Once the
hold is in place, set the row to CANDIDATE with its
id marked `(reserved)`. WRITE rewrites it whole from its current
description (the connector's `description` command), and it goes through
SIGN OFF and RELEASE like any reserved id.

If RECONCILE adds anything to a PLANNED map, set the status back to OPEN.

### 1 · CHART

A preliminary map (made outside CHART) goes through every step below;
what it already holds is a known input the planner confirms, never a
settled answer. Step 8 rewrites it, with the approved Destination and no
preliminary mark.

1. **Orient.** Send one read-only search subagent (grilling's Looking
   things up, but with a report under 150 lines; never a planning agent or
   plan mode) to map what the requirements touch. Use RELATED-REPOS.md for repos to consult
   (requirements and behavior, input cases and states, code patterns, change
   impact; honor `Don't use for:`). Keep the report for step 2 and
   summarize what you found in at most 5 lines.
2. **Propose** the destination (one or two sentences in glossary terms), the
   slug, and the home repo (where most tickets will be implemented, else
   where planning started). The planner approves all three. Then create the
   effort folder and save step 1's report there as ORIENTATION.md per
   MAP-FORMAT.md.
3. **Requirements.** When the connector fills `defer`, first run its
   `defer` command and show the open deferred issues by id and title; ask
   which, if any, belong to this effort, and Adopt each one named (never
   match them yourself). Skip on an empty list; on exit 3 or 4, say why in
   one line and go on. Then write one R line for each thing the planner
   said must be true or possible, in their words, an adopted issue's text
   included. Show the list; the planner approves it before step 4.
4. **Coverage checklist:** read planning-loop's `coverage-checklist.md`,
   then the connector's `checklist` file. Ask each area as a behavior question, one at a
   time per grilling. Record each answer on the map: needed (add an R line and
   point to it), not needed, or an open question.
5. **Sweeps.** Each sweep question is a behavior question backed by something
   found in code; ask them one at a time:
   - Lifecycle: for each new thing (record, status, setting), how it's
     created, seen, changed, and ended, and what's visible afterward.
   - Actor: for each role that touches the affected screens or data, what it
     sees or does differently.
   - Neighbor: for existing screens, jobs, exports, and integrations that read
     the changed data, only the behavior choices become questions; an
     "unchanged" answer becomes a requirement that the neighbor still works.

   Record each answer as an R line, not needed (on the Coverage section), or an
   open question.
6. **Breakdown:** read the connector's `breakdown` rules and apply them to
   the requirements as given.
   Each candidate lists its kind, blockers, and the questions it waits on.
   Group candidates under feature headings when two or more share a feature.
7. Record open questions (ANSWERED BY the planner), unknowns (with what each
   waits on), and out-of-scope entries with reasons.
8. Write MAP.md, with its Connector line, DECISIONS.md, and SESSION.md. Record
   `Gap check: {date}, through R{n} and #{n}` with the highest IDs, and,
   when the connector fills `source_drift`, `Code checked:` with the hash
   that check gives CHART (its own section says how). Show the
   planner the tickets and Open questions tables; any correction is new info.
   Then, when the connector fills `container`, do what it says.

### 2 · RELEASE

1. **Container.** When the connector fills `container` and the map
   still has no container id, do what it says first.
2. **Present** every READY ticket in release order: blockers before
   dependents, then by ticket number. For each, give what the connector's
   `release` lists.
3. **The go.** The planner gives the go the connector's `release` names,
   which yields an id for each ticket released. Release
   only the tickets an id was given for; the rest stay READY.
4. **For each id:** run the connector's `verify` command and name every
   difference; the planner fixes the target or says to go ahead. Then run
   `effort_map release <n> <id>`. It
   records the id, sets RELEASED, removes the Ready to release line, and
   deletes the ticket file and every attachment its `## Attachments` lists.
   When the connector fills `fingerprint`, it records the ticket's
   fingerprint from the target's saved text; a warning that it couldn't
   needs nothing, since the next drift starts it.
   Then run any `after-release` hook.
5. Name the stop point (Checkpoint): "{id} released. Clean stop: `/clear`,
   then `/{connector} {effort}` to continue."

### 3 · SIGN OFF

Take the oldest DRAFT not set aside this session. When the connector
fills `container` and the map has no container id, do what it says
first. Give its path, its target line (the connector's `release`), the writer
report's Flags, and, when the connector fills `cold_read`, its Cold read
line with the failures, their Fixed lines, and the flags under it (from `cold_read_check`'s output; in a later
session, print only those lines: `sed -n '/^Cold read:/,/^$/p' <file>`),
then run any `before-sign-off` hook and ask for the planner's verdicts.
Never read the ticket file into the main session.

- **Feedback:** first check it, against the writer report and the map,
  for a choice it leaves open: a value it doesn't give, two ways to apply
  it, or a conflict with a recorded decision. Ask each one first, one at a
  time, and record the answer as any grilled decision is recorded. Then
  send the feedback and the answers to a new `ticket-writer` run (WRITE.md's Writers,
  rule 4), which rewrites the file whole, in place, as if it had been
  planned that way from the start (WRITE.md writing rule). When the
  connector fills `cold_read`, run one cold read on the rewrite (WRITE.md
  step 9). Then record it (WRITE.md step 10) and present it again from
  the new report.
- **Approval:** route each correction the planner made during this review
  (see Corrections), one at a time. An item the planner accepted is routed
  only when the planner says to make it a rule. Then run
  `effort_map ready <n>`.
- **Combined verdict** (the connector's `release` names it): approval and
  release in one. Route corrections as for Approval, run
  `effort_map ready <n>`, then do RELEASE step 4 for it with the id the
  verdict yields (the connector's `release` says how), which verifies it.
- **"Later":** skip this draft for the rest of the session. It comes back at
  the next session.

Verdicts come only by chat. Notes the planner leaves in the file are read only
when the planner says so.

### 4 · WRITE

1. **Pick** one candidate whose condition holds: the one the planner
   names, when the planner names one; otherwise, in order:
   1. the kinds the connector's `ticket` writes first;
   2. then the one listed under Blocked by of the most other candidates;
   3. then the lowest number.
2. **Breakdown check.** Run the full check of the connector's `breakdown`
   rules on it. If a rule is
   broken, reshape the map, record a reshape note (MAP-FORMAT.md), and
   checkpoint without writing. Otherwise run any `before-write` hook.
3. **Write** it per WRITE.md's Writers. If the writer stops on a question
   only the planner can close, add it as an open question the candidate
   waits on and ask it at once, per GRILL steps 2 to 4, before any other
   WRITE starts; then checkpoint. The writer's files stay, and the answer
   goes to a new writer run (Writers rule 5).
4. From the writer's report, run WRITE.md steps 9 and 10: the cold read,
   when the connector fills `cold_read`, then the record, which sets it
   DRAFT. Name its target line (the connector's `release`): "#2 drafted;
   review it any time. {target line}". If the planner isn't reviewing it
   right away, name the clean stop (Checkpoint). A cold read that fails
   goes to one writer fix first (WRITE.md, Cold read step 4).

### 5 · GRILL

1. **Pick** the question:
   1. only open questions ANSWERED BY the planner are eligible;
   2. in a questions-only session, the one whose answer would make the
      most candidates writable (WRITE's condition) that aren't writable now;
   3. the one blocking the most candidates;
   4. ties go to the oldest (lowest Q number).
2. **Ask** it per grilling: one question, with your recommended answer and a
   one- or two-sentence reason, worded so "yes" accepts it. Fact lookups
   never block; questions that don't depend on a running lookup go ahead.
3. **First ask only** (the question's Asked cell is blank), in the same
   message you may:
   - suggest another answerer, when the connector's `answerers` lists any
     ("This sounds like one for the {answerer}; send it to them?"). Never
     assign one yourself.
   - If the planner sends it to someone else, propose an interim decision,
     only if it passes the interim test below.

   Record `Asked: {date}`. After the first ask, never suggest an answerer or an
   interim for that question again; only the planner raises them.
4. **Record** the answer as a dated decision in DECISIONS.md with a gist on
   the map, close the question, and update the glossary if a term settled.
   New requirements become R lines. An architectural decision is marked as
   an ADR candidate.
5. If the planner sends the question to a developer and the connector
   fills `delegated`, add a candidate of that kind and set the question's
   Answered by as `delegated` says. The candidates keep waiting on the
   question, never on the delegated ticket.

**What GRILL asks** is the connector's `grill_scope`: any new question must
be one of the kinds it names. Everything else is derived, never asked.

**Interim test.** Propose an interim only when one holds:

- Switching to another answer later only changes a value (UI text, job
  schedule, threshold, sort order, a config or data row), never logic,
  schema, or an API's shape.
- The interim preserves today's behavior, so a different answer later is new
  work, not undoing work.

Otherwise the question blocks its candidates. The planner can always choose to
wait.

### 6 · CLARIFY

Take the oldest unknown that waits on nothing. Propose what it now splits
into: precise open questions, candidates, out-of-scope entries, or a mix. The
planner approves. If it can't be split yet, record the open question it waits
on and leave it.

### 7 · GAP CHECK

1. Ask each coverage checklist area again (both files), only against the
   requirements and tickets added since the last gap check, plus any area
   added to either checklist file since then.
2. Run the three sweeps (see CHART) over the things added since the last gap
   check.
3. Record each answer as an R line, not needed, or an open question.
4. Update the line: `Gap check: {date}, through R{n} and #{n}`.

### 8 · WAITING

The action is fixed:

1. List what's waiting, grouped by answerer, with the candidates each
   question blocks. Include unknowns that wait on those questions, and drafts
   set aside this session.
2. For each answerer in the connector's `answerers` with a list file: if
   one of its questions is open and the list file is
   missing or older than its newest question, say so in one line:
   "3 {answerer} questions open; the list is stale. Want it?" On yes, write it
   per MAP-FORMAT.md.
3. If the connector fills `delegated`, a waiting question is ANSWERED BY
   that kind, and you
   haven't offered this session: name the one blocking the most candidates
   (ties to the oldest) and ask "Take back {question}?" On yes, set ANSWERED
   BY to the planner (GRILL picks it next) and either remove its
   delegated ticket from the map if it's still a CANDIDATE, or, if it's
   RELEASED, do what `delegated` says. Never offer a question ANSWERED BY
   one of the connector's `answerers`.
4. Stop.

### 9 · PLANNED

Set the status to `PLANNED {date}`, report "Planned; nothing to do until
something changes", and stop.

### 10 · CLOSE

1. List every decision marked ADR candidate whose ADR line is still open.
   Wait until each is written as an ADR file (after implementation) or the
   planner drops it; record which on the decision.
2. For each future idea not marked deferred, ask: defer it (Defer, inside
   an effort), or drop it? With `defer` waived, ask: keep it on the map, or
   drop it?
3. Run any `before-close` hook, then set the status to `CLOSED {date}`.
   The folder stays.

## Checkpoint

After every action, in order:

1. **Save.** Update MAP.md and DECISIONS.md first: state changes through
   `effort_map`, everything else by hand (set the map's Updated date when
   you edit it by hand). Then rewrite SESSION.md whole from its template
   (MAP-FORMAT.md). Never append to it.
2. **Check.** Run `effort_map <effort folder> check`, passing `--set-aside`
   with the drafts set aside this session, `--questions-only` in a
   questions-only session, and `--writing <n>` while a writer runs on #n.
   Fix every problem it prints and run it again until it prints `Map OK`.
   An R line pointing nowhere is a breakdown trigger.
3. **Breakdown triggers.** Re-apply the connector's `breakdown` rules only
   if the action added or
   removed a behavior, state, change, or symptom; found a ticket over the
   connector's size limit or task granularity; found reuse; or added a blocker or a repo. Work from the map
   rows in context: no code re-reads, no cases file, no subagents. Reshaping
   may add, split, merge, or drop candidates; a reshaped DRAFT or READY ticket
   returns to CANDIDATE and its file is deleted. Record each reshape note on
   the map (MAP-FORMAT.md). The planner overrules through "new info:".
4. **Next rule.** Take the rule and target `check` printed, except that
   RECONCILE comes first while intake holds an item not yet applied
   (`check` can't see intake). If step 3 reshaped the map, run `check`
   again first.

**Stop points.** The map is saved after every action, so stopping anywhere
is safe, but only the planner can clear or compact. Name the command in one
line, then carry on:
- After every release, and after a draft the planner isn't reviewing right
  away: "Clean stop: `/clear`, then `/{connector} {effort}` to continue."
- When the planner leaves a questions-only session or pauses: "Clean
  stop: `/clear`, then `/{connector} {effort}` to continue."
- When the loop is about to leave SIGN OFF or WRITE for a discussion (a
  feedback round that raises a new question, a rule change, research, or a
  move into GRILL, CLARIFY, or RECONCILE): "Good time to `/compact` first."
- When a planner message carries the line `Context ~{n}K (reset point
  130K).` (the connector's hook adds it), at the next topic boundary: "Context
  is past the reset point. Clean stop: `/clear`, then `/{connector}
  {effort}` to continue." A topic boundary is when the current candidate's
  or area's questions are answered and recorded and the next question moves
  elsewhere; never between two questions on the same topic. Mid-discussion,
  record the decision first. This line never calls for `/compact`.

Never judge your own context size; the hook's line is the only size
signal. Every other stop point is a loop event.

**"new info:"** from the planner at any time is intake; RECONCILE runs at the
next checkpoint.

## Defer and adopt

The planner may defer or adopt at any point; neither is a loop rule, and
the loop resumes from the top after either. With no effort folder, the
connector's commands take `-` for `{effort}`. With `defer` waived, say the
connector can't defer and stop.

### Defer

From session start's `defer` argument (standalone), or "defer this" or
"defer {idea}" inside an effort.

1. **Orient** (standalone only). Read `.claude/context/GLOSSARY.md` and run
   one quick search for the code area yourself. No subagents.
2. **Duplicates.** Run the connector's `defer` command, and grep the Out
   of scope sections of every map in `.claude/efforts/`. On a likely
   match, show it and ask "Add to this instead, or defer a new one?"
   Adding to a deferred issue is done as the connector's `defer` says;
   adding to a map's future idea defers that one.
3. **Ask** about each field of `~/.agents/skills/issue-content/DEFERRED.md`
   the idea leaves open, one at a time, with a recommendation. If an
   answer shows the idea needs design before it can be stated, offer to
   start an effort instead.
4. **Write** the deferred issue yourself, in the connector's `defer`
   format, to a new folder from `mktemp -d`, named `{slug}.md`. Run
   `~/.agents/skills/issue-content/scripts/deferred_lint <file>` until it
   prints `Deferred OK`.
5. **Release** as the connector's `defer` says; its go yields the id. Run
   the connector's `verify` on the id and file; fix and run it again until
   it shows no differences.
6. **Record.** Delete the temp folder. Standalone: print the id and stop.
   Inside an effort: write the future-idea line with `(deferred {id})`
   (MAP-FORMAT.md), then the checkpoint.

### Adopt

From "adopt {id}", or a yes at session start (step 1) or CHART step 3.

1. Run the connector's `status` on the id. Unless it reports `deferred`
   and unstarted, say what it is and stop.
2. Read its text (the connector's `description` command) and apply it as
   a new requirement (RECONCILE's kinds).
3. Do what the connector's `adopt` says.
4. Add a CANDIDATE row with the id marked `(reserved)`. From here it is a
   reserved id like any other: WRITE rewrites it whole, then SIGN OFF and
   RELEASE.
5. A reshape that splits it keeps the id on the piece closest to the
   original idea; the reshape note says which. If the effort drops it,
   ask the planner to close it as won't do at the target, then remove the
   row.

## Corrections

When the planner corrects you or states a rule, route it by this test. Ask in
order; the first yes wins:

1. Does it apply to code or test implementation or verification? A draft rule
   in a ruleset the connector's `rulesets` lists (format in the ruleset's
   README.md). When it lists more than one, ask the rule's scope; each
   ruleset gives its own.
2. Does it apply to how repos relate? An entry in RELATED-REPOS.md.
3. Does it name a requirement area all efforts should consider? An area in a
   coverage checklist: planning-loop's `coverage-checklist.md` when every
   connector's efforts should consider it, else the connector's `checklist`
   file.
4. Does it apply to all efforts in all repos? A note in SESSION.md under
   Notes for skill changes. Never edit a skill file mid-session.
5. Does it apply to all efforts in this repo? A rule in PLANNING-RULES.md.
6. Does it apply to just this effort? A rule in the map's Planning rules.
7. None of these: a decision on the map, or a glossary term.

Name the destination in one line ("That's a repo planning rule (row 5); add
it?"). The planner approves, edits, redirects, or drops it. Each correction
goes to exactly one place. Ruleset rules always start as `draft`.

**Writing to firstmate (rows 1 and 3).** Never edit the files the running
skills load. The first time in a session:

1. Find the skills checkout: `S="$(git -C "$(readlink -f ~/.agents/skills/planning-loop)" rev-parse --show-toplevel)"`.
2. Create a worktree beside it: `git -C "$S" worktree add
   "$(git -C "$S" rev-parse --path-format=absolute --git-common-dir)/planning-rules-{YYYY-MM-DD}" -b
   planning-rules-{YYYY-MM-DD} HEAD`. If that branch exists, add `-2`, `-3`.
3. Reuse it for the rest of the session. Write each approved change there,
   at its path in the checkout (the file's real path, `readlink -f`,
   relative to `$S`),
   uncommitted, and tell the planner the worktree path. The planner commits
   and merges.

## Conduct

- Lead with the point in one line, then why, then your recommendation. Keep it
  short.
- One question at a time. Log each answer in one line and move on.
- The planner can jump anywhere ("back up, let's rethink X"). Treat it as
  "new info:" and let the loop pick up from there.
- A denied action stays denied: never retry it, narrowed or by another
  route, and never test whether it works now. Tell the planner the exact
  command that was denied; a fact only a denied file holds becomes a
  question for the planner (WRITE.md, Writers rule 9).
