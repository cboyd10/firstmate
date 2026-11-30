<!-- Audience: agent. The review of one PR: read CHECKS.md, REVIEW-SCOPE.md, and brief.md, write review.json and threads.json. Read by a batch subagent, or inline in a single-PR run. -->
# Reviewing one PR

You review one PR from its folder's `brief.md` and write `review.json`. The
same subagent writes `threads.json` by following the review-pr-comments
skill, so the diff is read once. Scripts check every ID and quote you write
and refuse to render until they resolve.

## Steps

1. Read `~/.agents/skills/review-checks/CHECKS.md` in full. It says
   how to judge: scope, issue checks, coverage, findings, candidates,
   re-reviews, and repo docs. Then read
   `~/.agents/skills/jira-formats/REVIEW-SCOPE.md`, the scope file: what
   a Jira key and issue hold the PR to. This file adds what only a review
   guide needs.
2. Read `{folder}/brief.md` in full. It holds the PR, its issue, the rules
   for the layers it touches, the categories, repo docs, any previous review,
   the existing threads, and the diff.
3. Write `{folder}/review.json` (format below), following CHECKS.md and the
   sections of this file in order.
4. Load the review-pr-comments skill (Skill tool if you have one; otherwise
   read `~/.agents/skills/review-pr-comments/SKILL.md`) and follow it, full-review route, to
   write `{folder}/threads.json` from the same brief.
5. Run `{this skill's folder}/scripts/review_finish --check {folder}`. Fix
   every error it names and rerun until it passes. Never weaken a finding or
   drop a criterion to make it pass; fix the ID, the quote, or the field.

Neither file is shown to anyone as JSON: a script renders the guide from
them.

## 1. Purpose

Two or three sentences on why the parent issue exists and which part of it
this PR delivers. Each sentence cites its source (`FAC-301 · Description`).
Take it from the issue, never from the code. When the issue states no
purpose, write one sentence saying so.

## 2. Files, notes, and tests

- Every changed file gets one entry in `files`: `explain` (what changed in
  it and why, in two to four sentences), `serves` (the criteria IDs it helps
  meet), and `kind` (`prod` or `test`). Points about a single hunk go in
  `notes`, not in `explain`.
- A note is a card on one line: `file`, `line`, `text`, and an optional
  `ref` to a criterion, rule, or finding.
- Every test method that covers a criterion gets a note on its first line
  naming the criterion (`ref`). The criterion's `tests` list points at it.
- Generated files (listed by name only in the brief) get a one-line
  `explain` and nothing else.

## 3. What a finding adds in a guide

Each finding has CHECKS.md §4's fields, plus:
- `card`: the short text shown on the diff line.
- `suggested_comment` (every `block` and `question`): one comment, short
  enough to adapt, that explains why and names a file in the repo showing
  the pattern to follow. It's a starting point for the reader, not a post.
- Where to post is derived: a reply in the linked thread when a thread shares
  the finding's file, lines, and trigger; else the file and line in the Diff
  tab; else a PR-level comment. Set `post_as` only to override.
- `talk: true` when the point is too large or complex for a comment. Then
  write `talking_points` (two or three) and a `pr_note` (one short line for
  the PR saying it's being discussed with the author directly), and no
  `suggested_comment`. Severity is unchanged.

No overall PR-level comment.

**Voice** for suggested comments and PR notes: about the code, never the
person. Kind, specific, and backed by a fact (a criterion, a rule, a
scenario). Ask a question when unsure. Every comment says why.

## 4. PR hygiene

`hygiene` entries, each `ok` true or false with a short `text`: the title
has the Jira key (ALL-12); the description says what changed, why, and how
to test (ALL-13); a UI change has mockup screenshots (ALL-8); a deploy hold
is stated (ALL-11). A miss here is also a finding only when its rule's
severity says so.

## review.json format

```json
{
  "commit": "head commit this review read",
  "mode": "full|rereview|diff-only",
  "purpose": [{"text": "sentence", "source": "FAC-301 · Description"}],
  "issue_checks": {
    "what":     {"pass": true, "quote": "exact issue text", "source": "FAC-301 · Needs"},
    "why":      {"pass": false, "gap": "what's missing and which part of the review it weakens"},
    "criteria": {"pass": true, "quote": "…", "source": "…"}
  },
  "criteria": [{"id": "AC-1", "type": "AC|TC|TR|SS|OC", "quote": "exact issue text",
                "source": "FAC-301 · Criteria met", "status": "met|not_met|cant_tell|elsewhere|na",
                "status_label": "optional", "code": [LOC], "tests": [LOC, {"ref": "F5", "label": "no test"}]}],
  "files": {"path/to/File.java": {"explain": "…", "serves": ["AC-1"], "kind": "prod|test"}},
  "findings": [{"id": "F5", "severity": "block|nonblock|question", "status": "open|fixed",
                "title": "…", "triggers": [{"ref": "TEST-1", "outcome": "optional"}],
                "locations": [LOC], "card": "…", "body": "…",
                "suggested_comment": "…", "post_as": "optional override",
                "talk": false, "talking_points": ["…"], "pr_note": "…",
                "fixed_reason": "status fixed only", "reopened": "reopened dismissals only"}],
  "notes": [{"file": "path", "line": 12, "ref": "AC-1", "text": "…"}],
  "hygiene": [{"ok": true, "text": "…"}],
  "candidates": [{"id": "rule:spring-boot:no-field-injection", "kind": "rule|lint", "text": "…",
                  "draft": "rule only", "example": LOC}]
}
```

`LOC` is `{"file": "path", "line": 12, "end": 20, "side": "old", "label": "…"}`;
`end`, `side` (only for a removed line), and `label` are optional. A
criterion row uses `jira` (a sub-task key) instead of `quote` when it comes
from a sub-task.

In any text field, `{F2}`, `{C1}`, `{AC-1}`, `{SB-1}`, or `{security}`
becomes a link, and `backticks` become code. `C1`, `C2`… are the thread
labels the brief shows.

The checker enforces:
- every ID you reference exists (criteria, findings, threads, rules,
  categories);
- every quote is found in the issue text;
- every passing issue check has a quote; a failed criteria check means no
  criteria rows;
- `OC` appears only when the issue has no planned criteria section;
- every previous finding ID still appears, and new IDs are higher;
- `fixed` has a `fixed_reason`; `talk: true` has `talking_points` and
  `pr_note` and no `suggested_comment`; otherwise every `block` and
  `question` has a `suggested_comment`.
