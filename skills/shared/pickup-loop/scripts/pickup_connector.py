"""pickup_connector: finds a pickup connector by name, loads its connector.json,
checks it against CONTRACT.md, and expands its commands. pickup_lib, the
connectors' scripts, and the tests import it; nothing else parses a pickup
connector.json.

The slot list is read from CONTRACT.md's Slots table each time, so the
contract has one home. A pickup connector.json says `"loop": "pickup-loop"`;
planning-loop's connector.py skips those files.
"""

import json
import pathlib
import re
import shlex

HERE = pathlib.Path(__file__).resolve().parent
LOOP_DIR = HERE.parent
# Paths rule 3: the skills root is the folder above the buckets, found from this
# file's real location, never through a link.
SKILLS_ROOT = LOOP_DIR.parents[1]
CONTRACT = LOOP_DIR / "CONTRACT.md"
LINK_ROOT = "~/.agents/skills/"
LOOP = "pickup-loop"
PLACEHOLDERS = {"id", "file", "record"}
FILLS = ("file", "run", "value")
RULES = ("1", "2", "3", "4", "5", "6", "stuck", "cap")
ACTIONS = ("waiting", "choice", "proceed")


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


def is_pickup(path):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8")).get("loop") == LOOP
    except (OSError, ValueError):
        return False


def every():
    """Every pickup connector.json under the skills root."""
    return [p for p in sorted(SKILLS_ROOT.glob("*/*/connector.json")) if is_pickup(p)]


