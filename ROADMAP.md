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
  - 2026-11-30, from 010 (D3): likely a route on the pickup connectors
    (pickup-jira-issue, pickup-github-issue), not a new skill. It re-enters
    a pickup after sign-off (Jira: after the PR opens), triages by thread
    verdict (open: a feedback item; question: grill or reply; preference:
    the user's call; addressed: reply only), then grill, APPROACH, go,
    implement, review, ending in the connector's claimed-done state. Builds
    on 010's thread readers and review-loop's THREADS.md.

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
  - 2026-11-30, from 010 (D12): after 010, the renderer is review-loop's
    render_guide.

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

- **One connector per tracker for all three machines.** 2026-11-30, from
  010 (D2). The planning, pickup, and review machines each have a Jira or
  Bitbucket connector and a GitHub connector, and they repeat per tracker:
  the client, connector.json values, the scope module and rulesets. Judge
  once all three exist whether one connector per tracker could serve all
  three machines.
