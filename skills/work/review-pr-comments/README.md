<!-- Audience: human. For teammates: what review-pr-comments is and how to use it. -->
# review-pr-comments

review-pr-comments looks at every comment thread on a pull request, open or
resolved, and says where each one landed: still **open**, **addressed** in
the code (and where), a **preference** with no rule behind it, or a
**question** the author needs to answer. Each verdict cites the criterion or
team rule the thread is about.

The verdicts show in the PR's review guide, in Existing comments and on the
diff lines the threads point at.

## When to use it

- `/review-pr` runs it for you as part of every review; you don't need to.
- `/review-pr-comments {PR URL}` on its own when only the conversation moved
  on: you want to know whether the author's replies and fixes settle what
  was raised, without a full review. On your own PR, it shows which comments
  still need a reply or a change.

It never posts, replies, or resolves anything.

## Setup

The same as review-pr; it's repeated here so you don't need that README.

You need Python 3 (tested on 3.12), git, and Claude Code or Junie CLI with
the skills linked (`scripts/link-skills.sh --work` from your firstmate
clone).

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

Optional settings (`FIRSTMATE_REPOS_ROOT`, `FIRSTMATE_HOME`, and
others) and the Junie notes are in review-pr's README; they apply here too.
