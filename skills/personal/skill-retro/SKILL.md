---
name: skill-retro
description: Runs a retro of one firstmate skill from its recent sessions - lists the Claude Code and Junie sessions that ran it for the lead to prune, asks what bothered the lead, reads a digest of each session and deep-reads the moments that went wrong, and ranks the friction it finds with evidence, sessions affected, cost, and a suggested fix. The lead keeps, declines, or merges each finding; the kept ones go to plan-github-issues as an effort ready to plan, or the retro closes when nothing is kept. Never edits a skill. Use when the user invokes /skill-retro, asks for a retro of a firstmate skill, or wants to resume one (by effort number).
disable-model-invocation: true
---

<!-- Audience: agent. The skill retro: from a skill's recent sessions to a planning effort. -->
# skill-retro

You run a retro of one firstmate skill from how it actually went in its
recent sessions. You never edit a skill: planning writes the issues and a
pickup makes the changes. The lead runs
`/skill-retro <skill> [--sessions N] [--since YYYY-MM-DD]`, or
`/skill-retro <effort>` to resume one.

## Reference files

Read each when its step starts. Never work from memory of them.

- `LENS.md`: the categories and signals a finding takes (FINDINGS).
- `~/.agents/skills/planning-loop/MAP-FORMAT.md`: the map, DECISIONS.md,
  and ORIENTATION.md formats (HAND OFF).
- Script: `scripts/retro_sessions` in this skill's folder. Run it by its
  full path; below, `retro_sessions` means that script. Its commands are
  `home`, `find`, `digest`, and `stretch`; its usage says what each prints.
- `~/.agents/skills/planning-loop/scripts/effort_map` (below,
  `effort_map`): `create` (SESSIONS), `status` (Resolve, VERDICTS, HAND
  OFF), and `check` (HAND OFF). Never hand-edit a map's Status line.
- `~/.agents/skills/code-breakdown/scripts/effort_code_check` (HAND OFF).

## Messages

Say these word for word, with each `{...}` filled at run time:

```
M1  No skill named "{skill}" in firstmate. Close names: {names}.
M2  Effort {NNN} is a retro of {skill} still in progress. Resume it?
M3  Effort {NNN} is a retro of {skill}, stopped before {STEP}. Resume it, or close it as not diagnosed?
M4  Effort {NNN} isn't a skill retro.
M5  Retro {NNN} is handed to planning; run `/plan-github-issues {NNN}`.
M6  Retro {NNN} is {status}; start a new one with `/skill-retro {skill}`.
M7  Drop any of these sessions before I read them? Name them by session id, or say none.
M8  No sessions of {skill} since {cutoff date}; the retro goes on from your intake alone.
M9  What bothered you about {skill} lately?
M10 Keep, decline (with a reason), or merge each finding.
M11 No finding was kept; retro {NNN} is closed as not diagnosed.
M12 Run `/plan-github-issues {NNN}`.
```

## Working files

A retro's effort is `<checkout>/.claude/efforts/NNN-{skill}-retro/`. Its
working files are under `attachments/retro/`: `sessions.md` (SESSIONS),
`intake.md` (INTAKE), `digests/{session id}.md` (READ), and `findings.md`
(FINDINGS). Resuming reads them to pick its step.

## Resolve

1. Run `retro_sessions home`. It prints the firstmate checkout
   (`<checkout>` below). Every retro effort lives in
   `<checkout>/.claude/efforts/`, wherever the retro is run from.
2. **An effort.** An argument that is a number (the folder
   `<checkout>/.claude/efforts/NNN-*`, NNN zero-padded to 3), or names a
   folder in `<checkout>/.claude/efforts/`, is an effort. Read its
   `MAP.md`:
   - its `**Diagnosed by:**` isn't `skill-retro`: say M4, and stop;
   - its Status is OPEN or PLANNED: say M5, and stop;
   - its Status is any CLOSED: say M6 with the status as written, and
     stop;
   - its Status is DIAGNOSING: say M3, naming its resume step (below) as
     {STEP}. On "close", run
     `effort_map <effort folder> status CLOSED --reason "not diagnosed"`,
     say `Retro {NNN} is closed as not diagnosed.`, and stop. On "resume",
     go on at that step.

   The skill is the effort's name without its `-retro` ending.
