"""The layout, declared as data (projects.md § 4): `project/layout.toml` among the definitions an
operation reads (`ctx.definitions`, definitions.md § 2.2) declares each part kind, each folder that
holds no part, and the object types inside the parts. The door, the graph, the checks and the page read
this one declaration; adding a part kind is an entry there and its schema, registered at start
(projects.md § 6).

It is read two ways: by its own rules alone (`read`) — what finding projects, `project new`'s
names and `schema check` need — and bound to the part schemas the registry registered (`load`),
a key no package registered refused — what opening a project needs. An operation reads it each
way once per invocation, through its context (`read_once`, `load_once`; api.md § 2.4).

Its two orders are each one function here, every caller reading it (projects.md § 4): the
chain's order, `chain` — by rank, then the kind's place in the layout's file, then name: loading,
checking, the order of the findings — and the reading order, `reading` — by section, then rank,
then the kind's place, then name: everything a person reads lists parts so. An object type takes
its part kind's rank, section and place."""

from __future__ import annotations

import fnmatch
import re
from pathlib import Path, PurePosixPath
from typing import Annotated, Any, Iterable, Literal, get_args

from pydantic import BaseModel, Field, ValidationInfo, model_validator

from femkit.core.errors import UsageError
from femkit.core.operations import Context
from femkit.core.schema import Model, chapter_name, field_named, load_toml, matching, refuse
from femkit.core.sentence import Sentence, parsed, say
from femkit.definitions import programs
from femkit.projects import addresses, schemas
from femkit.projects.names import FILE, STEP

Writer = Literal["person", "femkit", "run"]
Moves = Literal["yes", "regenerated", "local"]
KEY = re.compile(r"[a-z][a-z0-9_]*")   # a key a part's file writes bare


class PartKind(Model):
    """One part kind: where its parts live, how each is held, what it loads with, who writes it."""

    folder: str = Field(default="", description="its folder at the project's top, e.g. `studies`; empty for the "
                                                "project file, which lies at the project's top")
    shape: Literal["file", "folder", "single"] = Field(
        description="`file`: each part is `<folder>/<name>.toml`; `folder`: each part is a folder "
                    "`<folder>/<name>/` holding its own file; `single`: the one unnamed part, the project file, "
                    "`project.toml`")
    file: str | None = Field(default=None, description="a `folder` part's own file: `component.toml`")
    files: list[str] = Field(default_factory=list, description="the other files every part of a `folder` kind "
                                                               "holds by a fixed name, from its folder: "
                                                               "`geometry.py`")
    optional: list[str] = Field(default_factory=list, description="the other files a part of its kind may hold by a "
                                "fixed name, read where they are there: from a `folder` part's folder, or, for the "
                                "project file, from the project's top — `definitions.py`")
    schema_: str = Field(alias="schema", description="the schema it loads with, by the key its owning package "
                                                     "registers it with")
    rank: int = Field(description="its place in the chain's order: what a part is made from comes before it")
    section: str = Field(description="where a person finds it: one of the layout's `sections`, which gives their "
                                     "order")
    library: bool = Field(default=False, description="whether the projects root holds a global library of its kind, "
                                                     "in a folder of its folder's name; only its names may open "
                                                     "with `GLOBAL/`")
    writer: Writer = Field(default="person", description="who writes its files")
    moves: Moves = Field(default="yes", description="whether it moves with the project, is regenerated, or stays local")
    reads: str | None = Field(default=None, description="the field of its schema naming the parts of another kind it "
                                                       "reads, by their names — an observables part's `studies`: the "
                                                       "reading relation a stage kind's `per = reader` reads",
                                                       json_schema_extra={"doc": "workflow.md § 2.1"})
    manual: str | None = Field(default=None, description="for a kind you write, the chapter of the user "
                                                         "manual that explains it, by its file's name in "
                                                         "`docs/manual/`, `6-materials.md`: each of its files names it "
                                                         "in its first comment; none: none named")

    @model_validator(mode="after")
    def _shape(self) -> "PartKind":
        if self.shape == "file" and (self.file is not None or not self.folder):
            raise ValueError(say("a `file` part kind has a folder and no `file`: each part is {path}",
                                 path="<folder>/<name>.toml"))
        if self.shape == "folder" and (self.file is None or not self.folder):
            raise ValueError(say("a `folder` part kind has a folder and names its parts' own `file`"))
        if self.shape == "single" and (self.file is not None or self.folder):
            raise ValueError(say("the `single` part kind is the project file, {file}: it names no file or folder",
                                 file="project.toml"))
        if self.files and self.shape != "folder":
            raise ValueError(say("only a `folder` part holds other files by a fixed name that it must hold"))
        if self.optional and self.shape == "file":
            raise ValueError(say("a `file` part has no folder to hold other files in"))
        bad = [f for f in [*self.files, *self.optional] if not FILE.fullmatch(f) or f == self.file
               or (self.shape == "single" and "/" in f)]
        if bad:
            raise ValueError(say("a fixed file is a path from the part's folder, other than its own file — the "
                                 "project file's, a name at the project's top: {files}", files=bad))
        if both := sorted(set(self.files) & set(self.optional)):
            raise ValueError(say("a file is fixed or optional, never both: {files}", files=both))
        if self.library and self.shape == "single":
            raise ValueError(say("the project file has no library"))
        return self

    @property
    def named(self) -> bool:
        return self.shape != "single"


