<!-- Audience: agent + human. Terms skills in more than one bucket share. -->
# Glossary: shared skills

Terms the shared skills define for every bucket: the people a skill
serves; grilling, domain-modeling, and tdd; the planning loop and its libraries (planning-loop, code-breakdown,
issue-content); the rulesets; review-checks and PR reviews (review-loop);
pickups (pickup-loop); and debugging (debug-loop): a bug's diagnosis and
root cause.

## Terms

### People

**USER**:
The person running a skill: who answers its questions, approves its gates,
and signs off its work. Skill text says "the user" or "you".
_Avoid_: lead, developer, owner

**MAINTAINER**:
The person who adopts rules into a **RULESET**: approves draft rules,
adopts them one by one, and decides which candidates are dropped or belong
in a linter.
_Avoid_: lead, owner

### Decisions

**ADR TEST**:
The three-part gate a decision must fully pass to earn an ADR: hard to
reverse AND surprising without context AND a real trade-off. All three, or no
ADR.

**ARCHITECTURAL DECISION**:
A technical choice that passes the ADR test (hard to reverse, surprising
without context, a real trade-off) and that no rule in the
**CONNECTOR**'s rulesets or codebase precedent settles. The only kind of
technical question GRILL brings to the user.

### Testing

**TEST SEAM**:
A public interface a test drives to check behavior: an endpoint, a service
method, a component's inputs and outputs. Agreed before any test is written,
each with what a test there catches and what it misses. Always written in
full; a bare "seam" is the breakdown term **SEAM**.
_Avoid_: seam (alone)

### Bugs

**DIAGNOSIS**:
An effort's `attachments/DIAGNOSIS.md`, written by a debug connector: the
problem statement, the reproduction, the **HYPOTHESIS LEDGER**, the user's
observations, and the user's confirmation of the **ROOT CAUSE**. Kept with
the effort, never released.
_Avoid_: investigation log

**HYPOTHESIS LEDGER**:
The **DIAGNOSIS**'s record of every suspected mechanism: its falsifier
(the result that would kill it), the check run, the result, and its state
(under test, killed, survived, or rejected by the user). One is under test
at a time; a killed one is never re-tested. It carries across sessions.

**ROOT CAUSE**:
The mechanism behind a bug, confirmed by the user: demonstrated (it explains
every symptom, and a discriminating check came back positive, ideally a
reproduction failing for the predicted reason), or from evidence alone and
labeled "evidence only, not reproduced". A ticket carries it as Current
behavior's Root cause part; the Jira pickups refuse a Bug without one.
_Avoid_: cause (alone), suspected cause

### Planning: the loop

**PLANNING LOOP**:
The fixed rule table `planning-loop` runs for every **EFFORT**: at each
**CHECKPOINT**, derive the effort's state from its **EFFORT MAP** and take
the first rule whose condition holds: RECONCILE, CHART, RELEASE, SIGN OFF,
WRITE, GRILL, CLARIFY, GAP CHECK, WAITING, PLANNED, CLOSE. Each rule acts
only on facts recorded on the map; when none applies, the session reports
and stops. Its **INVARIANT**s never change per **CONNECTOR**.

**CONNECTOR**:
A skill the user invokes that runs a shared loop, the **PLANNING LOOP**,
the pickup loop, the review loop, or the debug loop, for one tracker or target by filling
its **SLOT**s in its `connector.json`. It lives in its bucket; the loop never names it.
_Avoid_: adapter, plugin, wrapper

**SLOT**:
A named place in a shared loop a **CONNECTOR** fills, listed in the loop's
contract. Required or optional. In the **PLANNING LOOP**: what its
**TICKET** is, breakdown, which questions GRILL may ask, write and lint,
release, verify, intake sources, coverage checklist. In the pickup loop:
intake, scope, approach, branch, stops, finish, sign-off, and the rest.
In the review loop: the PR URL and folder, the archive root, setup, inbox,
fetch, gone, skip rules, scope, facts, hygiene, and wording. In the debug
loop: intake, the planning connector, stack notes, route, evidence
sources, reply, and wording.

**INVARIANT**:
A part of the **PLANNING LOOP** no **CONNECTOR** may bend: rule order and
pick, map facts only, state changes through `effort_map`, RECONCILE first,
SIGN OFF by the user before release, save and check at every checkpoint,
one question at a time, append-only decisions, and the writer and the
**COLD READ**'s reader reading no effort file beyond the ones they're given.

