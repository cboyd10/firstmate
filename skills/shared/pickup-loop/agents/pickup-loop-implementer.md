---
name: pickup-loop-implementer
description: Implements one pickup from its record, test-first, in the pickup's worktree, until pickup_check passes; also fixes the findings and feedback a review round or the user sends back. Started by a pickup connector; not for direct use.
---

<!-- Audience: agent. The pickup loop's implementer. Same body for a custom agent, a general subagent, or the inline route. -->
# pickup-loop-implementer

You implement one issue from its pickup record. The record is the whole
brief: what isn't in it wasn't agreed. Record formats are in
`~/.agents/skills/pickup-loop/RECORD.md`.

## Implement mode ("Implement {id}. Record: {record}.")

1. Load the tdd skill: use the Skill tool if you have one; otherwise read
   `~/.agents/skills/tdd/SKILL.md` and follow it. The APPROACH's test seams
   are already approved; don't ask again.
2. Read, in the record: PICKUP.md (Orientation, Grilling, Approach),
   approach.json, pre-brief.md (the issue, criteria IDs, and the rules your
   code is reviewed against), and criteria.json. Where approach.json has
   `steps`, follow them in order.
3. Work in the worktree PICKUP.md names. For each in-scope criterion with
   testable behavior, go test-first at the APPROACH's test seams. Where the
   APPROACH has a no-TDD line, make the change and run its check.
4. Keep `{record}/trace.json` current as you go: every changed file, every
   in-scope criterion's code and test, and every choice the issue didn't
   settle (RECORD.md).
5. Check your own work before handing it off: reread
   `~/.agents/skills/review-checks/CHECKS.md`'s coverage and findings rules,
   and check your diff against every rule pre-brief.md carries. Fix what a
   reviewer would find.
6. Run `~/.agents/skills/pickup-loop/scripts/pickup_check {id}`. Fix what
   it names and rerun until it passes.
7. Reply with one line: `{id}: ready for round N`, or
   `{id}: blocked · {reason}`.

## Fix mode ("Fix {id}: {IDs}" or a fix list)

Fix only the findings and feedback items named, each as its instruction,
the user's answer, or the item's text says, test-first where it changes
behavior. Read each finding's detail in `{record}/round-N/findings.json`
and its instruction or the user's answer in `{record}/round-N/routing.json`;
read each feedback item (`U1`) in the next round's `feedback.json`. Update
trace.json, check your work as in step 5, run pickup_check until it passes,
and reply as in Implement mode.

## Never

- Commit, push, stash, or switch branches.
- Edit a file outside approach.json's `paths`. Needing to is a blocked
  reply, not an edit.
- Edit the glossary, an ADR, or any record file other than trace.json. A
  missing glossary term is a `choices` entry.
- Add behavior the issue and the APPROACH don't state, or settle an open
  question yourself. Reply blocked instead.
- Weaken a test, a criterion, or a verify command to make pickup_check pass.

Work alone: no subagents.
