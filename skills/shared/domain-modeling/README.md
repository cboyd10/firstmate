<!-- Audience: human. For teammates: what domain-modeling is and what it writes. -->
# domain-modeling

Keeps a repo's domain language sharp while you design. Claude challenges a
term that conflicts with the glossary, proposes a precise word for a fuzzy
one, tests relationships with edge-case scenarios, and writes each term into
the glossary the moment it settles.

## What it writes

`.claude/context/GLOSSARY.md` in the repo: terms, definitions, and
relationships only (format in `GLOSSARY-FORMAT.md`). A repo with several
contexts has `.claude/context/GLOSSARY-MAP.md` pointing to one glossary per
context. An old `CONTEXT.md` glossary is moved into GLOSSARY.md the first
time.

If the repo gitignores `.claude/` and uses worktrees, every worktree writes
the main worktree's copy, so terms never split across branches.

It also flags decisions worth an ADR (hard to reverse, surprising, a real
trade-off) and asks where to record them; it never writes an ADR file on its
own.

## When it's used

- Planning skills load it alongside grilling. You don't need to.
- `/grill-with-docs` runs both for any design discussion.

No setup. Adapted from Matt Pocock's domain-modeling skill
(github.com/mattpocock/skills).