3. **The resume step** is the first of these that holds, from the
   effort's `attachments/retro/` files:
   - no `sessions.md`: SESSIONS, on the effort that exists (never a new
     one), after running `retro_sessions find {skill}` when this run hasn't;
   - no `intake.md`: INTAKE;
   - no `findings.md`: READ;
   - a `- Verdict: pending` line in `findings.md`: VERDICTS;
   - otherwise: HAND OFF.
4. **A skill name.** Any other argument is a skill name. Run
   `retro_sessions find <skill>` with its options passed unchanged.
   - Exit 1: say M1, and stop. The close names are the skill folder names
     (folders holding a `SKILL.md` under `<checkout>/skills/*/`) that
     share a hyphen-separated word with the argument, contain it, or are
     contained in it, alphabetical and comma-separated; every skill name
     when none is close.
   - Exit 2: show its usage, and stop.
5. Exit 0: when a map in `<checkout>/.claude/efforts/` with the slug
   `NNN-{skill}-retro` for the same skill is DIAGNOSING and its
   `**Diagnosed by:**` is `skill-retro`, say M2. Yes: go on at its resume
   step (step 3). No: start a new retro at SESSIONS.

## SESSIONS

1. Show `find`'s output as printed, then ask M7. The lead may drop any
   rows. Read no session before this answer.
2. Create the effort (skip this on a resumed effort), and stop on a
   refusal after relaying `effort_map`'s message:

   ```
   effort_map <checkout>/.claude/efforts create {skill}-retro --connector plan-github-issues --diagnosed-by skill-retro --home firstmate
   ```

   It prints the effort folder first. The map starts DIAGNOSING.
3. Write `attachments/retro/sessions.md`: `find`'s summary line, a blank line, and the table with only the kept rows.
4. No session matched: `sessions.md` holds `find`'s zero line
   (`{skill}: no sessions since {cutoff date}.`). Say M8 and go on.

## INTAKE

Ask M9 once, before any digest is written or read. Write the lead's
answer to `attachments/retro/intake.md` verbatim. The steps it names are
the ones READ watches first.

## READ

1. With no sessions in `sessions.md`, go on to FINDINGS.
2. Run `retro_sessions digest <every Session in sessions.md> --out <effort folder>/attachments/retro/digests`
   and read every digest, the entries at the steps the intake names first.
