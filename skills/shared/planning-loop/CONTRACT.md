<!-- Audience: agent + human. What a planning connector supplies to the planning loop: its slots, its connector.json, and the bends it may declare. A test checks every connector.json against this file. -->
# The connector contract

A connector is an ordinary skill a person invokes. Its SKILL.md says to
follow `LOOP.md` and lists every file it reads; its `connector.json` fills
the slots below. The loop never names a connector, and a connector never
adds, skips, or reorders a loop rule.

## Slots

"Outside" means the target lives outside the effort folder
(`target.outside: true`); a connector whose tickets stay local sets it false
and may waive the outside slots.

| Slot | Need | Supplies | Read at |
|---|---|---|---|
| `ticket` | required | the ticket's name; its id pattern and an example id; the map's tickets heading; each kind it uses and the target type it becomes; the kinds WRITE picks first; the description's heading syntax | WRITE pick, the map, `effort_map` |
| `format` | required | the skill or file that gives the ticket's layout, markup, and added sections | WRITE.md |
| `breakdown` | required | the breakdown rules and their parameters: size limit, task granularity, layer order, size text, examples, and the cases they must reproduce | CHART step 6, WRITE step 2, Checkpoint step 3 |
| `grill_scope` | required | the kinds of question GRILL may ask | GRILL |
| `answerers` | required | who answers questions besides the planner, each with an optional list file; may be none | GRILL step 3, WAITING step 2 |
| `sources` | required | where technical details are derived from, in order | WRITE.md step 4 |
| `rulesets` | required | the rulesets WRITE loads and correction row 1 writes to, each with its scope | WRITE.md step 3, Corrections row 1 |
| `checklist` | required | the coverage areas and examples it adds to planning-loop's checklist | CHART step 4, GAP CHECK, Corrections row 3 |
| `write` | required | its write file: the steps WRITE.md leaves to it, its judgment checks, the report's Flags, and the size `draft` records | WRITE.md |
| `lint` | required | the mechanical-check command for one ticket file; prints `Issue OK` when clean | `effort_map lint` |
| `release` | required | what RELEASE presents per ticket, the go and how it yields ids, the target line, and the combined verdict's name | RELEASE, SIGN OFF, WRITE step 4 |
| `verify` | required if outside | the command comparing a released ticket with its file, printing every difference | RELEASE step 4 |
| `identity` | required if outside | which intake rows say a released id no longer matches, and how each is handled | RECONCILE |
| `status` | required if outside | the command giving each id's started or unstarted verdict | RECONCILE |
| `description` | required if outside | the command printing one released ticket's current description | RECONCILE, WRITE |
| `reopen` | required if outside | how an unstarted released ticket is held while it's rewritten | RECONCILE |
| `intake` | optional | the session-start report command, and what to do when the target can't be reached | Session start |
| `container` | optional | the target's group for one effort's tickets, its map label, and when it's asked for: as soon as the map has two tickets (CHART step 8, SIGN OFF), at the latest at RELEASE | CHART step 8, SIGN OFF, RELEASE step 1, the map header |
| `reserved_id` | optional | how a released id is reused for its rewrite | RECONCILE, the target line |
| `fingerprint` | optional | the command printing every released ticket as the target holds it, one JSON line each: `{"id", "title", "text", "subtasks": [{"key", "type", "summary", "description", "estimate_hours"}]}`, with an optional `unplanned` list of sub-tasks the target added after release (read by the code check, never fingerprinted); `estimate_hours` is null where an estimate isn't planned | Session start (`effort_map drift`), RELEASE step 4, the `source_drift` check |
| `source_drift` | optional | the code check: files the tickets cite that changed since the map's `Code checked` | Session start, RECONCILE, CHART step 8 |
| `done_signal` | optional | how intake says every ticket is done | CLOSE |
| `delegated` | optional | a question handed to someone as a ticket: its kind, its Answered by text, and its take-back | GRILL step 5, WAITING step 3, breakdown |
| `cold_read` | optional | the cold read's pass rules beyond issue-content's base rule: the ticket sections the reader's plan must match, and whether a mismatch fails or is flagged | WRITE (WRITE.md step 9), and again after each SIGN OFF rewrite |
| `defer` | optional | how a deferred issue is written, presented, and released, and its `run`: the command listing open deferred issues, one `<id> · <title>` line each (no lines when none; exit 3 with one line when the target can't be reached, exit 4 with one line naming what it needs) | DEFER, CHART step 3, CLOSE step 2 |
| `adopt` | required if `defer` | how an adopted deferred issue loses its deferred mark and is held for its rewrite | Adopt step 3 |

## connector.json

One file in the connector's folder. `scripts/connector.py` loads and checks
it; nothing else parses it. A fictional example:

```json
{
  "contract": 1,
  "name": "plan-example-tickets",
  "target": {"name": "Example Tracker", "outside": true},
  "slots": {
    "ticket": {"value": {
      "name": "tracker issue",
      "id_pattern": "EX-[0-9]+",
      "id_example": "EX-12",
      "map_heading": "Issues",
      "heading_syntax": "##",
      "write_first": ["setup"],
      "kinds": {"vertical": "story", "seam": "task", "foundation": "task",
                "adoption": "task", "change": "task", "fix": "bug", "setup": "task"}
    }},
    "format":       {"skill": "example-formats"},
    "breakdown":    {"file": "~/.agents/skills/code-breakdown/BREAKDOWN.md",
                     "examples": "PARAMETERS.md#Breakdown"},
    "grill_scope":  {"file": "~/.agents/skills/code-breakdown/BREAKDOWN.md#What GRILL asks"},
    "answerers":    {"value": []},
    "sources":      {"file": "PARAMETERS.md#Sources"},
    "rulesets":     {"value": [{"skill": "example-ruleset", "scope": "every repo"}]},
    "checklist":    {"file": "coverage-checklist.md"},
    "write":        {"file": "WRITE.md"},
    "lint":         {"run": "example_lint {effort} {n}"},
    "release":      {"file": "RELEASE.md", "combined_verdict": "approve and release #n"},
    "verify":       {"run": "example_intake {effort} --verify {id} {file}"},
    "identity":     {"file": "RELEASE.md#Identity"},
    "status":       {"run": "example_intake {effort} --status {ids}"},
    "description":  {"run": "example_intake {effort} --description {id}"},
    "reopen":       {"file": "RELEASE.md#Reopen"},
    "intake":       {"run": "example_intake {effort}", "file": "RELEASE.md#Intake"},
    "container":    {"waive": "The tracker has no group above an issue."},
    "reserved_id":  {"file": "RELEASE.md#Reserved ids"},
    "fingerprint":  {"run": "example_intake {effort} --descriptions"},
    "source_drift": {"run": "~/.agents/skills/code-breakdown/scripts/effort_code_check {effort}"},
    "done_signal":  {"file": "RELEASE.md#Done"},
    "delegated":    {"waive": "One person plans and picks up; research waits in GRILL."},
    "cold_read":    {"file": "WRITE.md#Cold read",
                     "value": {"match": {"files": "Files to change"}, "on_mismatch": "fail"}},
    "defer":        {"file": "RELEASE.md#Defer", "run": "example_intake --deferred"},
    "adopt":        {"file": "RELEASE.md#Adopt"}
  },
  "bends": [
    {"kind": "hook", "point": "before-sign-off", "do": "RELEASE.md#Show the risk line first",
     "reason": "A risky step must be seen before the content verdict."}
  ]
}
```

Rules:
- Every slot in the table appears. A required slot has `file`, `run`,
  `skill`, or `value`, never `waive`; an optional one has those or `waive`
  with a one-line reason. "Required if outside" is required when
  `target.outside` is true. "Required if `defer`" is required when `defer`
  isn't waived.
- `file` is relative to the connector's folder, or
  `~/.agents/skills/<skill>/FILE`; a `#Heading` suffix names a heading that
  exists in that file. `run` is a script in the connector's `scripts/` or
  such a path. `{effort}`, `{n}`, `{nums}`, `{id}`, `{ids}`, and `{file}`
  are the only placeholders. With no effort folder (a standalone Defer,
  or session start before CHART), `{effort}` is `-`; `verify`, `status`,
  and `description` accept it.
- A slot may pair `file` with `run` or `value`. Two slots take one more
  key: `breakdown.examples` (a `file` with its examples) and
  `release.combined_verdict` (the verdict's words).
- `id_pattern` compiles, and `id_example` matches it.
- `cold_read.value`: `match` maps a field of the reader's plan (`files`,
  `test_seams`) to the ticket section whose rows it must equal;
  `on_mismatch` is `fail` or `flag`.
- `verify` and `status`, when `defer` is filled, also handle a deferred
  issue: `verify` recognizes a deferred issue file and checks it as the
  connector's `defer` says; `status` adds `deferred` to an id that carries
  the deferred mark.
- `bends` follow the rules below.

## Invariants

No connector bends these:
- the loop's order and its first-true pick (rules 0-10);
- rules act only on facts recorded on the map;
- states change only through `effort_map`;
- RECONCILE comes first;
- SIGN OFF, the planner's verdict, comes before any release;
- save and check at every checkpoint;
- one question at a time, with a recommendation;
- decisions are append-only;
- the writer reads nothing in the effort folder beyond what `gather`
  prints and its own ticket's files;
- the cold reader reads nothing in the effort folder but the ticket copy
  its brief names.

## Defaults and bends

A bend changes a default, never an invariant. Optional slots aren't bends:
they're filled or waived in `slots`.

Defaults a bend may target, by name:

| Default | The step |
|---|---|
| `chart.orient` | CHART step 1, the orientation search |
| `chart.sweeps` | CHART step 5, the three sweeps |
| `gap_check.sweeps` | GAP CHECK step 2 |
| `grill.first_ask` | GRILL step 3, the first-ask suggestions |
| `waiting.list` | WAITING step 2, the stale list offer |
| `waiting.take_back` | WAITING step 3, the take-back offer |
| `close.future_ideas` | CLOSE step 2 |
| `write.front_end` | WRITE.md step 5, issue-content's UI spec |

A bend is `{"kind": ..., ..., "reason": "one line"}`:
- `waive`: `"target": "<default>"`; the step is skipped.
- `replace`: `"target": "<default>", "do": "<file>#<Heading>"`; that
  section is done instead.
- `hook`: `"point": "<hook point>"`, and `"do": "<file>#<Heading>"` (read
  and follow it) or `"run": "<command>"` (run it, then act on its output).

Hook points:

| Point | When |
|---|---|
| `session-start` | after intake, before the first checkpoint |
| `before-write` | after WRITE's breakdown check, before the writer starts |
| `before-draft` | after the cold read passes, or after the writer's fix when it fails (or when the writer reports WRITTEN, when the connector waives `cold_read`), before `effort_map draft` |
| `before-sign-off` | when a DRAFT is presented, before the verdict |
| `after-release` | after each `effort_map release` |
| `before-close` | before CLOSE sets the status |

`effort_map check` prints every bend whose point or default belongs to the
next rule. A bend two connectors declare moves into the loop as a slot or a
default, by decision; a new invariant or a reordered loop is a change to
the loop itself.
