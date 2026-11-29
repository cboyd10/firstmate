<!-- Audience: human + agent. Team ruleset: Angular front ends. -->
# Angular

### NG-1 · Styles use design tokens only: no hard-coded colors or pixel values

draft · always · added 2026-11-23 · from: planning v2

Why: one change to a token restyles the app consistently; literals drift.

Instead: the app's CSS custom properties, in the one SCSS file the block
belongs to.

### NG-2 · A table row puts its most important information first; row actions go in a row action menu unless an action is used often enough to earn its own button

draft · justify · added 2026-11-23 · from: lead (planning session, 2026-11-23)

Why: Every button on a row crowds out the details people scan the table for. A menu keeps the row clean but costs one extra click, so how often an action is used decides where it goes.

Instead: Weigh each row action by how often it's used. A frequent action can be a visible button. The rest go in one "more actions" button that opens a popover menu. The issue names which actions are visible and why.

### NG-3 · Every page is usable in a 1280×720 browser viewport (CSS pixels) without sideways page scrolling; smaller screens are supported only when the app is meant for them

draft · justify · added 2026-11-23 · from: lead (planning session, 2026-11-23)

Why: The smallest screen most of our users work on is a recent small laptop. Supporting smaller sizes everywhere costs real time for no users, but some apps are built to be mobile friendly.

Instead: Check each changed page at 1280×720; a wide table may scroll inside its own container. Add tablet or phone layouts only in an app meant for those screens, and the issue says which sizes it supports.
