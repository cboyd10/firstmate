# Orientation: firstmate

Derived: 2026-11-26 on branch skills-v2

Skills for Claude Code and Junie CLI, linked flat into `~/.claude/skills/`
and `~/.agents/skills/` by `scripts/link-skills.sh`. Used by a lead planning
Jira work for a 4-person Oracle/Spring Boot/Angular team and reviewing its
Bitbucket PRs. Jira and Bitbucket are read only, by scripts; issues are
pasted by hand.

## Module map

- `CLAUDE.md` (and `AGENTS.md`): layout, guard, and path rules for editing
- `skills/shared/planning-loop/`, `issue-content/`, `code-breakdown/`: the planning loop and what a ticket says, shared by the connectors
- `skills/work/plan-jira-issues/`, `skills/personal/plan-github-issues/`: planning connectors (Jira, GitHub)
- `skills/work/jira-formats/`: issue templates, statuses, estimates
- `skills/work/review-pr/`, `review-pr-comments/`: PR review guides and comment verdicts
- `skills/work/atlassian-client/`, `team-ruleset/`: library skills (client scripts; team rules)
- `skills/shared/grilling/`, `domain-modeling/`, `grill-with-docs/`: interview mechanics, glossary discipline, and the wrapper
- `skills/shared/worktree-conventions/`: library skill for gitignored `.claude/` across worktrees
- `skills/<bucket>/GLOSSARY.md`, mapped by `.claude/context/GLOSSARY-MAP.md`
- `.claude/efforts/`: one folder per skill rewrite (map, decisions, session)
- `ROADMAP.md`: skills still to bring back from main
- `tests/`: unittest suite for every script

## Entry points

- `/plan-jira-issues`, `/plan-github-issues`, `/pickup-issue`, `/review-pr`, `/review-pr-comments`, `/grill-with-docs`
- plan-jira-issues runs planning-loop and loads grilling, domain-modeling, jira-formats; review-pr loads review-pr-comments

## Conventions

- Library skills for anything shared; scripts find them by name from their real path — `skills/work/atlassian-client/scripts/firstmate_http.py` (`skill_dir`)
- One question at a time with a recommended answer — `skills/shared/grilling/SKILL.md`
- Skill changes go through an effort: grill, numbered decisions, one lettered batch — `.claude/efforts/001-planning-v2/`

## Gotchas

- Two files are named ORIENTATION.md: this repo brief and the planning loop's per-effort brief in a work repo's `.claude/efforts/<slug>/`
- `~/.claude/skills` may point at any checkout; check with `readlink -f ~/.claude/skills/plan-jira-issues`
