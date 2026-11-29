"""
firstmate_http: read-only Bitbucket and Jira clients shared by the firstmate
scripts. Standard library only, so teammates need nothing installed.

Settings (environment, all required by the client that uses them):
  FIRSTMATE_BITBUCKET_TOKEN, FIRSTMATE_JIRA_TOKEN   personal access tokens
  FIRSTMATE_BITBUCKET_BASE_URL, FIRSTMATE_JIRA_BASE_URL   server URLs

Every client counts its calls and time for the stderr summary. Tokens are
never printed. Requests go only to base_url, so a token never reaches another host. Read-only, enforced in _send(): GET requests only, plus POST
to Jira's search endpoint (a read; Jira takes long JQL queries only by POST).
Anything else is refused before a request is made: both clients stay
read-only.
"""

import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

TOKEN_HELP = {
    "bitbucket": "a Bitbucket HTTP access token with read permission",
    "jira": "a Jira personal access token",
}
# The only non-GET requests allowed, per server: (method, path) pairs.
READ_ONLY_POSTS = {
    "bitbucket": set(),
    "jira": {("POST", "rest/api/2/search")},
}


class WriteRefused(Exception):
    """A request that could change data on the server; never sent."""


class HostRefused(Exception):
    """A request to a host other than the client's base_url; never sent, so
    the token stays on its own server."""
# skills/<bucket>/atlassian-client/scripts/firstmate_http.py
SKILLS_ROOT = pathlib.Path(__file__).resolve().parents[3]


def skill_dir(name):
    """The folder of skill or library `name`, found by name under the skills root
    from this file's real location (never through a link view), so it works in
    any checkout, worktree, or test, whatever bucket the skill is in."""
    found = sorted(SKILLS_ROOT.glob(f"*/{name}/SKILL.md"))
    if len(found) != 1:
        raise RuntimeError(f"skill {name!r}: expected one skills/*/{name}/SKILL.md, found {len(found)}")
    return found[0].parent


RULESET_DIR = skill_dir("team-ruleset")


def server_url(kind):
    """The server URL for 'bitbucket' or 'jira' from FIRSTMATE_{KIND}_BASE_URL;
    stops with a clear message when it is not set (no built-in host)."""
    name = kind.upper()
    url = os.environ.get(f"FIRSTMATE_{name}_BASE_URL")
    if not url:
        sys.exit(f"FIRSTMATE_{name}_BASE_URL is not set. Export your {kind.capitalize()} server URL first, "
                 f"for example https://{kind}.example.com (see the review-pr README, Setup).")
    return url.rstrip("/")


class HttpError(Exception):
    def __init__(self, status, url, body=""):
        super().__init__(f"HTTP {status} from {url}")
        self.status = status
        self.body = body


class Client:
    """A read-only REST client for one server ('bitbucket' or 'jira')."""

    def __init__(self, kind, base_url=None, timeout=60):
        self.kind = kind
        name = kind.upper()
        token = os.environ.get(f"FIRSTMATE_{name}_TOKEN")
        if not token:
            sys.exit(f"FIRSTMATE_{name}_TOKEN is not set. Export {TOKEN_HELP[kind]} first "
                     f"(see the review-pr README, Setup).")
        self.base_url = (os.environ.get(f"FIRSTMATE_{name}_BASE_URL") or base_url
                         or server_url(kind)).rstrip("/")
        self._headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        self.timeout = timeout
        self.calls = 0
        self.started = time.monotonic()
        self.username = None  # Bitbucket: from the X-AUSERNAME header of the first response

    def _check_read_only(self, method, url):
        if method == "GET":
            return
        path = url.split("?")[0]
        if path.startswith(self.base_url + "/"):
            path = path[len(self.base_url) + 1:]
        if (method, path.strip("/")) not in READ_ONLY_POSTS[self.kind]:
            raise WriteRefused(f"Refused {method} {path}: the {self.kind} client is read-only.")

    def _send(self, method, path, params=None, body=None, raw=False):
        url = path if path.startswith("http") else f"{self.base_url}/{path.lstrip('/')}"
        if not url.startswith(self.base_url + "/"):
            raise HostRefused(f"Refused {method} {url.split('?')[0]}: the {self.kind} client only calls {self.base_url}.")
        self._check_read_only(method, url)
        if params:
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
        data = None
        headers = dict(self._headers)
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        self.calls += 1
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                if self.username is None:
                    self.username = response.headers.get("X-AUSERNAME")
                text = response.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as error:
            raise HttpError(error.code, url.split("?")[0],
                            error.read().decode("utf-8", "replace")[:500]) from None
        if raw:
            return text
        return json.loads(text) if text.strip() else {}

    def get(self, path, params=None, raw=False):
        return self._send("GET", path, params, raw=raw)

    def post(self, path, body):
        return self._send("POST", path, body=body)

    def pages(self, path, params=None, limit=100):
        """Bitbucket-style paging (start / isLastPage / nextPageStart)."""
        values, start = [], 0
        while True:
            page = self.get(path, {**(params or {}), "start": start, "limit": limit})
            values.extend(page.get("values", []))
            if page.get("isLastPage", True):
                return values
            start = page["nextPageStart"]

    def runner(self):
        """The token owner's username. Bitbucket only; costs a call only when no
        earlier response carried X-AUSERNAME."""
        if self.username is None and self.kind == "bitbucket":
            try:
                self.username = self.get("plugins/servlet/applinks/whoami", raw=True).strip() or None
            except HttpError:
                pass
        return self.username

    def summary(self):
        return f"{self.calls} {self.kind} calls in {time.monotonic() - self.started:.1f}s"


def bitbucket(base_url=None):
    return Client("bitbucket", base_url)


def jira(base_url=None):
    return Client("jira", base_url)


def ruleset_file(name):
    """A file in the team-ruleset library."""
    return RULESET_DIR / name


def read_list(name):
    """A one-entry-per-line ruleset file, without blank lines and # comments."""
    path = ruleset_file(name)
    if not path.exists():
        return []
    return [line.strip() for line in path.read_text().splitlines()
            if line.strip() and not line.strip().startswith("#")]


def load_script(path):
    """Import a script file without a .py extension (e.g. jira_fetch) as a module."""
    import importlib.machinery
    import importlib.util
    path = pathlib.Path(path).resolve()
    sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
    loader = importlib.machinery.SourceFileLoader(path.name.replace("-", "_"), str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def load_jira_fetch():
    return load_script(pathlib.Path(__file__).resolve().parent / "jira_fetch")


def output_dir(name):
    """A skill's output folder under the neutral root: $FIRSTMATE_HOME/{name}, default ~/firstmate/{name}.
    Throwaway data such as the Jira cache stays in ~/.cache instead."""
    return (pathlib.Path(os.environ.get("FIRSTMATE_HOME") or pathlib.Path.home() / "firstmate").expanduser()) / name


def reviews_dir():
    """The per-person review archive: output_dir("pr-reviews"), default ~/firstmate/pr-reviews."""
    return output_dir("pr-reviews")


def write_json(path, data):
    """Write JSON atomically, so an interrupted run never leaves half a file."""
    path = pathlib.Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    tmp.replace(path)


def now():
    import datetime
    return datetime.datetime.now().isoformat(timespec="minutes")
