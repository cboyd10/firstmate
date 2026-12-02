<!-- Audience: agent. How the GitHub connector's issues reach GitHub and are read back: the milestone, the go and gh_release, verify, intake, status and the hold, reserved numbers, done, deferred issues, and the hitl line. -->
# RELEASE: GitHub

Nothing is created or edited on GitHub until the user gives the go; then
`gh_release` does it (`C=~/.agents/skills/plan-github-issues/scripts`).
`gh_intake` only reads. Run both from inside the home repo. When `gh`
isn't signed in, ask the user to run `gh auth login`, then run the script
again. Quote every id in a command (`'#41'`): in a shell, a word starting
with `#` starts a comment. On the map, Blocked by names tickets by map
number only (`#3`), never by a home-repo id.

## Milestone

(RELEASE step 1.) Nothing to ask: each repo that receives an issue gets a
milestone named after the effort slug, which `gh_release` creates at the
go if it's missing, and every issue goes in its repo's milestone. The
map's container label is `Milestone`; after the first release, set it to
the slug by hand (and the map's Updated date).

## Present

(RELEASE step 2.) For each READY issue: its file path, its repo
(`owner/repo`), its title, its label (`afk` or `hitl`), the ids under its
Blocked by, and its target line (Target line). A hitl issue's entry starts
with its Autonomy line, word for word.

## The go

(RELEASE step 3.) The user says "release" (every issue presented) or names
issues ("release #3 #5"). Run `"$C/gh_release" <effort folder> <n...>` with
those map numbers, in release order. For each target repo it checks that
`gh` is signed in and that the repo is the user's own (its owner is the
signed-in user, or the user has admin rights); it ensures the labels
`afk`, `hitl`, and `on-hold` and the milestone. Then, for each issue, it
creates it (the title, the body github-formats says is posted, the label,
the milestone), or for a reserved number edits it in place (Reserved
numbers); wires GitHub's native blocking where the repo allows it; and
prints one line: `#3 -> owner/repo#41`. Each printed id is the id RELEASE
step 4 records: `#41` in the home repo, `owner/repo#41` elsewhere. It
writes nothing to the map. If it stops partway, the issues it printed are
released and the rest stay READY.

## Verify

(RELEASE step 4.) `"$C/gh_intake" <effort folder> --verify <id> <issue
file>` reads that issue and lists every difference from the file: title,
label, milestone, Blocked by (and the native blocking, where wired), and
body. `## Review` and `## Attachments` are ignored. If the user wants a
UI issue's mockup on GitHub for people to see, they drag the PNG into a
comment on the issue, never the body (verify compares the body), before
going ahead: release deletes the file.

A deferred issue file (its Labels line is `deferred`) is checked for its
title, body, the label `deferred` with none of `afk`, `hitl`, and
`on-hold`, and no milestone. Any other file also lists "label `deferred`
still set" when the label is there.

## Approve and release

(SIGN OFF's combined verdict.) The user says "approve and release #n":
approval and the go for that one issue. After `effort_map ready <n>`, run
`"$C/gh_release" <effort folder> <n>`; its printed id is the one RELEASE
step 4 verifies and records.

## Target line

(WRITE step 4 and SIGN OFF.) "GitHub: new issue in owner/repo", or "GitHub:
rewrite reserved owner/repo#41" for an id the map's Key column marks
`(reserved)`.

## Intake

(Session start.) `"$C/gh_intake" <effort folder>` reads GitHub directly,
one query per repo on the map (no cache), and prints the map rows whose id
is missing, in another milestone, or closed as not planned; map titles
without an id that match an issue title exactly; milestone issues that
aren't on the map; and whether every issue is closed as completed.
`--descriptions` prints every released issue's current title and body,
for the code check and `effort_map drift`. Each finding is an intake item: an exact title match is an id to
record (ask the user to confirm it), and an issue not on the map is new
info to ask about.

If GitHub can't be reached, say so in one line and carry on without
GitHub data.

## Identity

(RECONCILE: a row in intake's report.) An id missing from GitHub is cleared
from the row unless the user names the right issue. An issue in another
milestone: the user moves it back on GitHub, or the row leaves the effort.
An issue closed as not planned: the user reopens it, or the row leaves the
effort.

## Status

(RECONCILE.) `"$C/gh_intake" <effort folder> --status <id...>` prints each
issue's status from GitHub's own records, never from labels: started (a
linked branch, or a pull request that closes it), in review (that pull
request open and not a draft), done (closed as completed), or unstarted.
For RECONCILE, started, in review, and done are all started.
An issue carrying the `deferred` label ends its line with `deferred`.

## Reopen

(RECONCILE.) For each unstarted issue, run `"$C/gh_release" <effort folder>
--hold <id>`, which adds the `on-hold` label so no pickup starts it while
it's rewritten. Then run `--status` on it again: still unstarted means the
hold is in place. If it started in between, it's a started issue (a new
CANDIDATE for the difference), and the user removes the label.
`"$C/gh_intake" <effort folder> --description <id>` prints its current body
for WRITE's rewrite.

## Reserved numbers

(RECONCILE and the go.) A reserved id's REVISION is released like any
other issue, but `gh_release` edits that issue in place: the new body,
label, and milestone, and it removes `on-hold`. The issue keeps its number
and its history.

## Done

(CLOSE.) Intake's last line says whether every issue is closed as
completed. GitHub closes an issue that way when the pull request that
closes it merges.

## Defer

(Defer.) The format is github-formats' Deferred issue, in the home repo.
`"$C/gh_intake" --deferred` lists the home repo's open deferred issues;
exit 3 means GitHub couldn't be reached, exit 4 that the current folder
isn't inside a repo whose origin is on GitHub.
Show its title and body; on the user's yes run `"$C/gh_release" --deferred
<file>`: it creates the `deferred` label when the repo lacks it, then the
issue, and prints its number: the go. Adding to a matching deferred issue:
show the comment; on the user's yes, `gh issue comment <id> --repo <home
repo> --body "<text>"`.

## Adopt

(Adopt step 3.) `"$C/gh_release" --adopt <id>` swaps `deferred` for
`on-hold` in one edit: the hold for its rewrite. Releasing the reserved
number removes `on-hold` as today.

## Show the hitl line first

(The `before-sign-off` hook.) When a DRAFT is hitl, its presentation
starts with its Autonomy line, word for word, before the path and the
other flags: the user sees the human step before judging the content. The
line comes from the writer's report (WRITE.md, Report flags); in a later
session, print only that section: `sed -n '/^## Autonomy$/,/^## /p'
<file>`. Approving a hitl issue approves that step.