#: What the door forms inside a folder that holds no part (projects.md §§ 2, 6), each by what it is,
#: with the steps its path is formed from: a stage's folder, by its study, the machine whose run
#: folder holds it, its kind and its ID (workflow.md § 4; jobs.md § 1); a job's folder, by its study,
#: its machine and its name (jobs.md § 1.2); a case's
#: file, by its study and its ID (models.md § 5.3); a study's computed definitions' values, kept,
#: by its study (models.md § 3); a study's held-back record, by its study (workflow.md § 6); in a
#: demo, what one replacement moved aside, by its moment (projects.md § 7). The layout declares each
#: once.
FORMED = {"stage": ("study", "machine", "kind", "id"), "job": ("study", "machine", "name"), "case": ("study", "id"),
          "definitions": ("study",), "held_back": ("study",), "moment": ("moment",), "stubs": ()}


class Folder(Model):
    """A folder that holds no part (projects.md § 4): what femkit or a run writes — cases, runs,
    results, `.femkit` — or the person's own, `custom`. Its files are never read as parts, and
    none is a stray finding."""

    writer: Writer = Field(description="who writes it: femkit, a run, or you")
    moves: Moves = Field(description="whether it moves with the project, is regenerated, or stays local")
    holds: dict[str, str] = Field(default_factory=dict, description="what the door forms inside it, each by what it "
                                  "is — a stage's folder, `stage`; a job's folder, `job`; a case's "
                                  "file, `case`; a study's kept definitions, `definitions`; in a demo, what one "
                                  "replacement moved aside, `moment` — with its path from this folder, each step "
                                  "it is formed from a placeholder of its own: `{study}/{machine}/{kind}/{id}`",
                                  json_schema_extra={"placeholders": sorted({s for f in FORMED.values() for s in f})})
    modules: str | None = Field(default=None, description="for the person's folder of the project's own zip "
                                "modules, the pattern of a zip module's name in it, `*.zip`: each a module any script "
                                "may import; none for any other folder", json_schema_extra={"doc": "models.md § 2"})
    copies: list[str] = Field(default_factory=list, description="the project's folders each folder it forms holds as "
                              "they stood — in a demo's `replaced/`, each replacement's folder holding the run folders, "
                              "`runs` — their forms holding inside each copy as at the project's top",
                              json_schema_extra={"doc": "projects.md § 4"})


def _formed_problems(what: str, path: str) -> list[Sentence]:
    """What is wrong with ``path``, the declared path of what the door forms as ``what``: a
    relative path of steps, each a placeholder of its own or a fixed name, naming each step
    ``what`` is formed from once and nothing else."""
    if what not in FORMED:
        return [say("the door forms no {what}: it forms {formed}", what=what, formed=list(FORMED))]
    problems = []
    steps = path.split("/")
    if any(s in ("", ".", "..") for s in steps):
        problems.append(say("{path} is no path inside its folder: steps joined by `/`, none `.` or `..`", path=path))
    found = [(s, p) for s in steps for p in parsed(s)]
    if any(p.optional or p.argument is not None or p.span != (0, len(s)) for s, p in found):
        problems.append(say("{path}: each placeholder is a whole step of its own, {example}, with no `?` or argument",
                            path=path, example="{study}"))
    named = sorted(p.name for _, p in found)
    if named != sorted(FORMED[what]):
        problems.append(say("{path} names {named}; a {what} is formed from {formed}, each once", path=path,
                            named=["{%s}" % n for n in named] or say("nothing"), what=what,
                            formed=["{%s}" % n for n in FORMED[what]]))
    if not problems and not all(FILE.fullmatch(s) for s in steps if not parsed(s)):
        problems.append(say("{path}: a fixed step is a file's name: letters, digits, `.`, `_` and `-`", path=path))
    return problems


