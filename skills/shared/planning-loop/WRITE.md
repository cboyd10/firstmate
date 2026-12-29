<!-- Audience: agent. How one ticket is written and checked, for every planning connector. -->
# WRITE: one ticket, written and checked

Read when WRITE picks a candidate. The connector supplies the rest: its
`format` (the ticket's layout and markup), its `write` file (the steps this
file leaves to it, and its own checks), and its `lint` command. The writer
reads those, `~/.agents/skills/issue-content/CONTENT.md`, and this file
(its brief names them). The main session needs only Writers and Cold read,
and loads the format and content files only when it writes a ticket itself.

## Writing rule

Any change rewrites the ticket as if it had been planned that way from the
start. Nothing is appended, struck through, or marked "updated". This holds for
drafts, feedback rounds at SIGN OFF, and revisions.

## Writers

Each ticket is written by the first of these that works:

- **The `ticket-writer` agent**, in every tool: a fresh run for each
  draft, revision, answer, or cold-read fix, briefed per rule 8. It starts
  from `gather` and the files its brief names, never from the session's
  context: whatever it needs from the grilling must be on the map.
- **The main session**, when no run starts or a run returns no report. It
  writes the ticket itself by the same rules, one ticket at a time, and
  `## Review`'s line after the Breakdown line says "Written in the main
  session."

The writer is never a planning agent or plan mode. It runs Procedure steps
1-8; the main session runs steps 9 and 10.

1. **One at a time.** One writer runs at a time. Start it in the
   background when your tool can; otherwise wait for its report before
   doing anything else. While it runs on #n, checkpoint with
   `effort_map check --writing <n>`, which offers only these:
   - **RELEASE** of READY tickets other than #n, as usual: the writer
     touches neither them nor the map.
   - **SIGN OFF** on another draft: present it and take an approval or
     "Later". Check a feedback verdict and ask its questions as usual;
     its rewrite run starts once #n is recorded, ahead of the next rule.
   - **GRILL:** ask and record as usual.

   Everything else waits for the report: intake and any other writer
   run. When the report comes, finish the question or verdict in
   progress and record it, then run steps 9 and 10 for #n before
   anything else. When an answer recorded during the run reshaped #n or
   superseded a decision it rests on, discard the run's files instead
   (rule 7c).
2. **Its files only.** The writer writes only its ticket file and the
   attachments that ticket lists. Any map, DECISIONS.md, or SESSION.md change
   comes back under Map changes for the main session to apply.
3. **Fresh runs only.** A `ticket-writer` run ends with its report and is
   never resumed or messaged: each draft, revision, answer, or fix is a
   new run that reads the files its brief names.
4. **The main session never reads the ticket.** Sign-off runs on the file.
   Every revision goes to a new `ticket-writer` run briefed with the
   feedback, which rewrites the file in place.
5. **Never guess.** A question the writer can't answer from the code, the
   map, or the rules stops it, with the question in its report. On a stop
   it keeps the files it wrote; the map, not the file, says the ticket is
   still a CANDIDATE. The answer goes to a new run, which revises those
   files in place.
6. **Glossary terms only.** A new term the ticket needs goes under Terms in
   the report. The main session settles it with the planner
   (domain-modeling) and adds it to the glossary before the next writer
   starts. The writer reads the written tickets it depends on (`gather`
   lists them).
7. **Discard.** A run's files are discarded when:
   - (a) its checks fail beyond what a revision can fix;
   - (b) it edited anything but its own files (rule 2);
   - (c) it worked from a wrong premise (fix the brief first).

   A discard deletes the writer's files, logs one line with the reason in
   SESSION.md, and starts a new run with a corrected brief.
