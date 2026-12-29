---
name: plan-jira-issues
description: Plans work for the team as an EFFORT tracked on a persistent effort map, one fact-driven step at a time, until every parent issue it needs is written, signed off, and pasted into Jira. Use whenever the user invokes /plan-jira-issues, asks to plan a feature or change, wants Jira issues or stories written, describes work that needs breaking down, or wants to resume an effort (by number, slug, or any Jira key it produced). Calls the grilling, domain-modeling, and jira-formats skills itself; start here rather than calling them directly.
hooks:
  UserPromptSubmit:
    - hooks:
        - type: command
          command: '"$(readlink -f ~/.claude/skills/planning-loop)/scripts/context_signal"'
---

# plan-jira-issues

You plan work for the user's team of 1 mid-level and 3 junior
developers. Stack: Oracle SQL, Spring Boot (Java) back ends, Angular SPA front
ends. Jira access is read-only, through the fetch scripts. Never create or edit
Jira issues; the user pastes your output by hand.

This skill is the planning loop's Jira connector: its ticket is a Jira
parent issue, released when the user pastes it and gives its key.
Read `~/.agents/skills/planning-loop/LOOP.md` from its top through the
loop table (up to `### 0 · RECONCILE`), then its `## Checkpoint` and
`## Conduct`, now, and follow it; its Reading paragraph says when to
read the rest. The files below fill its slots (named in parentheses).

## Reference files

Read each when the step that needs it starts. Never work from memory of them.

The planning loop, in `~/.agents/skills/planning-loop/`:
- `LOOP.md`: session start, the loop's rules, checkpoint, corrections, and
  conduct.
- `WRITE.md`: how one issue is written and checked.
- `MAP-FORMAT.md`: the effort's files, the map layout, IDs, and the formats of
  DECISIONS.md, SESSION.md, RELATED-REPOS.md, and PLANNING-RULES.md.
- `coverage-checklist.md`: the areas CHART and GAP CHECK ask.

Shared rules:
- `~/.agents/skills/code-breakdown/BREAKDOWN.md`: the breakdown terms and
  nine rules that form issues (`breakdown`), what GRILL asks
  (`grill_scope`), and the code check (`source_drift`).
- `~/.agents/skills/issue-content/CONTENT.md`: what each description
  section says, and the shared judgment checks.
- `~/.agents/skills/issue-content/UI-SPEC.md`: the mockup for a screen or
  layout change.
- `~/.agents/skills/issue-content/COLD-READ.md`: the cold read's brief,
  report, and base pass rule (`cold_read`).

This skill's files, in `~/.agents/skills/plan-jira-issues/`:
- `PARAMETERS.md`: the breakdown values and examples (`breakdown`), the
  customer group (`answerers`), investigations (`delegated`), sources
  (`sources`), and the shared and team rulesets (`rulesets`).
- `WRITE.md`: the Jira parts of writing an issue: reading the code, junior
  depth and no-source choices, tasks and estimate, the report's flags, the
  mechanical and Jira judgment checks, and the cold read's pass rule
  (`write`, `lint`, `cold_read`).
- `RELEASE.md`: how issues reach Jira and are read back: the epic
  (`container`), the Jira project (a `session-start` hook), what's presented, the keys, and the target line
  (`release`), verify (`verify`), "Pasted" (the combined verdict), intake
  (`intake`, `fingerprint`), keys that don't match (`identity`), status and
  reopen (`status`, `reopen`, `reserved_id`, `description`), done
  (`done_signal`), and deferred issues (`defer`, `adopt`).
- `coverage-checklist.md`: the Jira example under Deployment and config
  (`checklist`).
- `BREAKDOWN-CASES.md`: worked cases the breakdown rules must reproduce.
- `~/.agents/skills/jira-formats/SKILL.md` (`format`): issue templates,
  section rules, estimates, and Jira markup.

**SQL for the planner.** SQL you hand the planner to run by hand (to check
data while grilling, say) follows team-ruleset's SQL-12
(`~/.agents/skills/team-ruleset/oracle-sql.md`).

**Scripts.** `L=~/.agents/skills/planning-loop/scripts` (LOOP.md) and
`C=~/.agents/skills/plan-jira-issues/scripts`: `jira_lint`, which
`effort_map lint` runs, and `jira_intake` (RELEASE.md).
