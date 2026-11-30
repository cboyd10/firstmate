<!-- Audience: agent. The format of every file in a pickup record, read by the main session, pickup-loop-implementer, and pickup-loop-reviewer. -->
# The pickup record

One folder per pickup: `~/firstmate/pickups/{repo}-{id}/`
(`$FIRSTMATE_HOME` moves the root), named as the connector's `id` slot
says. Scripts check every file below and refuse to go on until it's valid.

| File | Written by | Holds |
|---|---|---|
| `state.json` | scripts only | connector, stage, round, worktree, base, waiting, snapshots, history |
| `PICKUP.md` | scripts and the main session | the one file the user reads |
| `issue.json` | the intake | the issue as fetched; every brief uses it |
| `criteria.json` | the intake, pickup_approve | criteria rows with their IDs |
| `pre-brief.md` | the intake, pickup_approve | the PRE-REVIEW BRIEF |
| `approach.json` | main session, or the connector's script | the APPROACH |
| `waiting.json` | scripts; the main session writes answers | the open questions while the stage is waiting |
| `waited.json` | pickup_status | every earlier waiting, with its answers |
| `revision/` | pickup_status --revision | a REVISION of the issue and its lint output |
| `trace.json` | implementer | which file serves which criterion, and the choices made |
| `checks/` | pickup_check, pickup_approve | verify command logs; `base-1.log` is base verify |
| `round-N/feedback.json` | pickup_status --feedback | the user's feedback after claimed-done, for round N |
| `round-N/brief.md` | pickup_check | the REVIEW BRIEF for round N |
| `round-N/findings.json` | reviewer | the round's findings |
| `round-N/routing.json` | main session | routing, causes, and the user's answers |

A connector may keep files of its own in the record; its SKILL.md names
them.

`LOC` below is `{"file": "path", "line": 12, "end": 20, "label": "…"}`;
`end` and `label` are optional. Paths are relative to the worktree.

## PICKUP.md

Script sections sit between `pickup:{name}` and `/pickup:{name}` HTML
comment markers and are rewritten in place: Issue, Approach,
Implementation, Checks, Review rounds, Issue gaps, Waiting, Revision. Never
edit inside them.
The main session writes only these two:

**Orientation**: three headings.
- `What exists`: the code the change builds on, each point with
  `file:line`.
- `What will change`: files to add or edit, and why, one line each.
- `Open points`: anything the grilling must settle. Empty once it has.

**Grilling**: one entry per question, in order:
`**Q{n}.** {question}` then `**A.** {answer}` on the next line. Note a
glossary term written as `(glossary: TERM)` after the answer. A `choice`
answer from a waiting goes here too, as `**Q{n}.** ({W id}) {question}`.

## state.json

Script-owned. `connector` names the pickup connector's skill; scripts find
its folder by name from the skills root. `stage` is one of `approach`,
`implementing`, `round-N`, `waiting`, `claimed-done`, `signed-off`,
`abandoned`. `waiting` is `{"reason", "resume_to", "since", "flag"}` while
the stage is waiting, else null. `cycle_start` is the round at the last
claimed-done (0 before one); the round cap counts from it. `abandoned` is
`{"reason", "cause", "round"}`; round 0 with cause `issue-gap` is an intake
refusal. `base_red_accepted`, `stale_accepted`, and `blockers_accepted`
turn true when the user answers that waiting with a `choice` to go on; the
script that checks it then skips the check. `last_verify` holds the last
passing `pickup_check`'s verify results (`name`, `ok`, `seconds`).

## waiting.json

Scripts write it with the questions; the main session writes only
`answer`, `kind`, and, for a question from a finding, `resolution` and
`resolution_note`.

    {"reason": "base-red|stale|blockers|hitl|compact|findings|blocked|reviewer-failed|cap|stuck|feedback",
     "resume_to": "approach|implementing|round-N|claimed-done",
     "questions": [{"id": "W1", "text": "…", "recommended": "…", "source": "F3|intake|implementer|cap",
                    "answer": null, "kind": "choice|revision|scope",
                    "resolution": "fix|accepted|review-error (from a finding)", "resolution_note": "…",
                    "flag": "optional: this question's planning rule, as below"}],
     "flag": {"rule": "~/.agents/skills/<planning skill>/<FILE>.md#<section>", "why": "…"}}

