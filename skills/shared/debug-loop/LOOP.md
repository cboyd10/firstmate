<!-- Audience: agent. The debug loop every debug connector runs. A connector's SKILL.md says to read this file; it is never loaded as a skill. -->
# The debug loop

The loop every debug connector runs. The connector is the skill the user
invoked: it names the tracker, the planning connector that writes the
fix, and fills the loop's slots. It never adds, skips, or reorders a rule.

**Connector parts.** "The connector's `<slot>`" means what the connector
fills that slot with (`CONTRACT.md` lists the slots). `diagnosis check`
prints the files the next rule reads. When the connector waives a slot,
do what CONTRACT.md says a waived slot means. A bare file name here
(`DIAGNOSIS-FORMAT.md`, `CONTRACT.md`) means debug-loop's own file.

## The principle

Debug finds the confirmed cause of a bug. It never fixes it: the fix is
planned by the planning connector and implemented by a pickup.

- **The user confirms; the agent never declares.** A cause is confirmed
  when it's demonstrated (it explains every symptom and a discriminating
  check came back positive, ideally a reproduction failing for the
  predicted reason) or rests on evidence alone, labeled "evidence only,
  not reproduced", and the user says yes. Every outcome is the user's yes.
- **Debug diagnoses; planning writes.** A confirmed cause ends as a
  planning map in OPEN status with CHART's work done. The planning
  connector writes, cold-reads, signs off, and releases the ticket with
  its own loop. Only the connector's `route` ends an effort another way.
- **Read-only on the tracker, hands off the user's checkout.** Debug reads
  issues and probes in its own worktree. It posts, edits, and moves nothing
  on the tracker, and never touches production: the user applies every
  change outside the worktree.
- **DIAGNOSIS.md is the record.** Each fact is written there when it's
  learned, so stopping anywhere is safe and the next session resumes from
  the file, never from memory.

## Session start

Run once per session, in order:

1. **Resolve the effort.** Run
   `~/.agents/skills/worktree-conventions/scripts/shared_root` as
   planning-loop's LOOP.md says (Session start, step 1), and use the
   answer for the session. Efforts are in `.claude/efforts/` under it. The
   argument may be:
   - an effort number or slug: resume that effort;
   - an issue id on a map whose `**Diagnosed by:**` line names this
     connector (`grep -l '\*\*Diagnosed by:\*\* {connector}'
     .claude/efforts/*/MAP.md`, then the id in those maps): resume that
     effort;
   - any other id or text: a new effort (INTAKE).
   With no argument, list the efforts whose map is DIAGNOSING and names
   this connector (slug, the reserved id, Updated) and ask "New problem, or
   one of these?"

   A resumed effort whose Diagnosed by line names another debug connector:
   say "Effort 004 belongs to {name}; run `/{name} 004`." and stop. One
   whose status is OPEN or PLANNED: say "Diagnosis is done; run
   `/{Connector} 004`." and stop. `CLOSED (not diagnosed)`: ask "Reopen the
   diagnosis?"; on yes run `effort_map <effort folder> status DIAGNOSING`,
   delete DIAGNOSIS.md's Outcome section, set its Worktree to `none`, and
   go on. Any other CLOSED: say how it closed and stop.
2. **Load the skills.** Load the `grilling` skill, then the
   `domain-modeling` skill: use the Skill tool if you have one; otherwise
   read `~/.agents/skills/<skill>/SKILL.md` and follow it. Decisions go in
   the effort's DECISIONS.md, never as ADR files.
3. **Read**, from the shared-doc root: `.claude/context/GLOSSARY.md` and
   `.claude/context/RELATED-REPOS.md` if they exist, and the connector's
   `stack` file (waived: read the repo's build files for the stack and its
   test commands). For a resumed effort, also run `diagnosis <effort
   folder> check` and read SESSION.md and DIAGNOSIS.md, and only MAP.md's
   header.
4. Ask "Anything new since {DIAGNOSIS.md's last dated entry, or the map's
   Updated date}?" for a resumed effort. Write what's new in DIAGNOSIS.md
   (an answer to a waiting observation, a new symptom) before the loop
   runs.
5. Run the loop from the top.

**Scripts.** `D=~/.agents/skills/debug-loop/scripts` and
`L=~/.agents/skills/planning-loop/scripts`. Run them from inside the repo.
- `"$D/diagnosis" <effort folder> check`: DIAGNOSIS.md's format
  (DIAGNOSIS-FORMAT.md, Rules), then `Next:` with the rule and its target,
  the files it reads, and any command it needs.
- `"$D/diagnosis" <effort folder> confirm`: refuses unless check passes and
  the Confirmation is complete. Run it after writing the Confirmation.
