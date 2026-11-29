<!-- Audience: human. For teammates: what tdd is and when it's used. -->
# tdd

How Claude writes code test-first: it agrees the test seams with you (where
a test attaches, and what a test there catches and misses), then writes one
failing test, makes it pass, and repeats, one behavior at a time. Expected
values come from the issue or the spec, never from running the code.
Refactoring is left to review.

## When it's used

- pickup-issue loads it for every implementation. The test seams you
  approve with its "go" are the ones tdd uses; it doesn't ask again.
- Run `/tdd` yourself to build something test-first.

No setup. Adapted from Matt Pocock's tdd skill (github.com/mattpocock/skills,
skills/engineering/tdd, read 2026-11-27).
