"""gh_common: what gh_lint, gh_release, and gh_intake share: the planning loop's
effort_map, github-formats' gh_tables, the home repo, GitHub ids, and one way to
run `gh`. Imported by path, never run.

GitHub ids on the map (the Key column) are `#41` for an issue in the home repo
and `owner/repo#41` elsewhere (RELEASE.md, The go). In an issue file, `#41`
means the issue's own repo. full_ref() turns either into `owner/repo#41`.
"""

import importlib.machinery
import importlib.util
import json
import pathlib
import re
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
SKILLS_ROOT = HERE.parents[2]  # Paths rule 3: from this file's real location
sys.path.insert(0, str(next(SKILLS_ROOT.glob("*/github-formats/scripts"))))
import gh_tables  # noqa: E402
import issue_sections  # noqa: E402  (gh_tables put issue-content on the path)

LABELS = {
    "afk": ("0e8a16", "A pickup session completes it unattended"),
    "hitl": ("d93f0b", "Only the lead can do it; it carries no code"),
    "on-hold": ("fbca04", "Being rewritten in planning; pickup never starts it"),
}
REF = re.compile(r"^(?:([\w.-]+/[\w.-]+))?#(\d+)$")


def _load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


effort_map = _load("effort_map", next(SKILLS_ROOT.glob("*/planning-loop/scripts/effort_map")))
Refused = effort_map.Refused


class GhError(Exception):
    """`gh` is missing, not signed in, or a command failed."""


# ---------------------------------------------------------------- repos and ids

def repo_root(effort_dir):
    """The home repo's working tree: <repo>/.claude/efforts/<slug>."""
    return pathlib.Path(effort_dir).resolve().parents[2]


def home_repo(effort_dir):
    """The home repo as owner/repo, from its origin remote (no network); '' when it isn't GitHub."""
    try:
        url = subprocess.run(["git", "-C", str(repo_root(effort_dir)), "remote", "get-url", "origin"],
                             capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""
    match = re.search(r"github\.com[:/]+([\w.-]+/[\w.-]+?)(?:\.git)?/?$", url)
    return match.group(1) if match else ""


def split_ref(ref, base):
    """(owner/repo, number) for `#41` (in base) or `owner/repo#41`; raises Refused otherwise."""
    match = REF.match(ref.strip())
    if not match or not (match.group(1) or base):
        raise Refused(f"{ref} isn't a GitHub id (#41 or owner/repo#41).")
    return match.group(1) or base, int(match.group(2))


def full_ref(ref, base):
    repo, number = split_ref(ref, base)
    return f"{repo}#{number}"


def map_id(repo, number, home):
    """The id the map records: `#41` in the home repo, `owner/repo#41` elsewhere."""
    return f"#{number}" if repo == home else f"{repo}#{number}"


# ---------------------------------------------------------------- the effort

def load(effort_dir):
    m = effort_map.Map(effort_dir)
    c = m.need_connector()
    return m, c


def ticket(m, num):
    """(path, gh_tables.Issue) for map ticket num; refuses unless exactly one file exists."""
    files = m.issue_files(num)
    if len(files) != 1:
        raise Refused(f"#{num} needs exactly one file at issues/{num}-*.md; found {len(files)}.")
    return files[0], gh_tables.parse(files[0].read_text(encoding="utf-8"))


def slug(m):
    return m.dir.resolve().name


# ---------------------------------------------------------------- gh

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
        raise GhError("gh isn't signed in: ask the lead to run `gh auth login`, then run this again") from error
    return gh("api", "user", "--jq", ".login", cwd=cwd).strip()


ISSUE_FIELDS = """
      number title state stateReason body url
      milestone { title }
      labels(first: 20) { nodes { name } }
      closedByPullRequestsReferences(first: 10, includeClosedPrs: true) { nodes { number state isDraft } }
      linkedBranches(first: 10) { nodes { ref { name } } }
      blockedBy(first: 20) { nodes { number repository { nameWithOwner } } }
"""


def read_repo(repo, numbers, milestone, cwd=None):
    """One GraphQL query: the issues `numbers` in repo, and every issue in its milestone named
    `milestone`. Returns ({number: issue or None}, [milestone issues] or None when there's no
    such milestone). An issue is a dict with plain lists for labels, prs, branches, blocked_by."""
    owner, name = repo.split("/", 1)
    aliases = "\n".join(f"    i{n}: issue(number: {n}) {{{ISSUE_FIELDS}    }}" for n in sorted(set(numbers)))
    query = (
        "query($owner: String!, $name: String!, $milestone: String!) {\n"
        "  repository(owner: $owner, name: $name) {\n"
        f"{aliases}\n"
        "    milestones(first: 20, query: $milestone, states: [OPEN, CLOSED]) {\n"
        f"      nodes {{ title issues(first: 100, states: [OPEN, CLOSED]) {{ nodes {{{ISSUE_FIELDS}      }} }} }}\n"
        "    }\n"
        "  }\n"
        "}")
    data = gh("api", "graphql", "-f", f"query={query}", "-F", f"owner={owner}", "-F", f"name={name}",
              "-F", f"milestone={milestone}", cwd=cwd, json_out=True, not_found_ok=True)
    repository = (data or {}).get("data", {}).get("repository")
    if repository is None:
        raise GhError(f"GitHub has no repo {repo} the signed-in user can read")
    issues = {n: _issue(repository.get(f"i{n}")) for n in numbers}
    found = next((m for m in repository["milestones"]["nodes"] if m["title"] == milestone), None)
    in_milestone = [_issue(i) for i in found["issues"]["nodes"]] if found else None
    return issues, in_milestone


def _issue(node):
    if not node:
        return None
    return {
        "number": node["number"], "title": node["title"], "state": node["state"],
        "state_reason": node.get("stateReason") or "", "body": node.get("body") or "",
        "milestone": (node.get("milestone") or {}).get("title", ""),
        "labels": [l["name"] for l in node["labels"]["nodes"]],
        "prs": node["closedByPullRequestsReferences"]["nodes"],
        "branches": [b["ref"]["name"] for b in node["linkedBranches"]["nodes"] if b.get("ref")],
        "blocked_by": [f"{b['repository']['nameWithOwner']}#{b['number']}" for b in node["blockedBy"]["nodes"]],
    }


def squash(text):
    return " ".join((text or "").split())
