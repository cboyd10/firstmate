<!-- Audience: human + agent. Team ruleset: Oracle SQL. -->
# Oracle SQL

### SQL-6 · A migration script contains no transaction control: no COMMIT, ROLLBACK, or SAVEPOINT

adopted · always · added 2026-11-23 · from: dbdeploy Guidelines for Using dbdeploy

Why: the migration tool wraps each script in a transaction; a COMMIT inside
it defeats the rollback of a failed script.

### SQL-8 · A migration script's name starts with its run-order number and describes the change: `003_create_foo_table.sql`

adopted · always · added 2026-11-23 · from: dbdeploy Guidelines for Using dbdeploy

Why: the number sets the run order; the description makes the history
readable.

Instead: before merging, confirm the number is still the next free one on
main; two branches can claim the same number.

### SQL-11 · Every migration script is needed in production; data changes only non-prod needs are run by hand from SQL in the issue

draft · always · added 2026-11-24 · from: maintainer (planning session, 2026-11-24)

Why: the dev and test databases are refreshed from a production snapshot every week and the team can change
them directly, so a script written only to prepare them adds a step every environment runs for nothing.

Instead: when a change can't be built or tested until non-prod data is changed (clearing rows a new
constraint would refuse, say), put that SQL in the issue: the Implementation guide for the developer, Manual
testing setup for the tester, each naming the database it runs on. Before changing shared dev data, the
developer tells the team, so no one is confused when their work breaks. The tester works alone in test and
needn't.
