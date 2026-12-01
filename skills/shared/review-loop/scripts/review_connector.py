"""review_connector: finds a review connector by name or by a PR folder, loads
its connector.json, checks it against CONTRACT.md, and hands the scripts what
its slots supply: the URL pattern and folder name, the archive root, the
commands, the skip rules, the scope and facts modules, and the wording.
Every review-loop script imports it; nothing else parses a review
connector.json.

The slot list is read from CONTRACT.md's Slots table each time, so the
contract has one home. A review connector.json says `"loop": "review-loop"`;
the planning and pickup loops skip those files.
"""

import json
import os
import pathlib
import re
import shlex
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
LOOP_DIR = HERE.parent
# Paths rule 3: the skills root is the folder above the buckets, found from this
# file's real location, never through a link.
SKILLS_ROOT = LOOP_DIR.parents[1]
CONTRACT = LOOP_DIR / "CONTRACT.md"
LINK_ROOT = "~/.agents/skills/"
LOOP = "review-loop"
PLACEHOLDERS = {"url", "folder", "role"}
FILLS = ("file", "run", "value")
WORDING = ("tracker", "file_url", "issue_url", "issue_key", "issue_class", "diff_tab", "pr_comment",
           "open_in", "truncated", "index_title")
FACTS = ("chips", "issue_header", "subtask_label", "index_issue", "index_chips", "index_group",
         "GROUPS", "RULE_ROWS", "SKIP_REASONS", "GONE")
NO_ISSUE = ("skip", "fetch")
URL_FILLS = {"pr_url", "file", "file_sha256"}
ENV_VAR = re.compile(r"\{([A-Z][A-Z0-9_]+)\}")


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


def is_review(path):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8")).get("loop") == LOOP
    except (OSError, ValueError):
        return False


def every():
    """Every review connector.json under the skills root."""
    return [p for p in sorted(SKILLS_ROOT.glob("*/*/connector.json")) if is_review(p)]


def find(name):
    found = [p for p in sorted(SKILLS_ROOT.glob(f"*/{name}/connector.json")) if is_review(p)] \
        if re.fullmatch(r"[\w.-]+", name or "") else []
    if not found:
        raise ConnectorError(f"no review connector named {name!r} (no connector.json with \"loop\": \"{LOOP}\")")
    if len(found) > 1:
        raise ConnectorError(f"review connector {name!r} is in more than one bucket")
    return found[0].parent


def home():
    """$FIRSTMATE_HOME, default ~/firstmate: every connector's root is a folder in it."""
    return pathlib.Path(os.environ.get("FIRSTMATE_HOME") or pathlib.Path.home() / "firstmate").expanduser()


def for_folder(folder):
    """The connector that made a PR folder: the `connector` its bundle.json or state.json
    names, else the connector whose `root` slot names the folder's parent (an archive
    written before review-loop names no connector)."""
    folder = pathlib.Path(folder)
    for name in ("bundle.json", "state.json"):
        try:
            named = json.loads((folder / name).read_text(encoding="utf-8")).get("connector")
        except (OSError, ValueError, AttributeError):
            named = None
        if named:
            return Connector.named(named)
    by_root = [Connector(p.parent) for p in every()]
    by_root = [c for c in by_root if c.value("root") == folder.parent.name]
    if len(by_root) == 1:
        return by_root[0]
    raise ConnectorError(f"can't tell which review connector made {folder}: its bundle.json names none, "
                         f"and {folder.parent.name!r} isn't one connector's root")


