"""debug_connector: finds a debug connector by name, loads its connector.json,
checks it against CONTRACT.md, and expands its intake command. `diagnosis`
and the tests import it; nothing else parses a debug connector.json.

The slot list is read from CONTRACT.md's Slots table each time, so the
contract has one home. A debug connector.json says `"loop": "debug-loop"`;
the other loops' connector modules skip those files.
"""

import json
import pathlib
import re
import shlex
import sys

HERE = pathlib.Path(__file__).resolve().parent
LOOP_DIR = HERE.parent
# Paths rule 3: the skills root is the folder above the buckets, found from this
# file's real location, never through a link.
SKILLS_ROOT = LOOP_DIR.parents[1]
CONTRACT = LOOP_DIR / "CONTRACT.md"
LINK_ROOT = "~/.agents/skills/"
LOOP = "debug-loop"
PLACEHOLDERS = {"input"}
FILLS = ("file", "run", "value")
WORDING = ("tracker", "id_example", "command")

sys.path.insert(0, str(next(SKILLS_ROOT.glob("*/planning-loop/scripts"))))
import connector as planning_connector  # noqa: E402


class ConnectorError(Exception):
    """No such connector, or a connector.json that can't be read."""


def contract():
    """{slot name: need} from CONTRACT.md's Slots table."""
    text = CONTRACT.read_text(encoding="utf-8")
    slots = {}
    for line in text[text.index("\n## Slots") + 1:].splitlines()[1:]:
        if line.startswith("## "):
            break
        if line.startswith("| `"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            slots[cells[0].strip("`")] = cells[1]
    return slots


def is_debug(path):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8")).get("loop") == LOOP
    except (OSError, ValueError):
        return False


def every():
    """Every debug connector.json under the skills root."""
    return [p for p in sorted(SKILLS_ROOT.glob("*/*/connector.json")) if is_debug(p)]


def find(name):
    found = [p for p in sorted(SKILLS_ROOT.glob(f"*/{name}/connector.json")) if is_debug(p)] \
        if re.fullmatch(r"[\w.-]+", name or "") else []
    if not found:
        raise ConnectorError(f"no debug connector named {name!r} (no connector.json with \"loop\": \"{LOOP}\")")
    if len(found) > 1:
        raise ConnectorError(f"debug connector {name!r} is in more than one bucket")
    return found[0].parent


class Connector:
    def __init__(self, folder):
        self.folder = pathlib.Path(folder)
        try:
            self.data = json.loads((self.folder / "connector.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise ConnectorError(f"{self.folder.name}/connector.json can't be read: {error}") from error
        self.name = self.data.get("name", "")
        self.slots = self.data.get("slots", {})

    @classmethod
    def named(cls, name):
        return cls(find(name))

    def value(self, slot):
        return self.slots.get(slot, {}).get("value")

    def filled(self, slot):
        entry = self.slots.get(slot, {})
        return bool(entry) and "waive" not in entry

    def command_name(self):
        return (self.value("wording") or {}).get("command") or f"/{self.name}"

    def file_line(self, slot):
        """The `file` a slot names, as the session reads it: ~/.agents/skills/<connector>/FILE.md (Heading)."""
        path, heading = self.shown(self.slots[slot]["file"])
        return f"{path} ({heading})" if heading else path

    # -- paths and commands

    def resolve(self, ref):
        path = ref.split("#", 1)[0]
        if path.startswith(LINK_ROOT):
            skill, _, rest = path[len(LINK_ROOT):].partition("/")
            matches = sorted(SKILLS_ROOT.glob(f"*/{skill}"))
            return (matches[0] if matches else SKILLS_ROOT / "_missing" / skill) / rest
        return self.folder / path

    def shown(self, ref):
        path, _, heading = ref.partition("#")
        if not path.startswith(LINK_ROOT):
            path = f"{LINK_ROOT}{self.name}/{path}"
        return path, heading

    def command(self, slot, **values):
        """argv for a slot's `run`, placeholders filled."""
        argv = []
        for i, token in enumerate(shlex.split(self.slots[slot]["run"])):
            if i == 0:
                argv.append(str(self.resolve(token if token.startswith(LINK_ROOT) else f"scripts/{token}")))
                continue
            argv.append(re.sub(r"\{(\w+)\}", lambda m: str(values[m.group(1)]), token))
        return argv

    # -- the checks (CONTRACT.md's rules; test_connectors runs them on every debug connector.json)

    def problems(self):
        need = contract()
        p = []
        if self.data.get("contract") != 1:
            p.append("contract: must be 1")
        if self.data.get("loop") != LOOP:
            p.append(f"loop: must be {LOOP!r}")
        if self.name != self.folder.name:
            p.append(f"name: {self.name!r} isn't the folder's name {self.folder.name!r}")
        if not isinstance(self.data.get("tracker"), str) or not self.data.get("tracker"):
            p.append("tracker: needs the tracker's name")
        for slot in sorted(set(self.slots) - set(need)):
            p.append(f"{slot}: not a slot in CONTRACT.md")
        for slot, how in need.items():
            entry = self.slots.get(slot)
            if entry is None:
                p.append(f"{slot}: missing")
                continue
            p += [f"{slot}: {x}" for x in self._slot_problems(slot, entry, how)]
        return p

    def _slot_problems(self, slot, entry, how):
        if not isinstance(entry, dict):
            return ["expected an object"]
        p = [f"unknown key {k!r}" for k in sorted(set(entry) - set(FILLS) - {"waive"})]
        if "waive" in entry:
            if how == "required":
                p.append("is required; it can't be waived")
            if set(entry) & set(FILLS):
                p.append("waive stands alone")
            if not isinstance(entry["waive"], str) or not entry["waive"].strip() or "\n" in entry["waive"]:
                p.append("waive needs a one-line reason")
            return p
        if not set(entry) & set(FILLS):
            p.append("needs file, run, or value")
        if "file" in entry:
            p += self._file_problems(entry["file"])
        if "run" in entry:
            p += self._run_problems(entry["run"])
        check = getattr(self, f"_value_{slot}", None)
        if check:
            p += check(entry.get("value"), entry)
        return p

    def _file_problems(self, ref):
        if not isinstance(ref, str) or ref.startswith(("/", "../")) or "/../" in ref:
            return [f"file {ref!r} must be connector-relative or {LINK_ROOT}<skill>/FILE"]
        path = self.resolve(ref)
        if not path.is_file():
            return [f"file {ref!r}: no such file"]
        heading = ref.partition("#")[2]
        if heading and not re.search(rf"(?m)^#+ {re.escape(heading)}\s*$", path.read_text(encoding="utf-8")):
            return [f"file {ref!r}: no heading {heading!r} in {path.name}"]
        return []

    def _run_problems(self, run):
        tokens = shlex.split(run) if isinstance(run, str) else []
        if not tokens:
            return [f"run {run!r} is empty"]
        p = []
        script = tokens[0]
        if "/" in script and not script.startswith(LINK_ROOT):
            p.append(f"run {script!r} must be a script in scripts/ or {LINK_ROOT}<skill>/...")
        elif not self.resolve(script if script.startswith(LINK_ROOT) else f"scripts/{script}").is_file():
            p.append(f"run {script!r}: no such script")
        for name in re.findall(r"\{(\w*)\}", run):
            if name not in PLACEHOLDERS:
                p.append(f"run uses {{{name}}}; the only placeholder is {{input}}")
        return p

    def _value_intake(self, v, entry):
        return [] if "{input}" in str(entry.get("run", "")) else ["needs run, taking {input}"]

    def _value_planning(self, v, entry):
        if not isinstance(v, str) or not v:
            return ["value must name the planning connector"]
        try:
            planning_connector.find(v)
        except planning_connector.ConnectorError:
            return [f"{v!r} isn't a planning connector"]
        return []

    def _value_wording(self, v, entry):
        if not isinstance(v, dict):
            return ["value needs " + ", ".join(WORDING)]
        p = [f"value needs {k}" for k in WORDING if not isinstance(v.get(k), str) or not v.get(k)]
        if v.get("command") and v["command"] != f"/{self.name}":
            p.append(f"command must be /{self.name}")
        return p
