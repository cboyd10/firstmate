---
name: debug-loop
description: Reference files only, never a task. The debug machine every debug connector runs - the problem statement, reproduction, hypothesize and test, the user's confirmation, the outcomes, and the hand off to planning - plus the DIAGNOSIS.md format, the slot contract a connector fills, and the scripts that check a diagnosis and a connector. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# debug-loop

A library skill: the debug machine, with no tracker of its own. A
connector (the debug skill a person invokes with an issue's id or a
description of what's broken) reads `LOOP.md` and follows it, filling the
slots `CONTRACT.md` lists, so a fix to the loop improves every connector.

- `LOOP.md`: session start, the rules from INTAKE to HAND OFF, the
  outcomes, the probe and observation rules, and conduct.
- `DIAGNOSIS-FORMAT.md`: the format of an effort's
  `attachments/DIAGNOSIS.md`.
- `CONTRACT.md`: the slots a connector fills, its `connector.json`, the
  intake JSON, and the invariants.
- `scripts/`: `diagnosis` (checks DIAGNOSIS.md and prints the next rule)
  and `debug_connector.py`, which it and the tests import.

Used by: debug connectors in any bucket (each one's SKILL.md names
LOOP.md).
