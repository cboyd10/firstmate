"""connector: finds a planning connector by name, loads its connector.json,
checks it against CONTRACT.md, and expands and runs its commands. effort_map,
effort_code_check, and the tests import it; nothing else parses connector.json.

The slot list, the defaults, and the hook points are read from CONTRACT.md's
tables each time, so the contract has one home.
"""

import json
import pathlib
import re
import shlex
import subprocess

HERE = pathlib.Path(__file__).resolve().parent
LOOP_DIR = HERE.parent
# Paths rule 3: the skills root is the folder above the buckets, found from this
# file's real location, never through a link.
SKILLS_ROOT = LOOP_DIR.parents[1]
CONTRACT = LOOP_DIR / "CONTRACT.md"
LINK_ROOT = "~/.agents/skills/"
PLACEHOLDERS = {"effort", "n", "nums", "id", "ids", "file"}
FILLS = ("file", "run", "skill", "value")
PAIRS = ({"file", "run"}, {"file", "value"})
EXTRA_KEYS = {"breakdown": {"examples"}, "release": {"combined_verdict"}}
BEND_KINDS = ("waive", "replace", "hook")
COLD_READ_FIELDS = ("files", "test_seams")


class ConnectorError(Exception):
    """No such connector, or a connector.json that can't be read."""


# ---------------------------------------------------------------- the contract

def _table(text, heading):
    """Rows of the first table after `## heading` (or `heading` text), as lists of cells."""
    rows = []
    for line in text[text.index(heading):].lstrip("\n").splitlines()[1:]:
        if line.startswith("## "):
            break
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not set("".join(cells)) <= set("-: "):
                rows.append(cells)
        elif rows and not line.strip():
            break
    return rows[1:]  # drop the header


def contract():
    """{'slots': {name: need}, 'read_at': {name: text}, 'defaults': [...], 'points': [...]}."""
    text = CONTRACT.read_text(encoding="utf-8")
    slots, read_at = {}, {}
    for cells in _table(text, "\n## Slots"):
        name = cells[0].strip("`")
        slots[name] = cells[1]
        read_at[name] = cells[3] if len(cells) > 3 else ""
    defaults = [c[0].strip("`") for c in _table(text, "Defaults a bend may target")]
    points = [c[0].strip("`") for c in _table(text, "Hook points:")]
    return {"slots": slots, "read_at": read_at, "defaults": defaults, "points": points}


# ---------------------------------------------------------------- finding and loading

def _planning(path):
    """False for another loop's connector.json (a pickup connector says "loop": "pickup-loop")."""
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("loop", "planning-loop") == "planning-loop"
    except (OSError, ValueError):
        return True  # unreadable: Connector() reports it


def find(name):
    """The folder of connector `name`: <skills root>/<bucket>/<name>/connector.json."""
    found = [p for p in sorted(SKILLS_ROOT.glob(f"*/{name}/connector.json")) if _planning(p)] \
        if re.fullmatch(r"[\w.-]+", name or "") else []
    if not found:
        raise ConnectorError(f"no connector named {name!r} (no connector.json in any bucket)")
    if len(found) > 1:
        raise ConnectorError(f"connector {name!r} is in more than one bucket")
    return found[0].parent


def every():
    """Every planning connector.json under the skills root."""
    return [p for p in sorted(SKILLS_ROOT.glob("*/*/connector.json")) if _planning(p)]


