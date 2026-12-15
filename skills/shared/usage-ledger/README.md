<!-- Audience: human. For the user and teammates: what the usage ledger records, how to set it up on a machine, and what it can't see. -->
# usage-ledger

Records how much of your Claude plan and your JetBrains Air credits each
Claude Code session on this machine uses, so you (or a script) can see
what a session cost and how much is left. Nothing is sent anywhere: the
ledger is one file, `~/firstmate/usage/ledger.jsonl`.

## What it records

| Reading | From | When |
|---|---|---|
| Claude plan limits: 5-hour % and reset, weekly % and reset | The JSON Claude Code hands its status line | Every status line refresh in a Claude-plan session |
| Air credits: used, maximum, remaining, billing period | `air limit --json` (numbers only; never your email or organization) | When an Air session starts and ends, and whenever `usage_ledger air` runs |
| Sessions: id, transcript, billing (Claude plan or Air) | Claude Code's SessionStart and SessionEnd hooks | Each start, resume, clear, and end |

A session bills Air when `CLAUDE_AIR_CREDITS` is set in the environment
Claude Code starts with. Run Claude through Air with a shell function that
sets it:

```bash
claude-work() { CLAUDE_AIR_CREDITS=1 command air agents run claude -- "$@"; }
```

Sessions started any other way bill the Claude plan.

## Setup (once per machine)

1. Python 3 and Claude Code, with firstmate's skills linked
   (`scripts/link-skills.sh --work` or `--all` from your firstmate clone).
2. Run the installer:

   ```bash
   ~/.claude/skills/usage-ledger/scripts/usage_ledger install --dry-run   # see what it would change
   ~/.claude/skills/usage-ledger/scripts/usage_ledger install
   ```

   It edits `~/.claude/settings.json` (through a symlink, if yours is one):
   - **Status line:** wraps your existing status line command, so
     `usage_ledger statusline -- <your command>` records the limits and
     then runs your command with the same input. With no status line, it
     prints a short one of its own.
   - **Hooks:** adds `usage_ledger hook` to SessionStart and SessionEnd,
     next to any hooks you have.
   - **Commands:** links `usage_ledger` and `usage_share` into
     `~/.local/bin`.

   `--no-statusline` skips the status line: enough if you only use Air,
   since Claude plan limits exist only on a Claude Pro or Max plan.
3. Start a new Claude Code session; the status line and hooks load at start.
4. Check: `usage_ledger status` shows a reading from the last few minutes.

To remove it: `usage_ledger uninstall` restores your status line command
and removes the hooks and the links. The ledger file stays.

Moving from an older status-line log (one JSON line per refresh with
`five_pct`, `five_reset`): `usage_ledger migrate ~/.claude/usage-log.jsonl`,
once.

## Using it

- `usage_share`: every session active while the ledger recorded, with its
  cost and its share. `--last 10` for the ten newest, `--intervals` for who
  each rise was charged to, `--help` for the rest.
- `usage_ledger status`: the latest readings and how old they are.
  `--json` for scripts.
- `usage_ledger air`: take an Air credit reading now (for a script or a
  timer; sessions take their own).

## Limits: what it can't see

- **Only this machine.** It sees the sessions whose transcripts are on this
  machine. Your Claude plan and your Air credits are account-wide: Claude
  in the browser, the desktop or mobile app, cloud sessions, another
  machine, and other Air agents spend from the same limits. Their spend
  still moves the readings, and the rise is charged to whatever sessions
  were running here, which makes those sessions look more expensive. A rise
  with no spend here shows as "unexplained". On each machine you use,
  install it separately; the ledgers aren't merged.
- **Readings only while something reads.** Claude plan limits are recorded
  only while a Claude-plan session refreshes its status line; Air credits
  only at Air session start and end, or when `usage_ledger air` runs. A
  script that decides from `status --json` should check `age_seconds`.
- **Shares are estimates.** A rise is split across the sessions that spent
  since the last reading, by their list-price cost. The 5-hour % is a whole
  number, so short sessions get rough shares; Est. % and Est. credits
  calibrate over the whole ledger and get better with time.
- **Sessions from before install** have no session record, so they count as
  Claude plan sessions.
