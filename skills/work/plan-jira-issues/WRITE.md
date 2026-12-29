<!-- Audience: agent. The Jira parts of writing one parent issue, read with planning-loop's WRITE.md by each writer. -->
# WRITE: the Jira parts

planning-loop's `WRITE.md` runs the procedure. These are the parts it
leaves to this connector, and the checks only Jira issues have.

## Read the code

(Step 2.) The schema
truth is the DDL scripts and Liquibase/Flyway changelogs, not the JPA
entities; a mismatch the issue's code touches is stated in the
Implementation guide.

## Write

(Step 4.) Write the issue at junior depth in the jira-formats layout for its
kind (`~/.agents/skills/jira-formats/SKILL.md`). Derive every technical detail
by the Sources order (PARAMETERS.md), and cite the
source in `## Review`, never in the issue text. A detail no source settles
follows issue-content's CONTENT.md, No-source choices: the pick goes in
the Implementation guide, which stays advisory, with its Reasons line.

Every fact a developer needs is in the issue text, never only in
`## Review`: the developer and the cold reader never see Review, which
holds the citation alone. Required behavior and Technical requirements
name no constructor, transaction, or in-memory structure unless something
outside the issue depends on it. Every class, member, file, or script a
binding section (Required behavior, Technical requirements, Acceptance
Criteria, Test criteria) names is in the repo, added by one of this
issue's Implementation guide code blocks, or provided by a blocker. A
blocker's name goes in its Blocked by line, and Technical requirements
states its shape (a signature, columns, or values) from that blocker's
description, which `scripts/jira_intake <effort folder> --description
<KEY>` prints. M22 checks the names lint can find; J33 is the rest.

## Tasks and estimate

(Step 6.) Form technical tasks per code-breakdown rule 9, with the layer
order and task granularity in PARAMETERS.md, and the jira-formats task
template; assign every criterion; estimate per jira-formats. The parent
estimate is the size step 9 records (`--size 15h`).

When M23 fails on the parent's description, move the Implementation guide
into the technical tasks (jira-formats, Over Jira's limits) and lint again.
When the parent has no technical tasks, or a description is still over
30,000 characters after the move, stop with the character counts under
Questions (planning-loop's WRITE.md, Writers rule 5): the main session
carves the issue. A title or criterion over 255 characters is shortened
to the same meaning.

## Report flags

The report's Flags line lists what `## Review` flags for the planner:
no-precedent choices (J26), ungrilled behavior (J12),
stricter-than-needed requirements (J5), and shared-code touchpoints (J8).

## Mechanical checks

`effort_map lint` runs these over the finished file, through `jira_lint`,
and prints only
failures. Don't run them by hand. Where a check has a part lint can't
decide, that part is a judgment check (J16-J24 and J33, here and in
issue-content's CONTENT.md).

| # | Check |
|---|---|
| M1 | Description sections appear in the jira-formats order; a section that doesn't apply is absent, never "N/A" |
| M2 | The opening (text before the first section) is 1-5 sentences |
| M4 | Blocked by has one line per blocker, `KEY: what it provides`, matching the map's Blocked by exactly, and every key is RELEASED |
| M5 | No placeholders (`{...}` outside code, `TBD`, `#n` issue numbers), PENDING, strikethrough (`-text-`), or "updated" markers |
| M7 | Test criteria are plain "Should..." bullets, none starting with a test-type label (`Unit:`, `Integration:`, `E2E:`, `Manual:`, `[unit]`, and similar) |
| M8 | Every parent criterion is assigned to exactly one technical task, word for word; test criteria carry the `Test:` prefix |
| M9 | Every task is 3h or 6h and has a Merge check, except in setup slices and investigations, which have no Merge check |
| M10 | Every task's estimate parts are shown in Review, with a one-line reason for its Implement hours; rounding follows jira-formats; the parent is the sum of its tasks, at least the raw total, and 18h at most |
| M11 | TypeScript is in `{code:javascript}` blocks |
| M12 | Every attached `.html` mockup has its `.png`, and the reverse |
| M13 | Every mockup frame (its `data-frame` name) is named in Manual testing setup or in a test criterion |
| M14 | Attachments are listed by filename, and the description refers to them by filename |
| M16 | `## Review` sections appear in the jira-formats order, starting with the breakdown line |
| M17 | Variant rules hold: setup slices have visible-check criteria and no test criteria; investigations have the one fixed criterion and a 3h or 6h timebox |
| M18 | Only ASCII characters; valid Jira wiki markup in descriptions; no `{...}` inside a `*...*` or `{{...}}` span; emoticon text such as `(*)` escaped outside `{code}` blocks |
| M19 | Full repo-relative paths in `{{...}}` appear only in the Implementation guide's *Read these first* list and in code blocks' first-line comments; everywhere else a file is named alone in `{{...}}`, with its parent folder only when two named files share a name |
| M20 | One code block per file, and each block's first line is a comment with the file's full repo-relative path (for JSON, the sentence just before the block names it) |
| M22 | Every one-name `{{...}}` span in Required behavior, Technical requirements, and Test criteria is in the repo's tracked files outside `.claude/` or at the HEAD of a repo RELATED-REPOS.md lists, named in Blocked by, or added by an Implementation guide code block for a new file |
| M23 | The description and each technical task's description are 30,000 characters at most; the title, each acceptance criterion, and each technical task title are 255 at most (each becomes a Jira summary) |

## Judgment checks

Run with issue-content's checks (CONTENT.md, UI-SPEC.md), in ID order, J15
last.

| # | Check |
|---|---|
| J6 | The Implementation guide is at junior depth: files to read, the pattern to copy and why, pseudo-code per layer, and each test named with the setup to copy, with pseudo-code only for a tricky test or one with no pattern to copy |
| J9 | A `Deployment:` line appears exactly when the deploy needs anything non-standard |
| J10 | No `always` rule is violated; every `justify` deviation states its reason |
| J13 | Each Implement estimate and its one-line reason fit a junior developer working from the Implementation guide |
| J19 | Acceptance criteria name no test data or staging steps; each Manual testing setup step or seed row that stages a criterion names it word for word (was M21) |
| J21 | Other issues are named by Jira key only, never by description (rest of M5) |
| J22 | No test-type label lint's list misses (rest of M7) |
| J23 | Each mockup frame carries its key; changed front-end code has HTML, SCSS, and TypeScript pseudo-code; text-only changes give old and new text (rest of M12) |
| J24 | Each frame's staging steps actually stage it (rest of M13) |
| J33 | Every class, member, file, or script a binding section names is in the repo, added by this issue's Implementation guide, or provided by a blocker its Blocked by line names, with its shape stated in Technical requirements from that blocker's description; Required behavior and Technical requirements name no constructor, transaction, or in-memory structure unless something outside the issue depends on it; every fact a developer needs is in the issue text, not only in Review (rest of M22) |

## Cold read

(WRITE.md step 9.) issue-content's base pass rule alone: `connector.json`'s
`cold_read` adds no plan match. Any question the reader records fails the
issue, and so does an assumption in a binding section (Required behavior,
Technical requirements, Acceptance criteria, Test criteria). Every other
assumption, the Implementation guide's included, is a flag under the Cold
read line for the planner at SIGN OFF: the guide is advisory, and a
developer may depart from it when every requirement and criterion still
holds. The guide's *Read these first* lists files to read, not files to
change, so it's never compared with the reader's plan. When the issue's
code lands in another repo than the home repo, run the brief with
`--repo <clone>`, the clone Read the code used. When the issue creates
that repo (a setup slice for a new repo), run it with `--no-repo`, never
with another repo's clone.
