<!-- Audience: agent + human. Terms the work skills share. Runtime copies (jira-formats Statuses, firstmate_issue) change only with their entry here. -->
# Glossary: work skills

The vocabulary of the work planning, implementation, and review skills: the
team's Jira structure and statuses, the team board's flags, the Jira
connector's own planning terms, and the team ruleset. Effort, ticket, planning loop, breakdown,
ruleset, review brief, and pickup terms are shared:
`skills/shared/GLOSSARY.md`.

## Terms

### Work planning: Jira structure

**JIRA PROJECT**:
The Jira container for one application and its codebase. Holds the team's
**EPIC**s and **PARENT ISSUE**s for that application.

**EPIC**:
The Jira issue type that groups the **PARENT ISSUE**s of one **EFFORT**,
usually within one **JIRA PROJECT**. An effort gets one epic once it has two
or more parent issues, and never more than one; an epic holding a single
parent issue has no value, so small changes go without one.

**PARENT ISSUE**:
A **USER STORY**, **TECHNICAL STORY**, **IMPROVEMENT**, or **BUG**: a testable
unit of work whose completion is proven by its **ACCEPTANCE CRITERION**
sub-tasks. Optionally broken into **TECHNICAL TASK**s. Sits under an
**EPIC** only when it belongs to a group of related parent issues. The Jira
connector's **TICKET**.

**USER STORY**:
A **PARENT ISSUE** whose completed result is a visible change in the UI the
user interacts with; titled in the "As a(n) {role}, I can..." form. It is the
complete **VERTICAL SLICE** of every change needed for the desired behavior.

**TECHNICAL STORY**:
A **PARENT ISSUE** whose changes have no visible or behavioral effect in a UI
the user interacts with: back end, SQL, or infrastructure work that is still
independently testable.

**IMPROVEMENT**:
A **PARENT ISSUE** that changes how something is implemented or presented
without changing what it does: no new capability, no changed business rule or
data outcome (a label rewording, extracting a shared service). Its acceptance
criteria verify that existing behavior is preserved or that the presentation
changed as described. Usually smaller than a story, but size is not the rule.

**BUG**:
A **PARENT ISSUE** correcting incorrect behavior observable in production:
the parent issue that was meant to implement the behavior correctly has
already been deployed. debug-jira-issue diagnoses one; plan-jira-issues
writes it from the confirmed **ROOT CAUSE**.
_Avoid_: defect (see **DEFECT**)

**DEFECT**:
A Jira sub-task recording incorrect behavior that is not observable in
production: either a parent issue's **ACCEPTANCE CRITERION** proves untrue
during testing, or a not-yet-deployed parent issue's change broke existing
behavior. Lives under the responsible, undeployed parent issue.
debug-jira-issue diagnoses one and writes it itself, from jira-formats'
Defect template; it never goes through planning.
_Avoid_: bug (see **BUG**)

**SUB-TASK**:
The Jira level below a **PARENT ISSUE**. Every sub-task is one of three
types: **ACCEPTANCE CRITERION**, **TECHNICAL TASK**, or **DEFECT**.

**ACCEPTANCE CRITERION**:
One "Should..." or "Should not..." statement of a behavior that proves a
**PARENT ISSUE** is complete and that someone can observe on a deployed
build without reading code (through the UI, a database query, or an
endpoint call). Each one becomes its own Jira sub-task. The set on a parent
must be comprehensive: together with its **TEST CRITERION**s they define
done.

**TEST CRITERION**:
A "Should..." statement of a behavior that only an automated test can show.
Lives in the parent issue's description, not as a sub-task, and doesn't
dictate the kind of test.

**TECHNICAL TASK**:
An optional sub-task that lets a developer complete a **PARENT ISSUE**
incrementally, so a large parent doesn't become one diff too big to review
and understand. Carries no acceptance criteria of its own.
_Avoid_: technical sub-task

### Work planning: Jira statuses

The statuses a **PARENT ISSUE** moves through in the team's Jira. Planning
skills read them (never set them) to decide what they may change.

