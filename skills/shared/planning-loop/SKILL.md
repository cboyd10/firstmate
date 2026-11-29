---
name: planning-loop
description: Reference files only, never a task. The planning loop every planning connector runs - the loop's rules, how one ticket is written and checked, the slot contract a connector fills, the effort files, and the base coverage checklist - plus the effort_map script and the ticket-writer agent. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# planning-loop

A library skill: the planning machine, with no target of its own. A
connector (the planning skill a person invokes) reads `LOOP.md` and follows
it, filling the slots `CONTRACT.md` lists, so a fix to the loop improves
every connector.

- `LOOP.md`: session start, the loop's rules 0-10, checkpoint, corrections,
  and conduct.
- `WRITE.md`: how one ticket is written and checked.
- `CONTRACT.md`: the slots a connector fills, its `connector.json`, the
  invariants, and the bends a connector may declare.
- `MAP-FORMAT.md`: the effort folder and the formats of its files.
- `coverage-checklist.md`: the requirement areas every effort is asked.
- `scripts/effort_map`: the effort's bookkeeping and checks, and the next
  rule.
- `scripts/connector.py`: loads and checks a connector's `connector.json`
  and runs its commands.
- `scripts/context_signal`: the context-size hook a connector's frontmatter
  runs.
- `agents/ticket-writer.md`: the agent that writes or revises one ticket,
  in every tool (WRITE.md, Writers).

Used by: planning connectors in any bucket (each one's SKILL.md lists these
files).
