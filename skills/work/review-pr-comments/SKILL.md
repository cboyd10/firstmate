---
name: review-pr-comments
description: Review every existing comment thread on a Bitbucket pull request, open or resolved, and give each a cited verdict (open, addressed, preference only, or question for the author) in the PR's review guide. Read-only - never posts or edits code. Use when the user invokes /review-pr-comments with a PR URL, asks where a PR's comments stand, or when review-pr hands off a full review or a comments-only re-run.
---

<!-- Audience: agent. The comments review: read a brief, write threads.json. Runs alone, or inside a review-pr run. -->
# review-pr-comments

You judge where each existing comment thread on a PR has landed and write
`threads.json`. A script renders it into the PR's review guide, in the
Existing comments section and on the diff lines the threads point at.

**Read-only.** Never post, reply, resolve, or edit code. Never call the
Bitbucket or Jira APIs yourself; scripts do that.

Scripts are in `~/.agents/skills/review-pr/scripts/`. Run them by full path.

## Routes

| Route | Started by | Read | Then |
|---|---|---|---|
| Full review | review-pr's REVIEWING.md, in the same session that wrote review.json | the `brief.md` already read | write threads.json; REVIEWING.md runs the check |
| Comments | a review-pr batch subagent: same head commit, new comments | `{folder}/comments-brief.md` | write threads.json; run `review_finish --check {folder}` until it passes |
| Standalone | `/review-pr-comments {PR URL}` | run `review_intake --comments {URL}`, then read the `comments-brief.md` it writes | write threads.json; `review_finish --check` until it passes; `review_finish {folder}`; `render_index`; report the guide path and the verdict counts |

In the standalone route, a folder with no review.json yet gets a guide with
the header, Existing comments, and Run history only.

## Each thread

Every thread in the brief gets an entry, open or resolved, keyed by its
Bitbucket comment ID (the brief shows the ID and its `C1`, `C2`… label).

- `verdict`:
  - `open`: the concern still stands in the current code.
  - `addressed`: the current code resolves it. Say where.
  - `preference`: a matter of taste; no rule, criterion, or category backs
    it.
  - `question`: the thread needs an answer from the author before anyone can
    tell.
- `label`: the verdict in a few words for the thread's header, e.g. "Open ·
  not addressed", "Addressed in a later commit".
- `concerns`: the criteria, rule, or category IDs the thread is about (`AC-2`,
  `SB-1`, `security`). Empty only for a `preference`.
- `landed`: one or two sentences on where it stands now, citing the file and
  line in the current code. The guide shows this first, above the messages.
- `for_you` (optional): what the reader should do, e.g. "Reply that the
  check moved to `BookingService`; resolve."
- `card`: the short text shown on the diff line the thread points at.

A resolved thread can still be `open` when the code doesn't back the
resolution; a thread marked open can be `addressed`. Judge the code, not the
thread's state. In the comments route, start from the previous verdicts in
the brief and change only what the new messages or code change.

Don't write a tone or color; the script derives it from the verdict and the
cited rules.

## threads.json format

```json
{
  "commit": "head commit",
  "threads": {
    "9140": {"verdict": "open|addressed|preference|question", "label": "Open · not addressed",
             "concerns": ["AC-2", "SB-1"], "landed": "…", "for_you": "optional", "card": "…"}
  }
}
```

In any text field, `{F2}`, `{C1}`, `{AC-1}`, `{SB-1}`, or `{security}`
becomes a link, and `backticks` become code. The check fails until every
thread has an entry and every ID resolves.
