<!-- Audience: human. For teammates: what review-bitbucket-pr is, how to set it up and run it, and how to read what it makes. -->
# review-bitbucket-pr

review-bitbucket-pr reads a Bitbucket pull request and its Jira issue and writes a
**review guide**: one HTML page that walks through what the PR is for, which
criteria it meets, every changed line, and anything worth raising, with a
suggested comment for each. It also says where every existing comment
thread on the PR has landed: still **open**, **addressed** in the code (and
where), a **preference** with no rule behind it, or a **question** the
author needs to answer.

It's the same guide whoever runs it:
- **Reviewing a teammate's PR:** read the guide, decide what to raise, and
  post your own comments. The suggested comments are a starting point.
- **Checking your own PR** before you move it out of draft: fix what it
  finds first.

It never posts, approves, or changes code. Everything it writes stays on
your machine, in `~/firstmate/pr-reviews/`.

## Setup (once)

You need:
- Python 3 (tested on 3.12) and git.
- Claude Code or Junie CLI, with the skills linked: from your firstmate
  clone, run `scripts/link-skills.sh --work` (see the repo README).

Two read-only tokens and your two server URLs, exported in your shell
before you start Claude Code or Junie (for example in `~/.bashrc`). Don't
put them in a repo.

| Variable | What | Where to get it |
|---|---|---|
| `FIRSTMATE_BITBUCKET_TOKEN` | Bitbucket HTTP access token, read permission | Bitbucket → your avatar → Manage account → HTTP access tokens |
| `FIRSTMATE_JIRA_TOKEN` | Jira personal access token | Jira → your avatar → Profile → Personal Access Tokens |
| `FIRSTMATE_BITBUCKET_BASE_URL` | Your Bitbucket server's address | The start of any Bitbucket page's URL, e.g. `https://bitbucket.example.com` |
| `FIRSTMATE_JIRA_BASE_URL` | Your Jira server's address | The start of any Jira page's URL, e.g. `https://jira.example.com` |

```bash
export FIRSTMATE_BITBUCKET_TOKEN='…'
export FIRSTMATE_JIRA_TOKEN='…'
export FIRSTMATE_BITBUCKET_BASE_URL='https://bitbucket.example.com'
export FIRSTMATE_JIRA_BASE_URL='https://jira.example.com'
```

A script stops with a message naming the variable when one is missing.

Optional settings:

| Variable | Default | Why you'd set it |
|---|---|---|
| `FIRSTMATE_REPOS_ROOT` | unset | The folder your clones live under, e.g. `~/repos`. With it, the review reads surrounding code, the repo's glossary and ADRs, and what changed since your last review. Without it, reviews use the PR's diff only. |
| `FIRSTMATE_HOME` | `~/firstmate` | Moves the folder guides are written under (`pr-reviews/` inside it). |
| `FIRSTMATE_JIRA_CACHE_DIR` | `~/.cache/firstmate/jira` | Where fetched Jira issues are cached, so each run asks Jira only for what changed. Deleting the folder is always safe; the next run fetches in full. |

The review runs `git fetch` in a matching clone so it has the PR's commits.
It never checks out a branch or touches your working files.

## Running it

In Claude Code or Junie:

| You type | What happens |
|---|---|
| `/review-bitbucket-pr {PR URL}` | Reviews that one PR, whatever its state, and answers follow-up questions in the session. |
| `/review-bitbucket-pr` | Reviews your whole inbox: PRs you're a reviewer on and your own. Skips drafts, bot PRs (Renovate), PRs with no Jira key in the title, and PRs with nothing new since the last run. |
| `dismiss F3 on 1283: config handles it` | Marks finding F3 on PR 1283 as not worth raising, with your reason. The guide's Dismiss button copies this sentence for you. |
| `undo dismiss F3 on 1283` | Brings it back. |
| `/review-bitbucket-pr comments {PR URL}` | Re-checks only the existing comment threads: whether the author's replies and fixes settle what was raised, without a full review. |

Re-running is safe and cheap: a PR is fully reviewed again only when it has
new commits, and finding IDs (F1, F2…) stay the same across runs.

