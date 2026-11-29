<!-- Audience: human. For teammates: what issue-content is. -->
# issue-content

Shared rules, not a task: you never run it, and Junie users should disable
it in `/skills`.

What makes a ticket good doesn't depend on where it's filed: a business
opening, every state of the required behavior, exact on-screen text,
criteria a tester or a test can check, nothing stricter than needed. Those
rules live here. Each format skill points
here and adds its own layout and markup.

| File | For |
|---|---|
| `CONTENT.md` | What each section of a ticket says, and the checks a written ticket must pass. |
| `UI-SPEC.md` | How a screen change is specified with a mockup. |
| `COLD-READ.md` | How a fresh reader checks a ticket before you see it: it reads only the ticket and the repo, and any question it would ask sends the ticket back to its writer. |
| `agents/cold-reader.md` | That reader: a smaller model that can only read. Its model and effort are the weakest a ticket must work for. |
| `scripts/mockup_render` | Renders a mockup to PNG and lists broken CSS. |
| `scripts/cold_read_check` | Gives the fresh reader its brief, then checks its report: any question fails the ticket. |
| `scripts/issue_sections.py` | Reads a ticket's sections by heading, for the other scripts. |