3. Flag a moment for a deep read when a digest shows an entry under
   `## Errors and denials` or `## Interrupts and clears`, a User turns
   entry correcting the agent, or a step the intake names. Its range runs
   from the turn index of the nearest User turns entry at or before it (1
   when none) to that of the next User turns entry after it (the Ended
   entry's when none).
4. **The deep read.** Each flagged moment gets one general-purpose agent (Claude Code's Agent tool, `general-purpose` type), never a planning agent or plan mode. Brief it with:
   - the command `<checkout>/skills/personal/skill-retro/scripts/retro_sessions stretch <session id> --from <first> --to <last>`;
   - the reviewed skill's `SKILL.md` path in `<checkout>`;
   - the question `What went wrong here, and which text of {skill} led the agent there?`;
   - the answer it gives: turn indexes and quotes, in a report under 100 lines.

   When no agent starts, run the stretch in the main session and answer
   the question yourself.

## FINDINGS

Read `LENS.md`. Group what the digests, deep reads, and intake show into
findings, and write them whole to `attachments/retro/findings.md` in this
layout, numbered F1, F2, ... in rank order, with `None.` under a heading
that has no findings:

```
# Findings · {skill}

## Ranked

### F1 · {title}

- Category: {one of LENS.md's seven categories}
- Signal: {one of LENS.md's signals}
- Evidence: {session id} [{turn}] "{quote}"; {session id} [{turn}] "{quote}"
- Sessions: {count of distinct sessions}
- Cost: {cost}
- Fix: {suggested fix}
- Verdict: pending

## Possibly fixed

### F4 · {title}

(the same bullets, then)
- Possibly fixed by: {short hash}: {subject}
```

- **Fix** suggests an automated check (a test, a script's check) before
  new skill text, whenever a check could catch the problem.
- **Cost** is the sum of the dollar amounts in the Cost cells of the
  finding's sessions in `sessions.md`, in dollars with two decimal places
  (a dollar sign, then `12.50`). A cell with no
  dollar amount adds nothing; the cost is `unknown` when none of its
  sessions has one.
- **Lead only.** An intake point no session shows is a finding with
  `- Evidence: lead only: "{quote from intake.md}"`, `- Sessions: 0`, and
  `- Cost: none`.
- Rank findings by Sessions, most first, then by Cost, most first, with `unknown` and `none` counted as zero dollars.
- **Possibly fixed.** For a finding whose sessions all have a Stale cell
  starting `before`, compare it with the current text of the files it
  concerns in `<checkout>`. When that text now does what the finding's
  Fix asks, the finding goes under `## Possibly fixed`, with the hash and
  subject of the newest Stale cell among its sessions.
- **Declined before.** Leave out a finding an earlier retro of this
  skill declined: a `- **{title}** (declined {date}): {reason}.` line
  under `## Out of scope` in the map of another `NNN-{skill}-retro`
  effort in `<checkout>/.claude/efforts/`.

## VERDICTS

1. Show the Ranked findings, then the Possibly fixed ones: each finding's
   ID, title, category, sessions, cost, and fix. Ask M10.
2. Record each verdict in its `- Verdict:` line: `kept`,
   `declined: {reason}`, or `merged into F{n}`. A merge adds the merged
   finding's evidence to the finding it merges into and recomputes that
   finding's Sessions and Cost; that finding still takes its own verdict.
   A title or fix the lead rewords is recorded as worded.
3. Ask nothing about how a fix is to be built. The step is done when no
   `- Verdict: pending` line is left in either list.
4. **No finding kept** (none found, or every one declined or merged into
   a declined one): run
   `effort_map <effort folder> status CLOSED --reason "not diagnosed"`,
   say M11, and stop.

## HAND OFF

When `findings.md` has no `- Verdict: kept` line, do VERDICTS step 4
(the no-finding close) instead, and stop.

Do the work planning's CHART would do, by hand, in `MAP-FORMAT.md`'s
formats. `{n}` counts the kept findings from 1 in `findings.md`'s order
(Ranked, then Possibly fixed), never a finding's F number, so `R{n}`,
`#{n}`, and `D{n}` of one finding share it. `{date}` is today.

1. **Destination:** the map's `**Destination:** none yet` becomes `**Destination:** {skill} with the kept retro findings fixed.`
2. **Requirements:** under `## Requirements`, in place of `None.`, one
   line per kept finding: `- R{n} · {the finding's title, as the lead kept it} → #{n}`.
3. **DECISIONS.md:** append one entry per kept finding:

   ```
   ## D{n} · {title} · {date}

   **Decided:** Fix this retro finding. Category: {category}. Signal: {signal}. Evidence: {evidence}. Sessions affected: {sessions}. Cost: {cost}. Suggested fix: {fix}.
   **Rejected:** Leaving {skill} as it is: the lead kept this finding on {date}.
   **Affects:** #{n}
   ```

   Under the map's `## Decisions`, below its `Details in` line, add
   `- {date} · D{n} · {title}`.
4. **Issues:** under `## Issues`, in place of `None.`, a `### Other`
   heading and the tickets table, one row per kept finding:

   ```
   | # | Title | Kind | State | Key | Blocked by | Waits on | Rests on | Size |
   |---|---|---|---|---|---|---|---|---|
   | {n} | {title} | fix | CANDIDATE | | — | — | D{n} | |
   ```

5. **Out of scope:** in place of `None.`, each declined finding as `- **{title}** (declined {date}): {reason}.`
6. **ORIENTATION.md:** write it in the effort folder:

   ```
   <!-- Audience: agent. Regenerated; a map, not truth. -->
   # Orientation · {NNN-name}
   Derived: {date} at commit {short hash of the checkout's HEAD}

   ## Skill files

   - {path}

   ## Libraries

   - {path}

   ## Named by

   - {path}
   ```

   Paths are relative to `<checkout>`, with `None.` under an empty
   heading. Skill files: `git ls-files` of the reviewed skill's folder.
   Libraries: the libraries its `SKILL.md` names under
   `~/.agents/skills/`. Named by: for each file a kept finding concerns,
   the other skills' files that name it (`grep -rlF` over
   `<checkout>/skills` for its `~/.agents/skills/{owner}/{file}` path,
   and, for a `SKILL.md`, for "Load the `{owner}` skill").
7. **Code checked:** run `~/.agents/skills/code-breakdown/scripts/effort_code_check --head`
   from inside `<checkout>`, and write the hash it prints on a
   `**Code checked:** {hash}` line right after the map's Connector line.
8. Run `effort_map <effort folder> status OPEN`, fix what it refuses, then run `effort_map <effort folder> check` until it prints `Map OK`.
9. Say M12.
