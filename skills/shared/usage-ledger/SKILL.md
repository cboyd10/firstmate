---
name: usage-ledger
description: Reference files only, never a task. The usage ledger - one JSON Lines file of Claude plan limit readings, JetBrains Air credit readings, and which sessions billed which - with its writer (usage_ledger) and reader (usage_share). Read when another skill points here. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# usage-ledger

A library skill: a data format and its commands, no workflow.

- The ledger: `~/firstmate/usage/ledger.jsonl` (`$FIRSTMATE_HOME` moves it).
  Record format: the docstring of `scripts/ledger.py`.
- `scripts/usage_ledger`: the writer. `statusline` and `hook` are what
  Claude Code runs; `air` samples the Air credits; `status --json` gives a
  script the latest readings and their age; `migrate`, `install`, and
  `uninstall` are setup.
- `scripts/usage_share`: the reader. Each session's cost and its share of
  the Claude 5-hour limit or of the Air credits.
- `scripts/ledger.py`: the format, append, read, billing by time, and
  status, for scripts that import it.

A script that decides from the ledger reads `usage_ledger status --json`
and checks `age_seconds`: a stale reading means no session has refreshed it.

Used by: nothing yet; the night queue will read it.
