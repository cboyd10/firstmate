<!-- Audience: agent. The GitHub parts of writing one issue, read with planning-loop's WRITE.md before the first writer. -->
# WRITE: the GitHub parts

planning-loop's `WRITE.md` runs the procedure. These are the parts it
leaves to this connector, and the checks only GitHub issues have. The
issue is the whole plan for a pickup session running unattended at the
pickup floor, so it leaves pickup no decision (github-formats, The
unattended contract).

## Read the code

(Step 2.) Read the target repo: the one the map row names, which is the
repo the issue's code lands in (for a hitl issue with no code, the home
repo). Use its local clone: the home repo itself, or the path
RELATED-REPOS.md gives. With no clone listed, stop with that as a question
(Writers rule 5).

1. `git -C <clone> fetch origin`, then `git -C <clone> rev-parse
   origin/HEAD` (if origin/HEAD is missing, run `git -C <clone> remote
   set-head origin --auto` once). That sha is the code you read, and it
   goes in Planned against.
2. Read the repo's CLAUDE.md or AGENTS.md first: its layer names, its test,
   lint, and build commands, and its conventions.
3. Read the code at that sha. When the clone's HEAD isn't that sha or its
   tree has changes, read with `git -C <clone> show <sha>:<path>` and search
   with `git -C <clone> grep <pattern> <sha>`.

## Write

(Step 4.) Write the issue in the github-formats layout. Name every file,
symbol, test seam, step, and command pickup needs. Derive every technical
detail by the Sources order (PARAMETERS.md), and cite each source in
`## Review`'s Backed details, never in the issue text.

## No-source choices

(Step 4.) A detail no source settles follows issue-content's CONTENT.md,
No-source choices. Its "simplest option that meets the criteria" is the
unattended contract's last tie-break (github-formats), so pickup would
have picked the same. A veto at SIGN OFF is feedback, and the cold read
runs again.

## Plan sections

(Step 6.) Fill the plan sections per github-formats, from the code you
read:

- **Read first:** what pickup must read before changing anything, with the
  one pattern-to-copy row.
- **Files to change:** one row per file. When the repo names no layers,
  say so in Backed details.
- **Test seams:** the seams the criteria are proven through, each with the
  criteria it proves; **No-TDD** for the rest.
- **Steps:** in the layer order (PARAMETERS.md), each ending green with
  its test or check named.
- **Verify:** the repo's own test, lint, and build commands, from its
  CLAUDE.md, AGENTS.md, or CI config, each with a timeout estimate.
- **Planned against:** the sha from Read the code.

The size `draft` records is the counts `gh_lint` prints after `Issue OK`:
`--size "r9 c4/2 t2 s5"`. When a count goes over its limit, stop (Writers
rule 5): put the counts, and the seam you'd carve at, under Questions. The
main session reshapes the map (a breakdown trigger).

## Report flags

The report's Flags line lists what `## Review` flags for the lead: the
Autonomy line, word for word, when it's hitl (RELEASE.md shows it first at
SIGN OFF); no-precedent choices (J26); ungrilled behavior (J12);
stricter-than-needed requirements (J5); and shared-code touchpoints (J8).

## Mechanical checks

`effort_map lint` runs these over the finished file, through `gh_lint`,
and prints only failures, or `Issue OK · size r9 c4/2 t2 s5`. Don't run
them by hand. The limits are PARAMETERS.md's.

| # | Check |
|---|---|
| G1 | Sections appear in the github-formats order; the required ones are present; a section that doesn't apply is absent, never "N/A"; "None." only where github-formats allows it |
| G2 | The opening (the text between the Repo line and the first section) is 1-5 sentences |
| G3 | Blocked by has one line per blocker, `- #n: what it provides`, matching the map's Blocked by exactly, and every blocker is RELEASED |
| G4 | Autonomy is `afk` alone, or `hitl` with **Cannot:** and **Because:**; a hitl issue has no prod or test rows |
| G5 | Read first has at most the read-set limit's rows, and exactly one "Pattern to copy:" row (none required in a hitl issue) |
| G6 | Files to change: Change is add, edit, or delete; Kind is prod, test, or doc; prod rows are within the production-file limit and their distinct Layer values within the layer limit |
| G7 | Test seams has at most the test-seam limit's rows, each with Criteria, Catches, and Misses filled |
| G8 | Every TR, AC, and TC is named in some Test seams or No-TDD row's Criteria, and every name there exists |
| G9 | Steps is a numbered list within the steps limit |
| G10 | Verify has a row (a hitl issue may write "None."), and each Timeout is a whole number of minutes |
| G11 | Planned against is a 7-40 character hex sha |
| G12 | No placeholders (`{...}` outside code, TBD), strikethrough, or "updated" markers |
| G13 | Technical requirements, Acceptance criteria, and Test criteria are numbered lists |
| G14 | `## Review` parts appear in the github-formats order, starting with the Breakdown line, and Judgment evidence has a line for every judgment check |
| G15 | `## Attachments` lists files by filename, each `.html` mockup with its `.png`; the posted sections name no attachment |

## Judgment checks

Run with issue-content's checks (CONTENT.md, UI-SPEC.md), in ID order, J15
last.

| # | Check |
|---|---|
| J27 | A hitl Because says why pickup literally cannot (the system is outside every repo it reaches, it has no credential, the step is a human-only ceremony), never risk, doubt, or judgment |
| J28 | Every criterion is one the model can check, through a listed test seam or a No-TDD check; none uses a visual adjective or needs human judgment |
| J29 | Each UI state frame in Required behavior is a complete text spec: every numbered part names the element, its component or token, its position relative to named elements, and its exact text, and every UI criterion points at a part |
| J30 | Each step ends green and names the test or check that turns green |

## Cold read

(WRITE.md step 9.) issue-content's base pass rule, plus the plan matches
in `connector.json`'s `cold_read`: the reader's `plan.files` must be Files
to change's paths, and its `plan.test_seams` the seams in Test seams' rows.
`cold_read_check` compares them, and a mismatch fails: pickup follows the
tables, and the reader's plan is the best evidence of what a floor model
would do instead. When the issue's Repo isn't the home repo, run the brief
with `--repo <clone>`, the clone Read the code used.
