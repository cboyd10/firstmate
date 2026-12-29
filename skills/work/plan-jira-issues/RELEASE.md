<!-- Audience: agent. How the Jira connector's issues reach Jira and are read back: the epic, the Jira project, the paste and keys, verify, intake, status and reopen, done, and deferred issues. -->
# RELEASE: Jira

The user creates and edits every Jira issue by hand; the scripts only read
(`C=~/.agents/skills/plan-jira-issues/scripts`). Run them from inside the
work repo. Never read the Jira cache yourself.

## Epic

(CHART step 8, SIGN OFF, and RELEASE step 1, until the map records an epic
key.) As soon as the effort has two or more issues (any state) and the map
records no epic key, present the epic (jira-formats) and ask for its key:
at the end of CHART, or at the latest before the first SIGN OFF, never
left for RELEASE. If an issue is already RELEASED, remind the planner to
move it under the epic. The map's container label is `Epic`.

## Jira project

(Session start, a `session-start` hook.) When PLANNING-RULES.md has no
`Jira project:` line, ask the planner for the Jira project key this repo's
issues go in, and, once they approve, add `- Jira project: {KEY}.
({date approved})` to it (Corrections row 5). When it has one, nothing to
do.

## Present

(RELEASE step 2.) For each READY issue: its file path, the epic to put
it under, its Jira target (Target line), and the
attachment filenames to upload to it.

## Keys

(RELEASE step 3, the go.) The planner pastes the issues and replies with
keys in the order presented. Each key is the id RELEASE step 4 records.

## Verify

(RELEASE step 4.) `"$C/jira_intake" <effort folder> --verify <KEY> <issue
file>` fetches
that one key and lists every difference between Jira and the file:
description, estimates, sub-tasks, attachment filenames, and whether the
issue and its technical tasks are Ready For Development. For a reused key
it lists which Jira tasks to edit, create, and delete. A deferred issue
file (its Labels line is `deferred`) is checked for its title, type,
description, status In Planning, label `deferred`, no epic, no estimate,
and no sub-tasks. Any other file also lists "label `deferred` still set"
when the label is there.

## Pasted

(SIGN OFF's combined verdict.) The planner pastes the draft into Jira as it
stands, skipping
`## Review`, and gives its key, or the intake output shows it. This is
approval and release in one.

## Target line

(WRITE step 4 and SIGN OFF.) "Jira: reuse reserved key SEC-9" for a key
the map's Key column marks `(reserved)`, or "Jira: create a new issue".

## Intake

(Session start.) `"$C/jira_intake" <effort folder>` syncs the
effort's epic and keys into the local Jira cache, then prints the keyed
issues that need attention (missing from Jira, or under another epic) and a
count of the rest, map titles
that match an unkeyed issue exactly, issues under the epic that aren't on
the map, and whether every issue is in a done status. `--csv <path> ...`
fills the cache from a CSV export instead of Jira: pass every file of the
export in one call, since Jira splits a large export and a sub-task's
parent may be in another file. `--refresh` forces a full fetch
(when the planner says "refresh"). `--descriptions` prints every released
issue's current description and sub-tasks from the cache, for the code
check and `effort_map drift`. Only
intake, `--status`, and
`--verify` call Jira. Each finding is an intake item: an exact title match
is a key to record (ask the planner to confirm it), an issue not on the map
is new info to ask about.

If it says Jira couldn't
be reached, ask for the Jira CSV export's path (every file, when Jira split
it) and run it again with
`--csv <path> ...`; with no CSV, carry on without Jira data and say so in
one line. A CSV-filled cache feeds `drift` like a synced one.

## Identity

(RECONCILE: a row in intake's "On the map" table.) A key missing from Jira,
or naming a sub-task, is cleared from the
row unless the planner names the right parent issue. A key under another
epic: the planner moves it in Jira, or the row leaves the effort.

## Status and reopen

(RECONCILE.) `"$C/jira_intake" <effort folder> --status <KEY...>` syncs
those keys
and prints each one's status, its technical tasks' statuses, and whether
it's started (jira-formats' Statuses). A key carrying the `deferred`
label ends its line with `deferred`. For
each unstarted one, ask the planner to move it and its technical tasks
back to In Planning. Once they confirm, run `--status` again; the hold is
in place when the
issue and every task are In Planning. Its key is then reserved, and
`--description <KEY>` prints its current description from the cache for
WRITE's rewrite.

## Done

(CLOSE.) Intake's last line says whether every issue is in a done status:
Resolved is the only one (jira-formats' Statuses).

## Defer

(Defer.) The format is jira-formats' Deferred issue. `"$C/jira_intake"
--deferred` lists the project's open deferred issues; the project is
PLANNING-RULES.md's `Jira project:` line. When it exits 4, ask the planner
for the project and add the line (Corrections row 5); exit 3 means Jira
couldn't be reached. Present the file
path, its issue type, the project, and "status In Planning, label
`deferred`, no epic." The planner creates it and gives the key: the go.
`--verify` checks it like any issue file. Adding to a matching deferred
issue: show the text to add and where; the planner edits Jira.

## Adopt

(Adopt step 3.) Ask the planner to remove the `deferred` label. The issue
is already In Planning, so the hold is in place. `--verify` on its rewrite
lists the label if it's still set.
