<!-- Audience: human + agent (test_parity.py). D8.1 parity table: every line of review-pr's SKILL.md and REVIEWING.md and review-pr-comments' SKILL.md, at commit 3205e14, has a home in review-loop or review-bitbucket-pr, or is dropped or changed by a numbered decision. Line ranges are inclusive; blank lines and frontmatter need no row. test_parity.py, beside this file, checks it. -->
# Parity: review-pr and review-pr-comments to review-loop + review-bitbucket-pr

Source paths are relative to `skills/work/`. Homes are relative to
`skills/`, bucket omitted, or `dropped (Dn)` for a rule a decision
removed. A range's row covers every rule inside it; Note names any part
that went elsewhere or changed, with the deciding decision.

## review-pr/SKILL.md

| Source | Lines | Rule | Home | Note |
|---|---|---|---|---|
| review-pr/SKILL.md | 6-7 | Audience line and title | review-bitbucket-pr/SKILL.md#review-bitbucket-pr | The loop has its own (D2) |
| review-pr/SKILL.md | 9-12 | PRs into review guides; scripts do the rest, you write JSON | review-loop/LOOP.md#The review loop | Tracker-neutral (D2) |
| review-pr/SKILL.md | 14-19 | Read-only; the only local change is the git fetch | review-loop/LOOP.md#Rules for every run | "the connector's archive folder" for `~/firstmate/pr-reviews` (D4) |
| review-pr/SKILL.md | 20-22 | No triage gate | review-loop/LOOP.md#Rules for every run | |
| review-pr/SKILL.md | 23-25 | Scripts own the files | review-loop/LOOP.md#Rules for every run | bundle.json named too |
| review-pr/SKILL.md | 26-29 | Tokens | review-bitbucket-pr/SKILL.md#Reference files | The loop keeps a tracker-free rule naming the setup slot (D2) |
| review-pr/SKILL.md | 31-32 | Scripts folder, stdout and stderr | review-loop/LOOP.md#Rules for every run | The scripts are review-loop's (D2) |
| review-pr/SKILL.md | 33-34 | PR folders and their names | review-bitbucket-pr/SKILL.md#Reference files | The loop says the root and names come from connector.json (D4) |
| review-pr/SKILL.md | 36-43 | Which run: URL, batch, dismiss, undo | review-loop/LOOP.md#Which run | |
| review-pr/SKILL.md | 44 | Comments only: hand off to review-pr-comments | review-loop/LOOP.md#Which run | The Comments run replaces the hand-off (D3) |
| review-pr/SKILL.md | 46-58 | Single PR | review-loop/LOOP.md#Single PR | `--connector {connector}` (R9); no linked issue joins the ignored filters |
| review-pr/SKILL.md | 60-67 | Batch: never read a brief; intake and the routing table | review-loop/LOOP.md#Batch | "applies the connector's skip rules" (D5) |
| review-pr/SKILL.md | 68-71 | One fresh agent per PR, at most 3; the guard; no subagents | review-loop/LOOP.md#Routes | review-loop-reviewer first, a general subagent as fallback (D9) |
| review-pr/SKILL.md | 72-78 | The full and comments subagent prompts | review-loop/LOOP.md#Batch | Job lines "Review the PR in {folder}." and "Review the comments in {folder}."; the rest is in the agent file (D9) |
| review-pr/SKILL.md | 79-84 | review_finish per ok reply; render_index; report | review-loop/LOOP.md#Batch | |
| review-pr/SKILL.md | 86-95 | Dismiss and undo | review-loop/LOOP.md#Dismiss | `--connector {connector}` (R9); "the tracker" for Bitbucket |

## review-pr/REVIEWING.md

| Source | Lines | Rule | Home | Note |
|---|---|---|---|---|
| review-pr/REVIEWING.md | 1-7 | Audience line, title, review.json and threads.json in one session | review-loop/REVIEWING.md#Reviewing one PR | THREADS.md for review-pr-comments (D3) |
| review-pr/REVIEWING.md | 9-16 | Step 1: CHECKS.md, then the scope file | review-loop/REVIEWING.md#Steps | The scope file the brief names, not jira-formats' (D2) |
| review-pr/REVIEWING.md | 17-21 | Steps 2-3: the brief, review.json | review-loop/REVIEWING.md#Steps | The brief names the hygiene file |
| review-pr/REVIEWING.md | 22-24 | Step 4: threads.json from the same brief | review-loop/REVIEWING.md#Steps | Reads THREADS.md (D3) |
| review-pr/REVIEWING.md | 25-30 | Step 5: review_finish --check until it passes | review-loop/REVIEWING.md#Steps | |
| review-pr/REVIEWING.md | 32-37 | 1. Purpose | review-loop/REVIEWING.md#1. Purpose | |
| review-pr/REVIEWING.md | 39-50 | 2. Files, notes, and tests | review-loop/REVIEWING.md#2. Files, notes, and tests | |
| review-pr/REVIEWING.md | 52-71 | 3. What a finding adds in a guide | review-loop/REVIEWING.md#3. What a finding adds in a guide | "the tracker's diff view" for the Diff tab |
| review-pr/REVIEWING.md | 73-79 | 4. PR hygiene: the four checks | review-bitbucket-pr/SKILL.md#Hygiene | REVIEWING.md §4 points at the hygiene file and keeps the severity rule (D6) |
| review-pr/REVIEWING.md | 81-113 | review.json format and LOC | review-loop/REVIEWING.md#review.json format | A criterion's `jira` is `subtask`, read by alias (D7) |
| review-pr/REVIEWING.md | 115-129 | Links in text; what the checker enforces | review-loop/REVIEWING.md#review.json format | The checker message reads "quote or subtask" (D7) |

## review-pr-comments/SKILL.md

| Source | Lines | Rule | Home | Note |
|---|---|---|---|---|
| review-pr-comments/SKILL.md | 6-11 | Audience line, title, threads.json into the guide | review-loop/THREADS.md#Reviewing a PR's comments | Folded into review-loop (D3) |
| review-pr-comments/SKILL.md | 13-14 | Read-only; never call the APIs | review-loop/THREADS.md#Reviewing a PR's comments | "a tracker's API" |
| review-pr-comments/SKILL.md | 16 | Scripts folder | review-loop/THREADS.md#Routes | The scripts are this skill's (D2) |
| review-pr-comments/SKILL.md | 18-23 | Routes: full review and comments | review-loop/THREADS.md#Routes | The comments route starts from LOOP.md or the reviewer agent (D3, D9) |
| review-pr-comments/SKILL.md | 24-27 | Standalone route and its header-only guide | review-loop/LOOP.md#Comments | `/review-bitbucket-pr comments {URL}` (D3) |
| review-pr-comments/SKILL.md | 29-32 | Each thread gets an entry, keyed by its id | review-loop/THREADS.md#Each thread | "the thread's id in the PR bundle" for the Bitbucket comment ID (D7) |
| review-pr-comments/SKILL.md | 34-57 | Verdict, label, concerns, landed, for_you, card; judge the code | review-loop/THREADS.md#Each thread | |
| review-pr-comments/SKILL.md | 59-73 | threads.json format | review-loop/THREADS.md#threads.json format | |
