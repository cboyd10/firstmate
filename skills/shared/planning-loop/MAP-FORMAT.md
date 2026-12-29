<!-- Audience: agent. The effort folder and the formats of its files, for every planning connector. -->
# Effort files and formats

Read by the planning loop at session start and before writing any effort file.

## The effort folder

Every effort lives at `.claude/efforts/<slug>/` under the shared-doc root
(main worktree, per `~/.agents/skills/worktree-conventions/WORKTREE-CONTEXT.md`). The set is closed: no other files.
Line one of each file is an audience comment. Each fact has one home.

| File | Line one | Lifecycle |
|---|---|---|
| `MAP.md` | `<!-- Audience: human. The one file to open to see where this effort stands. -->` | the effort's state; lives until the folder is deleted by hand |
| `DECISIONS.md` | `<!-- Audience: human. Append-only: a reversed decision is marked superseded, never rewritten. -->` | append-only |
| `SESSION.md` | `<!-- Audience: agent. Rewritten whole at every checkpoint. -->` | rewritten, never appended |
| `ORIENTATION.md` | `<!-- Audience: agent. Regenerated; a map, not truth. -->` | regenerated when re-oriented |
| `issues/` | `<!-- Audience: team. DRAFT or READY; deleted on release. -->` in each file | one file per DRAFT or READY ticket |
| `attachments/` | (no comment in binary or HTML files) | deleted with the ticket that lists them |
| `cold-read/` | (none: a ticket copy and JSON reports) | the cold read's files per ticket, `<n>-ticket.md` and `<n>-r<k>.json`; only when the connector fills `cold_read`; deleted with the ticket at release |

- **Slug:** `NNN-<name>`. NNN is the next number among the repo's efforts,
  zero-padded to 3. The name is two to four kebab-case words naming the
  destination in glossary terms. Approved by the planner; never renamed.
- **Ticket files:** `issues/<n>-<kebab-title>.md`, where n is the map's ticket
  number (`issues/7-release-a-hold.md`).
- **Attachments:** named for what they show (`hold-list-mockup.png`), never
  for a ticket number, since the name goes to the target with the ticket. The owning ticket's
  `## Attachments` lists them; that list is what RELEASE deletes. A map
  with a Diagnosed by line also holds that skill's working files under
  `attachments/` (a debug connector's `attachments/DIAGNOSIS.md` and
  `attachments/evidence/`). No ticket lists them, so RELEASE never
  deletes them.
- **Answerer lists:** the list file an answerer in the connector's
  `answerers` names, under `attachments/`, written only
  when the planner asks and regenerated whole from the map each time, with
  its planner-only companion (format below).

## MAP.md

```markdown
<!-- Audience: human. The one file to open to see where this effort stands. -->
# NNN · name

**Destination:** {one or two sentences in glossary terms}

**Status:** OPEN · **Home repo:** {repo} · **{Container label}:** {id | none}
**Connector:** {connector} · **Started:** {date} · **Updated:** {date}
**Code checked:** {short hash on origin's default branch}

## Ready to release

{READY tickets in release order, one line each: #n title (file path).
"Nothing yet." when empty.}

## Planning rules

{Effort planning rules, one bullet each, with the date approved. "None."}

## Requirements

- R1 · {the planner's words} → #3, #4
- R2 · {...} → Q2
- R3 · {...} → out of scope (D7)

## Coverage

- Roles and permissions: needed → R4
- Notifications: not needed
- Deployment and config: Q3

Gap check: {date}, through R{n} and #{n}

## Issues

### {Feature name}

| # | Title | Kind | State | Key | Blocked by | Waits on | Rests on | Size |
|---|---|---|---|---|---|---|---|---|
| 1 | Set up the deploy pipeline | setup | RELEASED | ABC-1301 | — | — | D2 | 3h |
| 3 | Release a hold | vertical | CANDIDATE | | #1 | Q2 | D4, D5 | |

### Other

{Tickets in no feature: changes, fixes, setup, delegated questions.}

## Open questions

| Q | Question | Answered by | Blocks | Asked | Interim |
|---|---|---|---|---|---|
| Q2 | Can a student have two active holds of the same type? | planner | #3, #5 | 2026-11-24 | |

## Unknowns

- U1 · {what isn't clear yet} · waits on: Q2

## Decisions

Details in [DECISIONS.md](DECISIONS.md).

- {date} · D1 · {one-line gist}

## Out of scope

- **{Item}:** {one-line reason}.
- **{Idea}** (future idea): {why deferred}. Trigger: {Qn or what would be
  observed}.
- **{Idea}** (future idea, deferred {id}): {why deferred}. Trigger: {...}.

## Released fingerprints

- #1 · ABC-1301 · 3f2a 91bc 07de 5a10 c4e8

## Related repos

- `{repo}`: {its role in this effort}
```