class Connector:
    def __init__(self, folder):
        self.folder = pathlib.Path(folder)
        try:
            self.data = json.loads((self.folder / "connector.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise ConnectorError(f"{self.folder.name}/connector.json can't be read: {error}") from error
        self.name = self.data.get("name", "")
        self.slots = self.data.get("slots", {})
        self.bends = self.data.get("bends", [])

    @classmethod
    def named(cls, name):
        return cls(find(name))

    # -- values

    @property
    def target(self):
        return self.data.get("target", {}).get("name", "the target")

    @property
    def ticket(self):
        return self.slots.get("ticket", {}).get("value", {})

    @property
    def id_re(self):
        return re.compile(self.ticket.get("id_pattern", r"(?!)"))

    @property
    def id_example(self):
        return self.ticket.get("id_example", "")

    @property
    def map_heading(self):
        return self.ticket.get("map_heading", "Issues")

    @property
    def write_first(self):
        return tuple(k.lower() for k in self.ticket.get("write_first", []))

    def filled(self, slot):
        entry = self.slots.get(slot, {})
        return bool(entry) and "waive" not in entry

    # -- paths and commands

    def resolve(self, ref):
        """A `file` or `run` path as a real path: connector-relative, or ~/.agents/skills/<skill>/...
        found under the skills root (Paths rule 3). The #Heading part is dropped."""
        path = ref.split("#", 1)[0]
        if path.startswith(LINK_ROOT):
            skill, _, rest = path[len(LINK_ROOT):].partition("/")
            matches = sorted(SKILLS_ROOT.glob(f"*/{skill}"))
            return (matches[0] if matches else SKILLS_ROOT / "_missing" / skill) / rest
        return self.folder / path

    def shown(self, ref):
        """A `file` reference as the session reads it: ~/.agents/skills/... with any heading."""
        path, _, heading = ref.partition("#")
        if not path.startswith(LINK_ROOT):
            path = f"{LINK_ROOT}{self.name}/{path}"
        return path, heading

    def command(self, slot, **values):
        """The argv of a slot's `run`, with placeholders filled. A list value (nums, ids) becomes
        one argument per item."""
        template = self.slots[slot]["run"]
        argv = []
        for i, token in enumerate(shlex.split(template)):
            if i == 0:
                path = self.resolve(token if token.startswith(LINK_ROOT) else f"scripts/{token}")
                argv.append(str(path))
                continue
            whole = re.fullmatch(r"\{(\w+)\}", token)
            if whole and isinstance(values.get(whole.group(1)), (list, tuple)):
                argv.extend(str(v) for v in values[whole.group(1)])
                continue
            argv.append(re.sub(r"\{(\w+)\}", lambda m: str(values[m.group(1)]), token))
        return argv

    def run(self, slot, cwd=None, **values):
        """Run a slot's command; returns (exit code, stdout, stderr)."""
        result = subprocess.run(self.command(slot, **values), capture_output=True, text=True, cwd=cwd)
        return result.returncode, result.stdout, result.stderr

    # -- the checks (CONTRACT.md's rules; test_connectors runs them on every connector.json)

    def problems(self):
        c = contract()
        p = []
        if self.data.get("contract") != 1:
            p.append("contract: must be 1")
        if self.name != self.folder.name:
            p.append(f"name: {self.name!r} isn't the folder's name {self.folder.name!r}")
        target = self.data.get("target", {})
        if not isinstance(target.get("name"), str) or not isinstance(target.get("outside"), bool):
            p.append("target: needs a name and outside (true or false)")
        outside = target.get("outside") is True
        defer = self.slots.get("defer")
        deferring = isinstance(defer, dict) and "waive" not in defer
        for slot in sorted(set(self.slots) - set(c["slots"])):
            p.append(f"{slot}: not a slot in CONTRACT.md")
        for slot, need in c["slots"].items():
            entry = self.slots.get(slot)
            if entry is None:
                p.append(f"{slot}: missing")
                continue
            p += [f"{slot}: {problem}" for problem in self._slot_problems(slot, entry, need, outside, deferring)]
        p += self._ticket_problems()
        for i, bend in enumerate(self.bends):
            p += [f"bends[{i}]: {problem}" for problem in self._bend_problems(bend, c)]
        return p

    def _slot_problems(self, slot, entry, need, outside, deferring=False):
        p = []
        required = (need == "required" or (need == "required if outside" and outside)
                    or (need == "required if `defer`" and deferring))
        keys = set(entry)
        allowed = set(FILLS) | {"waive"} | EXTRA_KEYS.get(slot, set())
        p += [f"unknown key {k!r}" for k in sorted(keys - allowed)]
        fills = keys & set(FILLS)
        if "waive" in keys:
            if required:
                p.append("is required; it can't be waived")
            if fills:
                p.append("waive stands alone")
            if not isinstance(entry["waive"], str) or not entry["waive"].strip() or "\n" in entry["waive"]:
                p.append("waive needs a one-line reason")
            return p
        if not fills:
            p.append("needs file, run, skill, or value")
        elif len(fills) > 1 and fills not in PAIRS:
            p.append("may pair file with run or value only, not " + " + ".join(sorted(fills)))
        for key in ("file", "examples"):
            if key in entry:
                p += self._file_problems(entry[key], key)
        if "run" in entry:
            p += self._run_problems(entry["run"])
        if "skill" in entry and not sorted(SKILLS_ROOT.glob(f"*/{entry['skill']}/SKILL.md")):
            p.append(f"skill {entry['skill']!r} doesn't exist")
        if slot == "cold_read" and "value" in entry:
            p += self._cold_read_problems(entry["value"])
        return p

    def _cold_read_problems(self, value):
        """CONTRACT.md: `match` maps a plan field to a ticket section; `on_mismatch` is fail or flag."""
        if not isinstance(value, dict):
            return ["value must be an object with match and on_mismatch"]
        p = []
        match = value.get("match", {})
        if not isinstance(match, dict):
            p.append("match must map a plan field to a ticket section")
        else:
            for field, section in match.items():
                if field not in COLD_READ_FIELDS:
                    p.append(f"match field {field!r} isn't one of {', '.join(COLD_READ_FIELDS)}")
                if not isinstance(section, str) or not section.strip():
                    p.append(f"match {field!r} needs a ticket section name")
        if value.get("on_mismatch") not in ("fail", "flag"):
            p.append("on_mismatch must be fail or flag")
        p += [f"unknown key {k!r} in value" for k in sorted(set(value) - {"match", "on_mismatch"})]
        return p

    def _file_problems(self, ref, key):
        if not isinstance(ref, str) or ref.startswith(("/", "../")) or "/../" in ref:
            return [f"{key} {ref!r} must be connector-relative or {LINK_ROOT}<skill>/FILE"]
        path = self.resolve(ref)
        if not path.is_file():
            return [f"{key} {ref!r}: no such file"]
        heading = ref.partition("#")[2]
        if heading and not re.search(rf"(?m)^#+ {re.escape(heading)}\s*$", path.read_text(encoding="utf-8")):
            return [f"{key} {ref!r}: no heading {heading!r} in {path.name}"]
        return []

    def _run_problems(self, run):
        p = []
        tokens = shlex.split(run) if isinstance(run, str) else []
        if not tokens:
            return [f"run {run!r} is empty"]
        script = tokens[0]
        if "/" in script and not script.startswith(LINK_ROOT):
            p.append(f"run {script!r} must be a script in scripts/ or {LINK_ROOT}<skill>/...")
        elif not self.resolve(script if script.startswith(LINK_ROOT) else f"scripts/{script}").is_file():
            p.append(f"run {script!r}: no such script")
        for name in re.findall(r"\{(\w*)\}", run):
            if name not in PLACEHOLDERS:
                p.append(f"run uses {{{name}}}; the placeholders are " + ", ".join(sorted(PLACEHOLDERS)))
        return p

    def _ticket_problems(self):
        t = self.ticket
        if not t:
            return []
        p = []
        for key in ("name", "id_pattern", "id_example", "map_heading", "heading_syntax"):
            if not isinstance(t.get(key), str) or not t.get(key):
                p.append(f"ticket: value needs {key}")
        try:
            pattern = re.compile(t.get("id_pattern", ""))
            if not pattern.fullmatch(t.get("id_example", "")):
                p.append(f"ticket: id_example {t.get('id_example')!r} doesn't match id_pattern")
        except re.error as error:
            p.append(f"ticket: id_pattern doesn't compile: {error}")
        kinds = t.get("kinds")
        if not isinstance(kinds, dict) or not kinds:
            p.append("ticket: value needs kinds (kind to target type)")
        else:
            p += [f"ticket: write_first kind {k!r} isn't in kinds" for k in t.get("write_first", []) if k not in kinds]
        return p

    def _bend_problems(self, bend, c):
        p = []
        kind = bend.get("kind")
        if kind not in BEND_KINDS:
            return [f"kind must be one of {', '.join(BEND_KINDS)}"]
        reason = bend.get("reason")
        if not isinstance(reason, str) or not reason.strip() or "\n" in reason:
            p.append("needs a one-line reason")
        if kind in ("waive", "replace"):
            if bend.get("target") not in c["defaults"]:
                p.append(f"target {bend.get('target')!r} isn't a default in CONTRACT.md (invariants can't bend)")
        if kind == "replace" and "do" not in bend:
            p.append("replace needs do")
        if kind == "hook":
            if bend.get("point") not in c["points"]:
                p.append(f"point {bend.get('point')!r} isn't a hook point in CONTRACT.md")
            if ("do" in bend) == ("run" in bend):
                p.append("hook needs do or run, not both")
        if "do" in bend:
            if "#" not in bend["do"]:
                p.append("do must name <file>#<Heading>")
            else:
                p += self._file_problems(bend["do"], "do")
        if "run" in bend:
            p += self._run_problems(bend["run"])
        allowed = {"kind", "reason", "target", "point", "do", "run"}
        p += [f"unknown key {k!r}" for k in sorted(set(bend) - allowed)]
        return p
