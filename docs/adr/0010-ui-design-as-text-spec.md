# 0010 · UI design is a text spec

**Status:** Accepted · **Date:** 2026-11-29

## Context
An unattended pickup can't judge "looks balanced". Planning renders a
mockup, but the mockup is ported CSS, not app code.

## Decision
UI design is decided in planning. Required behavior carries it as text:
numbered parts, one subsection per state (default, empty, loading,
error, each dialog, each role), each naming the element, the component
or token, its position relative to named elements, and its exact text.
Every UI criterion points at a part and is checkable (a test, a DOM
assertion, exact text, a threshold); visual adjectives fail a judgment
check. Taste the text can't hold goes in an optional `Review by eye`
section for the lead. The mockup is for humans at sign-off; the cold
reader never sees it, so a pass proves the text alone is buildable. A fit
claim is measured first (`mockup_render --width N`).

## Why
The text already won over the mockup when they disagreed. Keeping the
mockup out of the ticket keeps the description the only source (0003)
with no repo plumbing.

## Rejected
- An orphan assets branch with pinned links; committing mockups to the
  default branch; inlining HTML in the issue body.
