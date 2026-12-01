"""The guard rules (CLAUDE.md): a shared skill never names a work or personal
skill, and work and personal never name each other. Checked by skill name, in
every file of a skill folder: text, scripts, and the globs that find a
library by name."""

import re
import unittest

import support

BUCKETS = ("shared", "work", "personal")
# Which buckets' skill names each bucket may not write.
FORBIDDEN = {"shared": ("work", "personal"), "work": ("personal",), "personal": ("work",)}


def skills(bucket):
    return sorted(p.name for p in (support.SKILLS / bucket).iterdir() if (p / "SKILL.md").is_file())


def files(bucket):
    return sorted(p for p in (support.SKILLS / bucket).rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts)


def named(text, names):
    """The names written in text as whole skill names (not part of a longer name)."""
    return sorted({n for n in names if re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", text)})


class GuardTest(unittest.TestCase):
    def test_no_bucket_names_a_skill_it_may_not(self):
        for bucket, others in FORBIDDEN.items():
            names = [n for other in others for n in skills(other)]
            with self.subTest(bucket=bucket):
                hits = [f"{p.relative_to(support.SKILLS)}: {', '.join(found)}" for p in files(bucket)
                        if (found := named(p.read_text(encoding="utf-8", errors="replace"), names))]
                self.assertEqual(hits, [], f"{bucket} names skills from {', '.join(others)}")

    def test_named_matches_whole_names_only(self):
        self.assertEqual(named("see review-pr's guide", ["review-pr"]), ["review-pr"])
        self.assertEqual(named("see review-pr-comments", ["review-pr"]), [])
        self.assertEqual(named('glob("*/atlassian-client/scripts")', ["atlassian-client"]), ["atlassian-client"])


if __name__ == "__main__":
    unittest.main()
