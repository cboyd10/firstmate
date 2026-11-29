<!-- Audience: human + agent. -->
# Sample PR folder: FAC/roombook #412 (fictional)

Everything here is made up: project, people, code, and issues. It is the test
fixture for the review-pr scripts. Edit the JSON files directly.

It is run 2 of a re-review, as in the approved mockup:
- `bundle.json`: the PR with build, merge, threads, files, and a since-diff
  from `a1b2c3d`; one Jira parent with the Other stated criteria group (OC).
- `review.json`: F1 and F4 fixed, F2 a "raise in person" question, F3 open
  but dismissed, F5 a new blocking finding; notes, hygiene, a rule candidate.
- `threads.json`: two threads, both addressed; C2 has a reply new since run 1.
- `dismissed.json`, `history.json` (run 1 plus the dismissal), `state.json`
  (as left by run 1's finish).

To check the renderer: copy the folder to the scratchpad and run
`render_guide FOLDER`. It should write guide.html with no errors. Removing
review.json gives the comments-only guide (header, Existing comments, Run
history).

The old generator (make_fixture.py) and the mockup overlay (mock_rerun.py)
were removed once render_guide built those pieces; they are in git history.
