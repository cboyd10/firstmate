# GLOSSARY.md format

`GLOSSARY.md` is the repo's domain glossary: the shared language of the code,
the developers, and the domain experts. It is a glossary and nothing else.

## Structure

```markdown
# Glossary: {name of this context}

One or two sentences on what this context covers.

## Terms

### {Grouping, e.g. "Holds"}

**{TERM}**:
Definition in one to three sentences. Bold other defined terms when
referencing them. State the distinguishing rule precisely ("a booking whose
room code matches `{building}-{number}` and is not a hold").
_Avoid_: {competing word actually in use}

**{ANOTHER TERM}**:
...

## Relationships

- A **{TERM}** has zero or more **{OTHER TERM}**s; {constraint in plain language}
```

## Rules

- **Define what it is**, not how the code implements it. Naming a
  discriminating column or naming convention is fine when it IS the
  definition (`placed_by IS NULL`); describing service logic is not.
- **Only this repo's concepts.** General programming concepts don't belong,
  however often the code uses them.
- **Keep it small.** A term that hasn't earned a precise definition stays out.
- **`_Avoid_:`** is optional, one line, right after the definition. Only for
  a competing word actually in use (in code, in Jira, or said in a session),
  never a brainstormed synonym list. When the avoided word is itself a
  defined term, point to it: `_Avoid_: bug (see **DEFECT**)`.
- **Group terms** under `###` subheadings when natural clusters emerge.
- Every term used in issue text is either common English or defined here.

## Several contexts

When a repo has more than one context, `.claude/context/GLOSSARY-MAP.md` lists
them:

```markdown
# Glossary map

## Contexts

- [Holds](holds/GLOSSARY.md): placing, releasing, and reporting holds
- [Room booking](room-booking/GLOSSARY.md): booking rooms and managing their schedules

## Relationships

- **Room booking to Holds**: {how they connect, in plain language}
```
