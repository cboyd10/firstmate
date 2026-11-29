<!-- Audience: agent. The breakdown terms and rules every code connector forms tickets by; the connector's parameters give the numbers. -->
# Breakdown

Read by a code connector at CHART, at checkpoints with a breakdown trigger, and
in WRITE's full check. Sessions never change these rules. A change to these
rules must still reproduce every answer in each code connector's
`BREAKDOWN-CASES.md` and update its check table.

**Parameters.** The connector's `breakdown` parameters give the size limit,
the task granularity, the layer order, the size text, and examples; its
`ticket` kinds give the ticket type each slice kind becomes. "The size
limit" below means the connector's.

## Terms

- **BEHAVIOR:** one thing a user or the system can observably do or show,
  with all its STATES. "Release a hold", "show the Placed by column",
  "migrate masters", "export the filtered list".
- **STATE:** one outcome of a behavior: success, failure, empty, permission.
  Confirmed by acceptance and test criteria.
- **SEAM:** a boundary in the code where the part behind it can be built and
  tested before the part in front of it exists. Back end: an entry point
  (endpoint, job, listener) or a service entry points call. Front end: a
  component with its own inputs and outputs. A different repo is always a
  seam.
- **SLICE:** one ticket's worth of work, of exactly one kind:

  | Kind | What it is |
  |---|---|
  | vertical | one behavior through every layer it needs |
  | seam | part of a behavior carved off behind a seam, built before the rest |
  | foundation | a shared piece other slices use |
  | adoption | moving one existing place onto a foundation |
  | change | one change with no behavior change (refactor, wording, tests, config with no behavior change) at one place |
  | fix | one wrong behavior seen in production (one symptom) |
  | setup | one piece of infrastructure with no code (a repo, a build plan, a deploy target, a pipeline) |

  A delegated question (the connector's `delegated` kind, when it fills
  that slot) is a ticket but not a slice.
- **PLACE:** the smallest independently testable spot a change lands: a
  screen, an endpoint, a job.
- **FEATURE:** a named group of related behaviors. Naming and grouping only:
  it never changes how many tickets there are and never becomes a target object
  (the effort's one container, if any, holds every ticket).

## Rules

1. **List** the behaviors grilling settled, each with its states. List
   no-behavior-change work as changes, one per place. List wrong behavior in
   production as symptoms, one per symptom. List infrastructure with no code
   as setup, one per piece.
2. **One behavior, one vertical slice.** Two behaviors never share a ticket,
   whether independent or dependent, and whatever their size. A behavior that
   needs another lists it under Blocked by.
3. **One change per place, one change slice.** A refactor that can't be split
   by place is one change slice.
4. **One symptom, one fix slice.** When a known root cause is shared, the
   first carries the fix; the others are blocked by it and verify only.
5. **Shared pieces stay inside their first user**, unless:
   - existing code or another planned slice would also use it: then a
     foundation slice first, plus one adoption slice per existing place; or
   - it would push its first user over the size limit: then its own slice first.

   A guess that it might be reused someday doesn't count. When a second user
   appears later, a foundation slice extracts it then.
6. **A slice over the size limit is carved at seams** until every slice fits:
   - The behavior's own slice keeps the front end and the entry point the
     front end calls; it stays the ticket that makes the behavior observable.
   - Carve off, as earlier seam slices: logic behind a service seam; other
     entry points (jobs, listeners); front-end pieces built unwired; per-type
     back-end slices.
   - If the entry point and front end alone still don't fit, the split falls
     between them: the back end becomes a seam slice and the front end
     stays the behavior's slice.
   - Schema changes go with the first slice that depends on them.
   - No seam makes it fit: an open question for the planner.
7. **Work in another repo is its own slice,** released where the connector's
   parameters put another repo's work.
8. **A question nobody can answer yet** is an open question on the map; slices
   resting on it stay CANDIDATE. A question handed to a developer becomes the
   connector's delegated ticket, released first.
9. **Inside a slice**, work follows the connector's layer order and task
   granularity, within the size limit.

**Setup slices come first;** the first vertical slice lists them under
Blocked by.

## WRITE's full check

Before a candidate is written, all must hold; a failure reshapes the map:

- It is exactly one behavior, change, symptom, piece of infrastructure, or
  question (rules 1-4, 8).
- Its size fits the size limit (rule 6).
- No reuse is visible in the code it reads anyway (rule 5).
- Every blocker is RELEASED.

`## Review` opens with one breakdown line naming the rules, with the size
in the connector's size text:
"One issue: one behavior, 15h, no reuse found (rules 2, 5)."

## What GRILL asks

A new question GRILL asks must be one of these:

- **Behavior:** the answer changes what a user, stakeholder, or downstream
  system can observe (UI included), and the repo can't show it. Word it as
  behavior ("Can a student have two active holds of the same type?"), never
  implementation ("Is `student_id` unique?"). Current behavior the repo
  already shows is stated with a citation, not asked.
- **Architectural decision:** a technical choice that passes the ADR test
  (hard to reverse, surprising without context, a real trade-off) and that
  no rule in the connector's rulesets or codebase precedent settles. A requirement that can
  only be met by breaking an `always` rule is one.

Everything else is derived, never asked.

## Code check

The `source_drift` check of every code connector.
`~/.agents/skills/code-breakdown/scripts/effort_code_check <effort folder>`
lists the
files merged to origin's default branch since the map's `Code checked` hash
that the effort's tickets cite: local ticket files, and released tickets'
current descriptions from the connector's `fingerprint` command (no target
calls). It ends with the hash to record.
`effort_code_check --head` prints the hash CHART records. If it warns
that the fetch failed, tell the planner in one line; the check still ran
against the last fetched refs. Each row is a code-changed item for
RECONCILE.
