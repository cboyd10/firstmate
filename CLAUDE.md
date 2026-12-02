# firstmate: rules for editing this repo

## Layout
- `skills/<bucket>/<skill>/`: buckets are `work` (team: Jira, Bitbucket,
  Oracle/Spring Boot/Angular), `personal` (created with its first skill),
  and `shared` (any bucket). Teammates link work + shared.
- Every skill here is a rewritten one. The v1 skills live at tag
  `v1-final` and come back one effort at a time (`.claude/efforts/`), with
  their glossary terms.
- Anything two or more skills use is a **library skill**: an ordinary skill
  folder in the narrowest bucket covering its users, with
  `disable-model-invocation: true`, `user-invocable: false`, and a
  description starting "Reference files only, never a task." Something one
  skill uses lives in that skill.
- `scripts/`: repo tools only (`link-skills.sh`, `run_tests`,
  `session_cost`, `issue_trace`). Skill-called scripts live in their skill or library.
- A file moves only when these rules name a better home for it.

## Guard rules
- A shared skill never names a work or personal skill, file, tool, or
  tracker. Bucket-specific behavior reaches it through files the
  orchestrating skill names.
- Work and personal never name each other.
- A term goes in `skills/shared/GLOSSARY.md` only if skills in two buckets
  use it; otherwise in its bucket's GLOSSARY.md. A runtime copy of a term
  (jira-formats Statuses, `firstmate_issue`) changes only with its entry.
- Skill text that hands work to another agent names the job, the Claude
  Code agent type, and what to do without it (do the work in the main
  session), and says "never a planning agent or plan mode" (Claude Code's
  Plan agent, Junie's Plan Mode). `tests/test_delegation.py` checks it.

## Paths
1. Skill text names its own files relative to its folder (`WRITE.md`,
   `scripts/effort_map`).
2. Skill text names another skill's files as
   `~/.agents/skills/<skill>/FILE.md`; never `../`.
3. Code finds a library by name from its own real location (skills root =
   the folder above the buckets), never through a link.
4. To run another skill: "Load the `<skill>` skill: use the Skill tool if
   you have one; otherwise read `~/.agents/skills/<skill>/SKILL.md` and
   follow it."
5. Claude Code-only features (frontmatter hooks, invocation flags) must
   fail safe in other tools.

## Checks
- Tests: `scripts/run_tests` (parallel; name a test package or module to
  run only those). `python3 -m unittest discover -s tests` runs the same
  tests one at a time (stdlib only).
- Once per clone: `git config core.hooksPath scripts/hooks`. The pre-commit
  hook runs the tests when `skills/`, `scripts/`, or `tests/` change;
  `--no-verify` skips it for a deliberate WIP commit.
- After adding, removing, or moving a skill: `scripts/link-skills.sh --all`.
- Skill-file edits need the lead's approval of the exact text first. A
  pickup's pull request counts: the lead approves the text by reviewing and
  merging it.
