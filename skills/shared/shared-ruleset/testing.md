<!-- Audience: human + agent. Shared ruleset: automated tests. -->
# Testing

### TEST-1 · A change with testable behavior has meaningful tests

adopted · always · added 2026-11-23 · from: team PR expectations (tests)

Why: missing tests block approval.

Instead: the only exceptions are client styling and configuration.

### TEST-2 · Every new secured endpoint has three tests: authorized (200), unauthenticated (401), wrong permissions (403)

adopted · always · added 2026-11-23 · from: IT application and API security standards

Why: authorization gaps are invisible without the failing cases.
