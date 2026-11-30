"""gh_cli: one way to run the GitHub CLI for every personal skill that talks to
GitHub (plan-github-issues' scripts, pickup-github-issue's scripts).

    gh(*args, cwd=None, json_out=False, not_found_ok=False) -> stdout, or parsed JSON
    signed_in(cwd=None) -> the signed-in login
    GhError             -> gh is missing, not signed in, or a command failed

Imported by path, never run. Moved from plan-github-issues' gh_common, which
still re-exports all three.
"""

import json
import subprocess


class GhError(Exception):
    """`gh` is missing, not signed in, or a command failed."""


def gh(*args, cwd=None, json_out=False, not_found_ok=False):
    """Run `gh args...`; returns stdout (parsed when json_out). Raises GhError on failure.
    not_found_ok: a GraphQL answer whose only errors are NOT_FOUND (an issue number that
    doesn't exist) is returned with those fields null; `gh api graphql` exits 1 for it."""
    try:
        result = subprocess.run(["gh", *args], capture_output=True, text=True, cwd=cwd)
    except OSError as error:
        raise GhError(f"gh can't be run ({error}); install the GitHub CLI") from error
    if result.returncode != 0 and not_found_ok:
        try:
            data = json.loads(result.stdout)
        except ValueError:
            data = None
        if (isinstance(data, dict) and data.get("data") is not None
                and all(e.get("type") == "NOT_FOUND" for e in data.get("errors", []))):
            return data
    if result.returncode != 0:
        message = (result.stderr or result.stdout).strip().splitlines()
        raise GhError(f"gh {' '.join(args[:3])} failed: {message[-1] if message else result.returncode}")
    if json_out:
        try:
            return json.loads(result.stdout or "null")
        except ValueError as error:
            raise GhError(f"gh {' '.join(args[:3])} returned something that isn't JSON") from error
    return result.stdout


def signed_in(cwd=None):
    """The signed-in login; raises GhError with the fix when gh isn't signed in."""
    try:
        gh("auth", "status", cwd=cwd)
    except GhError as error:
        raise GhError("gh isn't signed in: ask the user to run `gh auth login`, then run this again") from error
    return gh("api", "user", "--jq", ".login", cwd=cwd).strip()
