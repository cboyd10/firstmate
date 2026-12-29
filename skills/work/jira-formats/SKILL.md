---
name: jira-formats
description: The team's Jira issue formats — issue types, the one parent issue layout and its section rules, acceptance and test criteria, technical task and defect sub-tasks, setup and investigation variants, epics, deferred issues, estimates, and Jira wiki markup rules. Read whenever writing, revising, or proposing Jira issues; plan-jira-issues loads it before writing every issue.
---

# jira-formats

The formats the team's issues are written in. Read
`~/.agents/skills/issue-content/CONTENT.md` first: what each description
section says, the criteria rules, and the shared judgment checks. This file
adds the team's and Jira's parts. Every issue is written at junior
depth: a junior developer can implement it from the issue text plus the repo,
and the user can verify every technical detail at review. Nothing records an
assignee tier.

## Issue types

| Type | Level | Use |
|---|---|---|
| Epic | top | groups every parent issue of one effort with two or more parent issues |
| User story | parent | a behavior that changes the UI. Title: `As a(n) {role}, I can {capability}` |
| Technical story | parent | a behavior with no UI change, a seam or foundation piece, a setup slice, or an investigation. Title: imperative |
| Improvement | parent | changes how something is implemented or presented without changing what it does, whatever its size (a UI label rewording is one). Title: imperative |
| Bug | parent | incorrect behavior observable in production. Title: imperative, naming what is fixed |
| Acceptance criterion | sub-task | one per acceptance criterion bullet; its title is the bullet |
| Technical task | sub-task | one step of a parent's implementation |
| Defect | sub-task | under the undeployed parent responsible: a failed acceptance criterion in testing, or breakage from an undeployed change. Layout in Defect below |

## Formatting rules (all issue types)

- **ASCII only.** Never arrows, em dashes, or smart quotes; Jira renders them
  as `?`. Use words (`to`, `then`, `via`) and ` - `.
- Description content is Jira wiki markup, never Markdown.
- `*text*` for bold: UI elements, menu items, routes, endpoint paths.
- `{{text}}` for monospace: code identifiers, DB objects, naming
  conventions. `{placeholder}` parts are fine inside `{{}}` unless they
  contain `.` or another `{...}` Jira would parse as a macro.
- **Never put `{...}` inside a `*...*` or `{{...}}` span.** Use colon style
  for path parameters (`*GET /api/holds/:id*`, `{{/holds/:id}}`). When the
  curly form is required (Spring placeholders), use a `{code}` block.
- **Escape emoticon text.** Jira renders some parenthesized text as an emoticon,
  even inside `{{...}}`: `(*)`, `(y)`, `(n)`, `(i)`, `(x)`, `(!)`, `(?)`, `(/)`,
  `(on)`, `(off)`. Put a backslash before the first character inside the
  parentheses: `{{SELECT COUNT(\*) FROM ...}}`. Text in `{code}` blocks needs
  no escaping.
- Code blocks: `{code:lang}` alone on its line, the code, `{code}` alone on
  its line. Always a language: `java`, `sql`, `yaml`, `javascript`, `js`,
  `json`, `xml`, `bash`, `sh`, `groovy`, `html`, `css`, `python`. TypeScript
  goes in `{code:javascript}` (this Jira has no typescript).
- Description headings use `h3.`, never `###`.
- Other issues are named by Jira key only. No strikethrough: a change
  rewrites the issue as if planned that way.
- Files: the Implementation guide's *Read these first* list and each code
  block's first-line comment give the full repo-relative path in `{{...}}`
  (`{{holds-api/src/main/java/com/example/holds/HoldService.java}}`), so a
  junior can open the file or knows where to create it. Everywhere else, name
  the file alone (`{{HoldService.java}}`); add its parent folder only when two
  files the issue names share a name.

## The issue file

One file per parent issue. Sub-tasks live inside it.

```markdown
<!-- Audience: team. DRAFT or READY; deleted on release. -->
# {Title}

**Issue Type:** {User Story | Technical Story | Improvement | Bug}

**Original Estimate:** {hours}

## Description

{opening}

h3. Blocked by
h3. Current behavior
h3. Required behavior
h3. Technical requirements
h3. Implementation guide
h3. Test criteria
h3. Manual testing setup

## Acceptance Criteria

* Should ...

## Sub-tasks

### 1. {Technical task title}
...

## Attachments

* {filename}: {what it shows}

## Review
...
```

Sections that don't apply are omitted, never "N/A". Type-specific content
goes inside a section, never as a new section.
The team relies on Blocked by, not Jira links, to tell a developer to skip
a blocked issue.

## Description sections

In the template's order. The opening and every section issue-content's
CONTENT.md names follow its rules there, with one addition:

**h3. Technical requirements** also carries a `Deployment:` line, only when
the deploy needs anything non-standard.

These two sections are Jira's own:

