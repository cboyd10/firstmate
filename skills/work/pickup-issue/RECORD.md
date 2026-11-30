<!-- Audience: agent. The format of every file in a pickup record, read by the main session, pickup-implementer, and pickup-reviewer. -->
# The pickup record

One folder per pickup: `~/firstmate/pickups/{repo}-{KEY}/`
(`$FIRSTMATE_HOME` moves the root). Scripts check every file below and
refuse to go on until it's valid.

| File | Written by | Holds |
|---|---|---|
| `state.json` | scripts only | stage, round, worktree, base, snapshots, history |
| `PICKUP.md` | scripts and the main session | the one file the user reads |
| `issue.json` | pickup_start | the issue as fetched; every brief uses it |
| `criteria.json` | pickup_start, pickup_approve | criteria rows with their IDs |
| `pre-brief.md` | pickup_start, pickup_approve | the PRE-REVIEW BRIEF |
| `approach.json` | main session | the APPROACH, approved with "go" |
| `trace.json` | implementer | which file serves which criterion, and the choices made |
| `checks/` | pickup_check | verify command logs |
| `round-N/brief.md` | pickup_check | the REVIEW BRIEF for round N |
| `round-N/findings.json` | reviewer | the round's findings |
| `round-N/routing.json` | main session | routing, causes, and the user's answers |

`LOC` below is `{"file": "path", "line": 12, "end": 20, "label": "…"}`;
`end` and `label` are optional. Paths are relative to the worktree.

## PICKUP.md

Script sections sit between `pickup:{name}` and `/pickup:{name}` HTML
comment markers and are rewritten in place: Issue, Approach,
Implementation, Checks, Review rounds, Issue gaps. Never edit inside them.
The main session writes only these two:

**Orientation**: three headings.
- `What exists`: the code the change builds on, each point with
  `file:line`.
- `What will change`: files to add or edit, and why, one line each.
- `Open points`: anything the grilling must settle. Empty once it has.

**Grilling**: one entry per question, in order:
`**Q{n}.** {question}` then `**A.** {answer}` on the next line. Note a
glossary term written as `(glossary: TERM)` after the answer.

## criteria.json

Script-owned. Rows come from the issue's planned sections, numbered in issue
order: `AC` acceptance criteria, `TC` test criteria, `TR` technical
requirements, `SS` should still. `OC` rows come from approach.json's
`oc_rows`. Nobody renumbers a row.

    {"scope": "task FAC-413 of FAC-412", "planned": true,
     "rows": [{"id": "AC-1", "type": "AC|TC|TR|SS|OC", "quote": "exact issue text",
               "source": "FAC-412 · Acceptance Criteria",
               "scope": "in|elsewhere|na", "reason": "elsewhere and na only"}]}

## approach.json

    {"key": "FAC-413",
     "summary": ["what changes, one line each, at most 5"],
     "paths": ["src/main/java/…/HoldController.java", "src/main/java/…/hold/"],
     "layers": ["spring-boot", "testing"],
     "test_seams": [{"seam": "POST /holds", "catches": "…", "misses": "…"}],
     "no_tdd": [{"criteria": ["TR-2"], "reason": "configuration", "check": "build + app starts"}],
     "verify": [{"name": "tests", "cmd": "./mvnw -q test", "timeout_min": 45},
                {"name": "lint", "cmd": "npm run lint"}],
     "docs": [{"path": "README.md", "for": "ALL-7"}],
     "out_of_scope": ["…"],
     "criteria_scope": {"SS-2": {"scope": "na", "reason": "…"}},
     "oc_rows": [{"quote": "exact issue text", "source": "FAC-413 · Description"}],
     "base": "origin/master"}

- `paths`: exact files, or folders ending in `/`. Every changed file must
  fall under one.
- `layers`: layer names from shared-ruleset and team-ruleset; they pick the
  rules both briefs carry.
- Every test seam has `catches` and `misses`. Every `no_tdd` line has a
  `reason` and a `check`.
- At least one `verify` command. `timeout_min` defaults to 15; it's a
  ceiling for a hung command, never a wait.
- `docs`: each doc to update and the criterion or rule (`ALL-7`) it serves.
- `oc_rows`: only when criteria.json says `"planned": false`.

## trace.json

The implementer keeps it current while it works.

    {"files": {"src/…/HoldService.java": {"serves": ["AC-1", "TR-1"], "kind": "prod|test|doc"}},
     "criteria": {"AC-1": {"code": [LOC], "tests": [LOC]}, "TR-2": "no-tdd"},
     "choices": [{"choice": "…", "alternative": "…", "reason": "…",
                  "cite": "file:line or FAC-412 · section", "adr_candidate": false}]}

- `files`: every changed or added file, including tests and docs. `serves`
  holds criteria IDs or ruleset rule IDs (`ALL-7` for a doc).
- `criteria`: every in-scope row: where the code meets it and the test that
  proves it, or `"no-tdd"` where an approach.json `no_tdd` line covers it.
  A Should still (`SS-`) row may cite code and an existing test the change
  left alone.
- `choices`: every judgment call the issue didn't settle, with the
  alternative you didn't take, why, and a citation. A glossary term the code
  needs but the glossary lacks is a choice too. `adr_candidate: true` when
  the choice is hard to reverse, surprising without context, and a real
  trade-off.

## round-N/findings.json

The reviewer writes it; nobody else edits it.

    {"round": 2, "mode": "full|rereview", "tree": "snapshot sha from the brief",
     "issue_checks": {"what": {"pass": true, "quote": "…", "source": "…"},
                      "why": {"pass": false, "gap": "…"}, "criteria": {"pass": true, "quote": "…", "source": "…"}},
     "criteria": {"AC-1": {"status": "met|not_met|cant_tell|elsewhere|na",
                           "code": [LOC], "tests": [LOC], "status_label": "optional"}},
     "findings": [{"id": "F1", "severity": "block|nonblock|question", "status": "open|fixed",
                   "title": "…", "triggers": [{"ref": "AC-1"}], "locations": [LOC],
                   "body": "…", "fixed_reason": "status fixed only"}],
     "candidates": [{"id": "rule:spring-boot:no-field-injection", "kind": "rule|lint",
                     "text": "…", "draft": "rule only", "example": LOC}]}

- `issue_checks` in round 1 only. A failed check is an issue gap, never a
  finding.
- Every in-scope criteria row has a status; `not_met` has a `block` finding
  it triggers.
- Every earlier round's finding ID is still present; new IDs are higher.
  `fixed` needs a `fixed_reason` citing the new code.

## round-N/routing.json

The main session writes it; one entry per open finding, except one the user closed (`accepted` or `review-error`) in an earlier round, which carries forward.

    {"F1": {"route": "fix", "cause": "rule-miss", "cause_note": "…", "instruction": "optional"},
     "F2": {"route": "user", "rule": "1|2|3|4|5|6|stuck|cap", "cause": "issue-gap",
            "cause_note": "…", "question": "…", "answer": "…",
            "resolution": "fix|accepted|review-error", "resolution_note": "…"}}

- `cause`: `issue-gap`, `deviation`, `rule-miss`, or `regression`.
  `review-error` only with the user's `answer`.
- `route: fix` is refused for a finding that already had a fix attempt
  (rule `stuck`) and for any finding in round 3 (rule `cap`).
- `accepted` and `review-error` close a finding; `fix` sends it to the
  implementer.
