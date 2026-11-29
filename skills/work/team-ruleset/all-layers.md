<!-- Audience: human + agent. Team ruleset: rules spanning layers. Always loaded. -->
# All layers

### ALL-1 · A developer may deviate from an issue's Implementation guide when every requirement and criterion still holds, and explains why in the PR

draft · always · added 2026-11-23 · from: planning v2 issue format

Why: the Implementation guide is a suggested path at junior depth, not a
contract; the Technical requirements and criteria are what must hold.

### ALL-2 · Follow the repo's established pattern for the thing being built

adopted · justify · added 2026-11-23 · from: team PR expectations (consistency); STACK-WORK.md

Why: consistent code is easier to review and maintain; a new pattern is a
decision someone should see.

Instead: name the existing file that shows the pattern, and copy it.

### ALL-3 · No plain-text secrets in source, scripts, config files, or the repo

adopted · always · added 2026-11-23 · from: IT application and API security standards

Why: anything committed is readable by everyone with repo access, forever.

Instead: read secrets from environment variables or the secret store. An
encrypted non-prod value may live in the repo only if its key doesn't.

### ALL-4 · Logs carry no personal or sensitive data, and never whole request or response bodies

adopted · always · added 2026-11-23 · from: IT application and API security standards

Why: logs are widely readable and kept long; bodies carry PII.

Instead: log the minimum needed to troubleshoot; mask or redact identifying
fields, and never combine fields that rebuild full PII.

### ALL-5 · User-supplied content never executes as code

adopted · always · added 2026-11-23 · from: IT application and API security standards

Why: XSS and injection.

Instead: sanitize user submissions before storing or rendering them. XML
parsing: SB-6.

### ALL-6 · Prefer longer, more specific names

adopted · justify · added 2026-11-23 · from: team PR expectations (naming)

Why: the team finds specific names easier to understand later.

### ALL-7 · A change that needs a doc update includes it in the same PR

adopted · always · added 2026-11-23 · from: team PR expectations (documentation)

Why: missing documentation blocks approval.

### ALL-8 · A PR that changes the UI includes a screenshot of each mockup frame it implements

draft · always · added 2026-11-23 · from: planning v2

Why: the reviewer checks the result against the issue's mockup without
running the app.

### ALL-9 · When code will read Canvas data at volume or where speed matters, choose between the Canvas REST API and the Warehouse DAP tables on purpose, and name the choice

draft · justify · added 2026-11-23 · from: lead (planning session, 2026-11-23)

Why: the REST API is current and convenient, since most apps already have the
Canvas API library, but many calls are slow and pile up against Canvas. DAP
(CD2) data in the Warehouse is up to about 4 hours stale, needs a Warehouse
connection, and makes bulk reads fast with no API calls.

Instead: default to the REST API. Prefer the Warehouse when the read is bulk or
repeated, or the repo already makes or plans many Canvas calls, and when about
4 hours of staleness is acceptable. Weigh adding a Warehouse connection to a
repo that has none against those gains; a few calls rarely justify one. The
issue states which source it uses and why.

### ALL-10 · Verifying a change in production uses only what the team can see there: the application logs and the UI, never a production database query

draft · always · added 2026-11-23 · from: lead (planning session, 2026-11-23)

Why: no one on the team has access to any production datasource, so a step that
queries a production database can't be done.

Instead: check production through the pod logs or the UI, and put any database
check in the test environment. A hidden, secured endpoint added to check or do
something in production is a possible option, but the issue must justify it.

### ALL-11 · A finished parent issue is safe to deploy; a deploy hold between its tasks is stated, not guarded against

draft · justify · added 2026-11-23 · from: lead (planning session, 2026-11-23)

Why: technical tasks merge to master one PR at a time, and a production deploy
can pick up master at any point. Guard logic that keeps every task deployable
costs more than it saves; a hold no one can see is what causes a bad deploy.

Instead: once every task of a parent issue has merged, no existing feature is
broken; if a parent can't avoid leaving one broken until a later parent ships,
planning merges or reorders them. A task may leave master undeployable: the
issue's `Deployment:` line names it ("Don't deploy to production after task 3
merges until task 4 merges"). The PR for the task that opens the hold starts
with "Deploy hold: don't deploy to production until {task key} merges", and the
PR that closes it says "Clears the deploy hold from {task key}".

### ALL-12 · A PR title includes the Jira key of the technical task it delivers, or the parent's key when the parent has no technical tasks

draft · justify · added 2026-11-25 · from: team PR expectations (PR hygiene)

Why: the key links the PR to the criteria it's held to; review-pr reads it to
pick the scope, and batch reviews skip PRs without one.

Instead: start the title with the key: `FAC-318 Cancel a booking`.

### ALL-13 · A PR description says what changed, why, and how to test it

draft · justify · added 2026-11-25 · from: team PR expectations (PR hygiene)

Why: the reviewer and the tester start from the description; a missing "how
to test" means each of them works it out again.
