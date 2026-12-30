---
name: github-formats
description: The GitHub issue format for the user's personal repos - the issue file and its sections (the whole plan a pickup session follows unattended), afk and hitl with their labels, deferred issues, the unattended contract pickup works under, the markdown rules, and the review section. Read whenever writing, revising, or reading a GitHub issue for a personal repo; plan-github-issues loads it before writing every issue.
---

# github-formats

The format of every GitHub issue the planning loop releases to the user's
personal repos. Read `~/.agents/skills/issue-content/CONTENT.md` first:
what each shared section says, the criteria rules, and the shared judgment
checks. This file adds GitHub's parts.

An issue is the whole plan for one pickup session that runs unattended at
the pickup floor: every decision made, every file and test seam named,
every criterion something the model can check. Pickup builds its plan from
the sections by script, with no questions and no approval step, so a
question pickup would have to ask is a planning defect.

## The issue file

One file per issue:

```markdown
<!-- Audience: team. DRAFT or READY; deleted on release. -->
# {Title}

**Repo:** {owner/repo}

{opening}

## Blocked by
## Autonomy
## Current behavior
## Required behavior
## Technical requirements
## Acceptance criteria
## Test criteria
## Review by eye
## Read first
## Files to change
## Test seams
## No-TDD
## Steps
## Verify
## Out of scope
## Planned against

## Attachments

## Review
```

