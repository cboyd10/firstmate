<!-- Audience: human. What the review-loop library is and who uses it. -->
# review-loop

The review machine, shared by every review connector (the skill you type
with a PR URL, or on its own for your whole inbox). It holds the runs, the
review of one PR and of its comment threads, the batch reviewer agent, and
the scripts that render the review guide and the index page and keep a
review's state. You never run it directly, and it's installed with a
connector; turn it off as a skill in Junie (`/skills`), like the other
library skills. Setup (tokens, sign-in) is in the connector's README.

| File | For |
|---|---|
| `LOOP.md` | The runs: one PR, its comments only, your inbox, and dismissing a finding. |
| `REVIEWING.md` | How one PR is reviewed into review.json. |
| `THREADS.md` | How each existing comment thread gets a verdict in threads.json. |
| `CONTRACT.md` | What a connector fills in, the PR bundle it fetches, and what it can never change. |
| `agents/` | The batch reviewer agent. |
| `scripts/` | Intake, finish, dismiss, the guide and index renderers, and their shared modules. |