- `"$L/effort_map"`: `create` (INTAKE), `status` (HAND OFF, OUTCOME, a
  reopen), and `check` (HAND OFF). Never hand-edit a map's Status.

## The loop

At every checkpoint, take the rule `diagnosis check` prints, do its action,
then checkpoint again. The script tries the rules in this order:

| # | Rule | Condition (facts in DIAGNOSIS.md) |
|---|---|---|
| 1 | INTAKE | no DIAGNOSIS.md yet |
| 2 | OUTCOME | the Outcome closes the effort, and the map is DIAGNOSING |
| 3 | TRIAGE | Incident is `yes, triage open` |
| 4 | STATE | the Problem statement isn't confirmed |
| 5 | HAND OFF | a Confirmation is recorded, or the Outcome is `not a bug, change wanted` |
| 6 | WORKTREE | the Worktree is `none` |
| 7 | REPRODUCE | Reproduction is `not yet` |
| 8 | TEST H{n} | a hypothesis is under test |
| 9 | CONFIRM | survived hypotheses explain every symptom |
| 10 | HYPOTHESIZE | none of the above |
| — | (none) | the map isn't DIAGNOSING: report its status in one line and stop |

The user can end the diagnosis at any rule by choosing an outcome
(Outcomes, below): write it in Outcome, then checkpoint.

### 1 · INTAKE

1. Run the connector's `intake` on the argument. Exit 3 (the tracker can't
   be reached): ask the user to paste the issue's text, and go on as text.
   Exit 2: say the id wasn't found and ask for the right one.
2. When `started` is true, say "{id} is {status}, assigned to {assignee}.
   Diagnose it anyway?" (without ", assigned to {assignee}" when it's
   null). On no, stop. The fix becomes a new issue at HAND
   OFF.
3. Propose the effort's name (two to four kebab-case words naming the
   symptom in glossary terms) and the home repo (the one you're in). The
   user approves both. Then run
   `"$L/effort_map" .claude/efforts create <name> --connector {planning}
   --diagnosed-by {connector} --home <repo>`, adding `--reserved {id}
   --title "{title}" --kind fix` when the intake found an issue that isn't
   a sub-task: the existing issue becomes a reserved id planning rewrites.
   A sub-task's id isn't reserved; its `parent` goes in the Problem
   statement.
4. Write DIAGNOSIS.md per DIAGNOSIS-FORMAT.md: the header with `**Base
   commit:** not yet · **Worktree:** none`, a Problem statement draft from
   the issue's title, text, and comments (or the user's text), `Confirmed:
   no`, and every other section empty. Name any attachments the issue has
   in the draft; ask for one only when a test needs it.

### 2 · OUTCOME

Do what Outcomes (below) says for the outcome recorded, then checkpoint:
the map is no longer DIAGNOSING, so the loop stops.

### 3 · TRIAGE

Production is down or degraded now: stabilize first, diagnose after.

1. From the Recent changes and the symptom, rank reversible mitigations
   (roll back the latest deploy, revert a config change, turn off a
   feature flag, restart, scale) by how cheaply each tests a likely cause.
   A rollback both mitigates and tests the deploy.
2. Give the user one at a time as an observation (`for triage`): what to
   do, and which result points to which cause. The user applies it; you
   never touch production.
3. When one works: `Incident: yes, stabilized {date}`, and its result is
   evidence the first hypothesis builds on. When none does: `Incident:
   yes, no mitigation worked`, and the loop goes on with the shortest
   observation requests.

### 4 · STATE

Grill until the Problem statement holds, one question at a time:

1. First: "Is production down or degraded right now?" Yes: `Incident: yes,
   triage open`, ask "What changed recently: deploys, config, data,
   dependencies?", and checkpoint (TRIAGE comes next).
2. The symptoms (S1, S2, ...), the expected behavior, and where it's seen,
   by whom, and since when. Then the connector's `route` questions, each
   answer on its own line.
3. Ask once: "What telemetry covers the time the symptom showed: logs,
   dashboards, alerts that fired?" Write Evidence sources: each source in
   the connector's `evidence` file (waived: each the repo's logging,
   metrics, or error-tracking code shows), `not yet`, or `asked (O{n})`
   when the user pasted something from it now.
4. Show the statement in three lines or fewer. On the user's yes, set
   `Confirmed: yes`. A correction is a fact: write it and show it again.

### 5 · HAND OFF

The cause is confirmed (or, for `not a bug, change wanted`, the user chose
a change). When the connector's `route` ends the effort for this
diagnosis, do what its file says instead of steps 2-6.

1. Write the Outcome: `one cause`, `several causes`, or `not a bug, change
   wanted`, with the date.
