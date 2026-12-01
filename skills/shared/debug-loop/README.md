<!-- Audience: human. What the debug-loop library is, who uses it, and how a bug goes from report to fix. -->
# debug-loop

The debug machine, shared by every debug connector (the skill you type
with a bug's id or a description of what's broken). It holds the rules
from the problem statement to the confirmed cause, the DIAGNOSIS.md
format, and the scripts that check a diagnosis. You never run it directly;
turn it off as a skill in Junie (`/skills`), like the other library
skills.

| File | For |
|---|---|
| `LOOP.md` | Session start, the rules, the outcomes, probes and observations, and conduct. |
| `DIAGNOSIS-FORMAT.md` | The format of the diagnosis file every effort keeps. |
| `CONTRACT.md` | What a connector fills in, and what it can never change. |
| `scripts/` | `diagnosis` (the format check and the next rule) and the connector loader. |

## From a bug report to a fix: three commands

Each command is your tracker's connector: its README names it.

1. **Debug** (`/debug-…-issue {id or description}`). It states the
   problem with you, reproduces it in its own worktree, and tests one
   hypothesis at a time, asking you for an observation when it can't make
   one itself. It never says it found the cause: you confirm it. Then it
   writes the cause into a planning effort and names the next command. It
   changes nothing on the tracker and never touches production.
2. **Plan** (`/plan-…-issues {NNN}`), in a fresh session. The planning
   loop writes the bug's ticket from the confirmed cause, cold-reads it,
   and you release it as you would any other ticket. An existing bug issue
   is rewritten in place.
3. **Pick up** (`/pickup-…-issue {id}`). The pickup checks that the ticket
   names its root cause, then fixes it test-first, starting from the
   reproduction test the diagnosis kept.

The diagnosis can also end without a ticket: not a bug (a paste-ready
reply explaining the design), not diagnosed (a paste-ready comment saying
what was ruled out and what would settle it; the same debug command
reopens it), or a route your tracker's connector adds.
