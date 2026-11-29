<!-- Audience: human. For teammates: what planning-loop is. -->
# planning-loop

The planning machine, not a task: you never run it, and Junie users should
disable it in `/skills`.

Every planning skill you run (one per place tickets go, such as a tracker)
works the same way: it charts an effort, grills you one question at a time,
writes each ticket in a separate context, has you sign it off, and releases
it. That shared loop lives here, so a fix to it improves every planning
skill. The skill you run supplies what differs: what a ticket is, how it's
written and checked, and how it reaches its target.

| File | For |
|---|---|
| `LOOP.md` | The loop: session start, the rules in order, checkpoints, corrections. |
| `WRITE.md` | How one ticket is written and checked. |
| `CONTRACT.md` | What a planning skill must supply, and what it may change. |
| `MAP-FORMAT.md` | The effort folder and its files. |
| `coverage-checklist.md` | The areas every effort is asked about. |
| `scripts/` | The effort map's bookkeeping and checks, and the context hook. |
| `agents/ticket-writer.md` | Writes or revises one ticket in a fresh context, in Claude Code and Junie alike. |