2. Do CHART's work, in planning-loop's MAP-FORMAT.md formats, by hand:
   - **Destination:** the corrected behavior, in glossary terms (the
     wanted behavior for a change).
   - **Requirements:** R1, the expected behavior, in the user's words; R2,
     "the reproduction test passes" (evidence only: "the evidence no longer
     shows the fault"); R3 for a kept monitoring candidate marked `R line`:
     "a {signal} shows whether the fix holds".
   - **DECISIONS.md:** D1, the confirmed cause, with its evidence
     (file:line), the confidence, and the reproduction test as a code
     block, so `effort_map gather` carries it to the writer. Several
     causes: one decision per cause. Then a decision for anything else
     STATE settled. Each gets its gist under the map's Decisions.
   - **ORIENTATION.md:** what the exploration found (the search reports
     and the code you read), under MAP-FORMAT.md's ORIENTATION header, at
     the Base commit.
   - **Ticket rows**, under `### Other`: #1 (the reserved row INTAKE made,
     or a new CANDIDATE row) with kind `fix` (a change: the connector's
     change kind) and Rests on its cause decision. Several causes: one row
     per symptom, each resting on its own cause. Point each R line at its
     rows.
   - **Open questions:** one for the fix's approach when it isn't obvious,
     ANSWERED BY the planner, blocking its row.
   - **Out of scope:** each kept monitoring candidate (`Kept: yes`) as
     `**{panel or alert} in {tool}** (future idea): {why deferred}.
     Trigger: {what would be observed}.`
   - **Code checked:** the Base commit's hash, when the planning
     connector fills `source_drift`: the code was read at that commit.
3. **The reserved id.** When row #1 has one, run the planning connector's
   `status` command on it (`diagnosis check` prints it as `Run:`).
   Started: delete the id from row #1's Key cell (the row stays
   CANDIDATE), and tell the user the fix becomes a new issue. Not started:
   show the user the planning connector's `reopen` text and ask them to
   apply the hold before planning releases the rewrite. You change nothing
   on the tracker.
4. **The worktree.** Remove it and its branch (`git worktree remove
   {path}`, `git branch -D debug-{NNN}`) and set `Worktree: removed`. The
   reproduction test lives on in DIAGNOSIS.md and D1.
5. Run `"$L/effort_map" <effort folder> status OPEN`, fix what it refuses,
   then `"$L/effort_map" <effort folder> check` until it prints `Map OK`.
6. Say: "Diagnosis confirmed. Run `/{planning} {NNN}` in a fresh session."

### 6 · WORKTREE

1. The base is the default branch's head after `git fetch`, or the
   release or tag the report names.
2. `P="$(~/.agents/skills/worktree-conventions/scripts/worktree_path
   debug-{NNN})"`, then `git worktree add -b debug-{NNN} "$P" {base}`.
   When worktree_path says it's reusing one, use it as it is.
3. Write `**Base commit:** {short hash} ({branch or tag}) · **Worktree:**
   {path}`. The branch is never pushed.

### 7 · REPRODUCE

Find a reliable trigger, then shrink it to the smallest reproduction that
still fails.

1. In the worktree, write a test that drives the nearest test seam and
   fails for the reported reason, and run it, filtered at the shell. The
   connector's `stack` file says what you run yourself.
2. What you can't run (the running app, shared data, another environment)
   goes to the user as one observation (`for reproduction`).
3. Reproduced: `Status: reproduced`, the test's path and the command that
   runs it. Genuinely impossible (production-only data, timing, an
   environment out of reach): say so, and on the user's agreement write
   `Status: impossible` with why. From then on the cause can only be
   evidence only, named as such, never silently.

### 8 · TEST H{n}

1. Choose the cheapest check that tells the hypothesis apart from the
   others still standing: a test or build in the worktree, a code read,
   additive instrumentation in the worktree, or one observation.
2. Write the Check, run it, and write the Result. `killed` when the
   falsifier came back; `survived` with Explains when the check came back
   positive. Revert any instrumentation before the next hypothesis.
3. An observation that's `waiting`: show the request again and wait. Its
   answer goes in Answer, dated, then in the hypothesis's Result.

### 9 · CONFIRM

1. **The evidence gate.** When Reproduction isn't `reproduced`, every
   evidence source must be asked or skipped before you present.
   `diagnosis check` names those still `not yet`: ask each through an
   observation, or agree with the user it can't help and write `skipped:`
   with why.
