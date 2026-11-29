"""Helpers shared by every test: paths into the repo and a loader for the
scripts, most of which have no .py extension."""

import importlib.machinery
import importlib.util
import pathlib
import os
import sys

sys.dont_write_bytecode = True
# A git hook exports GIT_DIR, GIT_INDEX_FILE, and friends. Tests that build temp
# repos would then write into the real one, so no test ever sees them.
for _name in [n for n in os.environ if n.startswith("GIT_")]:
    del os.environ[_name]
REPO = pathlib.Path(__file__).resolve().parent.parent
SKILLS = REPO / "skills"
SHARED_SCRIPTS = SKILLS / "work" / "atlassian-client" / "scripts"
sys.path.insert(0, str(SHARED_SCRIPTS))


def load_script(path):
    """Import the script at path (relative to skills/) as a module, without running main()."""
    path = SKILLS / path
    name = path.name.replace("-", "_").removesuffix(".py")
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


FIXTURES = REPO / "tests" / "fixtures"


def copy_pr_fixture(reviews_dir, name="FAC-roombook-412", as_name=None):
    """Copy the sample PR folder into reviews_dir; returns its path."""
    import shutil
    target = pathlib.Path(reviews_dir) / (as_name or name)
    shutil.copytree(FIXTURES / "review-pr" / name, target)
    return target


class GitRepoMixin:
    """Temp git repos for tests: self.tmp, self.git(), self.repo(), self.commit(). Call setup_tmp() in setUp."""

    def setup_tmp(self):
        import shutil
        import tempfile
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def git(self, repo, *args):
        import subprocess
        return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t",
                               "-c", "commit.gpgsign=false", *args],
                              capture_output=True, text=True, check=True).stdout.strip()

    def repo(self, path, origin=None):
        path.mkdir(parents=True)
        self.git(path, "init", "-q", "-b", "main")
        if origin:
            self.git(path, "remote", "add", "origin", origin)
        return path

    def commit(self, repo, name, text):
        target = repo / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        self.git(repo, "add", name)
        self.git(repo, "commit", "-qm", name)
        return self.git(repo, "rev-parse", "HEAD")


def sample_issue():
    """A jira_fetch record in the jira-formats layout: a parent with two technical tasks,
    acceptance-criteria sub-tasks (one "Should still"), and a defect."""
    return [{
        "key": "FAC-412", "type": "User Story", "status": "In Progress", "summary": "Staff can place a hold on a room",
        "epic": None, "url": "https://jira.example.edu/browse/FAC-412", "via": ["FAC-413"], "links": [],
        "sections": {
            "_intro": "Staff need to hold a room while they confirm a booking.",
            "Blocked by": "FAC-400: the rooms table",
            "Required behavior": "* Staff can place a hold\n* A hold expires after 15 minutes",
            "Technical requirements": "* POST /holds returns 201 with the hold id; the hold detail page consumes this shape",
            "Implementation guide": "*Read these first:* src/main/java/edu/fac/hold/HoldController.java\n"
                                    "{code:java}\n// src/main/java/edu/fac/hold/HoldService.java\n{code}\n"
                                    "{code:sql}\n-- db/changelog/hold.sql\n{code}",
            "Test criteria": "* Should expire a hold after 15 minutes",
        },
        "subtasks": {
            "acceptance_criteria": [
                {"key": "FAC-420", "type": "Acceptance Criteria", "status": "To Do", "summary": "Should show \"Hold placed.\" after Save", "description": ""},
                {"key": "FAC-421", "type": "Acceptance Criteria", "status": "To Do", "summary": "Should list the hold on My holds", "description": ""},
                {"key": "FAC-422", "type": "Acceptance Criteria", "status": "To Do", "summary": "Should still list bookings on My bookings", "description": ""},
            ],
            "technical_tasks": [
                {"key": "FAC-413", "type": "Technical Task", "status": "In Progress", "summary": "Hold endpoint (back end)",
                 "description": "*Criteria met:*\n* Should show \"Hold placed.\" after Save\n* Test: Should expire a hold after 15 minutes\n\n"
                                "*Merge check:* POST /holds with curl returns 201."},
                {"key": "FAC-414", "type": "Technical Task", "status": "To Do", "summary": "My holds page (front end)",
                 "description": "*Blocked by:* 1\n\n*Criteria met:*\n* Should list the hold on My holds\n\n*Merge check:* the page shows a seeded hold."},
            ],
            "defects": [
                {"key": "FAC-430", "type": "Defect", "status": "To Do", "summary": "Hold list is empty",
                 "description": "Should list the hold on My holds is untrue: the page is empty."},
            ],
            "other": [],
        },
    }]