class ObjectType(Model):
    """A type of object inside a part (projects.md § 4): a condition of a physics, a promised group
    of a component, an axis of a study — where it lives, whether it is named and what holds its
    type; its place in both orders is its part kind's."""

    part: str = Field(description="the part kind whose file holds it")
    table: str = Field(description="the table it lives in, as the part's file writes its keys: `conditions`, "
                                   "`inputs.files`")
    named: bool = Field(description="whether it is a table of entries, each by its name; else the one object "
                                    "at `table`")
    typed: str | None = Field(default=None, description="the key of an entry holding its type: a condition's `kind`")
    says: list[str] = Field(default_factory=list, description="the keys of an entry whose values its node says, each "
                            "as its file writes it: a condition's `kind` and `value`; none: it says none",
                            json_schema_extra={"doc": "web.md § 7.6"})
    short: bool = Field(default=False, description="whether its node is called by its key's short name — its last "
                        "name, one more before it while two share it — as a case's label writes it: an axis, keyed by "
                        "the address it varies; else by its key", json_schema_extra={"doc": "web.md § 7.6"})

    @property
    def keys(self) -> tuple[str, ...]:
        return tuple(self.table.split("."))

    def entries(self, data: BaseModel) -> dict[str, Any]:
        """Its entries in a part's loaded file, by key — the one object, under its table's last
        key, when it is not named."""
        found: Any = data
        for key in self.keys:
            found = held(found, key)
        if self.named:
            return dict(found or {})
        return {} if found is None else {self.keys[-1]: found}


def held(value: Any, key: str) -> Any:
    """What a loaded part's value holds under ``key``, as its file writes the key: a model's field
    by its alias or name, or a key it takes beyond its fields; a table's entry; None where there is
    none. The one reading of a part's value by key, whatever schema loaded it."""
    if isinstance(value, BaseModel):
        found = field_named(type(value), key)
        return getattr(value, found[0]) if found else (value.model_extra or {}).get(key)
    return value.get(key) if isinstance(value, dict) else None


#: The dimensions a definition read as `defs.<name>` may have where a script reads only some
#: (translation.md § 9), by the word the layout names each by.
DIMENSIONS = ("angle", "number")
#: The table of the person's own definitions, as a script's reads name it.
DEFINITIONS = "definitions"


class ScriptReads(Model):
    """What one script reads under `defs` (translation.md § 9): the tables it reads — `definitions`,
    each of the person's, and each of femkit's — and, where it reads only some definitions as
    `defs.<name>`, their dimensions, and whether only real numbers; whether it may import Python's
    standard library, and which modules of femkit's it may import; and whether its top level holds
    only imports and functions."""

    reads: list[str] = Field(description="the tables it reads: `definitions`, each of yours, and femkit's own")
    dimensions: list[Literal[DIMENSIONS]] | None = Field(default=None, description="the dimensions of a definition it "
                                                         "reads as `defs.<name>`; none: any")
    real: bool = Field(default=False, description="whether a definition it reads is a real number alone, never an "
                                                  "array nor a complex one")
    stdlib: bool = Field(default=False, description="whether it may import any module of Python's standard library",
                         json_schema_extra={"doc": "models.md §§ 2, 5.2"})
    femkit: list[Annotated[str, matching(programs.MODULE)]] = Field(
        default_factory=list, description="the modules of femkit's it may import, each by its full name, as a script "
                                          "imports it", json_schema_extra={"doc": "translation.md § 9"})
    functions: bool = Field(default=False, description="whether it holds only imports and functions, each femkit's "
                                                       "program calls: no statement runs as the file is read",
                            json_schema_extra={"doc": "models.md §§ 3, 5.2"})


