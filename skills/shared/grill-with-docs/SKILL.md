---
name: grill-with-docs
description: Interview the user one question at a time about a planned change until shared understanding is reached, grounded in the codebase and the repo's glossary, growing the glossary inline as terms settle. A thin wrapper that runs the grilling and domain-modeling skills together. Use when the user says "grill me" or wants a plan stress-tested. Orchestrating skills call grilling and domain-modeling directly instead.
---

# grill-with-docs

1. Load the `grilling` skill: use the Skill tool if you have one;
   otherwise read `~/.agents/skills/grilling/SKILL.md` and follow it.
2. Load the `domain-modeling` skill the same way.
3. Follow both for the rest of the session.

When domain-modeling finds an ADR-worthy decision and no calling skill says
where it goes, ask the user.