def fake_skills_root(tmp, connector, files=None, copy=("shared/planning-loop",)):
    """A skills root under tmp holding real copies of `copy` (skill folders relative to
    skills/) and a fake connector at test/<connector name>/: its connector.json from the
    `connector` dict, and `files` {relative path: text}, scripts/* made executable. Copies,
    not links: scripts find the root from their own real location (Paths rule 3)."""
    import json
    import shutil
    import stat
    root = pathlib.Path(tmp) / "skills"
    for rel in copy:
        shutil.copytree(SKILLS / rel, root / rel, ignore=shutil.ignore_patterns("__pycache__"))
    folder = root / "test" / connector["name"]
    folder.mkdir(parents=True)
    (folder / "connector.json").write_text(json.dumps(connector, indent=2))
    for rel, text in (files or {}).items():
        path = folder / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        if rel.startswith("scripts/"):
            path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return root


GITHUB_TICKET = FIXTURES / "tickets" / "github-complete.md"
GITHUB_MAP = """<!-- Audience: human. The one file to open to see where this effort stands. -->
# 004 · archive

**Destination:** cooks archive recipes.

**Status:** OPEN · **Home repo:** recipes · **Milestone:** none
**Connector:** plan-github-issues · **Started:** 2026-11-01 · **Updated:** 2026-11-01

## Ready to release

Nothing yet.

## Requirements

- R1 · Archive recipes → #1, #2

## Issues

### Archive

| # | Title | Kind | State | Key | Blocked by | Waits on | Rests on | Size |
|---|---|---|---|---|---|---|---|---|
| 1 | Add the filter bar | vertical | RELEASED | #12 | — | — | D1 | r2 c1/1 t1 s1 |
| 2 | Archive a recipe from the recipe list | vertical | {state} | {key} | #1 | — | D1 | {size} |

## Open questions

None.

## Decisions

- 2026-11-01 · D1 · Archive is a soft delete
"""


def github_effort(root, state="CANDIDATE", key="", origin="git@github.com:lead/recipes.git", ticket=None):
    """A home repo at root/recipes (origin lead/recipes) holding effort 004-archive, planned by
    plan-github-issues: #1 RELEASED as #12, and #2 in `state` with the GitHub fixture as its
    file and its two mockups. Returns the effort folder."""
    import subprocess
    repo = pathlib.Path(root) / "recipes"
    effort = repo / ".claude" / "efforts" / "004-archive"
    (effort / "issues").mkdir(parents=True)
    (effort / "attachments").mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    if origin:
        subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", origin], check=True)
    size = "r3 c4/3 t3 s4" if state != "CANDIDATE" else ""
    (effort / "MAP.md").write_text(GITHUB_MAP.format(state=state, key=key, size=size))
    (effort / "DECISIONS.md").write_text("# decisions\n\n## D1 · Archive is a soft delete · 2026-11-01\n\n"
                                         "**Decided:** a soft delete.\n")
    text = ticket if ticket is not None else GITHUB_TICKET.read_text()
    if state == "READY":
        text = text[:text.index("## Review")].rstrip() + "\n"
    (effort / "issues" / "2-archive.md").write_text(text)
    for name in ("archive-mockup.html", "archive-mockup.png"):
        (effort / "attachments" / name).write_text("mockup")
    return effort


JIRA_TICKET = FIXTURES / "tickets" / "jira-complete.md"
JIRA_REPO_FILES = ("holds-client/src/app/holds/holds.component.ts",
                   "holds-api/src/main/java/edu/example/holds/HoldService.java",
                   "holds-api/src/main/java/edu/example/holds/HoldController.java")


def jira_effort(root, map_text, decisions, ticket=None, state="CANDIDATE"):
    """A repo at root/repo holding effort 009-holds, planned by plan-jira-issues (`map_text`
    and `decisions` as the caller gives them), with the Jira fixture as #2's file, its two
    mockups, and the repo files its Implementation guide names. Returns the effort folder."""
    repo = pathlib.Path(root) / "repo"
    for rel in JIRA_REPO_FILES:
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text("x")
    effort = repo / ".claude" / "efforts" / "009-holds"
    (effort / "issues").mkdir(parents=True)
    (effort / "attachments").mkdir()
    (effort / "MAP.md").write_text(map_text.replace("| 2 | Show holds | vertical | CANDIDATE |",
                                                    f"| 2 | Show holds | vertical | {state} |"))
    (effort / "DECISIONS.md").write_text(decisions)
    (effort / "issues" / "2-show-holds.md").write_text(ticket if ticket is not None else JIRA_TICKET.read_text())
    (effort / "attachments" / "hold-list-mockup.png").write_text("png")
    (effort / "attachments" / "hold-list-mockup.html").write_text(
        '<section data-frame="list"></section><section data-frame="empty"></section>'
        '<section data-frame="error"></section>')
    return effort
