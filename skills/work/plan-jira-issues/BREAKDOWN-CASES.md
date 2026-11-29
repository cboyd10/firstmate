<!-- Audience: agent + human. The planner's own breakdowns (fictional facts, real answers). Every change to a code-breakdown BREAKDOWN.md rule, or to the values in PARAMETERS.md's Breakdown, must still reproduce every answer here; The check table at the end records which rule produces each answer. Cases marked OPEN were settled later: case 6 needs no extra rule, case 10 became the investigation issue, case 13's several-consumer shape was dropped. -->
# Breakdown cases

The rules for forming issues must reproduce every answer below. Facts are
fictional; answers are the user's, recorded as given.

## 1 · Baseline: release a hold

**Facts:** admins release a hold from the Holds page. Release button per
row (admins only), confirmation dialog, success toast, hold leaves the
active list. New `POST /api/holds/:id/release` sets a new `RELEASED_DATE`
column on `HOLD`. Nothing else uses the endpoint or column. SQL 3h, back
end 6h, front end 6h (15h).

**Answer:**
- If something else uses, or most likely will use, the dialog: a
  technical story first to build the shared dialog component (a
  foundation), with no technical tasks since the front end is only 6h.
- Everything else is one user story, with technical tasks by layer: SQL,
  then back end, then front end.

**Observations:**
- The foundation threshold counts likely future users, not only planned
  ones.
- Technical tasks split by layer inside the vertical slice (matches v1's
  sub-task order rule).

## 2 · The back end is the hard part (over the ceiling)

**Facts:** as case 1, dialog not reused. Releasing also rechecks the
student's registration eligibility across their remaining holds, writes an
audit record, and pushes to Banner's API with retry. Nothing else uses this
logic. SQL 3h, back end 15h, front end 6h (24h).

**Answer:**
- One technical story for SQL and back end, with technical tasks: one for
  SQL, at least three for the back end (15h split up). 18h total.
- One user story for the front end, likely no technical tasks (6h).

**Observations:**
- When a slice exceeds 18h, the split falls at the back end / front end
  line, even with a single consumer (no foundation needed).
- Issue type follows what's visible: the back-end half has no UI change
  (technical story); the half with the UI change is the user story (by the
  issue-type definitions).

## 3 · The back end alone is over the ceiling

**Facts:** as case 2, plus the eligibility recheck runs in bulk: registrar
staff trigger it for a whole term, and it runs nightly. SQL 3h, back end
21h, front end 6h (30h).

**Answer:**
- Assuming the API and front end fit in 18h, they stay together in the
  user story.
- First, a technical story for the SQL and the nightly job (12-18h), split
  into technical tasks.
- Then the user story for the API and the front end (12-18h).

**Observations:**
- The split follows seams in the back end: the job is one seam, the API
  is another. The job goes first, the API stays with the front end.
- The user story is kept as vertical as possible (front end plus the
  endpoint it calls); only back-end work behind another entry point moves
  out.
- Case 2's answer was revised after 2b: the API moves to the user story
  whenever the logic behind it is a separate seam.

## 2b · Case 2 with a service seam

**Facts:** as case 2, but the recheck, audit, and Banner push live in a new
`HoldReleaseService`; the endpoint is a thin wrapper that calls it (about
3h of the 15h). Nothing else uses the service.

**Answer (revises case 2):**
- First, a technical story for the service (12h) plus the SQL it depends
  on (3h). 15h.
- Then the user story for the endpoint that calls the service plus the
  front end. 9h.

**Observations:**
- The user story is the front end plus the entry point it calls; logic
  behind a separate seam moves to an earlier technical story, along with
  the SQL that logic depends on.
- The user asked to define SEAM and to decide whether the skill tracks
  seams.

## 4 · The front end is the hard part

**Facts:** thin endpoint, no service logic. Releasing opens a multi-step
dialog: pick a reason, review the student's other holds and choose whether
to release them too, confirm. Nothing else uses the dialog. SQL 3h, back
end 3h, front end 15h (21h).

