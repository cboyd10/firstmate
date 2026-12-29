<!-- Audience: human. For teammates: what plan-jira-issues is, how to set it up and run it, and how to use what it makes. -->
# plan-jira-issues

plan-jira-issues turns a feature or change into Jira-ready issues. You describe
the work; it interviews you one question at a time, checks your answers
against the code, and writes each issue as a file you review and paste into
Jira yourself.

It tracks the work as an **effort**: a folder in the repo holding a map of
every requirement, question, and issue, so you can stop at any point and
pick up later, in a new session or on another day.

It never creates or edits anything in Jira. It only reads.

## Setup (once)

You need:
- Python 3 (tested on 3.12) and git.
- Claude Code or Junie CLI, with the skills linked: from your firstmate
  clone, run `scripts/link-skills.sh --work` (see the repo README).
- A work repo with an `origin` remote. Run plan-jira-issues from inside it.
- Optional: Google Chrome or Chromium, to render UI mockups to PNG. Without
  it, mockups are still checked but not rendered.

A read-only Jira token and your Jira server's URL, exported in your shell
before you start Claude Code or Junie (for example in `~/.bashrc`). Don't
put the token in a repo.

| Variable | What | Where to get it |
|---|---|---|
| `FIRSTMATE_JIRA_TOKEN` | Jira personal access token | Jira → your avatar → Profile → Personal Access Tokens |
| `FIRSTMATE_JIRA_BASE_URL` | Your Jira server's address | The start of any Jira page's URL, e.g. `https://jira.example.com` |

```bash
export FIRSTMATE_JIRA_TOKEN='…'
export FIRSTMATE_JIRA_BASE_URL='https://jira.example.com'
```

plan-jira-issues never calls Bitbucket, so it doesn't need the Bitbucket token.

Without the token, plan-jira-issues still plans (it still needs
`FIRSTMATE_JIRA_BASE_URL`, for issue links). When it needs Jira data it asks
for a CSV export instead: in Jira, search for the epic and its issues, then
Export → CSV (all fields), and give it the file's path.

Optional settings:

| Variable | Default | Why you'd set it |
|---|---|---|
| `FIRSTMATE_JIRA_CACHE_DIR` | `~/.cache/firstmate/jira` | Where fetched Jira issues are cached, so each run asks Jira only for what changed. Deleting the folder is always safe; the next run fetches in full. |

## Running it

| You type | What happens |
|---|---|
| `/plan-jira-issues {what you want built}` | Starts a new effort, or lists open efforts and asks whether you mean one of them. |
| `/plan-jira-issues` | Lists the open efforts and asks which one, or whether this is new. |
| `/plan-jira-issues 004`, `/plan-jira-issues hold-release`, `/plan-jira-issues SEC-12` | Resumes that effort, by number, name, or any Jira key it produced. |
| `yes` | Accepts the recommended answer it gave with its question. |
| `new info: {anything}` | Something changed (a meeting, a new constraint). It works it into the map before going on. |
| `later` | Skips reviewing the current draft for this session. |
| `refresh` | Fetches the effort's Jira issues in full instead of only what changed. |
| `SEC-14` (after it presents issues to paste) | The key Jira gave the issue you pasted. Several keys, in the order presented, are fine. |

## How a session goes