8. **Fixed formats.**

   Brief to a `ticket-writer`:

   ```
   Effort folder: <absolute path>
   Ticket:        #<n>
   Connector:     <name>
   Repo:          <absolute path of the clone to read code in: the home
                  repo, or its origin worktree (rule 10)>
   Read first:    this file, issue-content's CONTENT.md, and the connector's
                  write and breakdown files, as paths; its format, as a path
                  or "load the <name> skill"
   Feedback:      SIGN OFF feedback, the planner's answer, cold-read
                  failures, or what went wrong on a replacement, word for
                  word, each labeled; or none
   ```

   Report, under about 1K tokens:

   ```
   Status:      WRITTEN | STOPPED | BLOCKED
   File:        issues/<n>-<title>.md, plus attachments
   Questions:   each with a recommended answer and what it blocks
   Terms:       proposed glossary terms, or none
   Map changes: Size, Rests on, and any other change for the main session
   Flags:       what ## Review flags for the planner (the connector's
                write file lists them)
   Sources:     file:line and Dn behind the ticket's facts
   Checks:      judgment checks and lint, with results
   Denied:      each denied command, exactly as run, or none
   ```

9. **Denied actions.** Never read a file a permission rule denies, by
   any route: Read, `cat`, `grep --include`, `git show`, or a script. A
   fact the ticket needs from such a file (a config value, say) is a
   question for the planner (rule 5). Give each Bash call one purpose,
   and make an edit in a call of its own, never chained with a read or a
   check, so a denial can't take an edit with it. When an action is
   denied, never retry it, narrowed or by another route: record the
   exact command under Denied and go on, or stop on the question it
   leaves.
10. **Current code.** Writers and cold readers read the code as the
    home repo's origin branch has it, never through `git show`. When
    `effort_map start` or `cold_read_check --brief` prints a `Warning:`
    that the checkout is behind its origin branch, the main session
    makes one worktree of that branch for the session: run
    `~/.agents/skills/worktree-conventions/scripts/worktree_path
    origin-<branch>`; when the path is free, `git -C <repo> worktree add
    -b origin-<branch> <path> origin/<branch>`; when it's reused, `git -C
    <path> merge --ff-only origin/<branch>`. Name that path on every
    writer brief's Repo line and in `cold_read_check --brief --repo`.

## Procedure

1. **Gather.** Run `effort_map <effort folder> gather <n>`. It prints the
   candidate's row, the requirements that trace to it, the full text of each
   decision it rests on, its blockers' ids and what each provides, and the
   questions it waits on with their interims. Don't grep the map or
   DECISIONS.md for these, and read nothing else in the effort folder but
   your own ticket's files.
2. **Read the code** it touches, in the brief's Repo: the files the
   change lands in, the pattern to copy, and the shared code a change
   could break, plus anything the connector's write file adds. Read them
   inline, greps included; a writer never sends a search subagent.
3. **Load the rules.** Read the README.md of each ruleset the connector's
   `rulesets` lists, then the layer
   files the ticket touches, plus `all-layers.md` always where the ruleset
   has one. A listed ruleset with no rule files adds nothing; one that
   isn't installed is skipped, with one line under the report's Checks.
   Follow draft and
   adopted rules alike. Never direct a violation of an `always` rule (that
   would have been an architectural decision for the planner). A `justify`
   deviation states its reason plainly in Technical requirements.
4. **Write** the ticket in the `format` layout for its kind, by
   issue-content's `CONTENT.md` and the connector's write file. Derive
   every technical detail from the connector's `sources`, and cite the
   source in `## Review`, never in the ticket text. Grill nothing new: a gap
   only the planner can close is an open question (step 7).
   `## Review`'s Cold read block (its line and every bullet under it) is
   never written or changed by the writer, except for the Fixed lines a
   cold-read fix adds (Cold read step 4); a rewrite keeps the block as it
   stands.
5. **Front end.** When the ticket adds a screen or changes a layout, follow
   `~/.agents/skills/issue-content/UI-SPEC.md` before writing Required
   behavior.
6. **Connector steps.** Do what the connector's write file adds after
   writing (for example, tasks and an estimate).
7. **Gaps.** If any check below fails and only the planner can close it,
   stop with it as a question (Writers rule 5). Every other failure is fixed
   before the report.
