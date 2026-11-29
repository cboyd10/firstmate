---
name: tdd
description: Test-driven development one behavior at a time - agree the test seams first, then red, green, repeat through each test seam's public interface, with expected values from an independent source. Use when the user says "tdd", "test first", or "red green", when building a feature or fixing a bug test-first, or when an orchestrating skill calls for it. Adapted from Matt Pocock's tdd skill (github.com/mattpocock/skills).
---

# tdd

Write the test first, watch it fail, make it pass, one behavior at a time.
Tests check behavior through public interfaces, so they survive a rewrite of
what's behind them.

## Before any test: the test seams

A **test seam** is a public interface a test drives to check behavior: an
endpoint, a service method, a component's inputs and outputs. Always say
"test seam", never bare "seam".

1. List the test seams the change needs. For each, say what a test there
   catches and what it misses.
2. Agree them with the user before writing any test.
3. When the calling skill hands you test seams it already got approved, use
   those and don't ask again. A behavior none of them can reach is a stop:
   say so to the caller instead of inventing a test seam.

## The loop

1. **Red.** Write one test for one behavior, through a test seam. Run it and
   watch it fail for the reason you expect. A test that passes at once
   proves nothing yet: check that it can fail.
2. **Green.** Write the least code that makes it pass. Run it.
3. Repeat with the next behavior. Start with the thinnest path through every
   layer (a tracer bullet), then add behaviors one at a time.

Fixing a bug: the first test reproduces the symptom and fails before the
fix.

## Expected values come from outside the code

Never write a tautological test: an expected value copied from what the code
returned, or computed the same way the code computes it. Take expected
values from an independent source: the spec, the issue's quoted text, or a
known literal worked out by hand. A test that can only agree with the code
catches nothing.

## Out of the loop

- **Refactoring.** Don't restructure while the loop runs. Make each test
  pass and move on; review handles the cleanup.
- **Implementation details.** Don't test private methods, call counts, or
  internal state. Mock only at a system boundary (a network call, the
  clock, another service), never your own code.

## The repo's words and decisions

Read the repo's glossary (GLOSSARY.md) and its ADRs before naming tests or
code. Use the glossary's terms in test names. Don't write code that
contradicts an ADR; if a behavior seems to need that, stop and say so.

## Running tests

Run the single test file you're working on often. Run the full suite once at
the end. Report a failure you didn't cause; don't fix it silently.
