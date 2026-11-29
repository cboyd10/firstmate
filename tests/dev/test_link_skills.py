"""scripts/link-skills.sh: flat links into ~/.claude/skills, ~/.agents/skills,
and ~/.junie/skills when ~/.junie exists, plus each
skill's agents/*.md into ~/.claude/agents, ~/.agents, and ~/.junie/agents
. Runs a copy of the script inside a temp fake repo with HOME
pointed at a temp dir, so the real links are never touched."""

import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

import support

SCRIPT = support.REPO / "scripts" / "link-skills.sh"


class LinkSkillsTest(unittest.TestCase):
    def setUp(self):
        tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        self.repo, self.home = tmp / "repo", tmp / "home"
        (self.repo / "scripts").mkdir(parents=True)
        shutil.copy(SCRIPT, self.repo / "scripts" / "link-skills.sh")
        for bucket, name in [("work", "a"), ("shared", "b"), ("personal", "c")]:
            self.skill(bucket, name)
        (self.repo / "skills" / "work" / "GLOSSARY.md").write_text("loose file, never linked\n")
        self.home.mkdir()

    def skill(self, bucket, name):
        folder = self.repo / "skills" / bucket / name
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(f"---\nname: {name}\n---\n")
        return folder

    def run_script(self, *flags):
        return subprocess.run(["bash", str(self.repo / "scripts" / "link-skills.sh"), *flags],
                              stdin=subprocess.DEVNULL,
                              env={**os.environ, "HOME": str(self.home)}, capture_output=True, text=True)

    def links(self, target):
        folder = self.home / target
        return {p.name: os.readlink(p) for p in folder.iterdir() if p.is_symlink()} if folder.exists() else {}

    def test_work_links_work_and_shared_into_both(self):
        self.assertEqual(self.run_script("--work").returncode, 0)
        want = {"a": str(self.repo / "skills/work/a"), "b": str(self.repo / "skills/shared/b")}
        self.assertEqual(self.links(".claude/skills"), want)
        self.assertEqual(self.links(".agents/skills"), want)

    def test_all_adds_personal_and_rerun_is_stable(self):
        self.run_script("--all")
        first = self.links(".claude/skills")
        self.assertEqual(set(first), {"a", "b", "c"})
        self.assertEqual(self.run_script("--all").returncode, 0)
        self.assertEqual(self.links(".claude/skills"), first)

    def test_removed_skill_link_is_deleted_and_foreign_links_kept(self):
        self.run_script("--work")
        foreign = self.home / ".claude/skills/mine"
        foreign.symlink_to("/somewhere/else")
        shutil.rmtree(self.repo / "skills/shared/b")
        self.run_script("--work")
        self.assertEqual(set(self.links(".claude/skills")), {"a", "mine"})

    def test_whole_folder_link_is_replaced(self):
        (self.home / ".claude").mkdir()
        old = self.home / "old-skills"
        old.mkdir()
        (self.home / ".claude/skills").symlink_to(old)
        self.assertEqual(self.run_script("--work").returncode, 0)
        self.assertFalse((self.home / ".claude/skills").is_symlink())
        self.assertTrue(old.is_dir())
        self.assertEqual(set(self.links(".claude/skills")), {"a", "b"})

    def test_clash_without_terminal_fails_before_changes(self):
        (self.home / ".agents/skills/a").mkdir(parents=True)
        result = self.run_script("--work")
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(self.home / ".agents/skills/a"), result.stderr)
        self.assertIn("--move-aside", result.stderr)
        self.assertEqual(self.links(".claude/skills"), {})
        self.assertTrue((self.home / ".agents/skills/a").is_dir())

    def test_move_aside_keeps_the_clash_and_links_ours(self):
        mine = self.home / ".junie/skills/a"
        mine.mkdir(parents=True)
        (mine / "SKILL.md").write_text("old copy\n")
        foreign = self.home / ".claude/skills/b"
        foreign.parent.mkdir(parents=True)
        foreign.symlink_to("/somewhere/else")
        self.assertEqual(self.run_script("--work", "--move-aside").returncode, 0)
        self.assertEqual(set(self.links(".junie/skills")), {"a", "b"})
        self.assertEqual(self.links(".claude/skills")["b"], str(self.repo / "skills/shared/b"))
        [moved] = (self.home / ".junie/skills.replaced").iterdir()
        self.assertTrue(moved.name.startswith("a-"))
        self.assertEqual((moved / "SKILL.md").read_text(), "old copy\n")
        [moved_link] = (self.home / ".claude/skills.replaced").iterdir()
        self.assertEqual(os.readlink(moved_link), "/somewhere/else")

    def test_junie_folder_linked_and_its_own_skills_kept(self):
        own = self.home / ".junie/skills/junie-only"
        own.mkdir(parents=True)
        self.assertEqual(self.run_script("--work").returncode, 0)
        self.assertEqual(set(self.links(".junie/skills")), {"a", "b"})
        self.assertTrue(own.is_dir())

    def test_no_junie_folder_created_without_junie(self):
        self.run_script("--work")
        self.assertFalse((self.home / ".junie").exists())

    def test_link_into_another_checkout_is_replaced_silently(self):
        other = self.home / "other-checkout"
        (other / "scripts").mkdir(parents=True)
        (other / "scripts/link-skills.sh").write_text("")
        (other / "skills/work/a").mkdir(parents=True)
        (self.home / ".claude/skills").mkdir(parents=True)
        (self.home / ".claude/skills/a").symlink_to(other / "skills/work/a")
        self.assertEqual(self.run_script("--work").returncode, 0)
        self.assertEqual(self.links(".claude/skills")["a"], str(self.repo / "skills/work/a"))
        self.assertFalse((self.home / ".claude/skills.replaced").exists())

    def test_dangling_links_from_a_moved_checkout_are_replaced_silently(self):
        gone = self.home / "moved-away-checkout"   # never created: the checkout moved
        self.agent(self.repo / "skills/work/a", "impl.md")
        (self.home / ".claude/skills").mkdir(parents=True)
        (self.home / ".claude/agents").mkdir(parents=True)
        (self.home / ".claude/skills/a").symlink_to(gone / "skills/work/a")
        (self.home / ".claude/agents/impl.md").symlink_to(gone / "skills/work/a/agents/impl.md")
        self.assertEqual(self.run_script("--work").returncode, 0)
        self.assertEqual(self.links(".claude/skills")["a"], str(self.repo / "skills/work/a"))
        self.assertEqual(self.links(".claude/agents")["impl.md"],
                         str(self.repo / "skills/work/a/agents/impl.md"))
        self.assertFalse((self.home / ".claude/skills.replaced").exists())
        self.assertFalse((self.home / ".claude/agents.replaced").exists())

    def test_dangling_link_of_another_shape_is_still_a_clash(self):
        (self.home / ".claude/skills").mkdir(parents=True)
        for name, dest in [("a", "/gone/elsewhere/a"),            # not under skills/<bucket>/
                           ("b", "/gone/skills/other/b")]:        # not one of our buckets
            (self.home / ".claude/skills" / name).symlink_to(dest)
        result = self.run_script("--work")
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(self.home / ".claude/skills/a"), result.stderr)
        self.assertIn(str(self.home / ".claude/skills/b"), result.stderr)

    def test_dangling_link_to_a_differently_named_skill_is_still_a_clash(self):
        (self.home / ".claude/skills").mkdir(parents=True)
        (self.home / ".claude/skills/a").symlink_to("/gone/skills/work/not-a")
        result = self.run_script("--work")
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(self.home / ".claude/skills/a"), result.stderr)

    def test_name_in_two_buckets_fails_before_changes(self):
        self.skill("shared", "a")
        result = self.run_script("--work")
        self.assertEqual(result.returncode, 1)
        self.assertIn("in both", result.stderr)
        self.assertEqual(self.links(".claude/skills"), {})

    def agent(self, skill_folder, name):
        (skill_folder / "agents").mkdir(exist_ok=True)
        (skill_folder / "agents" / name).write_text(f"---\nname: {name[:-3]}\n---\n")
        return skill_folder / "agents" / name

    def test_agents_are_linked_flat_and_stale_ones_removed(self):
        impl = self.agent(self.repo / "skills/work/a", "impl.md")
        self.agent(self.repo / "skills/personal/c", "mine.md")
        (self.home / ".junie").mkdir()
        self.assertEqual(self.run_script("--work").returncode, 0)
        for target in (".claude/agents", ".agents", ".junie/agents"):
            self.assertEqual(self.links(target), {"impl.md": str(impl)}, target)
        self.assertEqual(set(self.links(".agents/skills")), {"a", "b"})
        impl.unlink()
        self.assertEqual(self.run_script("--work").returncode, 0)
        self.assertEqual(self.links(".claude/agents"), {})
        self.assertTrue((self.home / ".agents/skills/a").is_symlink())

    def test_agent_clash_fails_before_changes_and_move_aside_keeps_it(self):
        self.agent(self.repo / "skills/work/a", "impl.md")
        (self.home / ".claude/agents").mkdir(parents=True)
        (self.home / ".claude/agents/impl.md").write_text("mine\n")
        result = self.run_script("--work")
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(self.home / ".claude/agents/impl.md"), result.stderr)
        self.assertEqual(self.links(".claude/skills"), {})
        self.assertEqual(self.run_script("--work", "--move-aside").returncode, 0)
        [moved] = (self.home / ".claude/agents.replaced").iterdir()
        self.assertEqual(moved.read_text(), "mine\n")
        self.assertIn("impl.md", self.links(".claude/agents"))

    def test_agent_name_in_two_skills_fails(self):
        self.agent(self.repo / "skills/work/a", "impl.md")
        self.agent(self.repo / "skills/shared/b", "impl.md")
        result = self.run_script("--work")
        self.assertEqual(result.returncode, 1)
        self.assertIn("agent 'impl.md' is in both", result.stderr)

    def test_bad_flag_is_usage_error(self):
        self.assertEqual(self.run_script("--nope").returncode, 2)


if __name__ == "__main__":
    unittest.main()
