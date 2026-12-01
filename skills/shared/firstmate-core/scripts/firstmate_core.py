"""
firstmate_core: tracker-neutral helpers shared by every firstmate script.
Standard library only, so teammates need nothing installed. Names no
tracker: a shared skill imports this, never a bucket's client library.

Settings (environment, optional):
  FIRSTMATE_HOME   root of the output folders (default ~/firstmate)
"""

import datetime
import importlib.machinery
import importlib.util
import json
import os
import pathlib
import sys

# skills/<bucket>/firstmate-core/scripts/firstmate_core.py
SKILLS_ROOT = pathlib.Path(__file__).resolve().parents[3]


def skill_dir(name):
    """The folder of skill or library `name`, found by name under the skills root
    from this file's real location (never through a link view), so it works in
    any checkout, worktree, or test, whatever bucket the skill is in."""
    found = sorted(SKILLS_ROOT.glob(f"*/{name}/SKILL.md"))
    if len(found) != 1:
        raise RuntimeError(f"skill {name!r}: expected one skills/*/{name}/SKILL.md, found {len(found)}")
    return found[0].parent


def load_script(path):
    """Import a script file without a .py extension (e.g. jira_fetch) as a module."""
    path = pathlib.Path(path).resolve()
    sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
    loader = importlib.machinery.SourceFileLoader(path.name.replace("-", "_"), str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def output_dir(name):
    """A skill's output folder under the neutral root: $FIRSTMATE_HOME/{name}, default ~/firstmate/{name}.
    Throwaway data such as the Jira cache stays in ~/.cache instead."""
    return (pathlib.Path(os.environ.get("FIRSTMATE_HOME") or pathlib.Path.home() / "firstmate").expanduser()) / name


def write_json(path, data):
    """Write JSON atomically, so an interrupted run never leaves half a file."""
    path = pathlib.Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    tmp.replace(path)


def now():
    return datetime.datetime.now().isoformat(timespec="minutes")
