<!-- Audience: agent. debug-jira-issue's `evidence` slot: the observability sources the team has, what each answers, how to ask for it, and the tools a monitoring candidate can name. -->
# The team's evidence sources

STATE lists each source below under Evidence sources (debug-loop's
DIAGNOSIS-FORMAT.md). Each observation names one as its Source and gives
a request the user can run without editing it.

| Source | Answers | Ask for it as |
|---|---|---|
| Kibana (application logs) | errors, stack traces, and request lines around the symptom's time; which instance; how often | the environment's data view, the time range (with timezone), and a KQL query: logger or class name, exception type, a request or record id; the lines that confirm and falsify |
| Elastic APM (Kibana's APM app) | a request's timing and which span is slow; errors with the transaction they belong to; a trace across services | the service, environment, transaction name, and time range, and what to read (a latency percentile, the slow span, an error group) that confirms or falsifies |
| Grafana (Prometheus metrics) | rates, latency, error counts, JVM memory and GC, and connection pool use over time; when a change started | the dashboard and panel, or a PromQL query, with the environment and time range, and the shape that confirms or falsifies |
| Bamboo build and deploy logs | what was deployed when, and with which version and variables | the plan and environment, and the deploy closest before the symptom started |
| Oracle query (shared database) | the data as it is now: the record's state, counts, duplicates, nulls, constraint values | read-only SQL, schema-qualified, with bind values filled in, and the rows that confirm and falsify |
| Oracle diagnostics views | locks, long-running sessions, and recent statement times (`V$SESSION`, `V$LOCK`, `V$SQL`), when the user's account can read them | the query, and what counts as abnormal |
| Deployed configuration | the Spring profile, Helm values, and Bamboo variables in the failing environment | the exact keys to compare between the working and failing environments |
| Browser developer tools | the request and response a screen sends (Network), console errors, and timing | the screen and steps, the request to find, and the field or status to read |
| The running application | what a user sees, step by step | numbered steps, the account role, and the result that confirms or falsifies |

## Monitoring and alerting tools

A monitoring candidate (debug-loop's LOOP.md, CONFIRM) names its tool from
this list:
- **Kibana**: a saved search or log-based visualization.
- **Elastic APM**: a transaction or error view to watch.
- **Grafana**: a dashboard panel on a Prometheus metric.
- **Grafana alerting**: an alert rule on a metric or query. Fired alerts
  reach the team in its Microsoft Teams channel.
