<!-- Audience: human + agent. Team ruleset: Oracle SQL. -->
# Oracle SQL

### SQL-1 · SQL is parameterized; user input is never concatenated into SQL text

adopted · always · added 2026-11-23 · from: IT application and API security standards

Why: SQL injection.

Instead: `PreparedStatement` bind variables or JPA.

### SQL-2 · A new value for a column with a CHECK constraint ships with a migration that drops and recreates the constraint

draft · always · added 2026-11-23 · from: STACK-WORK.md

Why: the insert fails at runtime otherwise, and only in environments where
the migration hasn't run.

Instead: follow the repo's established pattern for this kind of migration.

### SQL-3 · An app's DB service account gets only the access the app needs

adopted · always · added 2026-11-23 · from: IT application and API security standards

Why: least privilege limits the damage of a compromised app.

Instead: grant only the tables it touches, read-only where it never writes.

### SQL-4 · Every schema change, and every data change production needs, reaches a database only through a migration script in version control, never by hand (non-prod-only data changes: SQL-11)

adopted · always · added 2026-11-23 · from: dbdeploy Guidelines for Using dbdeploy

Why: a manual change makes databases drift apart, and later scripts fail
against the drifted ones.

### SQL-5 · A merged migration script is never edited; a fix or enhancement is a new script

adopted · always · added 2026-11-23 · from: dbdeploy Guidelines for Using dbdeploy

Why: environments that already ran the script never run it again, so an
edit silently splits them from new environments.

Instead: write the next-numbered script, e.g. `004_add_date_to_foo_table.sql`.
Editing a merged script that fails to run is a lead decision, and every
environment it reached must then be fixed by hand.

### SQL-6 · A migration script contains no transaction control: no COMMIT, ROLLBACK, or SAVEPOINT

adopted · always · added 2026-11-23 · from: dbdeploy Guidelines for Using dbdeploy

Why: the migration tool wraps each script in a transaction; a COMMIT inside
it defeats the rollback of a failed script.

### SQL-7 · A migration script holds at most one DDL statement; several DML statements are fine

adopted · justify · added 2026-11-23 · from: dbdeploy Guidelines for Using dbdeploy

Why: Oracle commits on every DDL statement, including any DML before it, so a
script that fails partway leaves the database half-changed and must be undone
by hand.

Instead: split the change into consecutive scripts, e.g. create the table in
one and add its constraint in the next.

### SQL-8 · A migration script's name starts with its run-order number and describes the change: `003_create_foo_table.sql`

adopted · always · added 2026-11-23 · from: dbdeploy Guidelines for Using dbdeploy

Why: the number sets the run order; the description makes the history
readable.

Instead: before merging, confirm the number is still the next free one on
main; two branches can claim the same number.

### SQL-9 · A migration script has run cleanly against a real database before it merges

adopted · always · added 2026-11-23 · from: dbdeploy Guidelines for Using dbdeploy

Why: a broken merged script can only be fixed by editing it and repairing
every environment it reached by hand (SQL-5).

### SQL-10 · A migration script includes an undo section only if its undo has been run and shown to work

adopted · always · added 2026-11-23 · from: dbdeploy Guidelines for Using dbdeploy

Why: many changes can't be truly undone (DROP TABLE), and an untested undo
fails exactly when it's needed.

### SQL-11 · Every migration script is needed in production; data changes only non-prod needs are run by hand from SQL in the issue

draft · always · added 2026-11-24 · from: lead (planning session, 2026-11-24)

Why: the dev and test databases are refreshed from a production snapshot every week and the team can change
them directly, so a script written only to prepare them adds a step every environment runs for nothing.

Instead: when a change can't be built or tested until non-prod data is changed (clearing rows a new
constraint would refuse, say), put that SQL in the issue: the Implementation guide for the developer, Manual
testing setup for the tester, each naming the database it runs on. Before changing shared dev data, the
developer tells the team, so no one is confused when their work breaks. The tester works alone in test and
needn't.