- `flag` is null unless the connector's `stops` slot writes flags. A
  question from a flagged routing entry carries that entry's `flag`; the
  waiting's own `flag` is the first of them, or the intake's.
- `pickup_status --resume` refuses while any question lacks an answer and
  kind, while a `scope` answer stands, while a finding's question lacks its
  resolution, and while a `revision` answer has no linted REVISION.
- A finding's answer, resolution, and note are copied into that round's
  routing.json by `pickup_round`.

## round-N/feedback.json

Written by `pickup_status --feedback` at claimed-done, for the next round.

    {"items": [{"id": "U1", "source": "user|thread", "text": "…",
                "thread_id": null, "path": null, "line": null}]}

Every item is routed fix. The implementer fixes them before round N; the
reviewer carries each one as a finding with its `source`.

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
     "summary": ["what changes, one line each, at most 6"],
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
     "steps": ["optional: the issue's planned steps, in order"],
     "base": "origin/master"}

- `paths`: exact files, or folders ending in `/`. Every changed file must
  fall under one.
- `layers`: layer names from the rulesets the connector's `scope` slot
  names; they pick the rules both briefs carry.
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
                   "body": "…", "fixed_reason": "status fixed only",
                   "source": "optional: review|user|thread|ci"}],
     "candidates": [{"id": "rule:spring-boot:no-field-injection", "kind": "rule|lint",
                     "text": "…", "draft": "rule only", "example": LOC}]}

- `issue_checks` in round 1 only. A failed check is an issue gap, never a
  finding.
- Every in-scope criteria row has a status; `not_met` has a `block` finding
  it triggers.
- Every earlier round's finding ID is still present; new IDs are higher.
  `fixed` needs a `fixed_reason` citing the new code.
- A feedback item (round-N/feedback.json) becomes a finding with its
  `source` and its item ID in the title (`U1: …`). Findings the review
  found need no `source`.

## round-N/routing.json

The main session writes it; one entry per open finding, except one the user closed (`accepted` or `review-error`) in an earlier round, which carries forward.

    {"F1": {"route": "fix", "cause": "rule-miss", "cause_note": "…", "instruction": "optional"},
     "F2": {"route": "user", "rule": "1|2|3|4|5|6|stuck|cap", "cause": "issue-gap",
            "cause_note": "…", "question": "…", "recommended": "…", "answer": "…",
            "resolution": "fix|accepted|review-error", "resolution_note": "…",
            "flag": {"rule": "~/.agents/skills/<skill>/<FILE>.md#<heading>", "why": "…"}},
     "F3": {"route": "choice", "rule": "1|2|3|4|5|6", "cause": "issue-gap", "cause_note": "…",
            "choice": "…", "cite": "file:line, #41 · section, or an ADR",
            "resolution": "fix|accepted|review-error", "resolution_note": "…", "instruction": "fix only"},
     "F4": {"route": "proceed", "rule": "5", "cause": "deviation", "cause_note": "…",
            "choice": "…", "cite": "…", "instruction": "…"}}

- `cause`: `issue-gap`, `deviation`, `rule-miss`, or `regression`.
  `review-error` only with the user's `answer`, or a `choice` resolved
  `review-error`.
- Each `user`, `choice`, or `proceed` entry's rule does that in the
  connector's `stops` slot. A `user` entry on rules 1-6 needs `flag` when
  the slot writes flags; the rule is a real file and heading.
- A fix (`fix`, `proceed`, or a `choice` resolved `fix`) is refused for a
  finding that already had a fix attempt (rule `stuck`) and for any
  finding in the third round since the last claimed-done (rule `cap`).
- A `user` entry with no resolution sends the pickup to waiting: its
  `question` and `recommended` become a waiting.json question. Write the
  answer there; `pickup_round` copies it back here.
- `accepted` and `review-error` close a finding; `fix` sends it to the
  implementer.
