<!-- Audience: human. For the lead: what skill-retro does, how to set it up and run it, and what it leaves behind. -->
# skill-retro

skill-retro improves a firstmate skill from how it actually went in its
recent sessions, not from memory. Give it a skill's name. It lists the
Claude Code and Junie sessions that ran the skill, asks what bothered
you, reads a digest of each session, and ranks the friction it finds,
each finding with its evidence, the sessions it affected, their cost,
and a suggested fix. You keep, decline, or merge each finding, and the
kept ones go to planning as an effort ready for `/plan-github-issues`.

It never edits a skill: planning writes the issues, and a pickup makes
the changes.

## Setup (once)

- Python 3 and git.
- Claude Code or Junie, with sessions of the skill on this machine.
- The skills linked: from your clone, run `scripts/link-skills.sh --all`.
- It reads only this machine's `~/.claude/projects` and
  `~/.junie/sessions`; sessions from other machines aren't seen.

## A run

| You type | What happens |
|---|---|
| `/skill-retro pickup-github-issue` | Lists the skill's newest 10 sessions from the last 30 days, with their cost and whether the skill changed since. |
| `/skill-retro pickup-github-issue --sessions 20 --since 2026-11-01` | The same, with more sessions or another cutoff date. |
| `/skill-retro 017` | Resumes retro 017 where it stopped, in a fresh session if you like. |
| `/plan-github-issues 017`, after it says so | Planning writes an issue for each kept finding and releases it as usual. |

It waits for you:
1. to drop any sessions you don't want read (it reads none before you
   answer);
2. to say what bothered you about the skill lately: the steps you name
   are read first, and a point no session shows still becomes a "lead
   only" finding;
3. to keep, decline (with a reason), or merge each finding. It never asks
   how a fix should be built: planning settles that.

A finding resting only on sessions from before the skill last changed,
where the current text already does what its fix asks, is listed under
Possibly fixed with that commit, and you give it a verdict like the rest.

Running `/skill-retro <skill>` while a retro of that skill is still open
asks whether to resume it or start a new one.

## How it ends

- **Findings kept:** the effort is handed to planning and moved to OPEN.
  It tells you to run `/plan-github-issues {NNN}`.
- **Nothing kept:** the effort is closed as not diagnosed. Closed retros
  aren't reopened; a new `/skill-retro <skill>` starts over with fresh
  sessions.

## What it leaves behind

In firstmate's `.claude/efforts/{NNN}-{skill}-retro/`, wherever you ran
the retro from:
- the effort map, and for a handed-off retro its decisions, ticket rows,
  and orientation, as planning expects them;
- `attachments/retro/`: `sessions.md` (the sessions you kept),
  `intake.md` (your answer, verbatim), `digests/` (one digest per
  session), and `findings.md` (every finding and its verdict);
- declined findings under the map's Out of scope, with your reason, so
  planning treats them as settled and the next retro of the skill skips
  them.
