<!-- Audience: human + agent. Shared ruleset: Angular front ends. -->
# Angular

### NG-1 · Styles use design tokens only: no hard-coded colors or pixel values

draft · always · added 2026-11-23 · from: planning v2

Why: one change to a token restyles the app consistently; literals drift.

Instead: the app's CSS custom properties, in the one SCSS file the block
belongs to.

### NG-2 · A table row puts its most important information first; row actions go in a row action menu unless an action is used often enough to earn its own button

draft · justify · added 2026-11-23 · from: maintainer (planning session, 2026-11-23)

Why: Every button on a row crowds out the details people scan the table for. A menu keeps the row clean but costs one extra click, so how often an action is used decides where it goes.

Instead: Weigh each row action by how often it's used. A frequent action can be a visible button. The rest go in one "more actions" button that opens a popover menu. The issue names which actions are visible and why.