**Answer:**
- First, a technical story for about 12h of front-end work built behind a
  front-end seam, not wired up to be used yet.
- Then the user story (about 9h: SQL, back end, and about 3h of front-end
  wiring) that pulls it together and completes the behavior change.

**Observations:**
- Seams exist in the front end too; work built behind one but not yet
  reachable by users is a technical story (no visible change).
- The user story is always the issue that makes the behavior observable.
  Earlier pieces are carved out behind seams until it fits in 18h.
- SQL goes with the first piece that depends on it (with the service in
  2b; with the user story here).

## 5 · Several independent requests on one page

**Facts:** on the Holds page: (a) Release button as case 1 (15h); (b)
Export CSV of the filtered list, new endpoint plus button (6h); (c) new
"Placed by" column, view change plus column (3h). No dependencies between
them.

**Answer:** three user stories, one each.

**Observations:**
- Behaviors that don't depend on each other are separate issues, whatever
  their combined size and even when they share a page.

## 6 · Two behaviors where one depends on the other

**Facts:** (a) Release button as case 1 (15h); (b) "Show released holds"
toggle showing released holds with `RELEASED_DATE` (3h). Released holds
only exist once (a) is built (a tester could fake one in the database).
18h together, exactly at the ceiling.

**Answer:** two user stories, one each. (The user has combined these in
the past; separating them is the ideal.)

