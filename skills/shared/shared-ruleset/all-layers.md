<!-- Audience: human + agent. Shared ruleset: rules spanning layers. Always loaded. -->
# All layers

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

Why: specific names are easier to understand later.

### ALL-7 · A change that needs a doc update includes it in the same PR

adopted · always · added 2026-11-23 · from: team PR expectations (documentation)

Why: missing documentation blocks approval.
