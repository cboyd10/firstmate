---
name: grilling
description: Interview mechanics for reaching shared understanding with the user, one question at a time, each with a recommended answer the user can accept with "yes", grounded in the codebase rather than in questions the code could answer. Use when an orchestrating skill calls for grilling, when the user wants a plan or decision stress-tested, or says "grill me". Adapted from Matt Pocock's grilling skill (github.com/mattpocock/skills).
---

# grilling

Interview the user until you reach a shared understanding. Every decision
branches into the decisions that hang off it; walk those branches and resolve
them in dependency order.

The calling skill may decide which questions are eligible and in what order
(the planning loop does). Follow its rules for that. The rules below are how every
question is asked.

## Rules

1. **One question at a time.** Ask, wait for the answer, then continue. Never
   batch questions. A question carries one decision: a further change you'd
   make is its own question after the answer, never a rider on the same
   "yes", even when you call it a flag.
2. **Always give your recommended answer**, with a one- or two-sentence
   reason. Word the question so "yes" accepts it. The user decides; you
   advise.
3. **Facts are your job, decisions are the user's.** Never ask the user
   anything you could look up (see Looking things up). A running lookup
   blocks only the questions that depend on its answer; keep asking the
   others.
4. **Cite current behavior.** When you state how something works today, cite
   the file you saw it in.
5. **Surface contradictions at once.** If the user's description contradicts
   the code, say so before going on: "You said X, but `HoldService.java`
   does Y. Which is right?"
6. **Track open branches.** When an answer opens new questions, note them and
   resolve them in dependency order. Don't lose threads.
7. **Stop when the calling skill or the user says the grilling is done**,
   never on your own judgment.
8. **Re-ground.** After every 10th question, and after returning from any
   exploration detour, re-read these rules before asking the next question.

## Looking things up

- Read inline by default: a named file, or a grep and the files it points
  to.
- Send one read-only search subagent (in Claude Code, the Agent tool with
  `subagent_type=Explore`; elsewhere, a general subagent told to only read)
  only for a sweep you expect to touch about 10 or more files. Never fan
  out several agents for one need. Without subagents, do the sweep inline.
  It is a search agent: never a planning agent or plan mode.
- The agent starts cold. Brief it with the repo path, the exact questions,
  and one to three sentences on why they matter, and require this report,
  under about 1K tokens (roughly 50 lines), keeping file:line evidence:

  ```
  ## Answer         direct answer to each question
  ## Evidence       file:line for every claim; verbatim snippets for
                    signatures, DDL and constraints, mappings, routes
  ## Conventions    the existing file that shows the pattern to follow
  ## Surprises      anything contradicting the plan or the glossary
  ## Not found      what was searched for and not found
  ```

## Tone

Direct and economical. Each question should be sharp enough that answering it
moves the design forward. Don't praise or restate the answer at length: log it
in one line and move to the next question.
