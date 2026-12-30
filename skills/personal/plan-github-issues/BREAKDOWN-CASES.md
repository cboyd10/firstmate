<!-- Audience: agent + human. Worked breakdowns for the GitHub connector (fictional facts; answers confirmed by the user). Every change to a code-breakdown BREAKDOWN.md rule, or to the values in PARAMETERS.md's Breakdown, must still reproduce every answer here; the check table at the end records which rule produces each answer. -->
# Breakdown cases

The rules for forming issues, with PARAMETERS.md's limits, must reproduce
every answer below. Facts are fictional.

## 1 · A CLI flag

**Facts:** a personal command-line tool gains `--dry-run` on its `sync`
command: it prints what would change and changes nothing. Pickup reads the
CLI entry point, the sync module, its tests, and the README (4 files),
changes the CLI and the sync module (2 production files, 1 layer), tests
through the sync function (1 test seam), in 3 steps.

**Answer:**
- One issue, afk: one behavior, `r4 c2/1 t1 s3`, well inside every limit.

**Observations:**
- A small behavior is one vertical slice; the limits only matter when one
  is reached.

## 2 · An API plus UI over the limits

**Facts:** a self-hosted recipe app gains "archive a recipe": a migration
adds `archived_at`; the service archives the recipe and its shopping-list
entries and writes an audit row; a new endpoint calls it; the list page
gets an archived filter, an Archive button with a confirmation dialog, and
a toast. As one issue: a read set of 15 files, 9 production files across 3
layers, 4 test seams, and 8 steps. Nothing else uses the archive logic.

**Answer:**
- A seam issue first, afk: the migration and the archive logic behind the
  service seam, tested through the service (about `r8 c4/2 t2 s4`).
- Then the behavior's issue, afk, blocked by it: the endpoint and the
  front end (about `r9 c5/2 t2 s5`).

**Observations:**
- Over any limit (here four of five), the slice is carved at a seam, not
  trimmed (rule 6).
- The behavior's issue keeps the front end and the entry point it calls;
  the schema change goes with the first slice that depends on it.

## 3 · A NAT rule plus the service using it

**Facts:** a home-lab webhook receiver must be reachable from the
internet. That needs a port forward and a firewall rule on the OPNsense
router, which is outside every repo pickup can reach and has no API
credential pickup can use, plus a listener setting and a health endpoint
in the service's repo.

**Answer:**
- A setup issue first, hitl, in the home repo: "hitl — **Cannot:** add the
  port forward and firewall rule on the OPNsense router — **Because:** the
  router is outside every repo pickup can reach, and pickup has no
  credential for its API." Its steps are the user's, exact; its Verify
  holds the reachability check the model can run once the user is done.
- Then an afk issue, blocked by it: the listener setting and the health
  endpoint.

**Observations:**
- This hitl issue changes no repo file, so its Files to change says
  "None."; the code that depends on it is its own afk issue
  (github-formats, afk and hitl).
- Setup comes first, and Network exposure on the coverage checklist is
  where CHART finds it.

## Check against the cases

| Case | Result |
|---|---|
| 1 CLI flag | rules 2, 5: one vertical slice within every limit |
| 2 API plus UI | rule 6: carved at the service seam; schema with the first slice |
| 3 NAT rule | rule 1 (setup) and setup slices first; hitl only for the step pickup literally cannot do |
