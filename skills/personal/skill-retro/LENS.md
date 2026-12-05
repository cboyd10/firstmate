<!-- Audience: agent. The categories and signals a skill retro's findings take, read at FINDINGS. -->
# The retro lens

Every finding takes one category and one signal from this file.

## Categories

- **navigation:** the agent spent turns finding the right file, step, or
  command.
- **automated checks:** a mistake a script or test could have caught
  before the lead saw it.
- **coding standards:** code or text written against the repo's
  conventions or rulesets.
- **AGENTS.md:** a standing instruction missing from, or wrong in, a
  CLAUDE.md or AGENTS.md.
- **tool economy:** wasted or oversized tool calls (whole-file reads,
  repeated commands, huge output).
- **no-ops:** steps that did nothing (a check that never fails, a repeated
  confirmation, a re-read).
- **information access:** the agent lacked something it needed, and asked
  or guessed.

## Signals

- **repeated context:** the lead tells the agent the same thing again.
- **corrections:** the lead says the agent got it wrong.
- **ambiguous or missing steps:** the skill's text leaves a step unclear,
  or leaves it out.
- **pickup waits and afk-to-hitl drops:** a pickup stopped to wait for
  the lead, or an afk issue turned out to need the lead.
- **grilling questions the issue should have answered:** a question asked
  at pickup whose answer belonged in the issue.
- **the agent not following the skill:** the agent did something other
  than the skill's text says; strongest when sessions go wrong at the same
  step.
- **cost outliers:** a session costing far more than the others in the
  list.

Check over rule: when a check could catch it, the fix is the check, not more text.
