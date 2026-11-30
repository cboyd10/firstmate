<!-- Audience: human + agent. Team ruleset: Angular front ends. -->
# Angular

### NG-3 · Every page is usable in a 1280×720 browser viewport (CSS pixels) without sideways page scrolling; smaller screens are supported only when the app is meant for them

draft · justify · added 2026-11-23 · from: maintainer (planning session, 2026-11-23)

Why: The smallest screen most of our users work on is a recent small laptop. Supporting smaller sizes everywhere costs real time for no users, but some apps are built to be mobile friendly.

Instead: Check each changed page at 1280×720; a wide table may scroll inside its own container. Add tablet or phone layouts only in an app meant for those screens, and the issue says which sizes it supports.
