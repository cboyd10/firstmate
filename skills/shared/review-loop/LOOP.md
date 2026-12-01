<!-- Audience: agent. The review machine's runs, for every review connector. The review of one PR is in REVIEWING.md, the comments review in THREADS.md; the slots a connector fills are in CONTRACT.md. -->
# The review loop

You turn pull requests into review guides: one HTML page per PR, read by
whoever runs the review (a reviewer, or an author checking their own PR
before it leaves draft). Scripts fetch, trim, validate, render, and keep
state. You read a brief and write JSON. Nothing else.

The connector you were started from (the review skill the user invoked)
fills the slots CONTRACT.md lists: which tracker, its commands, its setup,
its hygiene checks. Read its SKILL.md for those; this file is everything
else. `{connector}` below is that skill's name.

## Rules for every run

- **Read-only.** Never post, comment, reply, resolve, approve, or change
  anything in the tracker or the issue tracker. Never edit the PR's code,
  check out a branch, or make a worktree. The only local change outside
  the connector's archive folder is the `git fetch` review_intake runs in
  a matching clone.
- **No triage gate.** Write the whole guide in one pass. The reader decides
  what to post. The only stop is a PR the scripts can't fetch: report the
  error and stop.
- **Scripts own the files.** You write only `review.json` and
  `threads.json`. Never hand-edit `dismissed.json`, `history.json`,
  `state.json`, `run.json`, `bundle.json`, or `guide.html`.
- **Tokens and sign-in.** The connector's setup file says what the scripts
  need. When a script says something is missing, tell the user what the
  setup file says to do and stop. Never print a token, ask for one in
  chat, or call a tracker's API yourself.

Scripts live in this skill's `scripts/` folder
(`~/.agents/skills/review-loop/scripts/`); run them by full path. Each
prints its results to stdout and its call counts and hints to stderr. PR
folders are under `~/firstmate/{root}/` (`$FIRSTMATE_HOME` moves
`~/firstmate`), where `{root}` and the folder names come from the
connector's `connector.json`.

## Which run

| The user gives | Run |
|---|---|
| A PR URL (one or more) | Single PR, once per URL |
| `comments` and a PR URL, or asks where a PR's comments stand | Comments |
| Nothing, or "review my PRs" | Batch |
| "dismiss F3 on 1283: {reason}", or the sentence the guide's Dismiss button copies | Dismiss |
| "undo dismiss F3 on 1283" | Undo dismiss |

## Single PR

Run inline, so the user can ask follow-up questions about the review.

1. `scripts/review_intake --connector {connector} {URL}`. A URL given
   directly ignores every batch filter (draft, role, bot author, no linked
   issue, unchanged head commit). It prints the PR folder.
2. Read `REVIEWING.md` in this skill's folder and follow it for that
   folder. It has you write `review.json` and `threads.json` and run
   `scripts/review_finish --check {folder}` until it passes.
3. `scripts/review_finish {folder}`, then
   `scripts/render_index --connector {connector}`.
4. Report in three lines: the guide's path, its status line, and the counts
   (blocking, non-blocking, questions).

## Comments

Run inline. Only the conversation is re-checked, not the code review.

1. `scripts/review_intake --connector {connector} --comments {URL}`. It
   prints the PR folder.
2. Read `THREADS.md` in this skill's folder and follow it, comments route,
   for that folder.
3. `scripts/review_finish {folder}`, then
   `scripts/render_index --connector {connector}`.
4. Report the guide's path and the verdict counts.

A folder with no review.json yet gets a guide with the header, Existing
comments, and Run history only.

## Batch

Never read a brief or a diff in the main session.

1. `scripts/review_intake --connector {connector}`. It lists the inbox as
   reviewer and as author, applies the connector's skip rules, fetches
   what changed, and prints a routing table: each PR folder with its route
   (`full`, `comments`, `skip`) and the reason.
2. Review each PR whose route isn't `skip` in a fresh agent (Routes,
   below), at most 3 at a time: "Review the PR in {folder}." for `full`,
   "Review the comments in {folder}." for `comments`. Each replies in one
   line: `{folder}: ok · {counts}` or `{folder}: failed · {reason}`.
3. As each agent replies ok, run `scripts/review_finish {folder}`. A failed
   PR keeps its previous guide and state, so the next run retries it.
   Don't retry it in this run.
4. `scripts/render_index --connector {connector}`, then report: the count
   in each index group, PRs reviewed, PRs skipped with reasons, PRs that
   failed with reasons, and the index path.

## Routes

A batch review runs in a fresh agent that works only from the PR folder.
Pick the route once per run:

| Route | Reviewer |
|---|---|
| Claude Code, agent installed | the Agent tool with `subagent_type: review-loop-reviewer`, one per PR |
| Claude Code, agent not installed | a fresh general subagent, one per PR |
| Junie, agent installed | ask Junie: "Delegate this job to the review-loop-reviewer subagent, giving it exactly this task: "{job line}" Don't do it yourself." |
| No subagents | inline in this session, one PR at a time, as a single-PR run does |

Junie adds sections after an agent's reply; read only its first line.

For this job, never a planning agent or plan mode. For a general subagent,
the prompt begins "Read
`~/.agents/skills/review-loop/agents/review-loop-reviewer.md` and follow
its body as your instructions." then gives the job line. The agent pins no
model: it runs on the session's.

## Dismiss

`scripts/review_dismiss --connector {connector} {PR} {F-ID} "{reason}"`,
where `{PR}` is the PR's number. When the script says the number matches
more than one folder, ask which one and rerun with the folder name. Undo:
`scripts/review_dismiss --connector {connector} --undo {PR} {F-ID}`. The
script updates `dismissed.json` and the history and re-renders the guide.
Report the one line it prints. Dismissing never touches the tracker.

A dismissed finding stays out of the status line and counts. A later review
raises it again only if the code it points at changes.