**Observations:**
- Dependence between behaviors doesn't merge them; it makes a `Blocked
  by` line ((b) needs the column (a) adds).
- So far, merging only happens across the layers of one behavior (case
  1); separate behaviors never merge.

**Addendum (user, later):** the column could be seen as a shared piece for
(a) and (b): a technical story for it first, then (a) and (b) as two user
stories on top. Not worth it in this scenario, but a similar scenario could
make that the better option. Open: what objectively tips a shared piece
used by two slices in the same effort into its own issue (size? letting
the two be built in parallel?).

## 7 · An existing reuse signal

**Facts:** as case 1, plus the app already has two nearly identical
hand-rolled confirmation dialogs (Masters, Blueprints pages), outside this
effort.

**Answer:**
- A technical story to build the shared component.
- An improvement for each existing place that should use it.
- A user story for the rest of the release work.

**Observations:**
- Existing duplicates count as "likely will use" and make the piece a
  foundation.
- Moving existing code onto the foundation joins the effort, one
  improvement per place (no behavior change).

## 8 · No reuse signal

**Facts:** as case 7, but no other confirmation dialogs exist anywhere,
and nothing planned uses one. The dialog is generic and plausibly reusable
someday.

**Answer:** the dialog stays inside the release user story. If something
later needs it, a technical story then abstracts it into a shared
component, finished before the new user story, which uses the shared one.

**Observations:**
- "Likely will use" (case 1) means existing code or a planned slice would
  use it. Speculation alone doesn't make a foundation.
- Extraction happens when the second user appears, as a technical story
  blocking that user's story.

## 9 · Rolling a foundation out to many places

**Facts:** a shared loading overlay exists. Eight independent screens (four
list/detail pairs) switch to it, about 1-2h each, no behavior change.

**Answer:** one improvement per screen, so each is clearly defined and
testable on its own. (In practice the user has often done all of them in
one shot; that's a shortcut that muddles the criteria and makes testing
harder.)

**Observations:**
- Each replacement is its own issue, even below the 3h minimum of work
  (it's estimated at 3h). Estimating rules need to account for this.

## 10 · A question nobody can answer yet (OPEN)

**Facts:** planning hits a question no one can answer yet: does the vendor's
API support bulk room import? The answer changes a later sync
job from about 9h to 18h or more. Finding out takes a developer a few
hours in a test instance.

**Answer:** not known yet.
- Here the user would point the session at the vendor's API docs to research
  it during planning, but some questions can't or shouldn't be researched
  by the session then and there.
- An Inquiry sub-task exists in Jira. A technical story with an Inquiry
  sub-task would work but deviates from the structure decided so far. A
  custom issue type isn't worth waiting for.
- Evidence: the team's Jira has an Inquiry sub-task under a parent (a
  question raised in PR review) and a parent-level Administration issue
  used for a decision ("Decide whether ...").

**Observations:** until settled, the question is an OPEN QUESTION on the
map; candidates resting on it stay CANDIDATE  without blocking the
rest of the effort.

## 11 · A bug with two symptoms and one root cause

**Facts:** production shows the wrong active-hold count on the Holds page,
and Export CSV includes released holds. Both come from
`ACTIVE_HOLD_VIEW` not filtering rows with a `RELEASED_DATE`. Fixing the
view fixes both (SQL 3h plus checking both).

**Answer:** two bugs, one per symptom: that's how a tester logs them and
how the team finds them later. When a session knows the shared root cause:
- The first bug (the symptom whose fix is verified most directly) names
  the root cause in Current behavior and carries the fix.
- Each other symptom's bug: `Blocked by` the first ("fixes the shared root
  cause"); Current behavior adds "Same root cause as «key»"; the
  Implementation guide says no code change is expected, verify after the
  first merges, and reopen planning if it still reproduces; its own AC for
  its own symptom; 3h minimum for verification.
(Accepted to try and tweak later.)

**Observations:**
- Bugs split by symptom, not by root cause.

## 12 · A large one-time back-end job, no UI

**Facts:** one-time cutover migration of five entity types (buildings, room
types, rooms, bookings, mappings), each a source view, mapping, and
inserts (about 6h each, 30h). Order matters (buildings before rooms
before bookings...).

**Answer:** one technical story per type, with `Blocked by` following the
order. The first unblocked type also sets up the job, unless that makes it
too large; then job setup is its own first technical story (a job that runs
once and logs completion).

**Observations:**
- The seam here is each type's back-end vertical slice (view, mapping,
  insert), not a horizontal layer.
- Shared scaffolding goes with its first user and is only extracted when
  it would push that issue over the ceiling (consistent with case 8).

## 13 · A change that spans repos

**Facts:** release-hold needs a new `HoldClient.release()` in a shared Java
library used by three apps (6h, including version bump and publishing).
The holds app uses it for case 1's release feature. Libraries have no Jira project.

**Answer:**
- Library change used by one repo for now: a technical story in that
  repo's Jira project describing the library change. A tester can't test
  it; only test criteria cover it.
- Library change planned for use in other repos too: an epic in the team's
  shared administration project (ADMIN), an ADMIN technical story for the library
  change, then a technical story per consuming repo, in that repo's own
  project, to adopt the new method.

**Observations:**
- A different repo is always a seam: the library change is its own issue.
- Multiple planned consumers make it a cross-project shape (ADMIN epic),
  which touches two earlier calls: cross-project epics were marked out of
  scope, and an effort has one home repo (ADMIN has no repo).
  Reconcile when drafting the rules.

## Check against the cases

| Case | Result |
|---|---|
| 1 baseline | rules 5, 9 |
| 2 back end hard, no service seam | rule 6, last split bullet |
| 2b service seam | rule 6 |
| 3 back end over ceiling | rule 6: job carved first |
| 4 front end hard | rule 6: unwired front end carved first |
| 5 independent requests | rule 2 |
| 6 dependent behaviors | rule 2; no extra rule for shared pieces inside one effort |
| 7 existing duplicates | rule 5 |
| 8 no reuse signal | rule 5 |
| 9 rollout to many screens | rule 3: adoption slice per place |
| 10 nobody can answer | rule 8: investigation issue |
| 11 two symptoms | rule 4 |
| 12 one-time migration | rules 2, 5: one behavior per type, scaffolding with the first |
| 13 cross-repo | rule 7, one consumer; several consumers not handled until a real case |
| Test coverage for 6 controllers | rule 3: 6 improvements |
| Pure refactor | rule 3: one improvement per place it can be applied separately; one if it can't be split |
| Config only | changes behavior (routing, schedule): a vertical slice, technical story; no behavior change: change slice, improvement |
