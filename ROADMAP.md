<!-- Audience: human. Skill ideas no effort owns yet; the lead reads it when choosing the next effort. -->
# Skill roadmap

The backlog of skill ideas that no effort owns yet: new skills, or changes to
skills not on this branch. Each entry is dated and says where it came from.
When an effort takes an entry up, its map records the entry's text and the
entry is deleted here. Nothing reads this file automatically.

## Entries

- **Glossary sweep: build or audit a repo's glossary, then plan the renames.**
  2026-11-26, raised by the lead while planning. Explore an
  existing repo and grill the user through its terms to write a glossary
  where none exists. Where one exists, find inconsistent or weak entries and
  grill to strengthen them. Then generate efforts as needed to move the
  repo's naming in line with the refined glossary.
  - Upstream check (mattpocock/skills, 2026-11-26): nothing similar.
    domain-modeling grows the glossary lazily during design; it never sweeps
    or audits. improve-codebase-architecture is about module depth, not
    naming. Open issues #1396 (glossaries light on relationships) and #717
    (check terms against the tracker) are close in spirit.
  - Bucket: the build and audit fit in shared, with domain-modeling doing the
    work. Creating efforts means handing off to plan-jira-issues (work), which a
    shared skill can't name. So either the skill lives in work, or a shared
    core gets a thin work-side entry point.
  - Renames that cross a contract (Oracle columns, REST fields) are
    migrations with consumers on the other side. Separate them from
    code-only and UI-text renames.

- **Making agreed PR-comment fixes.** 2026-11-27, from planning pickup-issue v2.
  pickup-issue v2 takes a Jira key to a reviewed, uncommitted worktree; it
  doesn't address comments on an open PR. v1 address-pr-comments stays on
  main until an effort rewrites it, likely reusing pickup-issue's
  implementer, routing rules, and review-checks.

- **debug-problems: diagnose a Bug before it's picked up.** 2026-11-27,
  from planning pickup-issue v2. pickup-issue v2 refuses a Bug whose text names no
  confirmed cause ("diagnose first"). v1 debug-problems is on main; bring it
  back as its own effort, ending with the diagnosis written into the issue
  so pickup-issue can take it.
  - 2026-11-29, the lead: input is either a line or rough ticket saying
    what's broken, or a Jira key. The result is a ready-to-copy Jira issue,
    the same as plan-jira-issues produces, carrying the confirmed cause.

- **A slim review guide for a finished pickup.** 2026-11-27, raised by the
  lead while planning pickup-issue v2. An HTML page for a done pickup, built from the
  pickup record by review-pr's renderer, for a reader who wants more than
  PICKUP.md. Wait until real pickups show whether PICKUP.md is enough.

- **More connectors for the planning and pickup machines.** 2026-11-27,
  from planning the planning machine. Once both machines exist, other
  connectors can plug in: a runnable playbook (ordered steps, implemented
  as step files), a book (chapter outlines, drafted chapters), anything
  that works an idea into small, concrete, actionable pieces.

- **Red-base diagnosis skill.** 2026-11-28, from planning the planning machine. When pickup's
  pre-start Verify run fails on its base, pickup stops and flags "base
  red"; a skill it recommends then helps diagnose the failure (which
  command, since which commit, likely cause). Wait until the pickup
  machine exists.


- **Review machine: review-pr as a shared workflow with tracker connectors.**
  2026-11-29, raised by the lead while charting the shared review core.
  After the shared review core and the pickup machine, a GitHub review-pr
  needs only GitHub PR intake (`gh pr list/view/diff`, review threads) and
  review-pr's workflow and outputs (REVIEWING.md, render_guide,
  review_finish, review_dismiss, index) moved to a shared skill, with
  Bitbucket+Jira and GitHub connectors. Run after the pickup machine,
  which builds the GitHub scope file. Look then at what the planning,
  pickup, and review connectors repeat per tracker (client, connector.json
  values): maybe one connector per tracker serves all three machines.
