<!-- Audience: agent. What a ticket's description says, section by section, for every connector whose tickets change code. The format skill gives the layout, the markup, and the sections it adds. -->
# Issue content

What each section of a ticket's description says, whatever its target. The
connector's format skill points here first, then adds its layout, its
markup, and its own sections.

## The section set

Every format has these sections, by these names: Blocked by, Current
behavior, Required behavior, Technical requirements, Acceptance criteria,
Test criteria. A format skill adds its own sections and gives the heading
syntax. Scripts find a section by its heading alone; text inside a section
is written for people and is never something a script depends on.

## Opening

No heading. 1-5 sentences in business terms a stakeholder could
read: what changes and why it's needed. Names the feature it serves in plain
words, when it belongs to one. No class, table, or endpoint names.

## Blocked by

Only when blocked. One line per real blocker:
`{id}: what it provides that this ticket needs`. Related tickets that don't
block are mentioned where they matter, never here.

## Current behavior

Observable behavior first, then where it lives in
code. Bugs: numbered steps to reproduce, the actual behavior, then the Root
cause part: a line opening with `Root cause:` in the format's bold markup,
giving the **ROOT CAUSE**'s mechanism with file:line citations and the
evidence for it, and "evidence only, not reproduced" when it wasn't
reproduced. Pickups look for that lead. Omitted for brand-new capabilities.

## Required behavior

One observable behavior per bullet, in business or
UI terms, including the failure, empty, and permission states that apply.

- UI tickets give the exact on-screen text.
- Front end: open with how the user reaches the screen (route, menu item or
  link, which roles see it); then numbered visible parts with exact text,
  matching the mockup's numbered callouts; then each action's loading,
  success, empty, and failure states. This text wins over the mockup.
- Improvements: "Behavior must not change." plus the end state.
- Bugs: the expected behavior.
- When the change touches code existing features share: "Existing {feature}
  still works" bullets.
- May end with `Not included:` bullets, only where a reasonable developer
  would otherwise assume the work is in scope, naming where it lives if it's
  planned.

## Technical requirements

