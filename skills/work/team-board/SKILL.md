---
name: team-board
description: Writes the team board, an HTML page of the team's open Jira work from In Progress through In Testing with every issue that has sat in its status past its limit at the top, plus parents whose status disagrees with their tasks. Read-only on Jira. Use when the user invokes /team-board.
disable-model-invocation: true
---

<!-- Audience: agent. The whole run: one script, then a report. -->
# team-board

You run one script and report what it printed. The script computes every
flag; you add no judgment, no extra Jira calls, and no other steps.

1. Run `scripts/team_board` (in this skill's folder; run it by full path)
   with no arguments.
2. **Exit 0:** report, in this order, the page's path (the first line it
   printed), the counts line, and the Needs attention rows as printed (up
   to five). No rows: say nothing needs attention. Don't summarize the
   board beyond that; the page is where the user looks.
3. **Any other exit:** relay the script's message and say that nothing
   was written. Exit 2 is the parameters file (`PARAMETERS.md` in this
   folder), 3 is that the token's user leads no Jira project, 4 is Jira
   unreachable or refusing a request; 1 is a missing setting
   (`FIRSTMATE_JIRA_TOKEN` or `FIRSTMATE_JIRA_BASE_URL`), with the fix in
   the message. Don't retry and don't edit `PARAMETERS.md` unless the
   user asks.
