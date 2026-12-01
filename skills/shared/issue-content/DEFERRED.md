<!-- Audience: agent. What a deferred issue says, whatever its target. A connector's format gives the headings' syntax and the target's marks. deferred_lint reads the table. -->
# Deferred issue content

A deferred issue holds an idea no one is planning yet. It is written for a
backlog reviewer who wasn't there: enough to prioritize it for planning or
close it as won't do, and no more. No estimate, acceptance criteria, test
criteria, or tasks. No effort jargon (map ids, decision numbers) outside
Origin.

**Title:** the idea as a short noun phrase, the way a backlog list is
scanned.

| Field | Required | Says |
|---|---|---|
| Idea | yes | what it is, in one or two sentences |
| Why it matters | yes | who it helps, or what problem it removes |
| Why deferred | yes | why it isn't planned now |
| Trigger | yes | what would make it worth planning: an event, a decision, or something observed |
| Known so far | no | decisions, constraints, and code areas already found, as bullets; left out when empty |
| Rough size | yes | `small`, `medium`, or `large`, then an optional clause |
| Origin | yes | `effort NNN-slug` or `standalone`, then the date (YYYY-MM-DD) |

The fields appear in this order, each as a heading in the connector's
heading syntax.