**h3. Implementation guide.** The junior-depth path: a *Read these first* list of the files to read, each
by full repo-relative path, the
pattern to copy and why, pseudo-code per layer in `{code:lang}` blocks, then
the tests (below).
One code block per file. Each block's first line is a comment with the
file's full repo-relative path, in that language's comment style; for a
format with no comments (JSON), the sentence just before the block names
the path. A one-line reason for each non-obvious choice (issue-content's
CONTENT.md, Reasons), and a choice no source settles is written here as
settled (CONTENT.md, No-source choices). Follows
the ruleset without citing it. Front end: the model with sample JSON, HTML
(global classes, `data-testid` values), SCSS naming each block's file (design
tokens only), and TypeScript, whenever front-end code changes. Tests: name
each new or changed test by the behavior it proves, with the existing test
whose setup to copy. Add comment pseudo-code for a test's steps and
assertions only where a junior would otherwise stop and ask: a tricky or
non-obvious test, or a new kind of test with no pattern in the repo to
copy. Never a runnable test body or a run command, except a Bug's
reproduction test (issue-content's CONTENT.md, Test criteria), given whole
in its own block. Developers may
deviate from this section when every requirement and criterion still holds,
explaining why in the PR.

**h3. Manual testing setup.** Numbered steps a person follows to stage the
acceptance criteria scenarios: seed SQL, the account or role, flags, an
endpoint call when there's no UI. Every mockup frame that can be staged by
hand has steps here. Only when setup isn't obvious.

## Acceptance criteria for the tester

Acceptance criteria are written for the tester, who deploys a build after
the parent issue is done, stages scenarios by changing data, and checks the
UI, the database state, or an endpoint's response. issue-content's rules
apply, plus:

- A bulleted list under `## Acceptance Criteria`.
- Plain text only, no markup: each bullet becomes the title of an acceptance
  criterion sub-task.
- The tester forces a failed request the UI handles by blocking
  the request's URL in the browser's developer tools (*Network* tab, *Block
  request URL*), and Manual testing setup gives those steps.
- Manual testing setup points the other way: each step or seed row that
  stages a criterion names it word for word, in the step text or a SQL
  comment beside the row.

## Technical tasks

A parent whose raw estimate (see Estimates) is 6h or less has no technical
tasks. Above 6h, it splits into technical tasks under `## Sub-tasks`,
numbered within the parent, in layer order (SQL, back end, front end). Each
is 3h or 6h; the parent is the sum of its tasks.

```markdown
### {n}. {Title stating the outcome, not the activity or layer}

**Original Estimate:** {3 | 6}

*Blocked by:* {earlier tasks by number, other issues by key; omit if none}

{Opening: what this piece delivers toward the parent, and why it's a separate step.}

*Current behavior:* {where the previous task leaves the app}

*Required behavior:*
* {this task's slice of the parent's behavior}
* Not included: {what the next task does, naming it}

*Implementation guide:* {pointers to parts of the parent's guide; no repeated detail; when the guide has moved (Over Jira's limits), this task's code blocks and tests}

*Criteria met:*
* {parent criteria this task first makes true, word for word; test criteria prefixed "Test:"}

*Merge check:* {how the developer shows this task works when merged alone}
```

- Every parent acceptance and test criterion is assigned to exactly one task:
  the one after which it first becomes true. A task that makes nothing true
  yet says `none yet` and relies on its Merge check.
- Test criteria are written by the task that owns them.
- Business rules live only in the parent.

**Over Jira's limits.** Every description (the parent's and each
technical task's) is 30,000 characters at most, and every summary (the
title, each acceptance criterion, and each technical task title) is 255
at most. A parent whose description would be over 30,000 characters moves
its Implementation guide into its technical tasks: the parent's
h3. Implementation guide keeps the *Read these first* list and the pattern
to copy, and each code block and test moves, whole, into the task that
first changes its file or owns its test criterion. A later task that
changes the same file points to that block.

## Defect

A Defect is written from a confirmed diagnosis and pasted as a sub-task
under the undeployed parent responsible. It never goes through planning:
it corrects work already planned.

```markdown
**Summary:** {imperative, naming what is fixed}

**Original Estimate:** {3 | 6}

*Current behavior:*
# {step to reproduce}
# {step}
{the actual behavior}

*Root cause:* {the mechanism, with file:line citations, and the evidence; "evidence only, not reproduced" when it wasn't}

*Fails:* {the parent's acceptance criterion, word for word, or the existing behavior the parent's change broke}

*Regression test:*
{code:lang}
// {full repo-relative path}
{the reproduction test, whole}
{code}
```

- Formatting rules apply (ASCII only, wiki markup).
- The estimate uses Estimates' parts: Implement, Tests (the regression
  test), Verify, and a Manual check of the failed criterion. Over 6h raw,
  the fix is a Bug or a new parent issue, not a Defect.
- Omit *Regression test:* when the cause is evidence only.

## Variants

