"""The D16.1 parity table (parity.md, beside this file): every non-blank line
of pickup-issue's SKILL.md, RECORD.md, and agent files, read at the pinned
commit 57ca0f0 (spec P17: batch B's start), falls inside a row's range;
every home is a file on the branch with that heading, or `dropped (Dn)`
with Dn in effort 007's DECISIONS.md when that file is present (effort
files aren't committed, so a clone without them checks the form only)."""

import pathlib
import re
import subprocess
import unittest

import support

PIN = "57ca0f0"
TABLE = pathlib.Path(__file__).with_name("parity.md")
DECISIONS = support.REPO / ".claude" / "efforts" / "007-pickup-machine" / "DECISIONS.md"
SOURCES = ["SKILL.md", "RECORD.md", "agents/pickup-implementer.md", "agents/pickup-reviewer.md"]


def rows():
    """[(source, first, last, home)] from every table row in parity.md."""
    out = []
    for line in TABLE.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("| ") or len(cells) < 5 or cells[0] == "Source" or set(cells[0]) <= set("-: "):
            continue
        first, _, last = cells[1].partition("-")
        out.append((cells[0], int(first), int(last or first), cells[3]))
    return out


def source_lines(source):
    """{line number: text} of a source at PIN (skills/work/pickup-issue/<source>), frontmatter left out."""
    text = subprocess.run(["git", "-C", str(support.REPO), "show", f"{PIN}:skills/work/pickup-issue/{source}"],
                          capture_output=True, text=True, check=True).stdout
    lines = text.splitlines()
    start = 0
    if lines and lines[0] == "---":
        start = lines.index("---", 1) + 1
    return {i + 1: lines[i] for i in range(start, len(lines))}


class Parity(unittest.TestCase):
    def test_every_source_line_has_a_row(self):
        table = rows()
        for source in SOURCES:
            with self.subTest(source=source):
                ranges = [(a, b) for s, a, b, _ in table if s == source]
                self.assertTrue(ranges, f"{source} has no rows")
                lines = source_lines(source)
                missing = [n for n, text in lines.items() if text.strip()
                           and not any(a <= n <= b for a, b in ranges)]
                self.assertEqual(missing, [], f"{source}: lines with no row")
                self.assertLessEqual(max(b for _, b in ranges), max(lines), f"{source}: a range runs past the end")

    def test_rows_name_known_sources_and_sane_ranges(self):
        for source, first, last, _ in rows():
            self.assertIn(source, SOURCES)
            self.assertLessEqual(first, last, f"{source} {first}-{last}")

    def test_every_home_exists(self):
        decided = set(re.findall(r"(?m)^## (D\d+) ·", DECISIONS.read_text(encoding="utf-8"))) \
            if DECISIONS.exists() else None
        for source, first, last, home in rows():
            with self.subTest(row=f"{source} {first}-{last}"):
                dropped = re.fullmatch(r"dropped \((D\d+)\)", home)
                if dropped:
                    if decided is not None:
                        self.assertIn(dropped.group(1), decided)
                    continue
                path, _, heading = home.partition("#")
                skill, _, name = path.partition("/")
                found = sorted(support.SKILLS.glob(f"*/{skill}/{name}"))
                self.assertEqual(len(found), 1, f"{home}: file not found on the branch")
                text = found[0].read_text(encoding="utf-8")
                self.assertTrue(re.search(rf"(?m)^#+ {re.escape(heading)}\s*$", text), f"{home}: no such heading")


if __name__ == "__main__":
    unittest.main()