1. **Charting** (new efforts). It searches the code the work touches, then
   proposes a one-sentence destination, a short name, and the repo most of
   the work lands in. You approve those, then the list of requirements in
   your words. It walks a coverage checklist and a few sweeps (each new
   thing's lifecycle, each role, each neighboring screen or job) one
   question at a time, then breaks the requirements into candidate issues.
2. **Questions.** Each question comes with its recommended answer and the
   reason. Answer, say `yes`, or push back. It looks up facts itself and
   asks you only for decisions.
3. **Drafts.** When a candidate's questions are settled, it writes the issue
   in a separate context and tells you the file path. Open the file, then
   reply with what to change, or approve it. Feedback goes to a fresh
   writer, which changes only the parts your feedback touches.
4. **Releasing.** Approved issues are listed under "Ready to release" on the
   map. It presents them in order (blockers first), with the epic and the
   attachments for each. You paste them into Jira and reply with the keys.
5. **Checking.** For each key, it compares Jira with the file and names any
   difference. Once they match, it records the key and deletes the file.

You can paste a draft straight into Jira without approving it first; give
the key and it counts as approved and checks it the same way.

At the start of each later session it asks "Anything new since {date}?",
checks Jira for changes to the effort's issues, and checks whether code the
issues cite has changed on the default branch.

**Stop points.** The map is saved after every step, so stopping anywhere is
safe. It names good moments:
- "Clean stop: `/clear`, then `/plan-jira-issues 004` to continue." After a
  release, or a draft you aren't reviewing right away.
- "Good time to `/compact` first." Before a long side discussion.
- "Context is past the reset point." In Claude Code, a hook adds a line like
  `Context ~142K (reset point 130K).` to your messages once the session is
  large; it stops at the next topic boundary and tells you to `/clear`.

## What it makes

Everything is under `.claude/` in the repo. Work repos gitignore `.claude/`,
so none of this is committed. If you use worktrees, every worktree reads and
writes the main (master) worktree's copy, so there's one copy per repo.

`.claude/efforts/{NNN-name}/`:

| File | For |
|---|---|
| `MAP.md` | Open this to see where the effort stands: requirements, issues and their state, open questions, what's ready to release. |
| `DECISIONS.md` | Every decision with its reason. Append-only. |
| `issues/{n}-{title}.md` | One file per drafted or approved issue, in the team's Jira format. Deleted once released and checked. |
| `attachments/` | Mockups (`.html` and `.png`) and other files to upload to an issue. Deleted with their issue. |
| `SESSION.md`, `ORIENTATION.md` | Where the last session stopped, and the code search from charting. For plan-jira-issues; you don't need them. |

It also grows the repo's glossary, `.claude/context/GLOSSARY.md`, as terms
settle during the interview.

An issue's state on the map is CANDIDATE (not written yet), DRAFT (written,
waiting for your review), READY (approved), or RELEASED (in Jira, checked).

## Using the output

For each issue it presents to paste:
1. Create the issue in Jira (or open the reserved key it names) under the
   epic it names.
2. Paste the description: everything in the file except the `## Review`
   section, which is for you.
3. Create the sub-tasks the file lists, with their estimates.
4. Upload every file the issue's `## Attachments` section lists, by that
   filename.
5. Move the issue and its tasks to Ready For Development.
6. Reply with the key.

If the check finds a difference, either fix Jira and say so, or say to go
ahead as it is.

## Using it in Junie

- Turn off the library skills once (`/skills`; see the repo README) and
  decline `/import` for these skills.
- **Don't run it in Plan mode.** Junie's Plan mode (`Shift+Tab` or `/plan`)
  is read-only and can't save the map. Use the default mode.
- **Allow the scripts once.** Junie asks before each command. Choose "Always
  allow" for the scripts under `~/.agents/skills/plan-jira-issues/scripts/`,
  `~/.agents/skills/planning-loop/scripts/`,
  `~/.agents/skills/code-breakdown/scripts/` (the code check), and
  `~/.agents/skills/issue-content/scripts/` (mockups) rather than turning
  on brave mode.
- **Drafts are written by the `ticket-writer` agent**, in Junie as in
  Claude Code. `link-skills.sh` links it into `~/.junie/agents`. If that agent doesn't start, the draft is written in
  your session, and its review section says so.
- **No context hook.** The `Context ~{n}K` line comes from a Claude Code
  hook. In Junie, check `/context` yourself and `/compact` or start a new
  session between topics, not mid-question.
- **Sandbox mode:** the effort folder is inside the repo, but the Jira cache
  (`~/.cache/firstmate/jira`) isn't. Under `/sandbox`, allow that folder in
  `~/.junie/sandbox.json` or set `FIRSTMATE_JIRA_CACHE_DIR` inside the
  project.
- Not yet tested in Junie: whether tokens exported in your shell profile
  reach the scripts. Start Junie from a shell that has them.

## What's in this folder

| File | For |
|---|---|
| `SKILL.md` | Where the planning loop gets its Jira parts: every file Claude reads, and when. |
| `connector.json` | The same, for the scripts. |
| `PARAMETERS.md` | The team's breakdown values, the customer group, investigations, and the ruleset. |
| `WRITE.md` | The Jira parts of writing an issue, and its checks. |
| `RELEASE.md` | Pasting into Jira, the keys, the checks against Jira, and intake. |
| `coverage-checklist.md` | The Jira example charting adds. |
| `BREAKDOWN-CASES.md` | Worked cases the breakdown rules must reproduce. |
| `scripts/` | The issue file's checks, and Jira intake and verify. |

The loop itself (how a session runs, the effort files, the map's checks,
the context hook) is in planning-loop; the breakdown rules and the code
check in code-breakdown; what each section of an issue says in
issue-content.

It uses these skills: planning-loop, code-breakdown, and issue-content (the
shared planning machine and rules), grilling and domain-modeling (the
interview and the glossary), jira-formats (the issue format), shared-ruleset
and team-ruleset (the coding rules), atlassian-client (Jira access),
worktree-conventions (one copy across worktrees).