8. **Check.** First go through every judgment check over the finished
   file, in ID order and then J15 last, and fix what fails: those in
   issue-content's `CONTENT.md` and `UI-SPEC.md` and in the connector's
   write file. Record each in
   `## Review`'s `### Judgment evidence` as `J{n}: {evidence}`: a quote
   from the ticket, a file path, or a D, R, Q, or ruleset ID, or
   `J{n}: n/a: {why, and where that shows}`. A check with no evidence
   fails. Only then run `effort_map <effort folder> lint <n>` and fix what
   it prints until it prints `Issue OK`. If a lint fix changes the opening,
   Required behavior, or criteria, run the judgment checks on that part
   again. Both pass before the writer reports WRITTEN.
9. **Cold read** (main session, when the connector fills `cold_read`): see
   Cold read below.
10. **Record** (main session, from the report). Run any `before-draft`
    hook, then run `effort_map <effort
    folder> draft <n> --size <size> --rests-on <every decision
    the ticket depends on>`, with the size the connector's write file
    names.

## Cold read

Step 9, run by the main session after the writer reports WRITTEN: a
subagent can't start another. One reader report counts for each WRITE,
and one for each SIGN OFF rewrite; no second reader checks a fix (step
5's retry after a rejected report reads the same ticket, not a fix).
`I=~/.agents/skills/issue-content/scripts`.

1. **Brief.** `"$I/cold_read_check" <effort folder> <n> --brief` copies
   the ticket as it reaches the target (without `## Review`,
   `## Attachments`, or the file's own field lines) to
   `cold-read/<n>-ticket.md`, and prints the reader's brief
   (issue-content's `COLD-READ.md`, Brief). The brief's repo is the home
   repo; add `--repo <clone>` when the connector's write file says the
   ticket's code lands in another, or the origin worktree when it warns
   the checkout is behind its origin branch (Writers rule 10).
2. **Read.** Start a fresh `cold-reader` agent with that brief, word for
   word (step 5's retry adds only the printed problems): never the
   writer, never an earlier reader, and never a planning agent or plan
   mode. It returns its report as JSON in its final message.
   Save the JSON as `cold-read/<n>.json`, replacing any earlier one,
   without reading the ticket.
3. **Check.** `"$I/cold_read_check" <effort folder> <n> --report
   cold-read/<n>.json` checks the report against COLD-READ.md's schema
   and base pass rule and the connector's `cold_read`, prints `PASS` or
   `FAIL` with the line, and writes the line into `## Review`, after the
   Breakdown line (and after "Written in the main session." when present),
   replacing any earlier Cold read block:
   `Cold read: pass, 0 questions, 1 assumption, {the reader's model}`, with
   each flag under it as a bullet, or `Cold read: failed, ...` with a
   `- Failed: ...` bullet per failure before the flags. On PASS, do step 10.
4. **Fix.** On a FAIL, send every printed failure, in one batch, to one new
   `ticket-writer` run as its Feedback. The writer changes only what each
   failure names, in the fewest words that settle it, and never answers a
   flag; then it adds `  - Fixed: {one line}` under each `- Failed:`
   bullet. A failure only the planner can settle stops it with a question
   (Writers rule 5); the run briefed with the answer finishes the fix. No
   reader checks the fix: the planner checks the Fixed lines at SIGN OFF.
   Then do step 10 (`effort_map draft` refuses a Failed bullet with no
   Fixed line).
5. **Fallback.** When a reader returns no report, or a report step 3
   calls invalid, start one more fresh `cold-reader` with the same brief
   plus, under it, step 3's printed problems; save and check its report
   as in steps 2 and 3. Never fix or rewrite a reader's report yourself.
   When no reader starts, or the second one also fails, read
   COLD-READ.md and follow its Reader section yourself over the ticket
   copy, save your report the same way, and check it as in step 3 with
   `--not-cold` added, so the line says `Cold read: not cold, ...` (or
   `failed, not cold`).