#: What a name under `defs` holds, as the list of the names says it (translation.md § 10) — a number of
#: its type, a word, a list, or a table of names — each with its JSON schema type, as a key's fragment
#: writes it (web.md § 8.3), and its Python type, as a stub writes it: the one table of them. A
#: definition's type is one of the numbers (`NUMBERS`; models.md § 3).
HOLDS = {"int": ("integer", "int"), "float": ("number", "float"), "complex": ("number", "complex"),
         "word": ("string", "str"), "list": ("array", "list"), "table": ("object", "dict")}
NUMBERS = ("int", "float", "complex")


class Named(Model):
    """One of femkit's own names under `defs` that no declaration of a key states (translation.md § 10):
    what it holds, and its sentence."""

    type: Literal[tuple(HOLDS)] = Field(description="what it holds: a number of its type, a word, a list or a table")
    sentence: str = Field(description="what it is, in one plain sentence")


class Said(Model):
    """The words the list of the names under `defs` adds to a declaration's sentence (translation.md
    § 10)."""

    definition: str = Field(description="a definition's sentence, where no comment above it in the project file says "
                                        "what it is")
    frame: str = Field(description="what a length under `frame` adds to its definition's sentence")
    given: str = Field(description="what a value under `engine` adds to femkit's own value's sentence")


class Defs(Model):
    """What the scripts read under `defs` (translation.md §§ 9, 10): the names femkit gives, each a
    table; beside each script's file, where each name can be read — the one declaration the static
    reader's check and the names' list read; and what the list says of femkit's own names that no
    declaration of a key states, each by its chain, `*` standing for a group's name."""

    tables: list[str] = Field(default_factory=list, description="the names femkit gives under `defs`, each a table: "
                                                                "no definition is named as one")
    scripts: dict[str, ScriptReads] = Field(default_factory=dict, description="each script, by its file's name, with "
                                                                              "what it reads; none: no script is read")
    keys: dict[str, str] = Field(default_factory=dict, description="each of femkit's tables whose names femkit's keys "
                                 "declare (`keys.toml`), with the table of keys that declares them")
    given: dict[str, str] = Field(default_factory=dict, description="each table under `engine` holding each value as "
                                  "the engine was given it, one of femkit's, with the kind of value its lines hand")
    names: dict[str, Named] = Field(default_factory=dict, description="each of femkit's own names no other declaration "
                                    "states, under any of its tables, by its chain, its first step the table, `*` a "
                                    "group's name")
    said: Said | None = Field(default=None, description="the words the list adds to a declaration's sentence")