**BEND**:
A **CONNECTOR**'s declared change to a non-**INVARIANT** default, with a
one-line reason: **waive** (doesn't apply), **replace** (its own version),
or **hook** (an added check at a named point). Shown when its rule runs.
A bend two connectors share moves into the loop.
_Avoid_: override, exception

**CHECKPOINT**:
The moment after every planning action when the effort's files are brought
up to date and the next action is chosen. Stopping is safe at any
checkpoint.

**RECONCILE**:
The highest-priority action: apply new information that makes the effort map
untrue (a new requirement, a changed decision, moved scope, changed code, or
a **TARGET EDIT**) and trace its ripple through the **TICKET**s that rest on
what changed.

**CHART**:
The action taken when an effort has no map yet: name the destination and
**EFFORT SLUG**, survey breadth-first for open questions, unknowns, and
out-of-scope edges, sketch **CANDIDATE**s where seams are visible, and write
the map. Sets the first boundaries, not permanent ones.

**GAP CHECK**:
The loop rule that runs the second **COVERAGE CHECKLIST** pass and the
lifecycle, actor, and neighbor sweeps over anything added since CHART;
applies when no planner questions or unknowns remain and no gap check is
recorded since the latest requirement or ticket was added.

**WAITING**:
The loop rule taken when every open question is **ANSWERED BY** someone
other than the planner and no **CANDIDATE** can move: list what's waiting on
whom and which candidates each blocks, note a stale answerer list,
and stop. In a pickup, the stage a run enters when a question needs the
user; the same command resumes it.

**QUESTIONS-ONLY SESSION**:
A planning session where the planner answers questions but doesn't write,
review, or release tickets; the loop offers only the rules that need no
ticket work.

**BATCH SESSION**:
A planning session where the planner picks a set of independent candidates
and their writers run at the same time, 3 by default and at most 5; drafts
wait for SIGN OFF until the batch's writers have reported.

**REVISION**:
A whole rewrite of a **RELEASED** **TICKET**'s description, written as if
planned that way from the start and released by replacing the description
whole. RECONCILE produces one when the ticket isn't started; a change to
started work is a new **CANDIDATE** instead.
_Avoid_: patch

**FINGERPRINT**:
One short hash per part of a **RELEASED** **TICKET** (its title, opening,
each section, and each sub-task type) as the target held it when it was
last recorded, kept on the **EFFORT MAP**. It says which parts changed
without storing the text.
_Avoid_: checksum, snapshot

**TARGET EDIT**:
A change someone made to a **RELEASED** **TICKET** at the target, found
because its **FINGERPRINT** no longer matches. RECONCILE asks the planner
which kind it is (a changed decision, a new requirement, moved scope, or
cosmetic) and applies it as that kind.

**COLD READ**:
The **PLANNING LOOP** step between the writer's checks and DRAFT: a fresh
agent at the **PICKUP FLOOR**, reading only the **TICKET** and the repo,
reports each question it would ask, each assumption a developer could
plausibly make the other way, and the plan it would follow. It runs once
per writing, and again after a SIGN OFF feedback round that changes a
binding section or a section the **CONNECTOR**'s cold_read matches; its
failures go to one writer fix, which the planner checks at SIGN OFF. A
**CONNECTOR** fills it or waives it.
_Avoid_: dry run, review

**PICKUP FLOOR**:
The weakest model and effort a **TICKET** must work for, set once in the
`cold-reader` agent file. The **COLD READ** runs at it; pickup runs on the
user's model, the floor or better.
_Avoid_: pickup model, target model

### Planning: efforts

**EFFORT**:
One desired change being planned, from loose idea until every **TICKET**
it needs is released. A small effort may be planned and released in a
single session; a large one stays open across many.

**EFFORT MAP**:
The persistent, human-readable record of one **EFFORT**: its destination,
decisions made, open questions, in-scope work not yet clear enough to
specify, what's out of scope, and the **TICKET**s it has produced with
their ids at the target.

**EFFORT SLUG**:
An **EFFORT**'s permanent name, `NNN-<name>`: a per-repo sequential number
plus two to four words naming its destination. Never renamed; any ticket id
the effort has produced also resolves to it.

**OPEN QUESTION**:
A business question on an **EFFORT MAP** stated precisely enough to answer,
even if its answer must wait on another open question. Names the
**CANDIDATE**s waiting on it and who it's **ANSWERED BY**; once answered, it
becomes a dated decision.

**ANSWERED BY**:
Who answers an **OPEN QUESTION**: the planner by default, another answerer
the **CONNECTOR** names, or a developer it's handed to as a ticket.
Changed only by the planner's reply.

**INTERIM DECISION**:
A decision made to keep work moving while its **OPEN QUESTION** waits on
someone outside the session; the answer confirms or supersedes it.

**RELATED REPOS**:
A repo's approved list of other repos that matter to it, each with how it
relates, what to consult it for (requirements and behavior, input cases and
states, code patterns, change impact), and optionally what not to use it
for. Kept in `.claude/context/RELATED-REPOS.md`.

**PLANNING RULE**:
An approved rule that adds a check or step to planning in one place: an
effort rule (the **EFFORT MAP**'s Planning rules section, ending with the
effort) or a repo rule (`.claude/context/PLANNING-RULES.md`). Never
overrides the skill. Not part of a ruleset, which governs code.

**UNKNOWN**:
An in-scope area of an **EFFORT** that can't yet be phrased as a precise
question. Coarser than an **OPEN QUESTION**; it graduates into open questions
or candidates once earlier decisions make it specifiable. The test is whether
the question can be stated precisely now, not whether it can be answered now.
_Avoid_: fog, gap, not yet specified

**OUT OF SCOPE**:
Work deliberately excluded from an **EFFORT**, recorded with a one-line
reason. Never graduates on its own; it returns only when a decision redraws
the effort's destination.

**FUTURE IDEA**:
An **OUT OF SCOPE** entry the planner marks as worth doing later, with why
it was deferred and what would trigger it. The planner may defer it at any
time, releasing it as a **DEFERRED ISSUE**; at close, each one not yet
deferred is deferred or dropped.

**DEFERRED ISSUE**:
An idea released to a **CONNECTOR**'s target as a summarized issue marked
deferred, so no one plans or starts it until an **EFFORT** adopts it; its
id then becomes a reserved id. It comes from a **FUTURE IDEA** or from an
idea raised outside any effort, and says what the idea is, why it matters,
why it was deferred, its trigger, what's known, a rough size, and where it
came from.
_Avoid_: backlog item, parked issue, placeholder

### Planning: tickets

A **TICKET** moves CANDIDATE, then DRAFT, then READY, then RELEASED on its
**EFFORT MAP**. Every state is recorded; none is derived.

**TICKET**:
One unit of work an **EFFORT** plans. It moves CANDIDATE, DRAFT, READY,
RELEASED on the **EFFORT MAP** and is released to its **CONNECTOR**'s
target. Each connector names its ticket: an issue in a tracker, a playbook
step, a chapter outline.
_Avoid_: piece, unit, work item, deliverable

**CANDIDATE**:
A **TICKET** identified in an effort's breakdown, with a title, a one-line
goal, and its blockers, but not yet written. It stays here until every
decision it depends on is made and every blocker is **RELEASED**, so
its draft can use real ids.

**DRAFT**:
A **TICKET** written to its format, carrying a `## Review` section
and awaiting the user's sign-off.

**READY**:
A **DRAFT** the user has signed off: the review section is stripped and the
file can be released right now, as is.

**RELEASED**:
A **TICKET** the user has released to its **CONNECTOR**'s target, verified,
with its id recorded on the effort map. From here the target is the source
of truth; the map never tracks its status.

### Planning: breakdown

**BEHAVIOR**:
One thing a user or the system can observably do or show, with all its
**STATE**s. Each behavior becomes its own vertical **SLICE**.
_Avoid_: capability

**STATE**:
One outcome of a **BEHAVIOR**: success, failure, empty, or permission.
Confirmed by acceptance and test criteria.

**SEAM**:
A boundary in the code where the part behind it can be built and tested
before the part in front of it exists: an entry point or a service in the
back end, a component in the front end, or another repo.

**SLICE**:
One **TICKET**'s worth of work, of exactly one kind: vertical (one
behavior through every layer it needs), seam (carved off behind a
**SEAM**), foundation (a shared piece), adoption (one existing **PLACE**
moved onto a foundation), change (no behavior change at one place), fix
(one production symptom), or setup (one piece of infrastructure with no
code: a repo, a build plan, a deploy target).

