<!-- Audience: human + agent (test_parity.py). D16.1 parity table: every line of pickup-issue's SKILL.md, RECORD.md, and both agent files, at commit 57ca0f0, has a home in pickup-loop or pickup-jira-issue, or is dropped or changed by a numbered decision. Line ranges are inclusive; blank lines and frontmatter need no row. test_parity.py, beside this file, checks it. -->
# Parity: pickup-issue to pickup-loop + pickup-jira-issue

Source paths are relative to `skills/work/pickup-issue/`. Homes are
relative to `skills/`, bucket omitted, or `dropped (Dn)` for a rule a
decision removed. A range's row covers every rule inside it; Note names any
part that went elsewhere or changed, with the deciding decision.

## SKILL.md

| Source | Lines | Rule | Home | Note |
|---|---|---|---|---|
| SKILL.md | 6-7 | Audience line and title | pickup-jira-issue/SKILL.md#pickup-jira-issue | |
| SKILL.md | 9-11 | One issue to an uncommitted worktree; one approval, then stops only for the user | pickup-jira-issue/SKILL.md#pickup-jira-issue | "stops" reads "waits" (D4); sign-off added (D4) |
| SKILL.md | 13-17 | The issue should be enough | pickup-loop/LOOP.md#Rules for every run | waiting.json added as a record of agreement (D4) |
| SKILL.md | 18-22 | Scripts own the state | pickup-loop/LOOP.md#Rules for every run | The main session also writes waiting.json answers (D4) |
| SKILL.md | 23-24 | Nothing is committed | pickup-jira-issue/SKILL.md#Reference files | The loop says commits are the connector's (D3, P11) |
| SKILL.md | 25-28 | A lean main session | pickup-loop/LOOP.md#Rules for every run | Every resume is a fresh session added (D6.3) |
| SKILL.md | 29-31 | Tokens | pickup-jira-issue/SKILL.md#Reference files | The loop keeps a tracker-free token rule |
| SKILL.md | 33-37 | Scripts folder, record path, RECORD.md | pickup-loop/LOOP.md#Rules for every run | Two script folders; `{id}` for `{KEY}` (D3) |
| SKILL.md | 39-42 | Start: always pickup_status | pickup-loop/LOOP.md#Start: always `pickup_status` | `/{connector} {id}` |
| SKILL.md | 44-50 | Stage table: no record to needs-input | pickup-loop/LOOP.md#Start: always `pickup_status` | approach-pending reads approach; needs-input reads waiting (D4, P4) |
| SKILL.md | 51 | done or stopped: report and the extra round | dropped (D4) | claimed-done and feedback replace the extra round; signed-off and abandoned added |
| SKILL.md | 53-54 | A resumed run reuses the worktree and APPROACH | pickup-loop/LOOP.md#Start: always `pickup_status` | |
| SKILL.md | 56-71 | Intake: pickup_start, CSV, refusals, which task, Bug | pickup-jira-issue/SKILL.md#Intake | jira_pickup_start (P10); a Bug refusal abandons the pickup (D4) |
| SKILL.md | 72-73 | A blocker that isn't Resolved: ask | pickup-jira-issue/SKILL.md#Intake | The pickup waits (blockers) instead (D4) |
| SKILL.md | 75-86 | Orient | pickup-jira-issue/SKILL.md#Orient | |
| SKILL.md | 88-98 | Grill | pickup-jira-issue/SKILL.md#Grill | |
| SKILL.md | 100-125 | Gate: approach.json contents and the rendering | pickup-jira-issue/SKILL.md#Gate: the APPROACH | |
| SKILL.md | 127-130 | On "go", pickup_approve | pickup-loop/LOOP.md#2 · Approach | Base verify added (D10) |
| SKILL.md | 132-148 | Routes table, Junie, the guard, general subagent | pickup-loop/LOOP.md#Routes | Agent names pickup-loop-implementer and pickup-loop-reviewer until cutover; no model pins (D6.6) |
| SKILL.md | 150-156 | Inline route and its two /compact stops | pickup-loop/LOOP.md#Routes | Each stop is a waiting with reason compact (D15) |
| SKILL.md | 158-163 | Implement | pickup-loop/LOOP.md#3 · Implement | Self-check (D6.1); blocked waits (D4) |
| SKILL.md | 165-170 | Review round N; one retry | pickup-loop/LOOP.md#4 · Review round N | A second failure waits (D4) |
| SKILL.md | 172-194 | Route: the six rules, stuck, cap, causes | pickup-loop/LOOP.md#5 · Route | The cap counts from the last claimed-done (D4); each rule's action from the stops slot (D3) |
| SKILL.md | 196-202 | pickup_round and the stage it sets | pickup-loop/LOOP.md#5 · Route | waiting, implementing, claimed-done (D4) |
| SKILL.md | 204-212 | Grill findings | pickup-loop/LOOP.md#6 · Waiting | Questions in waiting.json; resolutions copied to routing.json (D4, P5) |
| SKILL.md | 214-221 | Fix | pickup-loop/LOOP.md#7 · Fix | Feedback items too (D4); same implementer only while it runs (D6.2) |
| SKILL.md | 223-228 | Report, then answer from the record | pickup-loop/LOOP.md#8 · Claimed-done | The connector's finish first (D3) |