A batch run reviews up to three PRs at once, each in its own reviewer
agent. Where agents aren't available it reviews them one at a time, which
takes longer but gives the same guides.

## Reading the guide

Open `~/firstmate/pr-reviews/{PROJECT}-{repo}-{id}/guide.html`. Sections, top to
bottom:

1. **Header:** the PR, its Jira task and parent, build and merge state,
   approvals.
2. **Summary:** whether anything stands in the way of approval, and gaps in
   the issue itself (an issue with no stated why, say) that weaken the
   review.
3. **What this PR is for:** taken from the issue, with sources.
4. **Criteria coverage:** each criterion the PR is held to, with where the
   code and tests meet it.
5. **Changes** and 6. **Tests:** every changed file with a short explanation
   and every hunk in full. Findings, comment threads, and notes appear on the
   lines they're about.
7. **Findings:** Blocking, Non-blocking, and Questions, each with why it
   matters, what it's based on, and a suggested comment with a copy button
   and where to post it. Some say "Raise this in person" instead.
8. **Existing comments:** every thread, with where it landed first.
9. **Rules and categories cited:** the text of every rule a finding cites.
10. **PR hygiene**, 11. **Candidates** (ideas for new team rules), 12. **Run
    history.**

Severity isn't a judgment call. A finding blocks only when it breaks an
in-scope criterion, a technical requirement, or an adopted team rule, or
when there's concrete evidence of a problem like a regression or a security
hole. Draft rules never block. The rules live in `shared-ruleset`
(`skills/shared/shared-ruleset/`, rules for every repo) and `team-ruleset`
(`skills/work/team-ruleset/`, rules for work repos only), and the checks
themselves in `review-checks` (`skills/shared/review-checks/`), which
the pickup skills' own review shares. What a Jira issue holds a PR to is
jira-formats' `REVIEW-SCOPE.md`. The runs, the guide, and the index are
review-loop's (`skills/shared/review-loop/`), shared with any other
review connector.

Every section and card collapses; clicking a link opens what it points at.

## The index page

`~/firstmate/pr-reviews/index.html` lists every PR from the last run in one group:
**Needs your attention** (new messages for you, new commits, blocking
findings, a failing build), **Ready to merge**, **No change since last
run**, and **Waiting**. Your own PRs get their own block. Below that: PRs
that left your inbox (merged, declined, or you were removed) and PRs the run
skipped, with the reason.

## Using it in Junie

- Turn off the library skills once (`/skills`; see the repo README) and
  decline `/import` for these skills.
- **It isn't Junie's `/review` or `/pr`.** Those are Junie's own review
  commands. Type `/review-bitbucket-pr`.
- **Don't run it in Plan mode** (`Shift+Tab` or `/plan`). Use the default
  mode.
- **Allow the scripts once.** Choose "Always allow" for the scripts under
  `~/.agents/skills/review-loop/scripts/` and
  `~/.agents/skills/review-bitbucket-pr/scripts/` rather than turning on
  brave mode.
- **Batch runs** use the review-loop-reviewer agent when it's installed;
  otherwise they go one PR at a time.
- **Sandbox mode blocks it.** Under `/sandbox`, commands can only write
  inside the project, and reviews write to `~/firstmate/pr-reviews` and
  `~/.cache/firstmate/jira`. Allow both in `~/.junie/sandbox.json`, or run
  without the sandbox.
- Not yet tested in Junie: whether tokens exported in your shell profile
  reach the scripts. Start Junie from a shell that has them.

## What's in this folder

| File | For |
|---|---|
| `SKILL.md` | What this connector adds to review-loop's runs: its setup, skip rules, and hygiene checks. |
| `connector.json` | The slots review-loop reads: URL pattern, folder, commands, skip rules, scope, facts, wording. |
| `bot-authors.txt` | Bitbucket usernames whose PRs batch reviews skip (Renovate). To add one, add a line; no code changes. |
| `scripts/` | The Bitbucket inbox and fetch scripts, and the facts module behind the header chips and index groups. |
