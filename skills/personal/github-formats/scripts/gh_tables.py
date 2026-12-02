"""gh_tables: the plan sections of a github-formats issue (Read first, Files to
change, Test seams, No-TDD, Verify) as rows by header name, plus Steps, on top
of issue-content's issue_sections.

    parse(text)        -> Issue: title, repo, opening, pairs, and the helpers below
    table(body)        -> [{header: cell}], [] for "None." or no table (issue_sections')
    plain(cell)        -> the cell without backticks or surrounding space

Imported by path, never run. A section a file lacks gives no rows, never an
exception; gh_lint reports what's missing.
"""

import pathlib
import re
import sys

# Paths rule 3: find issue-content by name from this file's real location.
_SKILLS_ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(next(_SKILLS_ROOT.glob("*/issue-content/scripts"))))
import issue_sections  # noqa: E402

TABLES = {
    "Read first": ("Path#symbol", "Why"),
    "Files to change": ("Path", "Change", "Kind", "Layer", "Why"),
    "Test seams": ("Test seam", "Criteria", "Catches", "Misses"),
    "No-TDD": ("Criteria", "Reason", "Check"),
    "Verify": ("Name", "Command", "Timeout min"),
}
POSTED_FIRST, POSTED_LAST = "Blocked by", "Planned against"
FILE_ONLY = ("Attachments", "Review")
CRITERION = re.compile(r"\b(?:AC|TC|TR|SS)-\d+\b")


def plain(cell):
    return cell.strip().strip("`").strip()


table = issue_sections.table
headers = issue_sections.headers


def says_none(body):
    return " ".join((body or "").split()) == "None."


class Issue:
    """One github-formats issue file, parsed by heading."""

    def __init__(self, text):
        self.text = text
        self.opening_raw, self.pairs = issue_sections.sections(text, "##")
        lines = [l for l in re.sub(r"(?s)<!--.*?-->", "", self.opening_raw).splitlines()]
        self.title = next((l[2:].strip() for l in lines if l.startswith("# ")), "")
        repo = next((re.match(r"^\*\*Repo:\*\*\s*(\S+)\s*$", l) for l in lines
                     if l.startswith("**Repo:**")), None)
        self.repo = repo.group(1).strip("`") if repo else ""
        labels = next((l[len("**Labels:**"):] for l in lines if l.startswith("**Labels:**")), "")
        self.labels = [x.strip().strip("`") for x in labels.split(",") if x.strip()]
        self.opening = "\n".join(l for l in lines
                                 if not l.startswith(("# ", "**Repo:**", "**Labels:**"))).strip()

    @property
    def headings(self):
        return [h for h, _ in self.pairs]

    def section(self, name):
        return issue_sections.section(self.pairs, name)

    def has(self, name):
        return any(h.lower() == name.lower() for h in self.headings)

    def rows(self, name):
        return table(self.section(name))

    def column(self, name, header):
        return [plain(r.get(header, "")) for r in self.rows(name)]

    @property
    def steps(self):
        return issue_sections.numbered(self.section("Steps"))

    @property
    def criteria(self):
        return issue_sections.criteria_rows(self.pairs)

    @property
    def autonomy(self):
        """'afk', 'hitl', or '' when the section is neither."""
        text = " ".join(self.section("Autonomy").split())
        if text == "afk":
            return "afk"
        return "hitl" if text.startswith("hitl") else ""

    @property
    def planned_against(self):
        return plain(" ".join(self.section("Planned against").split()))

    def blocked_by(self):
        """[(id as written, what it provides)] from the Blocked by lines, and the lines that aren't."""
        good, bad = [], []
        for line in (l.strip() for l in self.section("Blocked by").splitlines()):
            if not line:
                continue
            match = re.match(r"^- ((?:[\w.-]+/[\w.-]+)?#\d+):\s*(\S.*)$", line)
            if match:
                good.append((match.group(1), match.group(2)))
            else:
                bad.append(line)
        return good, bad

    def posted_body(self):
        """What gh_release posts: the opening, then Blocked by through Planned against, as written."""
        start = re.search(r"(?m)^## (?!#)", self.text)
        end = re.search(r"(?m)^## (?:" + "|".join(FILE_ONLY) + r")\s*$", self.text)
        sections_text = self.text[start.start():end.start() if end else len(self.text)] if start else ""
        return (self.opening + "\n\n" + sections_text.strip()).strip() + "\n"


def parse(text):
    return Issue(text)