## RECORD.md

| Source | Lines | Rule | Home | Note |
|---|---|---|---|---|
| RECORD.md | 1-6 | Audience, title, one folder per pickup | pickup-loop/RECORD.md#The pickup record | `{id}` from the id slot (D3, D8) |
| RECORD.md | 8-20 | The file table | pickup-loop/RECORD.md#The pickup record | waiting.json, waited.json, revision/, feedback.json added (D4, D13) |
| RECORD.md | 22-23 | LOC | pickup-loop/RECORD.md#The pickup record | |
| RECORD.md | 25-40 | PICKUP.md script sections, Orientation, Grilling | pickup-loop/RECORD.md#PICKUP.md | Waiting and Revision sections added (D4, D13) |
| RECORD.md | 42-52 | criteria.json | pickup-loop/RECORD.md#criteria.json | |
| RECORD.md | 54-79 | approach.json | pickup-loop/RECORD.md#approach.json | Summary at most 6, optional steps (D10, P12); layers from the scope slot (D3) |
| RECORD.md | 81-100 | trace.json | pickup-loop/RECORD.md#trace.json | |
| RECORD.md | 102-122 | round-N/findings.json | pickup-loop/RECORD.md#round-N/findings.json | Optional source (D4, D7) |
| RECORD.md | 124-138 | round-N/routing.json | pickup-loop/RECORD.md#round-N/routing.json | recommended added; the cap counts from the last claimed-done (D4) |

## agents/pickup-implementer.md

| Source | Lines | Rule | Home | Note |
|---|---|---|---|---|
| agents/pickup-implementer.md | 6-11 | Audience, title, the record is the brief | pickup-loop/agents/pickup-loop-implementer.md#pickup-loop-implementer | "one issue" (D3) |
| agents/pickup-implementer.md | 13-26 | Implement mode steps 1-4 | pickup-loop/agents/pickup-loop-implementer.md#Implement mode ("Implement {id}. Record: {record}.") | Follows approach.json steps (P12) |
| agents/pickup-implementer.md | 27-30 | Run pickup_check; reply | pickup-loop/agents/pickup-loop-implementer.md#Implement mode ("Implement {id}. Record: {record}.") | Self-check before pickup_check (D6.1) |
| agents/pickup-implementer.md | 32-38 | Fix mode | pickup-loop/agents/pickup-loop-implementer.md#Fix mode ("Fix {id}: {IDs}" or a fix list) | Feedback items too (D4) |
| agents/pickup-implementer.md | 40-51 | Never; work alone | pickup-loop/agents/pickup-loop-implementer.md#Never | |

## agents/pickup-reviewer.md

| Source | Lines | Rule | Home | Note |
|---|---|---|---|---|
| agents/pickup-reviewer.md | 7-11 | Audience, title, the job | pickup-loop/agents/pickup-loop-reviewer.md#pickup-loop-reviewer | |
| agents/pickup-reviewer.md | 13-15 | Read CHECKS.md, then the scope file | pickup-loop/agents/pickup-loop-reviewer.md#pickup-loop-reviewer | The scope file the PRE-REVIEW BRIEF names (D3, ADR 0018) |
| agents/pickup-reviewer.md | 16-28 | Read the brief; write and check findings; reply | pickup-loop/agents/pickup-loop-reviewer.md#pickup-loop-reviewer | Feedback items carried as findings (D4) |
| agents/pickup-reviewer.md | 30-33 | Judge only from the brief; never edit or route | pickup-loop/agents/pickup-loop-reviewer.md#pickup-loop-reviewer | |
