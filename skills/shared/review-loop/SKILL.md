---
name: review-loop
description: Reference files only, never a task. The review machine every review connector runs - single-PR, comments, batch, and dismiss runs, the review of one PR and of its comment threads, the slot contract and PR bundle a connector fills - plus the batch reviewer agent and the scripts that fetch through the connector, render the review guide and index, and own a review's state. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# review-loop

A library skill: the review machine, with no tracker of its own. A
connector (the review skill a person invokes with a PR URL, or nothing for
a batch) reads `LOOP.md` and follows it, filling the slots `CONTRACT.md`
lists, so a fix to the loop improves every connector.

- `LOOP.md`: the rules for every run, the single-PR, comments, batch, and
  dismiss runs, and the batch routes.
- `REVIEWING.md`: the review of one PR and the review.json format, on top
  of review-checks' `CHECKS.md` and the connector's scope file.
- `THREADS.md`: the review of a PR's comment threads and the threads.json
  format.
- `CONTRACT.md`: the slots a connector fills, its `connector.json`, the PR
  BUNDLE and THREAD shapes, the facts module, and the invariants.
- `agents/review-loop-reviewer.md`: the batch reviewer (LOOP.md, Routes).
- `scripts/`: `review_intake`, `review_finish`, `review_dismiss`,
  `render_guide`, `render_index`, with `guide/` and `index/` assets;
  `review_connector.py`, `review_bundle.py`, `review_brief_pr.py`, and
  `review_html.py`, which they share and a connector's facts module may
  import.

Used by: review connectors in any bucket (each one's SKILL.md names
LOOP.md).
