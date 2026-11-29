---
name: worktree-conventions
description: Reference files only, never a task. Where skills put a new git worktree, and how they find the one shared copy of a repo's gitignored .claude/ docs across worktrees. Read when another skill points here. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# worktree-conventions

A library skill: conventions, no workflow.

- `WORKTREE-CONTEXT.md`: when a repo gitignores `.claude/`, read and write
  the main worktree's copy of its context docs and efforts.
- `scripts/resolve-main-worktree.sh`: prints that worktree's path.
- `scripts/shared_root`: prints the shared-doc root to use, and catches a
  second `.claude/efforts/` or `.claude/context/` copy in the current
  checkout.
- `WORKTREE-LOCATION.md`: where a new worktree goes.
- `scripts/worktree_path NAME`: prints that path.

Used by: planning-loop, domain-modeling, and skills in other buckets.
