<!-- Audience: human. For the user: what plan-github-issues is, how to set it up and run it, and how to use what it makes. -->
# plan-github-issues

plan-github-issues turns a feature or change in one of your personal repos
into GitHub issues that a pickup session can implement unattended. You
describe the work; it interviews you one question at a time, checks your
answers against the code, writes each issue as a file, has a fresh smaller
model try to follow it cold, and creates the issues on GitHub only when you
say "release".

It tracks the work as an **effort**: a folder in the repo holding a map of
every requirement, question, and issue, so you can stop at any point and
pick up later.

## Setup (once)

You need:
- Python 3 (tested on 3.12) and git.
- Claude Code or Junie CLI, with every bucket linked: from your
  firstmate clone, run `scripts/link-skills.sh --all`.
- The GitHub CLI, `gh`, signed in (`gh auth login`) as the owner of the
  repos you plan for. Issues are only created in your own repos.
- A local clone of each repo the effort touches. Run plan-github-issues
  from inside the repo most of the work lands in; list the others in
  `.claude/context/RELATED-REPOS.md` (it offers to add them).
- Optional: Google Chrome or Chromium, to render UI mockups to PNG.

## Running it

| You type | What happens |
|---|---|
| `/plan-github-issues {what you want built}` | Starts a new effort, or lists open efforts and asks whether you mean one of them. |
| `/plan-github-issues` | Lists the open efforts and asks which one, or whether this is new. |
| `/plan-github-issues 004`, `/plan-github-issues archive-recipes`, `/plan-github-issues #41` | Resumes that effort, by number, name, or any issue number it produced. |
| `yes` | Accepts the recommended answer it gave with its question. |
| `new info: {anything}` | Something changed. It works it into the map before going on. |
| `later` | Skips reviewing the current draft for this session. |
| `release`, or `release #3 #5` | Creates the presented issues on GitHub (all, or the ones you name). |
| `approve and release #4` | Approves a draft and creates it on GitHub in one step. |

## How a session goes

1. **Charting** (new efforts). It searches the code, proposes a
   destination, a short name, and the home repo, then lists the
   requirements in your words. It asks a coverage checklist, including
   network exposure and data and backups, and breaks the requirements into
   candidate issues that each fit hard size limits (files to read and
   change, layers, test seams, steps).
2. **Questions.** Each comes with its recommended answer and the reason.
   It asks only about behavior and architectural decisions; everything
   else comes from your rulesets, the repo's CLAUDE.md or AGENTS.md, its
   ADRs, and its code.
3. **Drafts.** A writer in a separate context writes the issue as a
   complete plan. Then a fresh, smaller model reads only the issue and the
   repo and reports any question it would ask; a question sends the issue
   back to the writer. You see a draft only once that cold read passes.
   Reply with what to change, or approve it.
4. **Releasing.** Say "release". It creates the issues in each repo's
   milestone (named after the effort), with the `afk` or `hitl` label, and
   checks each one against its file.

An issue is `afk` (pickup does it unattended) unless pickup literally
cannot do it, such as a firewall rule on your router. Such an issue is
`hitl`: its first line says exactly what you must do and why, and it
lists any files you change along the way.

At the start of each later session it asks "Anything new since {date}?",
reads the effort's issues on GitHub, and checks whether code the issues
cite has changed on the default branch.

## What it makes

`.claude/efforts/{NNN-name}/` in the home repo:

| File | For |
|---|---|
| `MAP.md` | Where the effort stands: requirements, issues and their state, open questions, what's ready to release. |
| `DECISIONS.md` | Every decision with its reason. Append-only. |
| `issues/{n}-{title}.md` | One file per drafted or approved issue. Deleted once released and checked. |
| `attachments/` | UI mockups (`.html` and `.png`) for you to look at while reviewing. They never go to GitHub. |
| `cold-read/` | The cold read's copy of each issue and its reports. Deleted with the issue. |
| `SESSION.md`, `ORIENTATION.md` | Where the last session stopped, and the code search from charting. |

## Using it in Junie

- **Don't run it in Plan mode.** Junie's Plan mode is read-only and can't
  save the map.
- **Allow the scripts once.** Choose "Always allow" for the scripts under
  `~/.agents/skills/plan-github-issues/scripts/`,
  `~/.agents/skills/planning-loop/scripts/`,
  `~/.agents/skills/code-breakdown/scripts/`, and
  `~/.agents/skills/issue-content/scripts/`.
- **Drafts are written by the `ticket-writer` agent**, and the cold read by
  the `cold-reader` agent; `link-skills.sh` links both into
  `~/.junie/agents`.
- **No context hook.** Check `/context` yourself, and `/compact` or start a
  new session between topics.

## What's in this folder

| File | For |
|---|---|
| `SKILL.md` | Where the planning loop gets its GitHub parts: every file Claude reads, and when. |
| `connector.json` | The same, for the scripts. |
| `PARAMETERS.md` | The size limits, sources, and rulesets. |
| `WRITE.md` | The GitHub parts of writing an issue, and its checks. |
| `RELEASE.md` | Creating issues on GitHub, checking them, and intake. |
| `coverage-checklist.md` | The two areas a personal project adds. |
| `BREAKDOWN-CASES.md` | Worked cases the breakdown rules must reproduce. |
| `scripts/` | The issue file's checks (`gh_lint`), creating issues (`gh_release`), and reading them back (`gh_intake`). |

It uses these skills: planning-loop, code-breakdown, and issue-content (the
shared planning machine and rules), grilling and domain-modeling,
github-formats (the issue format), shared-ruleset and personal-ruleset (your
coding rules), and worktree-conventions.
