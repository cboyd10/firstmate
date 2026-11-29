<!-- Audience: human. For teammates: what worktree-conventions is. -->
# worktree-conventions

Shared conventions, not a task: you never run it, and Junie users should
disable it in `/skills`.

When a repo gitignores `.claude/`, each git worktree would get its own copy
of the glossary and planning files, and they'd drift apart for good. Skills
that use this library read and write the main (master) worktree's copy
instead, so a repo has one. Repos that commit `.claude/` are unaffected.

It also says where a new worktree goes: beside the repo in
`../{repo}-worktrees/`, or inside a bare repo's folder when the repo is set
up that way.

| File | For |
|---|---|
| `WORKTREE-CONTEXT.md` | Which paths are shared and how a skill finds the main worktree. |
| `scripts/resolve-main-worktree.sh` | Prints the main worktree's path, or nothing. |
| `scripts/shared_root` | Prints the root to read and write shared docs in; fails when this checkout holds a second efforts or context copy. |
| `WORKTREE-LOCATION.md` | Where a new worktree goes. |
| `scripts/worktree_path` | Prints that path for a name. |