class Layout(Model):
    """`project/layout.toml`: every part kind, every folder that holds no part, and the object types
    inside the parts (projects.md § 4). Its validation context may hold `schemas`, the keys the
    packages registered (projects.md § 6): given, each kind's schema is one of them; and `modules`,
    each module of femkit's table of its programs by its full name (`schema check`'s): given, each
    module of femkit's a script may import is one of them."""

    sections: list[str] = Field(min_length=1, description="the sections a person finds the parts in, in their "
                                "order, from what is shared to what is computed: Definitions, Component, Physics, "
                                "Mesh, Study, Results", json_schema_extra={"doc": "projects.md § 4"})
    kinds: dict[str, PartKind] = Field(description="each part kind by the name addresses give it")
    folders: dict[str, Folder] = Field(default_factory=dict, description="each folder that holds no part, by its "
                                                                         "name at the project's top")
    objects: dict[str, ObjectType] = Field(default_factory=dict, description="each type of object inside a part, by "
                                                                             "the name a graph's node gives it")
    editor_files: list[str] = Field(default_factory=list, description="the names of the files an editor keeps beside "
                                    "the one it edits — a backup, a swap file, a lock — each a pattern, `*~`: such a "
                                    "file is no part and no stray, and a copy leaves it out")
    listed: str | None = Field(default=None, description="the part kind whose parts `project list` names beside each "
                                                         "project, its studies; none: no part is named",
                                                         json_schema_extra={"doc": "web.md § 8.6"})
    trash: str = Field(description="the projects root's folder a removed project is moved to, `.trash`: one step the "
                                   "name rule cannot write, so it is never a project's name, and the root's search for "
                                   "projects passes it by", json_schema_extra={"doc": "projects.md § 4"})
    demos: str = Field(description="the projects root's folder that holds femkit's demos, `demos`: one step of the "
                                   "name rule, where `project demos` alone places a project",
                       json_schema_extra={"doc": "projects.md § 4"})
    writers: dict[Writer, str] = Field(description="what a sentence says of each writer — who writes a file a copy "
                                                   "leaves out", json_schema_extra={"doc": "projects.md § 4"})
    defs: Defs = Field(default_factory=Defs, description="the names femkit gives under `defs`, and where each "
                       "script reads them", json_schema_extra={"doc": "translation.md § 9"})

    @model_validator(mode="after")
    def _whole(self, info: ValidationInfo) -> "Layout":
        problems: list[tuple[tuple, Sentence]] = []
        problems += [(("kinds", k), say("a kind's name is one step of the name rule")) for k in self.kinds
                     if not re.fullmatch(STEP, k)]
        problems += [(("writers",), say("what is said of {writer} is not given: every writer's is", writer=w))
                     for w in get_args(Writer) if w not in self.writers]
        problems += [(("kinds", k), say("{form} names what femkit makes, so no part kind is named {kind} (they are: "
                                        "{made})", form=f"{k}:", kind=k, made=list(addresses.MADE)))
                     for k in self.kinds if k in addresses.MADE]
        single = [k for k, v in self.kinds.items() if v.shape == "single"]
        if len(single) != 1:
            problems.append((("kinds",), say("one part kind is the project file ({shape}); here {count}",
                                             shape='shape = "single"', count=len(single))))
        places = [v.folder for v in self.kinds.values() if v.folder] + list(self.folders)
        problems += [(("folders",), say("a folder is one step at the project's top: {folder}", folder=p))
                     for p in sorted(places) if "/" in p or p in ("", ".", "..")]
        problems += [(("folders",), say("a folder holds one kind of thing: {folder} declared twice", folder=p))
                     for p in sorted({p for p in places if places.count(p) > 1})]
        problems += [(("folders", f, "holds", what), problem) for f, v in self.folders.items()
                     for what, path in v.holds.items() for problem in _formed_problems(what, path)]
        problems += [(("folders", f, "copies"), say("{folder} is no folder of the layout's", folder=c))
                     for f, v in self.folders.items() for c in v.copies if c not in self.folders]
        declared = [what for v in self.folders.values() for what in v.holds]
        problems += [(("folders",), say("the door forms a {what} in one folder: declared {times}", what=what,
                                        times=say("in none" if declared.count(what) == 0 else "twice")))
                     for what in FORMED if declared.count(what) != 1]
        for name, o in self.objects.items():
            at = ("objects", name)
            if not re.fullmatch(STEP, name) or name in self.kinds:
                problems.append((at, say("an object type's name is one step of the name rule, and no part kind's")))
            if o.part not in self.kinds:
                problems.append(((*at, "part"), say("{part} is no part kind", part=o.part)))
            if not all(KEY.fullmatch(k) for k in o.keys):
                problems.append(((*at, "table"), say("{table} is no table: bare keys joined by `.`", table=o.table)))
        problems += [(("editor_files",), say("{pattern} is no pattern of a file's name: not empty, and no `/`",
                                             pattern=p))
                     for p in self.editor_files if not p or "/" in p]
        if "/" in self.trash or self.trash in ("", ".", "..") or re.fullmatch(STEP, self.trash):
            problems.append((("trash",), say("{folder} is no folder the name rule keeps from a project: one step, which "
                                             "no project's name can be — {example}", folder=self.trash,
                                             example=".trash")))
        if not re.fullmatch(STEP, self.demos) or self.demos in self.libraries().values():
            problems.append((("demos",), say("{folder} is no folder of the demos: one step of the name rule, no "
                                             "library's", folder=self.demos)))
        if self.listed is not None and not (self.listed in self.kinds and self.kinds[self.listed].named):
            problems.append((("listed",), say("{kind} is no part kind whose parts are named", kind=self.listed)))
        problems += [(("sections",), say("{section} is declared twice: each section once, in its order", section=s))
                     for s in sorted({s for s in self.sections if self.sections.count(s) > 1})]
        problems += [(("kinds", k, "section"), say("{section} is none of the sections ({sections})",
                                                   section=v.section, sections=list(self.sections)))
                     for k, v in self.kinds.items() if v.section not in self.sections]
        problems += [(("kinds", k, "manual"), say("{chapter} is no chapter of the manual: a file's name in {folder}, "
                                                  "ending in {suffix}", chapter=v.manual, folder="docs/manual/",
                                                  suffix=".md"))
                     for k, v in self.kinds.items() if v.manual is not None and not chapter_name(v.manual)]
        registered = (info.context or {}).get("schemas")
        problems += [(("kinds", k, "schema"), say("no package registered the schema {schema}", schema=v.schema_))
                     for k, v in self.kinds.items() if registered is not None and v.schema_ not in registered]
        held = [f for f, v in self.folders.items() if v.modules is not None]
        problems += [(("folders", f, "modules"), say("the project's own zip modules lie in one folder the person "
                                                     "writes: {folders}", folders=held))
                     for f in held if len(held) > 1 or self.folders[f].writer != "person"]
        scripts = {f for v in self.kinds.values() for f in (*v.files, *v.optional)}
        problems += [(("defs", "scripts", f), say("{file} is no file a part kind holds", file=f))
                     for f in self.defs.scripts if f not in scripts]
        problems += [(("defs", "scripts", f, "reads"), say("{table} is no table under {defs}", table=t, defs="defs"))
                     for f, r in self.defs.scripts.items() for t in r.reads
                     if t != DEFINITIONS and t not in self.defs.tables]
        problems += [(("defs", "names", n), say("{table} is no table under {defs}", table=n.split(".")[0], defs="defs"))
                     for n in self.defs.names if n.split(".")[0] not in self.defs.tables]
        held_modules = (info.context or {}).get("modules")
        problems += [(("defs", "scripts", f, "femkit", i), say("{module} is no module of femkit's table of its "
                                                               "programs", module=m))
                     for f, r in self.defs.scripts.items() for i, m in enumerate(r.femkit)
                     if held_modules is not None and m not in held_modules]
        refuse("Layout", problems)
        return self

    def part_kind(self, kind: str) -> str:
        """A part kind's name — for an object type, its part kind's, whose place it takes."""
        return self.objects[kind].part if kind in self.objects else kind

    def kind(self, kind: str) -> PartKind:
        """A part kind's declaration — for an object type, its part kind's, whose place it takes."""
        return self.kinds[self.part_kind(kind)]

    def chain(self, kind: str, name: str | None) -> tuple[int, int, str]:
        """A part's place — or an object's, its part's — in the chain's order (projects.md § 4):
        by its kind's rank, then the kind's place in the layout's file, then its name. What a part
        is made from comes before it: loading, checking, and the order of the findings."""
        return self.kind(kind).rank, list(self.kinds).index(self.part_kind(kind)), name or ""

    def reading(self, kind: str, name: str | None) -> tuple[int, int, int, str]:
        """A part's place — or an object's, its part's — in the reading order (projects.md § 4): by
        its kind's section, in the sections' order, then its rank, then the kind's place in the
        layout's file, then its name. Everything a person reads lists parts so."""
        return self.sections.index(self.kind(kind).section), *self.chain(kind, name)

    @property
    def project_kind(self) -> str:
        return next(k for k, v in self.kinds.items() if v.shape == "single")

    def kind_of(self, schema: str) -> str:
        """The part kind loaded with the schema registered as ``schema`` (projects.md § 4): how a
        package names the kind its own schema is, by its key, never by the kind's name. A
        `KeyError` for a key no kind loads with, a defect."""
        found = [k for k, v in self.kinds.items() if v.schema_ == schema]
        if len(found) != 1:
            raise KeyError(f"{len(found)} part kinds load with the schema {schema!r}, not one")
        return found[0]

    def edited(self, file: str) -> bool:
        """Whether ``file``, a path in a project, is one an editor keeps beside what it edits
        (`editor_files`): no part, no stray, never copied."""
        name = PurePosixPath(file).name
        return any(fnmatch.fnmatchcase(name, pattern) for pattern in self.editor_files)

    def formed(self, what: str) -> str:
        """Where the door forms ``what`` — a stage's folder, a job's folder, a case's file, a
        study's kept definitions — as the layout declares it: its folder at the project's top, then
        its path there, each step it is formed from a placeholder (`runs/{study}/{machine}/{kind}/{id}`)."""
        return next(f"{f}/{v.holds[what]}" for f, v in self.folders.items() if what in v.holds)

    def person_writes(self) -> list[str]:
        """The folders holding no part that the person writes — where their own files go."""
        return [f for f, v in self.folders.items() if v.writer == "person"]

    def made(self) -> frozenset[str]:
        """The folders holding no part that femkit or a run writes — never the person's, never
        counted as their change, taken by an archive only with its runs (projects.md §§ 4, 7)."""
        return frozenset(f for f, v in self.folders.items() if v.writer != "person")

    def local(self) -> frozenset[str]:
        """The folders holding no part that stay local, never moving with the project: `.femkit`."""
        return frozenset(f for f, v in self.folders.items() if v.moves == "local")

    def named(self) -> dict[str, bool]:
        """Each kind, and whether its parts are named — what an address is parsed against."""
        return {k: v.named for k, v in self.kinds.items()}

    def address(self, text: str, made: bool = False) -> addresses.Address | addresses.Made:
        """``text`` read as an address against these kinds (projects.md § 5): a part, a value in
        it, or a folder part's file; with ``made``, or what femkit makes — a stage, a
        job's folder. Refused, `bad-address`, otherwise."""
        found = addresses.parse(text, self.named(), self.libraries(),
                                {k: v.file for k, v in self.kinds.items() if v.shape == "folder"})
        if not made and not isinstance(found, addresses.Address):
            raise UsageError(say("{text} names a stage, a job's folder or a job; name a part, a value in it, or a "
                                 "part's file", text=text), code="bad-address", subject=text)
        return found

    def scripts(self) -> dict[str, str | None]:
        """Each part kind, with its script (`script`), none for one holding none: what a stage kind's
        `brings` is held to, and a kind naming `{part_script}`, the part it brings holding one
        (definitions.md § 2.3)."""
        return {k: self.script(k) for k in self.kinds}

    def script(self, kind: str) -> str | None:
        """The file of the person's Python a part of ``kind`` holds, by its fixed name (framework.md
        § 6): the one its kind holds that the layout says what it reads of (`defs.scripts`) —
        `definitions.py` for the project, `geometry.py` for a component, `observe.py` for an
        observables part, what its check reads and the stage bringing it runs (projects.md § 4) —
        else the one file its row fixes beside its own; none for a kind holding no script."""
        k = self.kinds[kind]
        declared = [f for f in (*k.files, *k.optional) if f in self.defs.scripts]
        if declared:
            return declared[0]
        return k.files[0] if len(k.files) == 1 else None

    def modules(self) -> tuple[str, str] | None:
        """The person's folder of the project's own zip modules, with the pattern of a zip module's
        name in it (models.md § 2); none where the layout declares none."""
        return next(((f, v.modules) for f, v in self.folders.items() if v.modules is not None), None)

    def libraries(self) -> dict[str, str]:
        """Each kind the projects root holds a global library of, and that library's folder at the
        root (projects.md §§ 1, 4)."""
        return {k: v.folder for k, v in self.kinds.items() if v.library}