class Connector:
    def __init__(self, folder):
        self.folder = pathlib.Path(folder)
        try:
            self.data = json.loads((self.folder / "connector.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise ConnectorError(f"{self.folder.name}/connector.json can't be read: {error}") from error
        self.name = self.data.get("name", "")
        self.slots = self.data.get("slots", {})
        self._facts = self._scope = None

    @classmethod
    def named(cls, name):
        return cls(find(name))

    def value(self, slot):
        return self.slots.get(slot, {}).get("value")

    # -- url and archive

    @property
    def url_re(self):
        return re.compile((self.value("url") or {}).get("pattern", r"(?!)"))

    def parse_url(self, url):
        """{group: text} for a PR URL, with `folder` added, or None when it doesn't match."""
        m = self.url_re.match((url or "").strip())
        if not m:
            return None
        groups = m.groupdict()
        return {**groups, "url": url.strip(), "folder": self.value("url")["folder"].format(**groups)}

    def root(self):
        return home() / self.value("root")

    def candidates_file(self):
        """The one running candidates list every connector and pickup share (spec R8)."""
        return home() / "pr-reviews" / "candidates.json"

    # -- skip rules

    def skip(self):
        return self.value("skip") or {}

    def bots(self):
        """Bot usernames from the skip slot's bots file, without blank lines and # comments."""
        name = self.skip().get("bots")
        path = self.folder / name if name else None
        if not path or not path.exists():
            return []
        return [line.strip() for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.strip().startswith("#")]

    # -- scope, facts, wording

    def rulesets(self):
        return tuple(self.value("scope")["rulesets"])

    def scope_file(self):
        return self.shown(self.slots["scope"]["file"])[0]

    def scope_module(self):
        if self._scope is None:
            self._scope = load_module(self.resolve(self.value("scope")["module"]))
        return self._scope

    def facts(self):
        if self._facts is None:
            self._facts = load_module(self.resolve(self.value("facts")["module"]))
        return self._facts

    def hygiene_file(self):
        path, heading = self.shown(self.slots["hygiene"]["file"])
        return f"{path}#{heading}" if heading else path

    def setup_file(self):
        path, heading = self.shown(self.slots["setup"]["file"])
        return f"{path}#{heading}" if heading else path

    def wording(self, key):
        return self.value("wording")[key]

    def fill(self, wording_key, /, **values):
        """A wording URL template filled: {name} from values, {ENV_VAR} from the environment
        (spec R12: stops with a message naming the variable when it isn't set)."""
        def env(m):
            got = os.environ.get(m.group(1))
            if not got:
                sys.exit(f"{m.group(1)} is not set. Export it first (see {self.setup_file()}).")
            return got.rstrip("/")
        template = ENV_VAR.sub(env, self.wording(wording_key))
        return re.sub(r"\{(\w+)\}", lambda m: str(values[m.group(1)]), template)

    def issue_url(self, key):
        """An issue's link: issue_url filled with {key} and the issue_key pattern's named groups
        (a key like owner/repo#12 gives {repo} and {number})."""
        m = re.fullmatch(self.wording("issue_key"), key)
        return self.fill("issue_url", **(m.groupdict() if m else {}), key=key)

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

    def run(self, slot, **values):
        """Run a slot's command and return the JSON it prints. Its stderr (call counts,
        hints, a missing token) passes through; a failure stops the run with its message."""
        argv = self.command(slot, **values)
        done = subprocess.run(argv, stdout=subprocess.PIPE, text=True)
        if done.returncode != 0:
            raise ConnectorError(f"{self.name} {slot} failed ({pathlib.Path(argv[0]).name} exited {done.returncode})")
        try:
            return json.loads(done.stdout)
        except ValueError as error:
            raise ConnectorError(f"{self.name} {slot} printed something that isn't JSON: {error}") from error

    # -- the checks (CONTRACT.md's rules; test_connectors runs them on every review connector.json)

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

    def _needs_run(self, entry, what, placeholder=None):
        if "run" not in entry:
            return [f"needs run: {what}"]
        if placeholder and f"{{{placeholder}}}" not in entry["run"]:
            return [f"run must take {{{placeholder}}}"]
        return []

    def _value_url(self, v, entry):
        if not isinstance(v, dict) or not all(isinstance(v.get(k), str) for k in ("pattern", "example", "folder")):
            return ["value needs pattern, example, and folder"]
        try:
            m = re.compile(v["pattern"]).match(v["example"])
        except re.error as error:
            return [f"pattern doesn't compile: {error}"]
        if not m:
            return [f"example {v['example']!r} doesn't match pattern"]
        try:
            v["folder"].format(**m.groupdict())
        except (KeyError, IndexError) as error:
            return [f"folder names {error} that isn't a named group in pattern"]
        return []

    def _value_root(self, v, entry):
        return [] if isinstance(v, str) and re.fullmatch(r"[\w.-]+", v) else ["value must be one folder name"]

    def _value_setup(self, v, entry):
        return [] if "file" in entry else ["needs file: which tokens or sign-in the scripts need"]

    def _value_inbox(self, v, entry):
        return self._needs_run(entry, "the command listing open PRs")

    def _value_fetch(self, v, entry):
        return self._needs_run(entry, "the command fetching one PR", "url")

    def _value_gone(self, v, entry):
        return self._needs_run(entry, "the command recording why a PR left the inbox", "url")

    def _value_skip(self, v, entry):
        if not isinstance(v, dict):
            return ["value needs draft, bots, and no_issue"]
        p = [] if isinstance(v.get("draft"), bool) else ["value.draft must be true or false"]
        if v.get("bots") is not None and not (self.folder / str(v["bots"])).is_file():
            p.append(f"value.bots {v['bots']!r}: no such file")
        if v.get("no_issue") not in NO_ISSUE:
            p.append(f"value.no_issue must be one of {', '.join(NO_ISSUE)}")
        return p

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

    def _value_facts(self, v, entry):
        if not isinstance(v, dict) or not str(v.get("module", "")).endswith(".py"):
            return ["value.module must name the facts module's .py file"]
        p = self._file_problems(v["module"], "module")
        if p:
            return p
        try:
            module = load_module(self.resolve(v["module"]))
        except Exception as error:  # a facts module that won't import is the problem to report
            return [f"module doesn't import: {error}"]
        return [f"module has no {name}" for name in FACTS if not hasattr(module, name)]

    def _value_hygiene(self, v, entry):
        return [] if "file" in entry else ["needs file: the hygiene checks"]

    def _value_wording(self, v, entry):
        if not isinstance(v, dict):
            return ["value needs " + ", ".join(WORDING)]
        p = [f"value needs {k}" for k in WORDING if not isinstance(v.get(k), str) or not v[k]]
        for key in ("file_url", "issue_url"):
            if len(set(ENV_VAR.findall(str(v.get(key, ""))))) > 1:
                p.append(f"value.{key} may name one environment variable")
        try:
            groups = set(re.compile(str(v.get("issue_key", ""))).groupindex)
        except re.error as error:
            p.append(f"value.issue_key doesn't compile: {error}")
            groups = set()
        for key, allowed in (("file_url", URL_FILLS), ("issue_url", {"key"} | groups)):
            for name in re.findall(r"\{(\w+)\}", str(v.get(key, ""))):
                if name not in allowed and not ENV_VAR.fullmatch(f"{{{name}}}"):
                    p.append(f"value.{key} uses {{{name}}}; it may use " + ", ".join(sorted(allowed))
                             + " and one environment variable")
        return p


def load_module(path):
    """Import a connector's .py module (scope or facts) by path."""
    import importlib.util
    path = pathlib.Path(path)
    sys.dont_write_bytecode = True  # keep the skills folder free of __pycache__
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
