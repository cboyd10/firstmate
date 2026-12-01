<!-- Audience: agent. The work stack for debugging (Oracle / Spring Boot / Angular): what the agent runs, what goes through the user, and where bugs hide. debug-jira-issue's `stack` slot. -->
# Debugging the work stack

## What you run, in the debug worktree

Filtered at the shell, every time:

- `./gradlew test` (or `./mvnw test`), narrowed with `--tests
  '<pattern>'`. A slice test (`@DataJpaTest`, `@WebMvcTest`) is often the
  cheapest discriminating check and the best reproduction.
- Integration tests the repo already runs locally (an embedded or
  containerized database), when the build has them.
- Angular unit tests, single run and headless, and `ng build`.
- `grep` over code, DDL, and Liquibase or Flyway changelogs; git history
  (`git log -S`, `git blame`) for when the suspect line changed.

## What goes through the user

One observation at a time (debug-loop's LOOP.md, Probes and observations),
the source chosen from EVIDENCE.md:

- the running application and its UI, in any environment;
- Oracle queries against shared databases: give the exact read-only SQL,
  schema-qualified;
- server logs, and Bamboo build and deploy logs;
- anything environment-specific: Spring profiles, Helm values, Bamboo
  variables, secrets, external API responses (Canvas);
- browser network captures and console output.

## Where bugs hide on this stack

Check the cheap, high-yield mismatches before deep tracing:

- **Entity and schema drift:** JPA `@Column` and `@Table` mappings against
  the actual DDL; a `CHECK` constraint rejecting a new status value is a
  classic.
- **Changelog state:** a Liquibase or Flyway changeset in the code but not
  run in the environment that shows the bug.
- **Transaction boundaries:** `@Transactional` missing or self-invoked;
  lazy loading outside a session.
- **Scheduled jobs:** `@Scheduled` overlap, timezone assumptions, and
  exceptions swallowed in job bodies.
- **External clients:** Canvas API error handling: non-2xx paths,
  pagination, token expiry.
- **Angular:** stale observable chains, change detection on mutated
  objects, interceptor behavior on error responses, environment file
  mismatches.
- **Environment mismatch:** "works locally, fails deployed" means comparing
  Spring profiles, Helm values, and Bamboo variables for the differing
  setting before suspecting code.

## Briefing a search agent

When a trace goes to a search agent (LOOP.md, Exploration), add to its
brief what it should treat as truth on this stack: the DDL and changelogs
for the schema, the entities for the data model, and the controller,
service, and repository layers for a back-end path, or the route,
component, and service for a front-end one.