def file(root: Path) -> Path:
    """`project/layout.toml` under ``root``, the folder of definitions read."""
    return root / "project" / "layout.toml"


def read(root: Path, modules: Iterable[str] | None = None) -> Layout:
    """The layout under ``root`` by its own rules: what finding projects, `project new`'s names
    and `schema check` read, before or whether any part schema is registered (projects.md § 4); given
    ``modules`` — each module of femkit's table of its programs, by its full name, as `schema check`
    gives them — each module of femkit's a script may import one of them."""
    return load_toml(file(root), Layout, None if modules is None else {"modules": frozenset(modules)})


def load(root: Path) -> Layout:
    """The layout under ``root`` bound to the part schemas registered at start (projects.md § 6):
    what opening a project reads. A `DefinitionError` names each problem at its key path — a schema
    no package registered among them."""
    return load_toml(file(root), Layout, {"schemas": frozenset(schemas.registered())})


def read_once(ctx: Context) -> Layout:
    """The layout by its own rules (`read`), under the context's definitions, read once per
    invocation (api.md § 2.4)."""
    return ctx.cached("project/layout", lambda: read(ctx.definitions))


def load_once(ctx: Context) -> Layout:
    """The layout bound to the registered part schemas (`load`), under the context's definitions,
    read once per invocation."""
    return ctx.cached("project/layout bound", lambda: load(ctx.definitions))
