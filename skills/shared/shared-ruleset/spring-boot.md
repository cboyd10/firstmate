<!-- Audience: human + agent. Shared ruleset: Spring Boot back ends. -->
# Spring Boot

### SB-1 · Every endpoint parameter is validated: route, query, and body, on GET and POST alike

adopted · always · added 2026-11-23 · from: IT application and API security standards

Why: assume every input is malicious.

Instead: allow known-good values (an allowlist) rather than blocking known-bad
ones.

### SB-2 · An endpoint handling personal data checks that the caller may act on that specific data, not only that they're logged in

adopted · always · added 2026-11-23 · from: IT application and API security standards

Why: authentication alone lets any user read or change anyone's data.

### SB-3 · Endpoints return only the fields the task needs

adopted · always · added 2026-11-23 · from: IT application and API security standards

Why: extra fields leak data "just in case".

### SB-4 · JWTs are validated with an established library, never by hand

adopted · always · added 2026-11-23 · from: IT application and API security standards

Why: hand-rolled validation misses cases.

### SB-5 · Cookie-session authentication has CSRF protection; header token auth is preferred

adopted · justify · added 2026-11-23 · from: IT application and API security standards

Why: session cookies are sent automatically, so forged requests ride on them.

Instead: the framework's built-in CSRF protection, or API tokens in request
headers.

### SB-6 · XML is parsed with a parser configured to refuse external entities and DTDs, and users never edit XML or HTML the app later trusts

adopted · always · added 2026-11-25 · from: IT application and API security standards

Why: a default XML parser can be made to read server files or call other
systems (XXE); content a user wrote is untrusted however it's stored.

Instead: turn off DTDs and external entities on the parser factory, or use a
library that does so by default.

### SB-7 · A new public endpoint that does heavy work (large reports, expensive queries, frequent calls) has rate limiting, or the PR says why it doesn't need it

draft · justify · added 2026-11-25 · from: IT application and API security standards

Why: one caller, or a script, can tie up the app or the database for everyone.
