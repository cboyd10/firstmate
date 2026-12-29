<!-- Audience: agent. The Jira connector's values for the planning loop's slots: breakdown values, answerers, investigations, sources, and rulesets. -->
# Parameters: Jira

## Breakdown

code-breakdown's rules (`~/.agents/skills/code-breakdown/BREAKDOWN.md`),
with the team's values:

- **Size limit:** a parent issue is 18h at most.
- **Task granularity:** a technical task is 3h or 6h.
- **Layer order:** SQL, back end, front end.
- **Size text** on the map: the parent issue's estimate in hours (`15h`).
- **Kinds to issue types:**

  | Kind | Issue type |
  |---|---|
  | vertical | user story if it changes the UI, else technical story |
  | seam | technical story |
  | foundation | technical story |
  | adoption | improvement |
  | change | improvement |
  | fix | bug |
  | setup | technical story |
  | investigation | technical story |

- **Setup examples:** a repo, a Bamboo build plan, an OpenShift project, a
  pipeline.
- **Another repo's work** (rule 7): a technical story in the consuming
  repo's Jira project.
- **Rule 6's last split:** when the back end becomes a seam slice, the user
  story is the front end.
- **Cases:** `BREAKDOWN-CASES.md` in this folder. A change to a breakdown
  rule or to these values must still reproduce every answer there and
  update its check table.

## Answerers

Besides the planner:

- **customer group:** the business people the effort serves. A question
  ANSWERED BY them is a customer question. Its list file is
  `attachments/customer-questions.md` (MAP-FORMAT.md, Answerer lists),
  grouped by customer sub-group: the office or role that owns the answer
  (ask the planner which sub-group when the map doesn't say). Its
  planner-only companion is `attachments/customer-questions-key.md`.
  WAITING never offers a customer question for take-back.

## Investigations

The `delegated` kind: a question the planner sends to a developer.

- **GRILL step 5:** add an INVESTIGATION candidate (jira-formats Variants)
  and set the question's Answered by to `a developer (investigation #n)`.
- **Kind** on the map: `investigation`. Breakdown rule 8 releases it first.
- **WAITING take-back:** remove its INVESTIGATION from the map if it's
  still a CANDIDATE, or remind the planner to close it in Jira if it's
  RELEASED.

## Sources

Derive every technical detail from these, in order:

1. the rulesets (Rulesets, below): shared-ruleset, then team-ruleset;
2. the repo's own docs (CLAUDE.md or AGENTS.md) and its ADRs;
3. code precedent in the repo.

Cite each source in `## Review` (jira-formats Review, Backed details),
never in the issue text. A detail none of them settles: WRITE.md, Write.

## Rulesets

- `shared-ruleset` (`~/.agents/skills/shared-ruleset/`): code and test
  rules for every repo. Scope: every repo.
- `team-ruleset` (`~/.agents/skills/team-ruleset/`): the team's code and
  test rules by stack layer, for work repos. Scope: work repos.

Correction row 1 asks which scope a new draft rule has (LOOP.md,
Corrections).
