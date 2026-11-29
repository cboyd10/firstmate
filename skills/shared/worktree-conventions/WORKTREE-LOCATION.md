<!-- Audience: agent. Where a new git worktree goes, for any skill that creates one. -->
# Worktree location

Every skill that creates a git worktree puts it where this file says. Run
`~/.agents/skills/worktree-conventions/scripts/worktree_path {NAME}`: it
prints the path, applying the rules below. Run it once per session and reuse
the result.

## The default: a sibling folder

In a normal single-checkout repo, a worktree goes in
`../{repo}-worktrees/{NAME}/`, outside the repo, so worktrees never clutter
the working tree or get scanned by recursive searches.

## Bare repo and worktrees

When the primary checkout is a bare repo (no working tree at the top level,
only git's own files), the worktree goes inside it: `{bare-root}/{NAME}/`,
where the repo's main or master worktree already lives. There's nothing
there for a sibling folder to protect.

Never put a worktree in a folder named `worktrees` at the bare root. git
uses `{bare-root}/worktrees/` for its own records, and a clash corrupts
worktree tracking.

## When the path already exists

A path that's already a worktree of this repo on branch `{NAME}` is reused,
never recreated. Anything else at that path is a stop: report it, never
delete or overwrite it.

## Why

- The script asks git (`git worktree list --porcelain`) instead of guessing
  from paths or branch names, so it works whatever the layout.
- It decides where new worktrees go. It doesn't go looking for worktrees
  made under older conventions.
