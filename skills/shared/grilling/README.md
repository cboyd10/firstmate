<!-- Audience: human. For teammates: what grilling is and when it's used. -->
# grilling

How Claude interviews you: one question at a time, each with its
recommended answer and a short reason, worded so `yes` accepts it. It looks
up facts in the code itself and asks you only for decisions, cites the file
when it says how something works today, and says so at once when your
answer contradicts the code.

## When it's used

- Planning skills load it for their interviews. You don't need to.
- To stress-test a plan or decision yourself, run `/grill-with-docs`, which
  adds the glossary. `/grilling` alone works too.

No setup. Adapted from Matt Pocock's grilling skill
(github.com/mattpocock/skills).
