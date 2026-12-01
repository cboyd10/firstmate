<!-- Audience: human. For the user: what review-github-pr is, how to set it up and run it, and how to read what it makes. -->
# review-github-pr

review-github-pr reads a GitHub pull request and its linked issue and writes a
**review guide**: one HTML page that walks through what the PR is for, which
criteria it meets, every changed line, and anything worth raising, with a
suggested comment for each. It also says where every existing comment
thread on the PR has landed: still **open**, **addressed** in the code (and
where), a **preference** with no rule behind it, or a **question** the
author needs to answer.

It's the same guide every review connector makes, from the same machine
(review-loop), for PRs in your personal repos and anyone else's:
- **Reviewing someone's PR:** read the guide, decide what to raise, and
  post your own comments. The suggested comments are a starting point.
- **Checking your own PR**, a pickup's included, before you merge it.

It never posts, approves, or changes code. Everything it writes stays on
your machine, in `~/firstmate/gh-pr-reviews/`.

## Setup (once)

You need:
- Python 3 (tested on 3.12), git, and the GitHub CLI signed in:
  `gh auth login`. There are no tokens to export.
- Claude Code or Junie CLI, with the skills linked: from your firstmate
  clone, run `scripts/link-skills.sh --all` (see the repo README).

A script stops and says to run `gh auth login` when gh isn't signed in.

Optional settings:

| Variable | Default | Why you'd set it |
|---|---|---|
| `FIRSTMATE_REPOS_ROOT` | unset | The folder your clones live under, e.g. `~/repos`. With it, the review reads surrounding code, the repo's glossary and ADRs, and what changed since your last review. Without it, reviews use the PR's diff only. |
| `FIRSTMATE_HOME` | `~/firstmate` | Moves the folder guides are written under (`gh-pr-reviews/` inside it). |

The review runs `git fetch` in a matching clone so it has the PR's commits.
It never checks out a branch or touches your working files.

## Running it

In Claude Code or Junie, from any directory:

| You type | What happens |
|---|---|
| `/review-github-pr {PR URL}` | Reviews that one PR, whatever its state, and answers follow-up questions in the session. |
| `/review-github-pr` | Reviews your inbox: open PRs asking for your review or that you've reviewed, and your own. Skips drafts, bot PRs (GitHub Apps and `bot-authors.txt`), and PRs with nothing new since the last run. A PR with no linked issue is listed but not reviewed. |
| `dismiss F3 on 57: config handles it` | Marks finding F3 on PR 57 as not worth raising, with your reason. The guide's Dismiss button copies this sentence for you. |
| `undo dismiss F3 on 57` | Brings it back. |
| `/review-github-pr comments {PR URL}` | Re-checks only the existing comment threads: whether the author's replies and fixes settle what was raised, without a full review. |

Re-running is safe and cheap: a PR is fully reviewed again only when it has
new commits, and finding IDs (F1, F2…) stay the same across runs.

A batch run reviews up to three PRs at once, each in its own reviewer
agent. Where agents aren't available it reviews them one at a time, which
takes longer but gives the same guides.

## Reading the guide

Open `~/firstmate/gh-pr-reviews/{owner}-{repo}-{number}/guide.html`. The
sections are review-loop's, with GitHub's facts in the header:
checks, merge state, changes requested, unresolved review threads, and
approvals. What the PR is for and the criteria come from the linked issue
(github-formats' sections: Required behavior, Technical requirements,
Acceptance criteria, Test criteria). A PR with no linked issue gets a guide
without them.

Hygiene is three pass-or-fail checks, never findings: a closing reference
to the issue, a description that says what, why, and how to test, and the
issue's Review by eye checklist in the PR body when the issue has one.

Severity follows the same rules as every review: a finding blocks only
when it breaks a criterion or a requirement, an adopted rule in
`shared-ruleset` or `personal-ruleset`, or there's concrete evidence of a
problem. What an issue holds a PR to is github-formats' `REVIEW-SCOPE.md`.

## The index page

`~/firstmate/gh-pr-reviews/index.html` lists every PR from the last run in
one group: **Needs your attention**, **Ready to merge** (checks green, a
clean merge state, no changes requested or required review outstanding, no
unresolved review threads, and a finished review), **Waiting**, **No
linked issue**, and **No change since last run**. Your own PRs get their
own block. Below that: PRs that left your inbox (merged, closed, or no
longer asking for your review) and PRs the run skipped, with the reason.

## Using it in Junie

- Turn off the library skills once (`/skills`; see the repo README) and
  decline `/import` for these skills.
- **It isn't Junie's `/review` or `/pr`.** Type `/review-github-pr`.
- **Don't run it in Plan mode** (`Shift+Tab` or `/plan`). Use the default
  mode.
- **Allow the scripts once.** Choose "Always allow" for the scripts under
  `~/.agents/skills/review-loop/scripts/` and
  `~/.agents/skills/review-github-pr/scripts/` rather than turning on
  brave mode.
- **Batch runs** use the review-loop-reviewer agent when it's installed;
  otherwise they go one PR at a time.
- **Sandbox mode blocks it.** Reviews write to `~/firstmate/gh-pr-reviews`.
  Allow it in `~/.junie/sandbox.json`, or run without the sandbox.

## What's in this folder

| File | For |
|---|---|
| `SKILL.md` | What this connector adds to review-loop's runs: its setup, linked issue and skip rules, and hygiene checks. |
| `connector.json` | The slots review-loop reads: URL pattern, folder, commands, skip rules, scope, facts, wording. |
| `bot-authors.txt` | GitHub logins whose PRs batch reviews skip, beyond GitHub Apps. To add one, add a line. |
| `scripts/` | The GitHub inbox and fetch scripts (`gh_open_prs`, `gh_pr_fetch`, sharing `gh_review_lib.py`), and the facts module behind the header chips and index groups (`gh_review_facts.py`). |
