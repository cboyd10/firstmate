<!-- Audience: agent + human. What a debug connector supplies to the debug loop: its slots, its connector.json, the intake JSON its command prints, and the invariants it never bends. A test checks every debug connector.json against this file. -->
# The debug connector contract

A debug connector is an ordinary skill the user invokes with an issue's
id, a description of what's broken, or an effort number. Its SKILL.md
says to follow `LOOP.md` and adds only what its slots name; its
`connector.json` fills the slots below. The loop never names a connector,
and a connector never adds, skips, or reorders a rule.

## Slots

| Slot | Need | Supplies | Read at |
|---|---|---|---|
| `intake` | required | the command that reads one input: `{input}` in, one intake JSON object out (below), or `{"kind": "text"}` when the input isn't an id | session start, INTAKE |
| `planning` | required | the planning connector's name, which plans and releases the fix | INTAKE (`effort_map create --connector`), HAND OFF |
| `stack` | optional | the file that says what the agent runs itself, what goes through the user, and where bugs hide on the stack | session start, REPRODUCE, TEST |
| `route` | optional | the file with STATE's extra questions and a route that ends the effort without planning | STATE, HAND OFF |
| `evidence` | optional | the file listing the observability sources the team has, what each answers, how to ask for it, and the monitoring and alerting tools a candidate can name | STATE, TEST, CONFIRM |
| `reply` | required | the file that says how a paste-ready comment is formatted: markup and length | OUTCOME |
| `wording` | required | the tracker's name, an issue id example, and the debug command | every message |

A waived `stack` means the stack is inferred from the repo's build files.
A waived `evidence` means the sources are inferred from the repo (its
logging library, metrics client, error tracker). A waived `route` means
every confirmed cause goes to planning.

## connector.json

One file in the connector's folder. `scripts/debug_connector.py` loads and
checks it; nothing else parses it. A fictional example:

```json
{
  "contract": 1,
  "loop": "debug-loop",
  "name": "debug-example-issue",
  "tracker": "Example Tracker",
  "slots": {
    "intake":   {"run": "example_debug_intake {input}"},
    "planning": {"value": "plan-example-issues"},
    "stack":    {"file": "STACK.md"},
    "route":    {"waive": "every confirmed cause goes to planning"},
    "evidence": {"file": "EVIDENCE.md"},
    "reply":    {"file": "SKILL.md#Reply"},
    "wording":  {"value": {"tracker": "Example Tracker", "id_example": "EX-12",
                           "command": "/debug-example-issue"}}
  }
}
```

Rules:
- `"loop": "debug-loop"` marks a debug connector; the other loops skip the
  file. `name` is the connector's folder name; `tracker` names the
  tracker.
- Every slot in the table appears. A required slot has `file`, `run`, or
  `value`, never `waive`; an optional one has those or `waive` with a
  one-line reason.
- `file` is relative to the connector's folder, or
  `~/.agents/skills/<skill>/FILE`; a `#Heading` suffix names a heading that
  exists in that file. `run` is a script in the connector's `scripts/` or
  such a path. `{input}` is the only placeholder, and `intake` must take
  it.
- `planning.value` names a planning connector that exists.
- `wording.value` has `tracker`, `id_example`, and `command`, where
  `command` is `/` followed by the connector's name.

## The intake JSON

The `intake` command prints one JSON object on stdout:

```json
{"kind": "issue", "id": "EX-12", "url": "https://...", "type": "Bug",
 "status": "Open", "started": false, "assignee": null,
 "title": "...", "text": "the description",
 "comments": [{"author": "...", "at": "2026-11-30T10:02", "text": "..."}],
 "attachments": ["screenshot.png"], "parent": null}
```

- `started` follows the tracker's own rule for started work; `assignee`
  is a display name or null.
- A connector whose tracker doesn't use comments or assignees prints
  `"comments": []` and `"assignee": null`.
- `type` is the tracker's issue type, or `issue` when it has none.
- `parent` is the parent's id when the issue is a sub-task, else null.
- Input that isn't an id prints `{"kind": "text"}` and exit 0.
- Exit 2 with one line on stderr: an id the tracker doesn't have. Exit 3:
  the tracker can't be reached; LOOP.md says to ask for the issue's text.

## Invariants

No connector bends these:
- the rule order in LOOP.md, and `diagnosis check` deciding the next rule
  from DIAGNOSIS.md;
- read-only on the tracker: debug posts, edits, and moves nothing there,
  and never touches production;
- probes only in the debug worktree, never in the user's checkout; no
  change to behavior as a probe;
- one hypothesis under test at a time, each with its falsifier;
- the user confirms the cause and chooses every outcome; the agent never
  declares one;
- a confirmed cause goes to planning, written in planning's format, and
  planning writes the ticket, unless the connector's `route` ends the
  effort another way.
