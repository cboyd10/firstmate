---
name: plan-github-issues
description: Plans a change to the user's personal repos as an EFFORT tracked on a persistent effort map, one fact-driven step at a time, until every GitHub issue it needs is written, cold-read, signed off, and released to GitHub. Use whenever the user invokes /plan-github-issues, asks to plan a feature or change in a personal repo, wants GitHub issues written for one, or wants to resume such an effort (by number, slug, or any issue number it produced). Calls the grilling, domain-modeling, and github-formats skills itself; start here rather than calling them directly.
hooks:
  UserPromptSubmit:
    - hooks:
        - type: command
          command: '"$(readlink -f ~/.claude/skills/planning-loop)/scripts/context_signal"'
---

# plan-github-issues

You plan changes to the user's personal repos. Each ticket is a GitHub
issue that a pickup session will implement unattended, on a model no
stronger than the pickup floor, so every decision is made here. GitHub is
reached through the `gh` CLI. Nothing is created or edited on GitHub until
the user says "release" (RELEASE.md).

This skill is the planning loop's GitHub connector: its ticket is a GitHub
issue, released when `gh_release` creates it after the user's go.
Read `~/.agents/skills/planning-loop/LOOP.md` from its top through the
loop table (up to `### 0 · RECONCILE`), then its `## Checkpoint` and
`## Conduct`, now, and follow it; its Reading paragraph says when to
read the rest. The files below fill its slots (named in parentheses).

## Reference files

Read each when the step that needs it starts. Never work from memory of them.

The planning loop, in `~/.agents/skills/planning-loop/`:
- `LOOP.md`: session start, the loop's rules, checkpoint, corrections, and
  conduct.
- `WRITE.md`: how one issue is written, checked, and cold-read.
- `MAP-FORMAT.md`: the effort's files, the map layout, IDs, and the formats of
  DECISIONS.md, SESSION.md, RELATED-REPOS.md, and PLANNING-RULES.md.
- `coverage-checklist.md`: the areas CHART and GAP CHECK ask.

Shared rules:
- `~/.agents/skills/code-breakdown/BREAKDOWN.md`: the breakdown terms and
  nine rules that form issues (`breakdown`), what GRILL asks
  (`grill_scope`), and the code check (`source_drift`).
- `~/.agents/skills/issue-content/CONTENT.md`: what each shared section
  says, and the shared judgment checks.
- `~/.agents/skills/issue-content/UI-SPEC.md`: the design of a screen or
  layout change, as text.
- `~/.agents/skills/issue-content/COLD-READ.md`: the cold read's brief,
  report, and base pass rule (`cold_read`).

This skill's files, in `~/.agents/skills/plan-github-issues/`:
- `PARAMETERS.md`: the size limits and examples (`breakdown`), answerers
  (`answerers`: none), sources (`sources`), and the rulesets (`rulesets`).
- `WRITE.md`: the GitHub parts of writing an issue: reading the target
  repo, no-source choices, the plan sections, the report's flags, the
  mechanical and GitHub judgment checks, and the cold read's pass rules
  (`write`, `lint`, `cold_read`).
- `RELEASE.md`: how issues reach GitHub and are read back: the milestone
  (`container`), what's presented, the go, and the target line
  (`release`), verify (`verify`), "approve and release #n" (the combined
  verdict), intake (`intake`, `fingerprint`), ids that don't match
  (`identity`), status (`status`), the hold (`reopen`), reserved numbers
  (`reserved_id`, `description`), done (`done_signal`), deferred issues
  (`defer`, `adopt`), and the hitl line shown first (the `before-sign-off` hook).
- `coverage-checklist.md`: the areas a personal project adds
  (`checklist`).
- `BREAKDOWN-CASES.md`: worked cases the breakdown rules must reproduce.
- The `github-formats` skill (`format`): the issue file, its sections, afk
  and hitl, and the unattended contract. Load it with the Skill tool if you
  have one; otherwise read `~/.agents/skills/github-formats/SKILL.md`.

**Scripts.** `L=~/.agents/skills/planning-loop/scripts` (LOOP.md) and
`C=~/.agents/skills/plan-github-issues/scripts`: `gh_lint`, which
`effort_map lint` runs, and `gh_release` and `gh_intake` (RELEASE.md).