Rules:

- **Status** is `DIAGNOSING`, `OPEN`, `PLANNED {date}`, or `CLOSED {date}`.
  DIAGNOSING belongs to the skill the map's Diagnosed by line names: the
  map exists, but that skill hasn't handed it to planning yet (for a
  debug connector, the bug's cause isn't confirmed). That skill closes a
  map it doesn't hand to planning with a reason:
  `CLOSED {date} (not diagnosed)`, `(not a bug)`, or `(Defect {id})`.
  `effort_map create` and `status` make these changes. Planning's own
  changes (to PLANNED, to CLOSED) are hand edits by LOOP.md.
- **Diagnosed by**
  names the skill that created the map before handing it to planning,
  such as a debug connector (`effort_map create --diagnosed-by`), written
  between Connector and Started: `**Connector:** {connector} ·
  **Diagnosed by:** {skill} · **Started:**`. It stays after OPEN, so a
  planning session knows which skill the map came from and which skill
  reopens it. A map CHART writes has none.
- **Container label** is the connector's `container` label.
  When the connector waives `container`, the line ends after Home repo.
- **Connector** names the connector that plans the effort. CHART writes it,
  or `effort_map connect` on an older map; another connector's session
  stops (LOOP.md, Session start).
- **Code checked** is the commit the last code check ran through, present
  only when the connector fills `source_drift`. CHART
  sets it; RECONCILE moves it forward after handling the check's rows.
- **Ready to release** is `## Ready to paste` on older maps; `effort_map`
  reads either name, so an old map is never rewritten for it.
