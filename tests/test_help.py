"""Every script answers -h/--help: prints its usage and exits 0, before any
network call, token check, or argument parsing.

The test finds the scripts itself, so a new script is covered the day it
lands. A script still waiting on its --help guard goes in BROKEN and is
expected to fail until the guard is added."""

import os
import pathlib
import subprocess
import unittest

import support

# Remove a name once its --help guard is applied.
BROKEN = set()


def scripts():
    """Every executable file in a skill's scripts/ folder (not its subfolders)."""
    found = []
    for folder in sorted(support.SKILLS.glob("*/*/scripts")):
        for path in sorted(folder.iterdir()):
            if path.is_file() and os.access(path, os.X_OK):
                found.append(path)
    return found


def run_help(path, flag):
    env = {k: v for k, v in os.environ.items() if not k.startswith("FIRSTMATE_")}
    env["FIRSTMATE_JIRA_BASE_URL"] = env["FIRSTMATE_BITBUCKET_BASE_URL"] = "http://127.0.0.1:9"  # unroutable
    return subprocess.run([str(path), flag], capture_output=True, text=True, timeout=20,
                          stdin=subprocess.DEVNULL, env=env, cwd=support.REPO)


class HelpTest(unittest.TestCase):
    def test_finds_every_script(self):
        names = {p.name for p in scripts()}
        self.assertGreaterEqual(len(names), 13)
        self.assertLessEqual(BROKEN, names, "BROKEN names a script that no longer exists")


def _make(path, flag):
    def test(self):
        result = run_help(path, flag)
        self.assertEqual(result.returncode, 0, result.stderr[-500:])
        self.assertIn("usage", result.stdout.lower(), result.stdout[:500])
    if path.name in BROKEN:
        test = unittest.expectedFailure(test)
    return test


for _path in scripts():
    for _flag in ("--help", "-h"):
        _name = f"test_{_path.name.replace('-', '_').replace('.', '_')}_{_flag.strip('-')}"
        setattr(HelpTest, _name, _make(_path, _flag))


if __name__ == "__main__":
    unittest.main()
