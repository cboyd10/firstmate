"""review-checks review_rules: the rulesets a review loads, by name and in order,
from a skills root shaped like the repo's."""

import pathlib
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import support

sys.path.insert(0, str(support.SKILLS / "shared" / "review-checks" / "scripts"))
import review_rules  # noqa: E402

RULE = "### {id} · {text}\n\n{status} · always · added 2026-11-29 · from: test\n\nWhy: because.\n\n"


class FakeSkills:
    """A temp skills root with shared/shared-ruleset and work/team-ruleset."""

    def __init__(self, test):
        self.root = pathlib.Path(tempfile.mkdtemp())
        test.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        patcher = mock.patch.object(review_rules, "SKILLS_ROOT", self.root)
        patcher.start()
        test.addCleanup(patcher.stop)

    def write(self, rel, text=""):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def ruleset(self, bucket, name, **files):
        self.write(f"{bucket}/{name}/SKILL.md", f"---\nname: {name}\n---\n")
        for file_name, text in files.items():
            self.write(f"{bucket}/{name}/{file_name.replace('_', '-').replace('-md', '.md').replace('-txt', '.txt')}", text)


class RulesTest(unittest.TestCase):
    def setUp(self):
        self.skills = FakeSkills(self)
        self.skills.ruleset("shared", "shared-ruleset",
                            all_layers_md="<!-- c -->\n# All\n\n" + RULE.format(id="ALL-2", text="Follow the pattern", status="adopted"),
                            categories_md="### naming · Naming\n\nreview lens · from: test\n\nPrefer specific names.\n",
                            generated_files_txt="# comment\n\n**/package-lock.json\n",
                            ignored_md="- `rule:sql:a` · no · 2026-11-29\n")
        self.skills.ruleset("work", "team-ruleset",
                            all_layers_md=RULE.format(id="ALL-1", text="Deviate with a reason", status="draft"),
                            angular_md=RULE.format(id="NG-3", text="1280 wide", status="draft"),
                            generated_files_txt="**/package-lock.json\n**/openapi.json\n",
                            lint_candidates_md="- `lint:angular:b` · checks b\n")
        self.rules = review_rules.Rules(["shared-ruleset", "team-ruleset"])

    def test_entries_union_rules_and_categories_with_their_ruleset(self):
        e = self.rules.entries()
        self.assertEqual(sorted(e), ["ALL-1", "ALL-2", "NG-3", "naming"])
        self.assertEqual((e["ALL-2"]["ruleset"], e["ALL-2"]["status"], e["ALL-2"]["kind"]), ("shared-ruleset", "adopted", "rule"))
        self.assertEqual((e["ALL-1"]["ruleset"], e["ALL-1"]["status"]), ("team-ruleset", "draft"))
        self.assertEqual((e["naming"]["kind"], e["naming"]["text"]), ("category", "Prefer specific names."))

    def test_an_id_in_two_rulesets_stops_the_load(self):
        self.skills.write("work/team-ruleset/testing.md", RULE.format(id="ALL-2", text="again", status="draft"))
        with self.assertRaisesRegex(review_rules.RulesetError, "ALL-2 is in shared-ruleset/all-layers.md and team-ruleset/testing.md"):
            review_rules.Rules(["shared-ruleset", "team-ruleset"]).entries()

    def test_sections_give_each_rulesets_file_in_order_without_the_header_comment(self):
        got = self.rules.sections(["all-layers.md", "angular.md", "spring-boot.md"])
        self.assertEqual([label for label, _ in got],
                         ["shared-ruleset/all-layers.md", "team-ruleset/all-layers.md", "team-ruleset/angular.md"])
        self.assertTrue(got[0][1].startswith("# All"))

    def test_layers_are_every_rulesets_layer_files(self):
        self.assertEqual(self.rules.layers(), ["all-layers", "angular"])

    def test_lists_are_unioned_without_comments_or_repeats(self):
        self.assertEqual(self.rules.read_list("generated-files.txt"), ["**/package-lock.json", "**/openapi.json"])
        self.assertEqual(self.rules.read_list("none.txt"), [])

    def test_format_examples_are_not_listed_candidates(self):
        self.skills.write("shared/shared-ruleset/ignored.md",
                          "Slugs look like `rule:spring-boot:no-field-injection`.\n\n- `rule:sql:a` · no · 2026-11-29\n")
        self.assertEqual(self.rules.slugs("ignored.md"), ["rule:sql:a"])

    def test_candidate_slugs_come_from_every_ruleset(self):
        self.assertEqual(self.rules.slugs("ignored.md") + self.rules.slugs("lint-candidates.md"),
                         ["rule:sql:a", "lint:angular:b"])

    def test_only_the_named_rulesets_load(self):
        self.assertEqual(sorted(review_rules.Rules(["shared-ruleset"]).entries()), ["ALL-2", "naming"])

    def test_unknown_or_no_ruleset_is_refused(self):
        with self.assertRaisesRegex(review_rules.RulesetError, "no-such-ruleset"):
            review_rules.Rules(["shared-ruleset", "no-such-ruleset"])
        with self.assertRaises(review_rules.RulesetError):
            review_rules.Rules([])


class RepoRulesetsTest(unittest.TestCase):
    """The real rulesets, as review-pr and pickup-issue load them."""

    def test_work_review_loads_shared_then_team_with_no_duplicate(self):
        rules = review_rules.Rules(["shared-ruleset", "team-ruleset"])
        e = rules.entries()
        self.assertEqual(e["SB-1"]["ruleset"], "shared-ruleset")
        self.assertEqual(e["ALL-1"]["ruleset"], "team-ruleset")
        self.assertEqual(e["core-functionality"]["kind"], "category")
        self.assertIn("spring-boot", rules.layers())
        self.assertNotIn("categories", rules.layers())
        self.assertIn("**/package-lock.json", rules.read_list("generated-files.txt"))

    def test_the_format_example_in_the_candidate_lists_is_not_ignored(self):
        rules = review_rules.Rules(["shared-ruleset", "team-ruleset"])
        self.assertNotIn("rule:spring-boot:no-field-injection", rules.slugs("ignored.md"))

    def test_a_personal_review_loads_no_team_rule(self):
        e = review_rules.Rules(["shared-ruleset", "personal-ruleset"]).entries()
        self.assertIn("SB-1", e)
        self.assertNotIn("ALL-1", e)


if __name__ == "__main__":
    unittest.main()
