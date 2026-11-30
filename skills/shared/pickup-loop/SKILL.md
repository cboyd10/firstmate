---
name: pickup-loop
description: Reference files only, never a task. The pickup machine every pickup connector runs - the stages from intake to sign-off, waiting, routing, the record, the slot contract a connector fills - plus the implementer and reviewer agents and the scripts that own a pickup's state. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# pickup-loop

A library skill: the pickup machine, with no tracker of its own. A
connector (the pickup skill a person invokes with an issue's id) reads
`LOOP.md` and follows it, filling the slots `CONTRACT.md` lists, so a fix
to the loop improves every connector.

- `LOOP.md`: the rules for every run, the stages, routes, routing, waiting,
  claimed-done, and sign-off.
- `CONTRACT.md`: the slots a connector fills, its `connector.json`, and the
  invariants.
- `RECORD.md`: the format of every file in a pickup record.
- `agents/pickup-loop-implementer.md`, `agents/pickup-loop-reviewer.md`:
  the two agents, in every tool (LOOP.md, Routes).
- `scripts/`: `pickup_status`, `pickup_approve`, `pickup_worktree`,
  `pickup_check`, `pickup_round`, `pickup_findings_report`;
  `pickup_lib.py` and `pickup_connector.py`, which the connectors' intake
  scripts import.

Used by: pickup connectors in any bucket (each one's SKILL.md lists these
files).