def find(name):
    found = [p for p in sorted(SKILLS_ROOT.glob(f"*/{name}/connector.json")) if is_pickup(p)] \
        if re.fullmatch(r"[\w.-]+", name or "") else []
    if not found:
        raise ConnectorError(f"no pickup connector named {name!r} (no connector.json with \"loop\": \"{LOOP}\")")
    if len(found) > 1:
        raise ConnectorError(f"pickup connector {name!r} is in more than one bucket")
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

    @property
    def id_re(self):
        return re.compile((self.value("id") or {}).get("pattern", r"(?!)"))

    def canonical(self, given):
        """The id as the record names it: given when it matches the pattern, else the id slot's alias applied
        (CONTRACT.md's example: `12` becomes `EX-12`), else None."""
        if self.id_re.fullmatch(given):
            return given
        alias = (self.value("id") or {}).get("alias")
        if alias and re.fullmatch(alias["pattern"], given):
            return re.sub(alias["pattern"], alias["id"], given)
        return None

    def scope_module(self):
        return self.resolve(self.value("scope")["module"])

    def scope_file(self):
        return self.shown(self.slots["scope"]["file"])[0]

    def rulesets(self):
        return tuple(self.value("scope")["rulesets"])

    def stop(self, rule):
        """What a routing rule does for this connector: waiting, choice, or proceed."""
        return self.value("stops")["rules"][str(rule)]

    def flags(self):
        return bool(self.value("stops").get("flag"))

    def file_line(self, slot):
        """The `file` a slot names, as the session reads it: ~/.agents/skills/<connector>/FILE.md#Heading."""
        path, heading = self.shown(self.slots[slot]["file"])
        return f"{path}#{heading}" if heading else path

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

    def command(self, template, **values):
        """argv for a `run` template (a slot's run, or revise's lint), placeholders filled."""
        argv = []
        for i, token in enumerate(shlex.split(template)):
            if i == 0:
                argv.append(str(self.resolve(token if token.startswith(LINK_ROOT) else f"scripts/{token}")))
                continue
            argv.append(re.sub(r"\{(\w+)\}", lambda m: str(values[m.group(1)]), token))
        return argv

    # -- the checks (CONTRACT.md's rules; test_connectors runs them on every pickup connector.json)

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
            p += self._file_problems(entry["file"], "file")
        if "run" in entry:
            p += self._run_problems(entry["run"])
        check = getattr(self, f"_value_{slot}", None)
        if check:
            p += check(entry.get("value"), entry)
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

    def _run_problems(self, run, key="run"):
        tokens = shlex.split(run) if isinstance(run, str) else []
        if not tokens:
            return [f"{key} {run!r} is empty"]
        p = []
        script = tokens[0]
        if "/" in script and not script.startswith(LINK_ROOT):
            p.append(f"{key} {script!r} must be a script in scripts/ or {LINK_ROOT}<skill>/...")
        elif not self.resolve(script if script.startswith(LINK_ROOT) else f"scripts/{script}").is_file():
            p.append(f"{key} {script!r}: no such script")
        for name in re.findall(r"\{(\w*)\}", run):
            if name not in PLACEHOLDERS:
                p.append(f"{key} uses {{{name}}}; the placeholders are " + ", ".join(sorted(PLACEHOLDERS)))
        return p

    def _value_id(self, v, entry):
        if not isinstance(v, dict):
            return ["value needs pattern and example"]
        try:
            if not re.compile(v.get("pattern", "")).fullmatch(str(v.get("example", ""))):
                return [f"example {v.get('example')!r} doesn't match pattern"]
        except re.error as error:
            return [f"pattern doesn't compile: {error}"]
        alias = v.get("alias")
        if alias is None:
            return []
        if not isinstance(alias, dict) or not all(isinstance(alias.get(k), str) for k in ("pattern", "id", "example")):
            return ["alias needs pattern, id, and example"]
        try:
            made = re.sub(alias["pattern"], alias["id"], alias["example"]) if re.fullmatch(alias["pattern"], alias["example"]) else None
        except re.error as error:
            return [f"alias doesn't compile: {error}"]
        if made is None or not re.fullmatch(v["pattern"], made):
            return [f"alias example {alias['example']!r} doesn't become an id the pattern matches"]
        return []

    def _value_intake(self, v, entry):
        return [] if "run" in entry and "file" in entry else ["needs run (the intake command) and file (how to follow it)"]

    def _value_scope(self, v, entry):
        if "file" not in entry or not isinstance(v, dict):
            return ["needs file (the scope file) and value {module, rulesets}"]
        p = self._file_problems(v.get("module", ""), "module") if str(v.get("module", "")).endswith(".py") \
            else ["value.module must name the scope module's .py file"]
        rulesets = v.get("rulesets")
        if not isinstance(rulesets, list) or not rulesets:
            p.append("value.rulesets must list at least one ruleset skill")
        else:
            p += [f"ruleset {r!r} doesn't exist" for r in rulesets if not sorted(SKILLS_ROOT.glob(f"*/{r}/SKILL.md"))]
        return p

    def _value_approach(self, v, entry):
        if v == "grill":
            return [] if "file" in entry else ["grill needs file: the orient, grill, and gate steps"]
        if v == "script":
            return [] if "run" in entry else ["script needs run: the command that writes approach.json"]
        return ["value must be grill or script"]

    def _value_stops(self, v, entry):
        if not isinstance(v, dict) or not isinstance(v.get("rules"), dict):
            return ["value needs rules {rule: action} and flag"]
        rules = v["rules"]
        p = [f"rules: missing rule {r}" for r in RULES if r not in rules]
        p += [f"rules: {r!r} isn't a routing rule" for r in rules if r not in RULES]
        p += [f"rules[{r}]: {a!r} isn't one of {', '.join(ACTIONS)}" for r, a in rules.items() if a not in ACTIONS]
        p += [f"rules[{r}]: stuck and cap always wait" for r in ("stuck", "cap") if rules.get(r) not in (None, "waiting")]
        if not isinstance(v.get("flag"), bool):
            p.append("flag must be true or false")
        return p

    def _value_revise(self, v, entry):
        if "file" not in entry or not isinstance(v, dict):
            return ["needs file (how a REVISION is released) and value {format, write, content, lint}"]
        p = []
        for key in ("format", "write", "content"):
            p += self._file_problems(v.get(key, ""), f"value.{key}") if v.get(key) else [f"value needs {key}"]
        p += self._run_problems(v.get("lint", ""), "value.lint")
        if "{file}" not in str(v.get("lint", "")):
            p.append("value.lint must take {file}")
        return p

    def _value_base_verify(self, v, entry):
        return [] if v in ("approve", "intake") else ["value must be approve or intake"]
