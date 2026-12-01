<!-- Audience: agent. debug-jira-issue's `route` slot: the production question STATE asks, and the Defect route that ends an effort without planning. -->
# The production question and the Defect route

A Bug corrects behavior observable in production; a Defect corrects work
that hasn't been deployed (work GLOSSARY.md, BUG and DEFECT). Planning
writes the Bug; debug writes the Defect itself.

## STATE asks

"Is this observable in production?" Write the answer as `- Production:
yes | no` in the Problem statement. For no, also ask which parent issue's
change is responsible, unless the intake's `parent` already names it, and
write `- Parent: {KEY}`.

A key whose type isn't Bug (a story failing in production) is still the
reserved id; planning's rewrite sets the type. A parent failing in testing
gets this question first, never the Defect route straight away.

## At HAND OFF

`Production: yes`: a Bug. Do LOOP.md's HAND OFF as written.

`Production: no`, and the confirmed cause lies in the Parent's undeployed
change: the Defect route, instead of HAND OFF's steps 2-6.

1. Fill jira-formats' Defect template (`## Defect` in
   `~/.agents/skills/jira-formats/SKILL.md`) from the Confirmation: the
   Summary naming what's fixed; Current behavior with its steps; the Root
   cause line; Fails: the Parent's acceptance criterion word for word, or
   the existing behavior its change broke; the Regression test (left out
   for evidence only); the estimate by its rules. Over 6h raw, it isn't a
   Defect: say so, and do HAND OFF for a Bug instead.
2. Show it. On the user's yes, write the Outcome as `Defect {Parent} ·
   {date}` and close (LOOP.md, Outcomes): remove the worktree and its
   branch, then `effort_map <effort folder> status CLOSED --reason "Defect
   {Parent}"`. A reserved row stays on the closed map unreleased.
3. Say: "Paste this as a Defect sub-task under {Parent}." and show the
   Defect last.

`Production: no`, but the cause is in deployed code (the testing failure
exposed an older bug): a Bug. Write `- Production: yes (in deployed code)`
and do HAND OFF.