2. **Monitoring candidates.** Draft one (a panel or an alert, in a tool
   from the connector's `evidence` file) when the cause is an edge case in
   a complex area that could recur unseen, when the confidence is evidence
   only or the fix's hold is in doubt, or when the bug arrived as an
   incident. For evidence only, first ask whether a signal showing the fix
   holds belongs on the ticket as an R line.
3. **Present** the cause, the evidence with file:line citations, and the
   reproduction (or "evidence only, not reproduced"), then the candidates.
   Several survived hypotheses that each explain some symptoms are several
   causes: present each. Ask "Is this the cause?" Never declare it
   yourself.
4. **Yes:** write the Confirmation and each candidate's Kept, then run
   `diagnosis confirm` and fix what it names. **No:** end the hypothesis's
   Result with `Rejected by the user {date}: {reason}`, set it `rejected`,
   write any new fact the user gave (a new symptom is a new S line), and
   checkpoint.

### 10 · HYPOTHESIZE

1. Rank the candidate causes, each grounded in code you saw (cite the
   file). The connector's `stack` file says where bugs hide on the stack;
   check those cheap mismatches first.
2. Write the top one into the Ledger as the next H{n}, `under test`, with
   its Falsifier: the result that would kill it. A hypothesis nothing
   could disprove is a hunch: sharpen it or drop it. Keep the rest of the
   ranking in SESSION.md's In flight.
3. Never re-test a killed hypothesis.

## Probes and observations

- **One hypothesis under test at a time**; the Ledger tracks the rest.
- **No shotgun debugging:** never change behavior as a probe. Additive
  instrumentation (a log line, a debug assertion) in the worktree is fine;
  revert it before the next hypothesis.
- **Filter at the shell.** Raw logs and full test output never enter the
  conversation: `grep`, `tail`, and test-runner filters extract the lines
  that tell hypotheses apart.
- **The user as instrument.** For what you can't observe yourself, send
  ONE observation at a time and wait for the answer. Each names its
  Source (the cheapest evidence source that tells hypotheses apart), the
  exact steps or a query ready to run (the metric query, log search, or
  read-only SQL, schema-qualified, with its time range), and which result
  confirms and which falsifies.
- **Pasted data** over 20 lines is saved under `attachments/evidence/`;
  DIAGNOSIS.md quotes only the lines that matter.

## Exploration

Follow grilling's Looking things up. A file you can name is read in the
main session. A broad trace ("where does this value get set?") goes to one
read-only search agent: Claude Code's `Explore` type, never a planning
agent or plan mode. Without one, do the search in the main session. Brief
it with the symptom and the hypothesis under test, and ask for file:line
evidence in a report under 100 lines. Never hand a whole hypothesis to an
agent: the Ledger and the current hypothesis stay in the main session.

## Outcomes

Each is the user's yes, written in DIAGNOSIS.md's Outcome with the date.

| Outcome | What happens |
|---|---|
| one cause, several causes | HAND OFF |
| architectural cause | a confirmed cause like any other: HAND OFF; planning's breakdown sizes the fix |
| not a bug, change wanted | HAND OFF with R lines for the wanted behavior and the connector's change kind on the row; a reserved id stays, and planning's rewrite changes its type |
| not a bug, no change | a paste-ready reply explaining the design, citing file:line, per the connector's `reply`; then close with reason `not a bug` |
| not diagnosed | a paste-ready comment per `reply`: what was ruled out and how, what still stands, what evidence would settle it, and the monitoring candidates as "instrumentation that would settle it"; then close with reason `not diagnosed`, and say "`{command} {NNN}` reopens it." |
| the connector's `route` outcome | what its file says |

To close: remove the worktree and its branch (`Worktree: removed`; the
Ledger stays), then `"$L/effort_map" <effort folder> status CLOSED --reason
"{reason}"`. Show the paste-ready text last.

## Checkpoint

After every action, in order:

1. **Save.** Write DIAGNOSIS.md first, then rewrite SESSION.md whole from
   planning-loop's MAP-FORMAT.md template, with `next rule:` from step 2.
   Its In flight holds the hypothesis ranking and anything half-done.
2. **Check.** Run `"$D/diagnosis" <effort folder> check`. Fix every problem
   it prints and run it again until it prints `Diagnosis OK`.
3. **Next rule.** Take the rule it printed.

**Stop points.** Stopping anywhere is safe. After an observation request
the user can't answer now, and after HAND OFF or a close, say: "Clean
stop: `/clear`, then `{command} {NNN}` to continue."

## Conduct

- Lead with the point in one line, then why. Keep it short.
- One question or observation at a time, each with your recommended
  answer or the result you expect.
- Reproduce before theorizing; enter evidence only explicitly, never
  silently.
- Diagnosis only: no fix, not even a one-liner, outside a probe the
  worktree reverts.
- The user can jump anywhere ("back up, I think it's the cache"): write it
  as a fact or a hypothesis, and let `diagnosis check` pick the rule.
