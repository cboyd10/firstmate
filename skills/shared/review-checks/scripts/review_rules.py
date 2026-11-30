"""
review_rules: the rulesets one review loads (review-checks library).

Rules(["shared-ruleset", "{bucket}-ruleset"]) finds each ruleset by name
under the skills root, from this file's real location, and reads, in the
order given: the layer files, categories.md, the candidate slugs in
ignored.md and lint-candidates.md, and generated-files.txt. A ruleset
folder lacking a file adds nothing for it. A rule or category ID found in
two files stops it. The orchestrating skill names the rulesets; this
module never picks them.

As a module only.
"""

import pathlib
import re
import sys

sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
# skills/<bucket>/review-checks/scripts/review_rules.py
SKILLS_ROOT = pathlib.Path(__file__).resolve().parents[3]
NOT_LAYERS = {"README", "SKILL", "categories", "ignored", "lint-candidates"}
# A listed candidate is a `- {slug} · ...` line; the format help above the list is not one.
SLUG = re.compile(r"(?m)^- `?((?:rule|lint):[a-z0-9-]+:[a-z0-9-]+)`?")


class RulesetError(Exception):
    """A ruleset that can't be found, or an ID two files both define."""


def ruleset_dir(name):
    found = sorted(SKILLS_ROOT.glob(f"*/{name}/SKILL.md"))
    if len(found) != 1:
        raise RulesetError(f"ruleset {name!r}: expected one skills/*/{name}/SKILL.md, found {len(found)}")
    return found[0].parent


def parse_entries(path):
    """[entry] for every `### {ID} · {text}` block in one rule or category file."""
    entries, current, key = [], None, None
    for line in path.read_text().splitlines():
        m = re.match(r"^### (\S+) · (.+)$", line)
        if m:
            current = {"id": m.group(1), "text": m.group(2), "meta": "", "why": "", "instead": "", "body": "",
                       "file": path.stem, "ruleset": path.parent.name}
            entries.append(current)
            key = None
            continue
        if not current or not line.strip():
            continue
        if not current["meta"]:
            current["meta"] = line.strip()
        elif line.startswith("Why:"):
            current["why"], key = line[4:].strip(), "why"
        elif line.startswith("Instead:"):
            current["instead"], key = line[8:].strip(), "instead"
        elif key:
            current[key] += " " + line.strip()
        else:
            current["body"] += (" " if current["body"] else "") + line.strip()
    for e in entries:
        meta = [m.strip() for m in e["meta"].split("·")]
        e["kind"] = "category" if ("category" in meta[0] or "lens" in meta[0]) else "rule"
        src = next((m[5:].strip() for m in meta if m.startswith("from:")), "")
        if e["kind"] == "rule":
            e["status"], e["mode"] = meta[0], (meta[1] if len(meta) > 1 else "")
            e["source"], e["name"] = f"{e['file']} · {src}", e["id"]
        else:
            e["status"], e["mode"], e["source"] = meta[0], "", src
            e["name"], e["text"] = e["text"], e["body"]
    return entries


class Rules:
    """The named rulesets, in order. names: an ordered list of ruleset skill names."""

    def __init__(self, names):
        self.names = list(names)
        if not self.names:
            raise RulesetError("no rulesets named")
        self.dirs = [ruleset_dir(n) for n in self.names]
        self._entries = None

    def files(self, name):
        """Every ruleset's copy of file `name` that exists, in ruleset order."""
        return [d / name for d in self.dirs if (d / name).is_file()]

    def layers(self):
        """Layer names with a file in any of the rulesets."""
        return sorted({p.stem for d in self.dirs for p in d.glob("*.md") if p.stem not in NOT_LAYERS})

    def entries(self):
        """{id: entry} for every rule and category; refuses an ID defined twice."""
        if self._entries is None:
            out = {}
            for d in self.dirs:
                paths = [p for p in sorted(d.glob("*.md")) if p.stem not in NOT_LAYERS - {"categories"}]
                for path in paths:
                    for e in parse_entries(path):
                        if e["id"] in out:
                            first = out[e["id"]]
                            raise RulesetError(f"{e['id']} is in {first['ruleset']}/{first['file']}.md "
                                               f"and {e['ruleset']}/{e['file']}.md")
                        out[e["id"]] = e
            self._entries = out
        return self._entries

    def read_list(self, name):
        """A one-entry-per-line file from every ruleset, without blank lines and # comments, in ruleset order."""
        out = []
        for path in self.files(name):
            for line in path.read_text().splitlines():
                line = line.strip()
                if line and not line.startswith("#") and line not in out:
                    out.append(line)
        return out

    def slugs(self, name):
        """Candidate slugs listed in every ruleset's copy of `name` (ignored.md, lint-candidates.md)."""
        out = []
        for path in self.files(name):
            out += [s for s in SLUG.findall(path.read_text()) if s not in out]
        return out

    def sections(self, file_names):
        """[(label, body)] for each named file in each ruleset, file by file, the header comment dropped."""
        out = []
        for name in file_names:
            for path in self.files(name):
                body = re.sub(r"^<!--.*?-->\n", "", path.read_text(), flags=re.S).strip()
                out.append((f"{path.parent.name}/{name}", body))
        return out
