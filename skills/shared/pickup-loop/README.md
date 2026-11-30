<!-- Audience: human. What the pickup-loop library is and who uses it. -->
# pickup-loop

The pickup machine, shared by every pickup connector (the skill you type
with an issue's id). It holds the stages from intake to sign-off,
the record format, the implementer and reviewer agents, and the scripts
that own a pickup's state. You never run it directly; turn it off as a
skill in Junie (`/skills`), like the other library skills.

| File | For |
|---|---|
| `LOOP.md` | The stages, routes, routing, waiting, claimed-done, and sign-off. |
| `CONTRACT.md` | What a connector fills in, and what it can never change. |
| `RECORD.md` | The format of every record file. |
| `agents/` | The implementer and reviewer agents. |
| `scripts/` | Status, approval, worktree, checks, rounds, and the findings report. |
