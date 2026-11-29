# 0005 · Released tickets are fingerprinted

**Status:** Accepted · **Date:** 2026-11-29

## Context
After release, people edit tickets in the tracker. The effort map would
not notice and would plan against stale text.

## Decision
When verify passes, `effort_map release` records a fingerprint of the
ticket as the tracker holds it: one hash per description section, per
sub-task type, and for the title, whitespace and markup normalized,
statuses and defects left out. Stored in the map's
`## Released fingerprints`. Each intake compares them with the tracker's
current text; a change is a reconcile item with a short summary, which
the lead classifies (decision changed, new requirement, scope moved, or
cosmetic, which only refreshes the hash). A target that can't be read
back waives the slot with a reason.

## Why
One hash per section names what changed using data intake already
fetches. Hashing the tracker's saved text, not the local file, avoids
false drift from the tracker's own formatting.

## Rejected
- Trusting the map after release.
- Rebuilding sub-task structure as headings inside flat text.
