"""No skill hands work to a planning agent or plan mode, and every skill file
that delegates says so in the guard phrase."""

import re
import unittest

import support

GUARD = "never a planning agent or plan mode"
DELEGATES = re.compile(r"Agent tool|subagent_type|\b(send|start)s?\b[^.]{0,40}\b(subagent|fork)\b", re.I)
NAMES_PLAN = re.compile(r"plan agent|plan mode|subagent_type\W*plan\b", re.I)


def flat(text):
    return " ".join(text.split())


def skill_files():
    # READMEs are for people: they may warn teammates off plan mode.
    return sorted(p for p in support.SKILLS.rglob("*.md") if p.name != "README.md")


class DelegationTest(unittest.TestCase):
    def test_every_delegating_file_carries_the_guard(self):
        missing = [str(p.relative_to(support.REPO)) for p in skill_files()
                   if any(DELEGATES.search(line) for line in p.read_text(encoding="utf-8").splitlines())
                   and GUARD not in flat(p.read_text(encoding="utf-8"))]
        self.assertEqual(missing, [], f'delegating skill files without "{GUARD}"')

    def test_plan_agent_named_only_beside_the_guard(self):
        bad = []
        for p in skill_files():
            for para in re.split(r"\n\s*\n", p.read_text(encoding="utf-8")):
                if NAMES_PLAN.search(flat(para).replace(GUARD, "")):
                    bad.append(f"{p.relative_to(support.REPO)}: {flat(para)[:80]}")
        self.assertEqual(bad, [], "Plan agent or plan mode named outside the guard")


if __name__ == "__main__":
    unittest.main()