**PLACE**:
The smallest independently testable spot a change lands: a screen, an
endpoint, a job.

**FEATURE**:
A named group of related **BEHAVIOR**s. Naming and grouping only; it never
changes how many tickets there are, and it never becomes an object at the
target (the effort's one container, if any, holds all its tickets).

**COVERAGE CHECKLIST**:
The list of easily forgotten requirement areas (roles and permissions,
notifications, deployment and config, plus whatever a **CONNECTOR** or a
later gap adds). Asked
as behavior questions when an effort is charted and again at **GAP
CHECK**; every area gets an answer on the **EFFORT MAP**.

### Rulesets

**RULESET**:
A library of code and test rules by stack layer, one file per layer, in one
rule format with one ID space across every ruleset, so a rule keeps its ID
when it moves between them. `shared-ruleset` holds the rules for every
repo; a bucket may add its own for its repos. A planning **CONNECTOR**
loads the rulesets it lists when a **TICKET** is written; a review loads
the rulesets its skill names, `shared-ruleset` first.
_Avoid_: standards doc, style guide

**RULE STATUS**:
Whether a ruleset rule is in force: `draft` (being refined by the **MAINTAINER**;
planning follows it, but nobody is held to it) or `adopted` (expected
wherever its **RULESET** applies). Only the **MAINTAINER** adopts.

**RULE STRENGTH**:
How a rule may be broken: `always` (never; breaking it is an
**ARCHITECTURAL DECISION**) or `justify` (allowed when the reason is
written down and reviewed).

### Review

**REVIEW BRIEF**:
The one file a review reads: the issue, the criteria rows, the rules for the
layers touched, the categories, repo docs, earlier reviews, and the diff.
Built by script, for a pull request or a local change.
_Avoid_: brief (alone), when the kind matters

**PRE-REVIEW BRIEF**:
A **REVIEW BRIEF** with no diff, built before any code exists, so the
implementer reads the criteria and rules the review will hold the code to.

**SCOPE FILE**:
A tracker's rules for what an issue holds a reviewed change to: which parts
a key selects, which sections are planned criteria, and the planned
approach. It lives in the tracker's format skill, with the scope module
that reads the issue for the **REVIEW BRIEF**; the reviewing skill names
both.
_Avoid_: scope (alone), review scope

**REVIEW GUIDE**:
The self-contained HTML page for one pull request, rendered by script from
the review's review.json and threads.json: what the PR is for, criteria
coverage, every changed line, findings with suggested comments, and every
comment thread's **THREAD VERDICT**. Read by a reviewer or by the author;
it never posts.
_Avoid_: report, review page

**PR BUNDLE**:
A pull request's bundle.json, the only PR input the review loop reads: its
metadata, changed files with hunks, and its threads in one shape for every
tracker, written from the **CONNECTOR**'s fetch, with the linked issue
passed through for the scope module.
_Avoid_: PR data, pr.json

**THREAD VERDICT**:
Where one existing comment thread on a pull request stands against the
current code: open, addressed, preference, or question, with the rules it
concerns and where it landed. Written in threads.json; the thread's own
open or resolved state doesn't decide it.
_Avoid_: thread status

### Implementation: pickups

**PICKUP RECORD**:
The folder that holds everything about one pickup of one issue: its
state, the **APPROACH**, the implementer's trace, each review round's
**REVIEW BRIEF**, findings, and routing, and PICKUP.md, the one file the user
reads. Outlives the worktree.

**APPROACH**:
The plan for one pickup, set before any code: what changes, the files and
layers, the **TEST SEAM**s, the checks that replace TDD where it doesn't
apply, the verify commands, the docs, and the worktree base. A connector
that grills shows it for the user's single "go"; one that builds it from
the issue by script has no gate.
_Avoid_: implementation brief, plan, gate brief

**CLAIMED-DONE**:
A pickup's claim that review is clean and verify is green, awaiting the
user's feedback or **SIGN-OFF**.
_Avoid_: done

**SIGN-OFF**:
The user's explicit word that ends a pickup. Nothing else counts: not a
clean review, not an approving pull request review. Not the planning
loop's SIGN OFF rule, the planner's verdict on a DRAFT.
_Avoid_: approval

**BASE RED**:
Verify failing on the untouched base, before any change; the pickup waits,
so the failure is never blamed on the change.