**Setup slice** (technical story; one piece of infrastructure with no code):
acceptance criteria are checks anyone can see ("Should start a Bamboo build
that passes when master is pushed"; "Should show a running pod in the app's
OpenShift project"). No test criteria, no Merge checks. The estimate uses
Orient, Implement, and Manual check only.

**Investigation** (technical story; a question handed to a developer):

- Opening: the question, and the work waiting on its answer, described in
  plain words (it has no keys yet).
- Required behavior: what the answer must cover (the options to choose
  between, if any).
- One acceptance criterion: "Should have the answer written on this issue,
  with the evidence (docs link, test-instance result)".
- **Original Estimate:** a 3h or 6h timebox. No test criteria, no Merge
  check, no technical tasks.

**Epic:** one per effort with two or more parent issues, named after the
effort. Description: the effort's destination in business terms, and the
features it covers.

**Deferred issue** (an idea no one is planning yet; planning-loop's Defer):
the type the idea would become (User Story, Technical Story, Improvement,
Bug), status In Planning, label `deferred`, outside any epic. No estimate,
no acceptance criteria, no sub-tasks. The description is
`~/.agents/skills/issue-content/DEFERRED.md`'s fields as `h3.` headings,
in its order; Known so far is left out when empty.

```markdown
# {Title}

**Issue Type:** {User Story | Technical Story | Improvement | Bug}

**Labels:** deferred

**Status:** In Planning

## Description

h3. Idea
h3. Why it matters
h3. Why deferred
h3. Trigger
h3. Known so far
h3. Rough size
h3. Origin
```

An effort that adopts it removes the label; from then on it is a reserved
key, rewritten whole in this file's parent issue layout.

## Statuses

Planning reads these and never sets them.

- **In Planning:** the key exists but the description isn't final;
  planning owns it and no developer starts it. Reserved keys, deferred
  issues (label `deferred`), and issues pulled back for a revision
  together with their technical tasks.
- **Ready For Development:** final and released; any developer may pick
  it up.
- **Started:** the parent or any of its technical tasks is past Ready For
  Development (In Progress, In Review, Ready For Testing, In Testing,
  Resolved). A started issue is never revised; a change becomes a new
  issue for the difference.
- **Parent status:** a parent with technical tasks moves to In Progress
  with its first task, to In Review when its last task reaches In Review,
  and to Ready For Testing once every task is past In Review. Its status can lag, so planning decides Started from the tasks
  too.
- **Resolved:** finished and accepted; the only done status.

## Estimates

In junior-developer hours. Each technical task (or a parent without tasks) is
the sum of five parts:

| Part | Hours |
|---|---|
| Orient | 0.5h, plus 0.5h when the task names more than 3 files |
| Implement | the judgment part, in 0.5h steps |
| Tests | 0.5h per test criterion the task owns (write and run) |
| Verify | 0.5h (full build, lint, tests per pre-PR standards) |
| Manual check | 0.25h per acceptance criterion and Merge check the task owns, plus 0.5h when setup needs seeding |

- Round the raw sum to the nearest of 3 or 6; ties round up.
- A task over 6h raw splits.
- The parent's estimate is the sum of its tasks, must be at least the raw
  total, and is at most 18h; a larger issue is carved (code-breakdown's
  BREAKDOWN.md, rule 6).
- Setup slices use Orient, Implement, and Manual check. Investigations use
  their timebox.

## Review (DRAFT only)

The last section of a DRAFT. Removed at sign-off; a READY file never contains
it. In this order, omitting empty parts (Judgment evidence is never empty):

```markdown
## Review

Breakdown: {one line, e.g. "One issue: one behavior, 15h, no reuse found (rules 2, 5)."}
Written in the main session.
Cold read: {pass, failed, or not cold, questions, assumptions, model; written by the cold read's check, never by the writer}
- Failed: {a failure, when the cold read failed}
  - Fixed: {the writer's one-line fix}
- {a flag from the cold read}

### Ungrilled required behavior
* {behavior added from code or convention, e.g. "404 when the id doesn't exist"; regression touchpoints}

### Unbacked choices
* No precedent: chose {X} over {Y} because {Z}.

### Justify deviations
* {rule ID: the deviation and its reason}

### ADR candidates
* D{n}: {decision}

### Stricter than needed?
* {a technical requirement that may be stricter than needed}

### Backed details
* {detail}: {rule ID or precedent file}

### Estimate
* Task {n}: Orient {h} + Implement {h} ({one-line reason}) + Tests {h} + Verify {h} + Manual {h} = {raw}h, rounded {h}h

### Judgment evidence
* J{n}: {a quote from this issue, a file path, or a D/R/Q/ruleset ID} | n/a: {why, and where that shows}
```

"Written in the main session." appears only when no writer agent ran. The
cold read's check writes its line and its flags; the writer never does.


## Reviewing against an issue

`REVIEW-SCOPE.md` says what a Jira issue holds a change to when it is
reviewed: the key's scope, the planned criteria sections, the planned
approach. review-pr and pickup-issue hand review-checks
`scripts/jira_review_scope.py`, which reads the issue record into the
brief's Issue section and its criteria rows. Not needed when writing an
issue.
