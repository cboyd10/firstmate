<!-- Audience: agent. The GitHub connector's values for the planning loop's slots: size limits, answerers, sources, and rulesets. -->
# Parameters: GitHub

## Breakdown

code-breakdown's rules (`~/.agents/skills/code-breakdown/BREAKDOWN.md`),
with these values.

- **Size limit:** an issue is sized by what a pickup session must hold, in
  hard limits. Each is a list in the issue that `gh_lint` counts:

  | Limit | At most | Counted in | Over it, for example |
  |---|---|---|---|
  | Read set | 12 files | Read first rows | a list page, its filter, two services, their models, and eight components: 14 files |
  | Production files | 6 | Files to change rows of Kind prod | an endpoint, its service, a migration, a model, and four front-end files: 8 |
  | Layers | 3 | distinct Layer values over prod rows | a migration, a service, a page, and a reverse-proxy config change: 4 |
  | Test seams | 3 | Test seams rows | the service, the endpoint, the page, and a nightly job: 4 |
  | Steps | 6 | Steps items, each ending green | eight steps to green |

  Over any limit, carve at seams (rule 6). If no seam makes it fit, it's
  an open question for the user, never an exception the writer grants
  itself. Lines changed and hours are not measures. The numbers change
  only by decision, from what pickups record.
- **Task granularity:** one step, which ends green and names its test.
- **Layer order:** data, then back end, then front end; infra first when a
  later step needs it. The repo's own layer names when its CLAUDE.md or
  AGENTS.md names them.
- **Size text** on the map: the counts `gh_lint` prints with `Issue OK`,
  such as `r9 c4/2 t2 s5` (read set, production files/layers, test seams,
  steps).
- **Kinds to issue types:** every kind is a GitHub issue; GitHub has no
  issue types. Its label is `afk` or `hitl` (github-formats).
- **Write first:** setup.
- **Setup examples:** a repo, a CI workflow, a DNS record, a NAT or
  firewall rule, a reverse-proxy route, a TLS certificate.
- **Another repo's work** (rule 7): an issue in the repo its code lands in,
  in that repo's milestone; Blocked by names it as `owner/repo#n`.
- **Cases:** `BREAKDOWN-CASES.md` in this folder. A change to a breakdown
  rule or to these values must still reproduce every answer there and
  update its check table.

## Answerers

None besides the user. One person plans and picks up, so a question that
needs research waits in GRILL until the user has the answer; there's no
delegated ticket.

## Sources

Derive every technical detail from these, in order:

1. the rulesets (Rulesets, below): shared-ruleset, then personal-ruleset;
2. the target repo's CLAUDE.md or AGENTS.md;
3. the target repo's ADRs;
4. code precedent in the target repo.

Cite each source in `## Review` (github-formats Review, Backed details),
never in the issue text. A detail none of them settles: WRITE.md, No-source
choices.

## Rulesets

- `shared-ruleset` (`~/.agents/skills/shared-ruleset/`): code and test
  rules for every repo. Scope: every repo.
- `personal-ruleset` (`~/.agents/skills/personal-ruleset/`): rules for the
  user's personal repos only. Scope: personal repos.

Correction row 1 asks which scope a new rule has (LOOP.md, Corrections).