- **IDs** (R, Q, U, #, D) are sequential per effort and never reused. A closed
  question or unknown is removed from its table (its answer is a decision).
  A dropped ticket is removed from the table. Its number is not reused.
- **Requirement targets** (after `→`) are only ticket numbers (`#3`,
  `#3-#7`), question IDs, other R IDs, or `out of scope (Dn)`. A planning
  rule is never a target: a requirement met by following a process points at
  the tickets and questions that process produced.
- **A deferred future idea** names the id the target gave it (`deferred
  SEC-42`), matching the connector's id pattern. An id appears on one line
  of the map at most.
- **The tickets table** is headed by the connector's `ticket` map heading
  (`## Issues` above).
- **Kind** is one of the kinds the connector's `ticket` lists.
- **State** is CANDIDATE, DRAFT, READY, or RELEASED. All are recorded; none
  is derived. A READY file never contains `## Review`.
- **Blocked by** lists ticket numbers (and the id once released, unless the
  id reads like a ticket number, such as `#41`: `effort_map` reads every
  `#n` there as a ticket number). **Waits on**
  lists open question IDs. **Rests on** lists the decisions the ticket depends
  on. **Key** is the ticket's id at the target once released. **Size** is
  the connector's size text once WRITE has one.
- **Reshape notes:** one line under the feature's ticket table,
  `Reshaped {date}: {what changed} (rule {n}).`, for example
  `Reshaped 2026-11-25: #5 split into #5 and #12 (rule 3).` RELEASE results
  are never noted; the row's Key and State say it.
- **Answered by** is `planner`, an answerer the connector's `answerers`
  names, or the text the connector's `delegated` gives, naming the delegated
  ticket. It changes only by the
  planner's reply.
- **Blocks** lists the candidates waiting on the question. **Asked** is blank
  until GRILL first asks it. **Interim** is the decision ID of an interim, if
  one was recorded.
- **Waits on** for an unknown is a Q ID or `nothing`.
- The map never records target status; the connector's `status` command
  reads it when RECONCILE needs it.
- **Released fingerprints** is written only by `effort_map` (`release`,
  `drift`, `fingerprint`), never by hand: one line per released ticket,
  with its number, its id, and one short hash per part of the ticket as the
  target last held it (title, opening, each section, each sub-task type).
  `drift` compares the target's current text against it. The section
  appears with the first fingerprint, only when the connector fills
  `fingerprint`.

## DECISIONS.md

One entry per decision, appended:

```markdown
## D{n} · {title} · {date}

**Decided:** {what was decided, plainly}
**Rejected:** {alternatives and why}
**Supersedes:** D{n} | **Amends:** D{n}        (only when it does)
**ADR candidate:** open                         (only for architectural decisions)
**Affects:** #{n}, #{n}
```

- A superseded decision gets one line appended under it:
  `**Superseded by:** D{n}`. Its text is never edited.
- An interim decision says so in its title (`Interim: ...`) and names its
  question.
- **ADR candidate** moves from `open` to `docs/adr/{file}` once the ADR file
  is written after implementation, or `dropped ({date})` when the planner drops it.

## SESSION.md

Rewritten whole from this template at every checkpoint, never appended to.
It holds only what the map doesn't already say: no history and no release
results, under 40 lines. The one log is writer discards. Before rewriting, move anything in the
old file that isn't recorded elsewhere: a decision to DECISIONS.md, state
to MAP.md. `Notes for skill changes` carry over until the planner clears them.
Nothing else is kept.

```markdown
<!-- Audience: agent. Rewritten whole at every checkpoint. -->
# SESSION · NNN-name

last: {date} · next rule: {rule name}

## This session
- Drafts set aside: #n, #n
- Questions only: yes | no
- Take-back offered: yes | no
- Intake applied: {one line each}
- Writer discards: {#n: reason (a-c), one line each}

## In flight
{Anything half-done at the last checkpoint, e.g. a draft mid-feedback.
Each ticket's last writer: `#n ticket-writer ({WRITTEN | STOPPED |
BLOCKED})` or `#n main session`. A cold read in progress: `#n cold read`;
a failed one awaiting its fix: `#n cold-read fix`. "Nothing."}

## Notes for skill changes
{Corrections routed to row 4. "None."}
```

At session start, "This session" refers to the previous session; reset it.

## ORIENTATION.md

The orientation subagent's report, verbatim, under:

```markdown
<!-- Audience: agent. Regenerated; a map, not truth. -->
# Orientation · NNN-name
Derived: {date} at commit {short-hash}
```

## Answerer lists

One file per answerer that has one (the connector's `answerers` names it),
written for the people who answer it. Business language only: no question
ids, decision ids, ticket ids, "new" markers, or code. Each item is one plain
question with enough context for someone who wasn't in the planning to
answer it, never a multiple choice. Items are grouped under a `#` heading
per sub-group of the answerer when the connector's `answerers` names how it
splits (one group when it doesn't). Per question:

```markdown
## {The question, in one plain sentence}

{The context the person answering needs: what the work is, and what they'd
see or decide.}

**Why it matters:** {...}
**What we're doing for now:** {the interim, if any}
**If the answer is different:** {what changes}
```

Beside it, a planner-only companion, `{list file}` with `-key` before its
`.md` (`attachments/questions-key.md` for `attachments/questions.md`), is
regenerated with it and never sent: one line per question, in the list's
order, keying it to the map:

```markdown
<!-- Audience: planner only. Never sent with the list. -->
- {the question's first words} → Q12 (blocks #3, #5)
```

## Repo-level files

Both live in `.claude/context/` under the shared-doc root. Lines are added,
changed, or removed only with the planner's approval.

### RELATED-REPOS.md

```markdown
<!-- Audience: human + agent. Approved entries only. -->
# Related repos

## {Repo name}

**Path:** {the bare repo folder, not a worktree}
**Relationship:** {free text}
**Consult for:** {one or more of: requirements and behavior; input cases and states; code patterns; change impact}
**Don't use for:** {optional}
```

### PLANNING-RULES.md

```markdown
<!-- Audience: human + agent. Approved planning rules for every effort in this repo. -->
# Planning rules

- {The rule, naming the step it applies to}. ({date approved})
```
