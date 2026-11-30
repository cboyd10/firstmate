<!-- Audience: agent. The checks every review applies, read first by each reviewing skill, then the scope file that skill names. -->
# Review checks

One review of one change, read from a brief. The change is a pull request,
or a local worktree ("local mode"). The reviewing skill's own file says
what to write and where, and names the **scope file**: the tracker's rules
for what an issue's key and sections hold the change to. This file says
how to judge. Scripts check every ID and quote you write and refuse the
output until they resolve.

**The description** below means the pull request's description, or in
local mode the trace's choices the brief lists. Either is where the author
explains a departure.

## 1. Scope: what the change is held to

The scope file says which parts of the issue the change's key holds it to,
and which of the issue's sections are **planned criteria sections**. The
brief's Issue section says which kind of key it found.

**Criteria rows:**
- When the issue has any planned criteria section, rows come only from
  those, scoped as the scope file says. Types: `AC` acceptance, `TC` test,
  `TR` technical requirement, `SS` should still.
- Otherwise, rows are the issue's checkable statements (someone could say
  pass or fail), type `OC` (other stated criteria).
- Keep issue order.
- When the brief gives criteria rows with IDs (a criteria.json), use them
  as given: never add, drop, merge, or renumber a row. A row the brief
  marks `elsewhere` or `na` keeps that status and its reason.

A quote must be the issue's own words. The checker matches it after
collapsing whitespace and stripping markup, case-sensitive. Copy it;
never paraphrase inside a quote.

## 2. Issue checks

Three, each passing only with an exact quote:
- **what:** the issue names a behavior a user or system would observe.
  Naming only a component ("add mapping endpoint") fails.
- **why:** the issue gives a reason beyond restating the title or the work.
- **criteria:** the issue has at least one statement someone could pass or
  fail. When this fails, `criteria` is empty.

A failed check has a `gap`: what's missing and which part of the review it
weakens. A gap is never a finding and never a comment to post; the issue is
reviewed as written, whatever template it used.

## 3. Coverage

For each criteria row, set `status`:

| Status | When |
|---|---|
| `met` | The code does it; `code` points at where. |
| `not_met` | In scope and the code doesn't do it, or a test criterion has no test. |
| `cant_tell` | It depends on data, config, or code outside the diff and the clone. |
| `elsewhere` | Another part of the issue delivers it (the scope file says which). |
| `na` | It doesn't apply to this change's kind of change. Say why in `status_label`. |

`tests` points at the test that proves it, or `{"ref": "F5", "label": "no
test"}` naming the finding that says it's missing.

## 4. Findings

A finding is something the reader may want to raise. Each has one or more
`triggers`: the criterion, rule, or category it breaks. Severity follows the
trigger; never pick it by feel.

| Trigger | Severity |
|---|---|
| In-scope criterion not met, including a test criterion with no test | `block` |
| A technical requirement (`TR` row) broken | `block` |
| Adopted `always` rule broken | `block` |
| Adopted `justify` rule broken, with no reason in the description or a code comment | `block` |
| Adopted `justify` rule broken with a reason | `nonblock`; quote the reason |
| Draft rule broken | `nonblock`; the output labels it "draft rule" |
| Can't tell from the code whether a criterion holds | `question` |
| Departs from the issue's planned approach (the section the scope file names) | `question`, unless the description explains it; then nothing |
| A blocking category from `categories.md`, with concrete evidence | `block` |
| A non-blocking category, or a lens with no category | `nonblock` |
| Any concern without concrete evidence | `question` |

**Concrete evidence** is a failing input or scenario, a query in a loop with
rough counts, or the caller that breaks. A mismatch with the repo's glossary
or an ADR is a judgment finding held to the same bar.

Each finding:
- `title`: the problem in one line.
- `locations`: every place it applies.
- `body`: why it matters, what breaks, and what to do instead.

Write for a reader who is a junior developer: plain words, short sentences,
every claim tied to a file and line.

## 5. Candidates

While reviewing, you may notice a pattern the ruleset doesn't cover but
probably should, or that a linter could catch. Record it in `candidates`
only when the review noticed it while doing its job; zero is normal. Never
go looking.

- Slug: `{rule|lint}:{layer}:{kebab-words}`, e.g.
  `rule:spring-boot:no-field-injection`.
- Reuse an existing slug from the brief's list for the same thing. Never
  offer a slug the brief lists as ignored or sent to lint.
- A `rule` candidate includes `draft`: the rule in the ruleset format
  (`~/.agents/skills/shared-ruleset/README.md`, Rule format). Every
  candidate gives one `example` location.

## 6. Re-reviews

The brief's Previous review section exists when this change was reviewed
before.

- Re-check every open finding against the new code. Mark one `fixed` only
  with a `fixed_reason` citing the new code; a changed line alone isn't
  fixed. Fixed findings stay in the file.
- Keep every finding's ID. New findings continue after the highest ID the
  brief gives.
- Don't raise a dismissed finding again unless the brief marks it "code
  changed since". Then reopen it under its own ID with `reopened` saying
  what changed.
- With a since diff (the brief's "Since your last review", or "Since
  last round" in local mode): judge the new changes, and carry forward what
  the new changes don't touch. Without one (no clone, a force-push, the
  target merged in, or a snapshot git no longer has): do a full review that
  still keeps the IDs.
- `mode`: `full` for a first review, `rereview` after one, `diff-only` when
  the brief says there's no clone.

## 7. Repo docs

The brief has the repo's glossary and ADR titles when a clone was found.
Read surrounding code with `git -C {clone} show {head commit}:{path}`.
In local mode, read files in the worktree directly instead. Either
way, read only: never edit, check out, switch branches, or make a worktree.
Open a full ADR only when its title looks relevant to the change.