Only what can't change without breaking
something outside the ticket: contracts another ticket consumes, schema names
later tickets build on, `always` ruleset rules that apply, stated plainly. Each
line says what depends on it, by description ("the hold detail page consumes
this shape"), or by id when that dependent is already released. Endpoints a
screen calls go here. A `justify` deviation from a ruleset rule states its reason
here. Often short; sometimes absent.

## Criteria

Sort every criterion by one test: can someone observe it on a deployed build
without reading code?

- **Yes:** an acceptance criterion.
- **No, but an automated test can show it:** a test criterion.
- **No, it's about how the code is built:** not a criterion. It goes in
  Technical requirements.

One behavior may have both. Every criterion traces to a Required behavior
bullet, and every bullet is covered by at least one criterion. Done means the
acceptance criteria, test criteria, and technical requirements all hold.

## Acceptance criteria

- Every criterion starts with "Should" and describes one independently testable
  behavior, from the observer's view.
- Cover failure paths, not just the happy path. Each enumerable variant gets
  its own criterion.
- A failed request the UI handles (an error toast, message or state) is an
  acceptance criterion, not a test criterion.
- Exact on-screen text inside a criterion goes in double
  quotes, so the reader can see where it starts and ends: Should show the
  toast "Mapping saved." after a successful Save.
- A criterion names the behavior only, never the test data, seed rows or
  steps that stage it, so it stays true when a later ticket tests it another
  way.
- When existing features share changed code: a "Should still ..." criterion per
  touchpoint.
- A criterion that states a measurable outcome (fits at a width, without
  scrolling, within a size or a count) is measured before it's written:
  from the mockup render, or computed from the sizes in the cited files,
  with the numbers and their files in `## Review`'s Backed details. When the measurement says it won't
  hold, it isn't a criterion. It becomes a `Not included:` bullet, a
  technical requirement, or a question for the planner.

## Test criteria

Plain "Should..." bullets for what only an automated
test can show. No unit or integration labels.

Bugs: when the diagnosis kept a reproduction test, one criterion is that
regression test, which fails before the fix and passes after. Its code goes
whole where the format skill puts code, so pickup's first red test is the
one the diagnosis already saw fail.

## Reasons

A choice a developer might question gets one line of prose saying why,
where the format skill puts reasons. Obvious choices get none.

- The line names what any other route must still satisfy, not only the
  step or the precedent: "a subquery, not a join: a hold with two notes
  must still appear once", never just "copy the existing query".
- When consistency is the reason, it says so: "so it matches the other
  read-only views".
- When grilling rejected a plausible alternative, the same line names it:
  "in the database view, not the service: every consumer must agree on the
  label".

Still one line, so someone can depart from the guidance responsibly and
know what to protect.

## No-source choices

Derive every technical detail from the connector's sources, in the order
its `sources` slot gives, and cite each source in `## Review`, never in the
ticket text. A detail no source settles:

- If it passes the ADR test (a library, a framework, a data format,
  anything hard to reverse), it's a question for the planner: the writer
  stops (planning-loop's WRITE.md, Writers rule 5).
- Otherwise the writer chooses it: the simplest option that meets the
  criteria. It goes into the ticket as settled, with its Reasons line, and
  into `## Review`'s Unbacked choices as
  `No precedent: chose {X} over {Y} because {Z}.` The planner may veto it at
  SIGN OFF; a veto is feedback.

A pick is never left to whoever picks the ticket up.

## Judgment checks

Run at WRITE step 8 with the format's and the connector's checks, in ID
order, J15 last. Check IDs are one numbering across every file that
defines checks: a new check takes the next free number, and a number is
never reused.

| # | Check |
|---|---|
| J1 | The opening and Required behavior are in business or UI terms a stakeholder could read |
| J2 | Required behavior covers the failure, empty, and permission states that apply; UI tickets give exact on-screen text |
| J3 | Nothing only the planner could decide was derived instead of asked |
| J4 | Technical choices that pass the ADR test went to the planner, not into the ticket |
| J5 | Technical requirements hold only what something outside the ticket depends on; anything that looks stricter than needed is flagged in Review |
| J7 | `Not included:` bullets appear where a reasonable developer would otherwise assume the work is in scope |
| J8 | When shared code changes: an "Existing ... still works" bullet and a matching "Should still ..." criterion, with the touchpoints listed in Review as ungrilled |
| J12 | Every required behavior added from code or convention without being grilled is listed in Review |
| J14 | The breakdown check's "one behavior" call holds |
| J16 | The opening names no class, table, or endpoint |
| J17 | Every acceptance and test criterion traces to a Required behavior bullet, and every bullet has at least one criterion |
| J18 | Each Technical requirements line says what depends on it: by description, or by id if it's already released |
| J20 | The opening names the feature it serves, when the ticket belongs to one |
| J25 | Each non-obvious choice has one reason line naming what any alternative must still satisfy; consistency is said outright; a plausible alternative grilling rejected is named |
| J26 | Every detail no source settles is settled in the ticket and listed in Review as "No precedent: chose X over Y because Z", and none of them passes the ADR test |
| J31 | Every criterion stating a measurable outcome was measured first, with the numbers in Review, and holds by that measurement |
| J32 | A bug's Current behavior ends with the Root cause part, opening with the bold `Root cause:` lead, citing file:line, and saying "evidence only, not reproduced" when it wasn't; a kept reproduction test is a test criterion with its code given whole |
| J15 | Run last. A developer can't ask what, why, how, or "how do I know it's correct?"; a tester can't ask how to test it or how to know it's ready to deploy; a code reviewer can't ask what the developer was supposed to do or how to know they did it. Any question the ticket can't answer is a gap |