**IN PLANNING**:
The status of a **PARENT ISSUE** whose key exists but whose description isn't
final. Planning owns it and no developer starts it. Covers a reserved key (an
issue created to hold a key before its draft is written), an issue pulled back
for a revision, together with its **TECHNICAL TASK**s, and a **DEFERRED
ISSUE** (label `deferred`), which no effort owns until one adopts it. Anyone
who writes issues may use it, so a skill treats an
In Planning issue as its own only when its effort map lists the key. It leaves
this status when the signed-off description is pasted and the issue moves to
**READY FOR DEVELOPMENT**.
_Avoid_: backlog, draft (in Jira)

**READY FOR DEVELOPMENT**:
The status of a **PARENT ISSUE** (or **TECHNICAL TASK**) whose description is
final and released to the team; any developer may pick it up. Planning may pull
a parent issue back to **IN PLANNING** for a revision only while it isn't
**STARTED**.
_Avoid_: ready, released (in Jira; RELEASED is the effort map's state)

**STARTED**:
A **PARENT ISSUE** is started when it or any of its **TECHNICAL TASK**s is in
a status past **READY FOR DEVELOPMENT** (In Progress, In Review, Ready For
Testing, In Testing, Resolved). A parent with technical tasks moves to In
Progress with its first task, to In Review when its last task reaches In
Review, and to Ready For Testing once every task is past In Review; its status
can lag (see **OUT OF STEP**), so the parent's status alone doesn't decide it. A started issue is never revised; a change to it
becomes a new issue for the difference.

**RESOLVED**:
The status of an issue whose work is finished and accepted; the only done
status. CLOSE treats an effort as done when every issue on its map is
Resolved. (Planning acts only on whether an issue is **STARTED**; the team
board times each status before Resolved, see **STALLED**.)

### Team board

What the team-board page flags.

**STALLED**:
A timed issue that has sat in its status longer than that status's limit (24
working hours by default; weekdays only), counted from its latest entry into
the status. A parent with technical tasks also stalls when every task is past
In Review and the parent hasn't reached Ready For Testing within the limit.
The team board lists stalled issues under Needs attention, with who owns the
next move: the developer (In Progress), the reviewer (In Review), or the
tester (Ready For Testing, In Testing).
_Avoid_: stale, overdue

**OUT OF STEP**:
A **PARENT ISSUE** whose status disagrees with its **TECHNICAL TASK**s, in one
of two kinds: its status lags them (earlier than **STARTED**'s parent rule
expects), or a task was added after it started (an unstarted task under a
started parent, or an open task under a Resolved parent; the fix is a new
issue). Cleanup, not stuck work: the team board lists it apart from
**STALLED** issues.

**TESTS ON ITS OWN**:
A **TECHNICAL TASK** whose `*Criteria met:*` names at least one parent
**ACCEPTANCE CRITERION** (a bullet that is neither `none yet` nor a `Test:`
line), and every **DEFECT**. A tester tests it after review; any other
technical task waits in Ready For Testing for its parent.

### Work planning: the Jira connector

**CUSTOMER QUESTION**:
An **OPEN QUESTION** **ANSWERED BY** the customer group, the business people
the **EFFORT** serves. A designation on the open question, not a separate list.

**INVESTIGATION**:
A parent-level issue for an **OPEN QUESTION** **ANSWERED BY** a developer:
the question, what the answer must cover, one acceptance criterion (the
answer and its evidence are written on the issue), and a 3h or 6h timebox.
Released before the **CANDIDATE**s waiting on it.

### Work planning: team ruleset

**TEAM RULESET**:
The work bucket's **RULESET**: team-wide rules for work repos, curated from
best practices, team standards, and existing implementation. Its adopted
rules and adopted `shared-ruleset` rules are team expectations.
Repo-specific patterns aren't rules; they're read from the code.
_Avoid_: standards doc, style guide

### Breakdown principle

**VERTICAL SLICE**:
A unit of work that cuts through all layers end-to-end, so it is
exercisable and testable on its own; a **PARENT ISSUE** is one vertical
slice (jira-formats' parent-issue rule). Horizontal slicing, splitting by
layer or by like-kind work, is the anti-pattern.
