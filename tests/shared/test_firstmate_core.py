"""firstmate_core: the tracker-neutral helpers, and the re-export work scripts
reach them through."""

import json
import os
import pathlib
import tempfile
import unittest
from unittest import mock

import support

core = support.load_script("shared/firstmate-core/scripts/firstmate_core.py")


class FirstmateCoreTest(unittest.TestCase):
    def test_skill_dir_finds_any_bucket(self):
        self.assertEqual(core.skill_dir("review-checks"), support.SKILLS / "shared" / "review-checks")
        self.assertEqual(core.skill_dir("team-ruleset"), support.SKILLS / "work" / "team-ruleset")
        with self.assertRaises(RuntimeError):
            core.skill_dir("no-such-skill")

    def test_output_dir_follows_firstmate_home(self):
        with mock.patch.dict(os.environ, {"FIRSTMATE_HOME": "/tmp/fm-home"}):
            self.assertEqual(core.output_dir("pickups"), pathlib.Path("/tmp/fm-home/pickups"))
        with mock.patch.dict(os.environ, {"FIRSTMATE_HOME": ""}):
            self.assertEqual(core.output_dir("pickups"), pathlib.Path.home() / "firstmate" / "pickups")

    def test_write_json_leaves_no_temp_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "state.json"
            core.write_json(path, {"a": 1})
            self.assertEqual(json.loads(path.read_text()), {"a": 1})
            self.assertEqual([p.name for p in pathlib.Path(tmp).iterdir()], ["state.json"])

    def test_load_script_imports_a_file_without_extension(self):
        module = core.load_script(support.SKILLS / "shared" / "worktree-conventions" / "scripts" / "worktree_path")
        self.assertTrue(callable(module.locate))

    def test_firstmate_http_reexports_the_same_functions(self):
        import firstmate_http
        for name in ("skill_dir", "load_script", "output_dir", "write_json", "now"):
            self.assertEqual(getattr(firstmate_http, name).__code__.co_filename, core.__file__, name)


if __name__ == "__main__":
    unittest.main()
