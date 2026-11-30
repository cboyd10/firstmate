<!-- Audience: human + agent. Shared ruleset: Oracle SQL. -->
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

### SQL-4 · Every schema change, and every data change production needs, reaches a database only through a migration script in version control, never by hand

adopted · always · added 2026-11-23 · from: dbdeploy Guidelines for Using dbdeploy

Why: a manual change makes databases drift apart, and later scripts fail
against the drifted ones.

### SQL-5 · A merged migration script is never edited; a fix or enhancement is a new script

adopted · always · added 2026-11-23 · from: dbdeploy Guidelines for Using dbdeploy

Why: environments that already ran the script never run it again, so an
edit silently splits them from new environments.

Instead: write the next-numbered script, e.g. `004_add_date_to_foo_table.sql`.
Editing a merged script that fails to run is an architectural decision, and every
environment it reached must then be fixed by hand.

### SQL-7 · A migration script holds at most one DDL statement; several DML statements are fine

adopted · justify · added 2026-11-23 · from: dbdeploy Guidelines for Using dbdeploy

Why: Oracle commits on every DDL statement, including any DML before it, so a
script that fails partway leaves the database half-changed and must be undone
by hand.

Instead: split the change into consecutive scripts, e.g. create the table in
one and add its constraint in the next.

### SQL-9 · A migration script has run cleanly against a real database before it merges

adopted · always · added 2026-11-23 · from: dbdeploy Guidelines for Using dbdeploy

Why: a broken merged script can only be fixed by editing it and repairing
every environment it reached by hand (SQL-5).

### SQL-10 · A migration script includes an undo section only if its undo has been run and shown to work

adopted · always · added 2026-11-23 · from: dbdeploy Guidelines for Using dbdeploy

Why: many changes can't be truly undone (DROP TABLE), and an untested undo
fails exactly when it's needed.
