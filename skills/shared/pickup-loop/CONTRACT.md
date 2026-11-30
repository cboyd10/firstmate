<!-- Audience: agent + human. What a pickup connector supplies to the pickup loop: its slots, its connector.json, and the invariants it never bends. A test checks every pickup connector.json against this file. -->
# The pickup connector contract

A pickup connector is an ordinary skill the user invokes with one issue's
id. Its SKILL.md says to follow `LOOP.md` and adds only what its slots
name; its `connector.json` fills the slots below. The loop never names a
connector, and a connector never adds, skips, or reorders a stage.

## Slots

| Slot | Need | Supplies | Read at |
|---|---|---|---|
| `id` | required | the id pattern and an example, and an optional alias for other ways of writing it; how the record (`{repo}-{id}`) and the branch and worktree are named | every script, Start |
| `intake` | required | the intake command, and the file that says how to follow its output: refusals, blockers, the base, which task | 1 · Intake |
| `scope` | required | the scope file the reviewer reads after CHECKS.md, and the scope module and rulesets review-checks is handed (ADR 0018) | both briefs, pickup_approve, pickup_round, the reviewer |
| `approach` | required | `grill` with the file of its orient, grill, and gate steps, or `script` with the command that writes approach.json | 2 · Approach |
| `branch` | required | how the branch and worktree are made, and when | 2 · Approach, 1 · Intake |
| `stops` | required | what each routing rule does (`waiting`, `choice`, or `proceed`; stuck and cap always wait), whether a waiting writes a planning-rule flag, and the file that says how | 5 · Route, 6 · Waiting |
| `finish` | required | what claimed-done does | 8 · Claimed-done |
| `feedback` | optional | the command reading outside feedback at claimed-done, one JSON item per line | 8 · Claimed-done |
| `signoff` | required | what sign-off does | 9 · Sign-off |
| `revise` | required | the planning connector's format, write, and content files, the lint for one REVISION file, and how a REVISION is released | 6 · Waiting |
| `base_verify` | required | where base verify runs: `approve` (in pickup_approve, after the worktree) or `intake` | 2 · Approach, 1 · Intake |
| `hitl` | optional | the assisted run for an issue only a person can do | 1 · Intake |

## connector.json

One file in the connector's folder. `scripts/pickup_connector.py` loads and
checks it; nothing else parses it. A fictional example:

```json
{
  "contract": 1,
  "loop": "pickup-loop",
  "name": "pickup-example-issue",
  "tracker": "Example Tracker",
  "slots": {
    "id":          {"value": {"pattern": "EX-[0-9]+", "example": "EX-12",
                              "alias": {"pattern": "#?([0-9]+)", "id": "EX-\\1", "example": "12"},
                              "record": "{repo}-{id}", "branch": "{id}"}},
    "intake":      {"run": "example_pickup_start {id}", "file": "SKILL.md#Intake"},
    "scope":       {"file": "~/.agents/skills/example-formats/REVIEW-SCOPE.md",
                    "value": {"module": "~/.agents/skills/example-formats/scripts/example_review_scope.py",
                              "rulesets": ["shared-ruleset"]}},
    "approach":    {"value": "script", "run": "example_pickup_start {id} --approach"},
    "branch":      {"file": "SKILL.md#Branch"},
    "stops":       {"file": "SKILL.md#Stops",
                    "value": {"rules": {"1": "waiting", "2": "waiting", "3": "choice", "4": "choice",
                                        "5": "proceed", "6": "choice", "stuck": "waiting", "cap": "waiting"},
                              "flag": true}},
    "finish":      {"file": "SKILL.md#Finish"},
    "feedback":    {"run": "example_pickup_pr {id} --threads"},
    "signoff":     {"file": "SKILL.md#Sign-off"},
    "revise":      {"file": "SKILL.md#Revise",
                    "value": {"format": "~/.agents/skills/example-formats/SKILL.md",
                              "write": "~/.agents/skills/plan-example-issues/WRITE.md",
                              "content": "~/.agents/skills/issue-content/CONTENT.md",
                              "lint": "~/.agents/skills/plan-example-issues/scripts/example_lint --file {file}"}},
    "base_verify": {"value": "intake"},
    "hitl":        {"file": "SKILL.md#Assisted run"}
  }
}
```

Rules:
- `"loop": "pickup-loop"` marks a pickup connector; planning-loop skips the
  file. `name` is the connector's folder name; `tracker` names the tracker.
- Every slot in the table appears. A required slot has `file`, `run`, or
  `value`, never `waive`; an optional one has those or `waive` with a
  one-line reason.
- `file` is relative to the connector's folder, or
  `~/.agents/skills/<skill>/FILE`; a `#Heading` suffix names a heading that
  exists in that file. `run` is a script in the connector's `scripts/` or
  such a path. `{id}`, `{file}`, and `{record}` are the only placeholders.
- `id.value.pattern` compiles and `example` matches it. An optional
  `alias` (`pattern`, `id`, `example`) turns another way of writing an id
  into one the pattern matches; scripts accept either.
- `intake` has both `run` and `file`; `scope` has `file` and `value`
  (`module`, a `.py` file; `rulesets`, at least one ruleset skill);
  `revise` has `file` and `value` (`format`, `write`, `content`, and a
  `lint` that takes `{file}`).
- `stops.value.rules` names every rule (1-6, stuck, cap) once; `flag` is
  true or false.

## Invariants

No connector bends these:
- the stage order (intake, approach, implementing, review rounds,
  claimed-done, signed-off), with waiting reachable from any stage and
  resuming where it left;
- scripts own the state: only scripts write `state.json`, `criteria.json`,
  `findings.json`'s checks, and PICKUP.md's script sections;
- the APPROACH is set before any code;
- test-first wherever behavior is testable;
- review rounds run until clean, up to the cap, counted from the last
  claimed-done;
- every judgment call the issue didn't settle is a choice in trace.json;
- signed-off comes only from the user's explicit word.