- **Title:** imperative, naming the outcome ("Archive a recipe from the
  recipe list"). It becomes the issue's title.
- **Repo:** the repo the issue's code lands in; for a hitl issue with no
  code, the effort's home repo.
- Sections appear in this order. Required: Autonomy, Required behavior,
  Acceptance criteria, Read first, Files to change, Test seams, Steps,
  Verify, Planned against. Any other section that doesn't apply is absent,
  never "N/A".
- Read first, Files to change, Test seams, and Verify write "None." when
  they have no rows: Test seams when No-TDD covers every criterion, the
  other three only in a hitl issue. "None." means there is nothing to list,
  in a hitl issue as in any other.
- `gh_release` posts the opening and the sections from Blocked by through
  Planned against as the issue's body, and the title line as its title. The
  audience comment, the Repo line, `## Attachments`, and `## Review` stay
  in the file.
- **Attachments:** a UI issue's mockup files, by filename
  (`archive-mockup.html`, `archive-mockup.png`), for the user at SIGN OFF.
  They never reach GitHub with the issue, and the posted sections never
  name them.
- Scripts find a section by its `##` heading alone; a `###` heading stays
  inside its section. `scripts/gh_tables.py` reads the plan tables by
  their header names, so a table keeps the headers shown below.

## Sections

The opening and the shared sections follow CONTENT.md, with these
additions.

**Blocked by.** One line per blocker: `- #12: what it provides`, or
`- owner/repo#12: what it provides` for an issue in another repo. Every
blocker is released before this issue is written, so each line has a real
number. `gh_release` also wires GitHub's native blocking where the repo
allows it; this section is the record either way.

**Autonomy.** `afk` alone, or one line:
`hitl — **Cannot:** {the exact action, naming the system} — **Because:** {the exact reason pickup can't}`.
See afk and hitl, below.

**Required behavior.** A UI issue's Required behavior is its whole design,
as text (issue-content's UI-SPEC.md, Text-only spec): one `###` subsection
per state frame, each with numbered parts.

**Technical requirements, Acceptance criteria, Test criteria.** Numbered
lists (`1.`), so a criterion is named by its section and number: `TR-3`,
`AC-2`, `TC-1`. A "Should still ..." criterion is an acceptance criterion,
numbered with the rest. Every criterion is one the model can check: a test
through a listed test seam, or a No-TDD check the model can run (a command,
a DOM assertion, exact text, a numeric threshold). Never a visual
adjective ("clean", "balanced", "modern", "intuitive") or anything that
needs human judgment; that goes in Review by eye.

**Review by eye** (optional). Bullets the user checks on the pull request:
taste the spec can't state. Pickup lists each bullet in the pull request
with how to reach it; the user checks them before sign-off. Never a
criterion, and never a reason for hitl.

**Read first.** The files pickup reads before changing anything, at most
the read-set limit (plan-github-issues' PARAMETERS.md):

| Path#symbol | Why |
|---|---|
| `src/recipes/service.py#archive_shopping_items` | Pattern to copy: the soft delete and its audit row |
| `src/recipes/routes.py#list_recipes` | The list endpoint the archived filter changes |

Full repo-relative paths. `#symbol` names a function, class, or heading
that appears as a word in that file; pickup checks both before starting.
Exactly one row's Why starts "Pattern to copy:" (a hitl issue needs none).

**Files to change.** Every file pickup adds, edits, or deletes, or in a
hitl issue, the user:

| Path | Change | Kind | Layer | Why |
|---|---|---|---|---|
| `migrations/0007_archived_at.sql` | add | prod | data | Adds the archived_at column |
| `src/recipes/service.py` | edit | prod | back end | `archive()` sets archived_at and archives the recipe's shopping items |
| `tests/test_archive.py` | add | test | back end | Service tests for AC-1 and TC-1 |

- Change is `add`, `edit`, or `delete`; Kind is `prod`, `test`, or `doc`.
- Layer is one of the repo's own layer names when its CLAUDE.md or
  AGENTS.md names them, otherwise `data`, `back end`, `front end`, or
  `infra`. Only prod rows count toward the production-file and layer
  limits.
- A hitl issue lists the files its steps have the user add, edit, or
  delete, and says "None." only when they touch no repo file.
- A file pickup must touch beyond this table is a recorded choice under the
  unattended contract, not a stop.
- Why says what the change does, and for a choice that isn't obvious, the
  reason (issue-content's CONTENT.md, Reasons).

**Test seams.** The public interfaces the tests drive, each with what a test
there catches and misses:

| Test seam | Criteria | Catches | Misses |
|---|---|---|---|
| `RecipeService.archive()` | AC-1, AC-3, TC-1 | the column, the shopping items, the audit row | the HTTP status and the toast |

Criteria names each criterion the seam's tests prove; Catches and Misses
are both filled. Every TR, AC, and TC appears in some Test seams or No-TDD
row's Criteria. Pickup's tests go through these seams only.

**No-TDD.** Criteria a test-first loop doesn't fit, each with the check
that proves it, or "None.":

| Criteria | Reason | Check |
|---|---|---|
| TR-2 | A migration has no behavior to test first | `alembic upgrade head && alembic downgrade -1` exits 0 |

**Steps.** A numbered list, at most the steps limit, in the layer order.
Each step ends green and names the test or check that turns green: "3. Add
`archive()` to the service; `tests/test_archive.py::test_archives_items`
passes." A hitl issue's steps are the user's, exact enough to follow
without thinking.

**Verify.** The commands pickup runs on its base before changing anything,
and again at the end:

| Name | Command | Timeout min |
|---|---|---|
| tests | `pytest -q` | 15 |
| lint | `ruff check .` | 5 |

From the repo's CLAUDE.md, AGENTS.md, or CI config. Timeout is the
writer's estimate in whole minutes, 15 by default. A hitl issue lists the
checks the model can run once the user is done, when any exist.

**Out of scope.** Bullets: work pickup might take on here but must not
(a related refactor, a neighboring file, a cleanup), each with why or where
it's planned. Behavior left out goes in Required behavior's `Not included:`
bullets (CONTENT.md).

**Planned against.** The default branch's commit when the code was read,
as a 7-40 character sha: `a1b2c3d`. Pickup compares its base with it and
waits on an issue that's gone stale, proposing a revision.

## afk and hitl

Every issue carries exactly one label, `afk` or `hitl`, matching its
Autonomy section; a deferred issue carries neither (Deferred issue).

- **afk** is the default: a pickup session completes the issue unattended.
  Every code change pickup can make is afk, and the section says `afk` with no
  justification.
- **hitl** only when a pickup session literally cannot do the work, with
  the exact action and reason: "hitl — **Cannot:** add the port forward and
  firewall rule on the OPNsense router — **Because:** the router is outside
  every repo pickup can reach, and pickup has no credential for its API."
  Risky, unclear, or needs judgment is never a reason: the grilling isn't
  finished.
- A hitl issue is a setup slice. The only files it changes are the ones
  that can't land apart from the step pickup cannot do, such as an
  encrypted secret and the manifest that lists it. Every other change is
  its own afk issue, and code that depends on the hitl issue is blocked
  by it. Writing a migration is afk;
  running it against production is hitl. Code that reads a secret is afk;
  entering the plaintext is hitl.
- Pickup gives a hitl issue an assisted run: it shows the Cannot line and
  Required behavior, helps where it can without doing the step, and on the
  user's "done" checks each acceptance criterion it can and leaves the rest
  for the user to confirm. Sign-off closes the issue.
- Issues are split so none ever needs a downgrade. A pickup that would need
  one has found a planning defect: it waits and flags the planning rule
  that let the issue through.

Labels: `afk`, `hitl`, `on-hold` (planning holds an issue while it's
rewritten; pickup never starts one), and `deferred` (an idea not yet
planned; no pickup takes it). `gh_release` creates any that are missing.

## Deferred issue

An idea no one is planning yet (planning-loop's Defer), in the home repo,
with the label `deferred` and no other planning label, no milestone, and
no Blocked by. Pickup never starts it. The body is
`~/.agents/skills/issue-content/DEFERRED.md`'s fields as `##` headings, in
its order; Known so far is left out when empty. None of this file's other
sections appear.

```markdown
# {Title}

**Labels:** deferred

## Idea
## Why it matters
## Why deferred
## Trigger
## Known so far
## Rough size
```

The title and the sections are posted; the Labels line becomes the label.
An effort that adopts it swaps `deferred` for `on-hold`; from then on it is
a reserved number, rewritten whole as this file's issue.

## The unattended contract

How pickup handles what an issue leaves open. Issues never repeat it.

**Proceed** with a recorded choice when it stays inside the binding
sections (Required behavior, Technical requirements, Acceptance criteria,
Test criteria), the layers Files to change lists, and the limits. Pick by,
in order:

1. the issue's pattern-to-copy row;
2. the nearest existing code in the same layer;
3. the shared and personal rulesets, then the repo's CLAUDE.md or
   AGENTS.md and its ADRs;
4. the simplest option that meets the criteria.

Pickup records each choice with its run and in the pull request's
Deviations section. A file outside Files to change is a choice, not a
stop.

**Wait and flag the planning rule** that let the issue through when the run
would contradict a binding section or an ADR, touch a layer Files to change
doesn't list, go over a limit (read set, production files, layers, test
seams, steps), change behavior Required behavior doesn't describe, do
something it literally cannot (hitl), or take an irreversible action
outside its worktree. The run waits for the user and resumes with the same
command once the issue is revised or the question answered. No issue
carries its own "stop if" lines: one that needs them is under-decided and
goes back to planning.

## Markdown rules

- GitHub-flavored markdown. The plan sections, Read first through Verify,
  are tables, as above.
- Technical requirements and the criteria are numbered lists; other lists
  are bullets.
- No placeholders (`{...}`, TBD), strikethrough, or "updated" markers: a
  change rewrites the issue as if it had been planned that way.
- Full repo-relative paths in tables, in backticks.
- Other issues are named by number only (`#12`, `owner/repo#12`).

## Review (DRAFT only)

The last section of a DRAFT; removed at sign-off, so a READY file never
contains it. In this order, omitting empty parts (Judgment evidence is
never empty):

```markdown
## Review

Breakdown: {one line, e.g. "One issue: one behavior, r9 c4/2 t2 s5, no reuse found (rules 2, 5)."}
Written in the main session.
Cold read: {pass, failed, or not cold, questions, assumptions, model; written by the cold read's check, never by the writer}
- Failed: {a failure, when the cold read failed}
  - Fixed: {the writer's one-line fix}
- {a flag from the cold read}

### Ungrilled required behavior
- {behavior added from code or convention; regression touchpoints}

### Unbacked choices
- No precedent: chose {X} over {Y} because {Z}.

### Justify deviations
- {rule ID: the deviation and its reason}

### ADR candidates
- D{n}: {decision}

### Stricter than needed?
- {a technical requirement that may be stricter than needed}

### Backed details
- {detail}: {ruleset ID, CLAUDE.md or AGENTS.md line, ADR, or precedent file}

### Judgment evidence
- J{n}: {a quote from this issue, a file path, or a D/R/Q/ruleset ID} | n/a: {why, and where that shows}
```

"Written in the main session." appears only when no writer agent ran. When
the repo names no layers, Backed details says so: "Layers: data, back end,
front end, infra (the repo names none)".

## Reviewing against an issue

`REVIEW-SCOPE.md` says what an issue holds a change to when it is
reviewed: the whole issue, its binding sections, and how a departure from
the planned approach is judged. pickup-github-issue hands review-checks
`scripts/gh_review_scope.py`, which reads the issue into the brief's Issue
section and its criteria rows; review-github-pr hands it to review-loop.
`scripts/gh_threads.py` reads a pull request's comment threads for both.
Not needed when writing an issue.
