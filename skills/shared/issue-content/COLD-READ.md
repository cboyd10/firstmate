<!-- Audience: agent. The cold read: the reader's brief, what the reader does, its report, and the base pass rule, for every connector that fills `cold_read`. -->
# Cold read

A fresh reader at the pickup floor (the `cold-reader` agent) reads one
ticket the way pickup will: the ticket and the repo, nothing else. It
reports the questions it would have to ask, the assumptions that could
send the work the wrong way, and the plan it would follow. The planning
loop runs it once before a ticket becomes a DRAFT, and once after each
SIGN OFF rewrite (planning-loop's WRITE.md, Cold read). A pass means the
weakest model a ticket must work for can start it without asking.

## Brief

`scripts/cold_read_check <effort folder> <n> --brief` prints the brief, and
the reader gets it word for word:

```
Ticket:   <absolute path of cold-read/<n>-ticket.md>
Repo:     <absolute path of the target repo's local clone>
Headings: <the ticket's heading syntax: "##" or "h3.">
Read the ticket, then the repo, as a developer starting this ticket
would. Read nothing else under .claude/efforts/, and open no attachment
or mockup: the ticket must stand on its text. Follow
~/.agents/skills/issue-content/COLD-READ.md, Reader.
```

The ticket copy holds what reaches the target: the title and the
description, without `## Review`, `## Attachments`, or the file's own field
lines. The repo is the one the ticket's code lands in.

With `--no-repo`, for a ticket that creates the repo its code lands in,
the Repo line is `Repo:     none (the ticket creates it)` and the brief
opens "Read the ticket alone, as a developer starting this ticket would:
its repo doesn't exist yet." in place of its first sentence.

## Reader

The `cold-reader` agent follows this section, and so does the main session
in the fallback.

1. Read the ticket copy whole, every section. Then read the repo as a developer starting
   the ticket would: the files the ticket names first, then whatever else
   you need to plan the change. Search the repo freely. Read nothing else
   under `.claude/efforts/`, and open no attachment or mockup.
   When the brief's Repo is none, read no repo: plan from the ticket alone.
2. Never ask, and never change anything. Record instead, each naming the
   ticket section it's about by its heading (the text before the first
   heading is "Opening"):
   - a **question**: something you'd have to ask before you could start or
     finish, because neither the ticket nor the repo settles it;
   - an **assumption**: something the ticket leaves open that a competent
     developer could reasonably decide differently, where the different
     choice would break a requirement or criterion.

   Record every one that qualifies, in every section; never stop at the
   first. Record none of these: what you checked in the repo and found
   true, what the file's or repo's existing conventions settle (test
   order, indentation, the commands its package file names), what only
   restates the ticket, and what the test setup can't check (a rule jsdom
   ignores, a mockup you weren't to open).
3. Plan the work as you'd do it from this ticket: the files you'd change,
   the test seams you'd test through, the commands you'd run to verify it,
   and your steps in order.
4. Your final message is the report, as JSON, and nothing else.

## Report

```json
{"model": "sonnet-5.5",
 "questions":   [{"section": "Required behavior", "text": "..."}],
 "assumptions": [{"section": "Implementation guide", "text": "..."}],
 "plan": {"files": ["path", "..."], "test_seams": ["..."],
          "verify": ["command", "..."], "steps": ["...", "..."]}}
```

- `model`: the model you ran on, as you know it; in the fallback, the main
  session's.
- `questions`, `assumptions`: empty lists when there are none. `section` is
  one of the ticket's headings, word for word, or "Opening".
- `plan.files`: repo-relative paths. `plan.test_seams`: one entry per
  seam, named as the ticket names it when it names one. `plan.verify`: each
  command as you'd type it. `plan.steps`: one line each.

## Base pass rule

`cold_read_check --report` applies it, then the connector's `cold_read`,
and writes the Cold read line into `## Review` on a pass or a fail:

- Any question fails the ticket.
- An assumption naming a binding section fails it: Required behavior,
  Technical requirements, Acceptance criteria, or Test criteria.
- Every other assumption is a flag, listed under the Cold read line for the
  planner at SIGN OFF.
- The connector's `cold_read` may add matches: a plan field against a
  ticket section, failing or flagging as it says.
- On a fail the line reads `Cold read: failed, ...`, with one
  `- Failed: {failure}` bullet per failure, before the flags. The writer's fix adds
  `  - Fixed: {one line}` under each, and the planner checks them at
  SIGN OFF; no second reader runs.
- A report from a model above the pickup floor (the `cold-reader` agent's
  `model`) says so on the line, so a pass on a stronger model isn't taken
  for a pass at the floor.
