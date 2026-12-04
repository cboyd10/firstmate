# firstmate

Skills for Claude Code and Junie CLI: planning work into Jira issues
(plan-jira-issues), implementing one (pickup-issue), reviewing Bitbucket
pull requests (review-pr), and the interview and glossary skills they share.

> **Renamed (temporary note):** this repo was `claude-config` until
> 2026-11-29. GitHub redirects the old name, but update your clone when
> convenient:
> `git remote set-url origin git@github.com:cboyd10/firstmate.git`

## Setup

You need Python 3 (tested on 3.12), git, and Claude Code or Junie CLI.

```bash
git clone git@github.com:cboyd10/firstmate.git
cd firstmate
scripts/link-skills.sh --work
```

This links each skill into `~/.claude/skills/` (Claude Code),
`~/.agents/skills/`, and `~/.junie/skills/` if you have Junie. Re-run it
after pulling. If a folder of the same name is already there (an old copy,
say), the script lists it and asks before moving it aside (for example to
`~/.junie/skills.replaced/plan-jira-issues-{date}`); it never deletes anything.

Each skill's README covers its own setup, such as the Jira and Bitbucket
tokens.

### Using these skills in Junie

- **Run** a skill the same way as in Claude Code: `/plan-jira-issues`,
  `/review-pr`. If one doesn't show up when you type `/`, type its full
  name anyway, or put `$plan-jira-issues` in your prompt.
- **Turn off the library skills once.** atlassian-client, team-ruleset,
  review-checks, code-breakdown, issue-content, planning-loop,
  shared-ruleset, and worktree-conventions are shared files, not tasks.
  Claude Code hides them; Junie lists them. Run `/skills` and disable them
  all. Junie remembers.
- **Decline `/import` for these skills.** Junie offers to copy your Claude
  Code skills. Copies go stale when you pull; the links from
  `link-skills.sh` don't.
- Each skill's README has a "Using it in Junie" section for the rest.

## Layout

| Folder | What |
|---|---|
| `skills/work/` | Team skills: plan-jira-issues, jira-formats, pickup-issue, review-pr, review-pr-comments, and libraries atlassian-client and team-ruleset |
| `skills/personal/` | The lead's own: plan-github-issues, github-formats, skill-retro, and library personal-ruleset (`--all` links it) |
| `skills/shared/` | Skills any bucket uses: grilling, domain-modeling, grill-with-docs, tdd, and libraries planning-loop, issue-content, code-breakdown, review-checks, shared-ruleset, and worktree-conventions |
| `scripts/` | `link-skills.sh` and maintainer tools |
| `tests/` | `scripts/run_tests` (parallel; or `python3 -m unittest discover -s tests`) |

Rules for changing this repo are in `CLAUDE.md`.
