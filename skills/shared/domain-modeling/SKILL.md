---
name: domain-modeling
description: Build and sharpen a repo's domain language while designing — challenge terms against the glossary, sharpen fuzzy words, test relationships with scenarios, check claims against the code, write GLOSSARY.md the moment a term settles, and apply the ADR test to decisions. Use when an orchestrating skill calls for it, or whenever terminology is being discussed or GLOSSARY.md is being written. Merely reading the glossary for vocabulary doesn't need this skill. Adapted from Matt Pocock's domain-modeling skill (github.com/mattpocock/skills).
---

# domain-modeling

Actively build the repo's domain model as you design: challenge terms, invent
edge-case scenarios, and write the glossary down the moment a term settles.

## Where the glossary lives

`.claude/context/GLOSSARY.md`. Resolve the shared-doc root per
`~/.agents/skills/worktree-conventions/WORKTREE-CONTEXT.md` before any read or write. If
`.claude/context/GLOSSARY-MAP.md` exists, the repo has several contexts:
follow the map to the right GLOSSARY.md, and ask if it's unclear which one
the topic belongs to.

**Moving from CONTEXT.md.** If GLOSSARY.md doesn't exist and
`.claude/context/CONTEXT.md` does (or CONTEXT-MAP.md), move every term into
GLOSSARY.md (and the map into GLOSSARY-MAP.md), reformatted per
`GLOSSARY-FORMAT.md`, and replace the old file's body with one line: "This
glossary moved to GLOSSARY.md. Read terms there, and add new terms there, not
here." If a stub has stray terms below that line, move them over. Skills not
yet rewritten follow the stub.

If neither exists, create GLOSSARY.md when the first term settles, not before.

## During the session

- **Challenge against the glossary.** When the user uses a term that
  conflicts with GLOSSARY.md, say so at once: "Your glossary defines
  'release' as X, but you seem to mean Y. Which is it?"
- **Sharpen fuzzy language.** When a word is vague or overloaded, propose a
  precise canonical term: "By 'account', do you mean the Student or the
  Admin?"
- **Discuss concrete scenarios.** Stress-test relationships between concepts
  with specific edge cases that force a precise boundary.
- **Update GLOSSARY.md inline.** When a term settles, write it right then,
  per `GLOSSARY-FORMAT.md`. Don't batch. The glossary holds terms,
  definitions, and relationships only: no implementation details, specs,
  to-dos, or decisions.

## Decisions and the ADR test

A decision is ADR-worthy only when all three hold:

1. **Hard to reverse:** changing your mind later costs something real.
2. **Surprising without context:** a future reader will ask "why this way?"
3. **A real trade-off:** there were genuine alternatives, and one was picked
   for specific reasons.

If any is missing, it's not ADR-worthy. When one passes, record it where the
calling skill says. If no calling skill says, tell the user it passes the ADR
test and ask where to record it. Never write an ADR file unless the calling
skill says to.
