"""Listing and opening a project (projects.md §§ 2, 3, 6): each part kind's tree read from its
folder as the layout declares it; each part loaded through its registered schema on its own —
a part that does not load is a finding on that part, and every other part is still read; a
folder part's other files — those its kind fixes, those it may hold, those its own file declares —
and the files the project file may hold at the project's top (its `definitions.py`), read once,
each with its bytes and digest; a file no part kind declares is a finding, never read. A part's text
— or a folder part's file's — is the file as it holds it, comments kept (`text`), and with its
SHA-256 the file a node of the project's graph opens as (`file`). The references between parts are read from the
schemas' `ref` annotations. A project may be built with one file's text in place of the file's,
in memory, from an opened project's own bytes (`with_texts`): a save's impact (projects.md § 7). One part's file may be
read on its own, never the project opened (`read_alone`): a reader that needs one table of it
alone, through that table's schema — each project file's tables of packages, each named after an
environment (projects.md § 6).

The door writes a file the person wrote only as they typed it in the page's text editor
(`save_text`, projects.md § 7): exactly the text, refused, `Refused` · `file-changed`, when the
file's SHA-256 is not the one it had when it was opened. femkit's own outputs — a case's file —
it reads and writes itself, `read_output` and `write_output` — and a file femkit made elsewhere,
copied in whole, `copy_output` — each in a folder the layout declares femkit writes, refused
elsewhere: `UsageError`, code `not-femkits`; each read once for the opened project. What it forms
inside a folder that holds no part — a case's file (`case_file`), a study's kept definitions
(`definitions_file`), a stage's folder in a study's run folder for one machine (`stage_folder`) and
a job's folder (`job_folder`), where the jobs domain writes — it forms as the layout declares
(projects.md §§ 2, 4, 6), and finds by the same form, followed down to where it ends, known by what
lies there, a study's name holding `/` among them, and nothing below it listed (`found_by`): the
cases written as the project opens (`cases`), the stage and job folders a run folder holds
(`held_in`), the jobs under a folder in its `runs/` and each old copy under `replaced/`. Opening a
project walks the person's folders alone. It reads a stage's or a job's folder back by the same
pattern, its machine and its kind and ID or its name (`stage_at`, `job_at`), its run folder
(`run_folder_at`) and, in a project, its study (`study_at`), so no other package reads a path by the
position of its steps. A new folder part the person
brings — a material `material import` writes from another source's file (materials.md § 7) — it
writes whole where nothing is, in a project or a global library (`new_part`, `write_part`), never
over or into one: `Refused`, code `exists` or `inside-part`, its subject the new part's name. A
file an editor keeps beside what it edits (the layout's `editor_files`) is not looked at: no part,
no stray, never copied.

The global library of each kind the layout declares with one (materials.md § 4) is read when a
project opens: whether the root holds it yet, the parts it holds, by name, and its record of what
`project new` copied into it from femkit's shipped parts (`materials/.femkit/shipped.json`, the one
record of a copy femkit placed, `placed`); and
each part of it a loaded part of the project names — `GLOBAL/<name>`, or a name the project holds
no part of — loaded as the project's own are, its address `<kind>:GLOBAL/<name>` and its files
named by their full paths, since they lie outside the project, with the digest of its folder's
files, as femkit's shipped parts are digested. A part of it the project no longer names — one a
case holds — is loaded the same way when an operation asks (`load_library`). `named` finds the
part a name names: `GLOBAL/<name>` the library's; any other the project's own first, then the
library's. femkit's shipped parts (`femkit/data/materials/`) are read as a library is
(`shipped`), and `seed` writes them into a new library with its record, one folder written whole
— never over anything there, and never a library without its record.

The findings opening makes, each an `Issue` (core.md § 10) carrying the file the person opens
and, where there is one, the key, each message a plain sentence that leaves both to the finding:
- `unloadable` (error), subject the part's address, one for each problem at its key path, with
  what would be right there (`schema.problems`, core.md § 2): its file does not load;
- `missing-file` (error): a file the part's kind fixes, or its own file declares, is not there —
  subject the part's address and file the missing one's path, or subject the declaring key's
  address and file the part's own;
- `unreadable` (error), likewise: such a file is there and cannot be read;
- `outside-part` (error), subject the declaring key's address: a declared file whose path
  leaves the part's folder, or is hidden;
- `stray` (warning), subject the file's path in the project: a file in the tree no part kind
  declares, or in a loaded part's folder that neither its kind fixes nor its file declares —
  never read; its message names the folder the person's own files go in. A library's folders are
  not the project's tree, and hold no stray;
- `unloadable` (warning), subject the record's full path: a library's record of femkit's copies
  that does not load — read as recording none.

A refusal met in a project becomes a finding one way, `finding_of`: `Issue.of`, placed at its part's
file, key and line where its subject is a part's address or a value's in it (core.md § 10).

A file's text that cannot be given is refused: `UsageError` `unloadable`, subject the address
asked for — a file that could not be read, or is not UTF-8 text. A text
in place of a file the project does not hold is refused: `UsageError` `no-such-file`, subject its
address.
"""

from __future__ import annotations

import fnmatch
import io
import os
import re
import stat
from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Iterable, Literal, Mapping


from femkit.core import actions, clock, persist, schema, view
from femkit.core.actions import Action
from femkit.core.errors import Refusal, Refused, UsageError
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.schema import DefinitionError, Model, Problem, key_path, load_text, references as cited, render
from femkit.core.sentence import Sentence, count, parsed, say, spoken
from femkit.definitions import catalogue
from femkit.projects import layout as layouts
from femkit.projects import addresses, names, placed, schemas
from femkit.projects.requests import PROJECT_SAVE
from femkit.projects.addresses import Address
from femkit.projects.layout import Layout, PartKind
from femkit.projects.project import PROJECT_FILE, Library, Project
from femkit.projects.requests import PROJECT_NEW

FILE_REF = "file"               # a `ref` naming a file in the part's own folder, by its path from it (projects.md § 6)
SHIPPED = ".femkit/shipped.json"   # a library's record of femkit's copies, from its folder (materials.md § 4)

Home = Project | Library        # where a part's files lie: the project, or a global library


def in_library(address: Address) -> bool:
    """Whether ``address`` names a global library's part: its name opens with `GLOBAL/`
    (projects.md § 5)."""
    return address.name is not None and address.name.startswith(names.GLOBAL)


@dataclass(frozen=True)
class ProjectPart:
    address: Address
    file: str                    # its own file: from the project's folder; a library's by its full path
    data: Model | None           # None: it does not load (its finding says why)
    folder: str | None = None    # a folder part's folder, as its file is named; None for a part that is one file

    @property
    def library(self) -> bool:
        """Whether it is a global library's, which the project names (materials.md § 4)."""
        return in_library(self.address)


@dataclass(frozen=True)
class Held:
    """A folder part's other file — one its kind fixes, or its own file declares — as read once
    when the project opened (projects.md § 6): the case's digest of a script and the page's view
    of it read these bytes."""

    part: Address
    name: str                    # its path from the part's folder, as fixed or declared
    file: str                    # as its part's file is named: from the project's folder, or by its full path
    key: tuple[str, ...]         # the key in the part's own file that declares it; () for one its kind fixes
    data: bytes
    sha256: str


@dataclass(frozen=True)
class OpenedLibrary:
    """A global library as read when the project opened (materials.md § 4): where it lies, whether
    the root holds it yet, the parts it holds by name, its record of each part copied into it from
    femkit's shipped parts, with the digest of femkit's files then, and, for each of its parts
    loaded, the digest of its folder's files now — each digest as `shipped` digests femkit's."""

    library: Library
    there: bool
    names: tuple[str, ...]
    shipped: dict[str, str]
    digests: dict[str, str] = field(default_factory=dict)


@dataclass
class Opened:
    """A project as read once: every operation receives it, none reads a file again on its own."""

    project: Project
    layout: Layout
    parts: dict[str, ProjectPart] = field(default_factory=dict)          # by str(address): the project's, and the
                                                                  # library parts it names
    issues: list[Issue] = field(default_factory=list)             # what opening found
    texts: dict[str, str] = field(default_factory=dict)           # every part's file as read
    sha256: dict[str, str] = field(default_factory=dict)          # each of those files' SHA-256, as read, and
                                                                  # each zip module's (`modules`)
    files: tuple[str, ...] = ()                                   # every file of the person's folders
    held: dict[str, Held] = field(default_factory=dict)           # each folder part's other files, by path
    libraries: dict[str, OpenedLibrary] = field(default_factory=dict)    # each kind's global library, by the kind
    cases: dict[str, dict[str, str]] = field(default_factory=dict)       # each case's file, by its study, then its
                                                                         # ID, found by the layout's form
    outputs: dict[tuple[str, type], schema.Read] = field(default_factory=dict)   # each of femkit's outputs read,
                                                                         # by its path and its model, once
    as_is: "Opened | None" = None                                 # where it is built from another side's bytes
                                                                  # with a text in place (`with_texts`), that side
    modules: dict[str, bytes] = field(default_factory=dict)       # each zip module of the project's own,
                                                                  # `modules/<name>.zip`, by its path (models.md § 2)
    read: dict[Any, Any] = field(default_factory=dict)            # what is read once of it, by its reader's key:
                                                                  # each script of the person's (`models.scripts`)

    def part(self, address: Address) -> ProjectPart:
        found = self.parts.get(str(address.part))
        if found is None:
            raise UsageError(say("no {kind} {name} in the project {project}", kind=spoken(address.kind),
                                 name=address.name, project=self.project.name),
                             code="no-such-part", subject=str(address.part))
        return found

    def owner(self, subject: str) -> ProjectPart | None:
        """The part a finding's subject names — its address, a value's in it, or a file of it,
        `<kind>:<name>@<file>` (projects.md § 5): `observe.py`'s findings are its part's; none for a
        file that is no part's."""
        return next((p for a, p in self.parts.items() if subject == a or subject.startswith((a + ":", a + "@"))),
                    None)

    def held_by(self, address: Address) -> dict[str, Held]:
        """A folder part's other files as read, by their paths from its folder."""
        return {h.name: h for h in self.held.values() if h.part == address.part}


def named(opened: Opened, kind: str, name: str) -> ProjectPart | None:
    """The part a name of ``kind`` names, loaded or not (materials.md § 4): for a kind the layout
    declares with a global library, `GLOBAL/<name>` names the library's, and any other name the
    project's own first, then the library's; for any other kind, the project's own. None where
    neither holds it."""
    k = opened.layout.kinds.get(kind)
    if k is None:
        return None
    if not name.startswith(names.GLOBAL) and (own := opened.parts.get(str(Address(kind, name)))) is not None:
        return own
    return opened.parts.get(str(Address(kind, names.GLOBAL + name.removeprefix(names.GLOBAL)))) if k.library else None


def known(opened: Opened, kind: str) -> list[str]:
    """Every name of ``kind`` a part may cite, as it would write it: the project's own parts, and
    `GLOBAL/<name>` for each its global library holds (materials.md § 4)."""
    own = sorted(p.address.name for p in opened.parts.values() if p.address.kind == kind and not p.library)
    listed = opened.libraries.get(kind)
    return own + [names.GLOBAL + n for n in listed.names] if listed is not None else own


def finding(opened: Opened, at: Address, *, code: str, sentence: Sentence, severity: str = "error",
            right: str | None = None, choices: Iterable[str] = (), label: str | None = None,
            next: Iterable[Action] = ()) -> Issue:
    """A finding on a part, or a value in it (core.md § 10): its subject the address, its file the
    part's own — read here from the address, never formed by the domain that found it — its key the
    address's dotted path, and the line that key stands at, read from the file's text as it opened;
    ``right`` and ``choices`` as the file would write them."""
    part = opened.part(at)
    key = key_path(at.path) or None
    return Issue(severity=severity, code=code, subject=str(at), label=label, sentence=sentence, file=part.file,
                 key=key, line=line_of(opened, part.file, key), right=right, choices=tuple(choices),
                 next=tuple(next))


def finding_of(opened: Opened, refusal: Refusal, severity: str, sentence: Sentence | None = None) -> Issue:
    """``refusal`` as a finding in the project (core.md § 10): by the one way, `Issue.of` — its code,
    its subject, its next steps and its sentence kept, unless another sentence is given, a refusal naming
    no subject refused there — and, where its subject is a part's address or a value's in it,
    placed where the person opens it: the part's file, the address's key and the line that key
    stands at, read here (`line_of`), never formed by the domain that met it."""
    issue = Issue.of(refusal, severity, sentence)
    part = opened.owner(issue.subject)
    if part is None:
        return issue
    key = key_path(opened.layout.address(issue.subject).path) or None
    return issue.model_copy(update={"file": part.file, "key": key, "line": line_of(opened, part.file, key)})


def line_of(opened: Opened, file: str, key: str | None) -> int | None:
    """The line a key stands at in a part's TOML file, read from its text as the project opened
    (core.md § 10); None for no key, or a file whose text was not read."""
    text = opened.texts.get(file)
    return persist.key_line(text, key) if key and text is not None else None


# ------------------------------------------------------------------ the tree

@dataclass(frozen=True)
class Found:
    """One thing in a project's tree, as `walk` finds it: its POSIX path from the folder walked;
    what it is — a file, a link, never followed, a folder, or other (a pipe, a socket); and its
    size, a link's own."""

    path: str
    kind: Literal["file", "link", "folder", "other"]
    size: int


def walk(folder: Path, enter: Callable[[str], bool] = lambda path: True) -> list[Found]:
    """Every file, link and folder under ``folder``, by its POSIX path from it, each folder's
    things in the order of their names before the folders inside it are walked: the one walker of
    a project's tree (projects.md § 6). A link is never followed; a folder ``enter`` refuses, by its
    path, is listed and never entered. None where ``folder`` is no folder."""
    if not Path(folder).is_dir():
        return []
    found: list[Found] = []
    for here, dirs, files in os.walk(folder):
        base = Path(here)
        at = PurePosixPath(base.relative_to(folder))
        entered = []
        for name in sorted([*dirs, *files]):
            info = os.lstat(base / name)
            kind = ("link" if stat.S_ISLNK(info.st_mode) else "folder" if stat.S_ISDIR(info.st_mode)
                    else "file" if stat.S_ISREG(info.st_mode) else "other")
            rel = (at / name).as_posix()
            found.append(Found(rel, kind, info.st_size))
            if kind == "folder" and enter(rel):
                entered.append(name)
        dirs[:] = sorted(entered)
    return found


def files_in(folder: Path, skip: Iterable[str] = ()) -> list[str]:
    """Every file and link under ``folder`` — a link counted as a file, never followed — by its
    POSIX path from it, sorted; none in a folder at its top that ``skip`` names, never walked."""
    held = frozenset(skip)
    return sorted(f.path for f in walk(folder, lambda path: path not in held) if f.kind != "folder")


def _inventory(project: Project, layout: Layout) -> list[str]:
    """Every file of the person's folders of the project, as POSIX paths from its folder, but those an
    editor keeps beside what it edits: a folder femkit or a run writes is never walked — what the door
    forms there, it finds by the same form (`found`; projects.md §§ 4, 6)."""
    made = layout.made()
    return _files(project.folder, project.relative, layout, lambda path: PurePosixPath(path).parts[0] not in made)


def _files(folder: Path, relative, layout: Layout, enter: Callable[[str], bool] = lambda path: True) -> list[str]:
    """Every file in ``folder`` — a link read as the file it names — as ``relative`` names it, but
    those an editor keeps beside what it edits; in the folders ``enter`` takes, by their paths from
    ``folder``."""
    return sorted({f for e in walk(folder, enter)
                   if (e.kind == "file" or e.kind == "link" and (folder / e.path).is_file())
                   and not layout.edited(f := relative(folder / e.path))})


def _classify(layout: Layout, files: list[str]) -> tuple[dict[str, tuple[str, str | None]], list[str],
                                                          dict[str, list[str]]]:
    """Each part's own file → (kind, name); the files no part kind declares; and each folder part's
    own file → the other files in its folder, which its kind and its file judge. A written folder's
    files are its writer's, never read. Whether a folder is a part or a group is the layout's."""
    parts: dict[str, tuple[str, str | None]] = {}
    folders: dict[str, str] = {}                                     # a part's folder, ending in `/` → its own file
    for kind, k in layout.kinds.items():
        if k.shape != "folder":
            continue
        own = [f for f in files if PurePosixPath(f).name == k.file and PurePosixPath(f).parts[0] == k.folder
               and len(PurePosixPath(f).parts) > 2]
        for f in sorted(own, key=lambda f: len(PurePosixPath(f).parts)):   # the shallowest first: a part's
            name = "/".join(PurePosixPath(f).parts[1:-1])                    # folder holds no part — never both
            if names.valid(name) and not any(f.startswith(folder) for folder in folders):
                parts[f] = (kind, name)
                folders[f"{k.folder}/{name}/"] = f
    stray: list[str] = []
    inside: dict[str, list[str]] = {own: [] for own in folders.values()}
    for f in files:
        if f in parts:
            continue
        rel = PurePosixPath(f)
        top = rel.parts[0]
        if f == PROJECT_FILE:
            parts[f] = (layout.project_kind, None)
            continue
        if f in layout.kinds[layout.project_kind].optional:            # the project file's, at the top
            inside.setdefault(PROJECT_FILE, []).append(f)
            continue
        if len(rel.parts) > 1 and top in layout.folders:
            continue
        holder = next((own for folder, own in folders.items() if f.startswith(folder)), None)
        if holder is not None:
            inside[holder].append(f)
            continue
        owner = next((kind for kind, k in layout.kinds.items() if k.folder == top), None)
        if owner and len(rel.parts) > 1 and layout.kinds[owner].shape == "file" and rel.suffix == ".toml":
            name = PurePosixPath(*rel.parts[1:]).with_suffix("").as_posix()
            if names.valid(name):
                parts[f] = (owner, name)
                continue
        stray.append(f)
    return parts, stray, inside


def listing(project: Project, layout: Layout) -> dict[str, list[str]]:
    """Each named kind's parts by name — a group's in its name — read from the folders."""
    parts, _, _ = _classify(layout, _inventory(project, layout))
    out: dict[str, list[str]] = {kind: [] for kind, k in layout.kinds.items() if k.named}
    for kind, name in parts.values():
        if name is not None:
            out[kind].append(name)
    return {kind: sorted(found) for kind, found in out.items()}


# ------------------------------------------------------------------ opening

def open_project(project: Project, ctx: Context, layout: Layout | None = None) -> Opened:
    """Every part, each on its own, read as every declared file is: by `schema.load_text`, its
    numbers exact and the unit table in its validation context (projects.md § 6); each folder
    part's other files; and each study's cases, found by the layout's form (`found`). ``layout`` is
    one bound to the registered schemas (`layout.load`), the shipped one by default, read once per
    invocation (`layout.load_once`)."""
    layout = layout or layouts.load_once(ctx)
    return _opened(project, ctx, layout, _inventory(project, layout), _Bytes(), {})


def with_texts(opened: Opened, ctx: Context, texts: Mapping[Address, str]) -> Opened:
    """The project ``opened`` as it would be with each text ``texts`` holds in place of the file its
    address names — a part's own file, or a folder part's file — built in memory from that side's own
    bytes, reading no file it read (projects.md §§ 6, 7: a save's other side). A text naming no file
    the project holds is refused, `UsageError` `no-such-file`."""
    other = _opened(opened.project, ctx, opened.layout, list(opened.files), _Bytes.of(opened), dict(texts),
                    opened.outputs, opened.libraries)
    other.as_is = opened.as_is or opened
    return other


@dataclass
class _Bytes:
    """What a side of the project read, by each file's full path: the opened project's own bytes
    where a side is built from them, so no file is read twice (`with_texts`); a file it did not
    read is read now."""

    held: dict[Path, bytes | None] = field(default_factory=dict)
    texts: dict[Path, str] = field(default_factory=dict)

    @classmethod
    def of(cls, opened: Opened) -> "_Bytes":
        def full(shown: str) -> Path:
            return Path(shown) if Path(shown).is_absolute() else opened.project.path(shown)

        return cls(held={**{full(h.file): h.data for h in opened.held.values()},
                         **{full(f): data for f, data in opened.modules.items()}},
                   texts={full(f): t for f, t in opened.texts.items()})

    def text(self, path: Path) -> str | None:
        return self.texts[path] if path in self.texts else persist.read_text(path)

    def bytes(self, path: Path) -> bytes | None:
        return self.held[path] if path in self.held else persist.read_bytes(path)


def _opened(project: Project, ctx: Context, layout: Layout, files: list[str], read: _Bytes,
            given: dict[Address, str], outputs: dict | None = None,
            libraries: Mapping[str, OpenedLibrary] | None = None) -> Opened:
    """A side of the project: its parts loaded from ``files``, each read through ``read`` or taken
    from the text ``given`` holds for it; each global library as ``libraries`` holds it — the other
    side's, listed and its record read once — or read now."""
    found, stray, inside = _classify(layout, files)
    opened = Opened(project=project, layout=layout, files=tuple(files), outputs={} if outputs is None else outputs,
                    cases={})
    zips = layout.modules()
    for f in files if zips is not None else ():   # each zip module of the project's own, read once (models.md § 2)
        rel = PurePosixPath(f)
        if len(rel.parts) == 2 and rel.parts[0] == zips[0] and fnmatch.fnmatchcase(rel.name, zips[1]):
            held = read.bytes(project.path(f))
            if held is not None:
                opened.modules[f], opened.sha256[f] = held, persist.digest(held)
    context = {"units": catalogue.units(ctx)}
    for file, (kind, name) in sorted(found.items(), key=lambda item: layout.chain(*item[1])):   # the chain's order
        _load(opened, project, file, Address(kind, name), inside.get(file, []), context, given, read)
    opened.issues += [_stray(opened, f, say("femkit ignores this file: it is no part of the project"))
                      for f in stray]
    for kind, folder in layout.libraries().items():
        if libraries is not None and kind in libraries:
            opened.libraries[kind] = replace(libraries[kind], digests={})
            _take(opened, kind, _wanted(opened, kind), context, None, given, read)
        else:
            _library(opened, kind, Library(project.root, folder), context, given, read)
    for address in given:
        raise UsageError(say("{address} is no file of the project {project}", address=str(address),
                             project=project.name),
                         code="no-such-file", subject=str(address))
    for steps, path in found_by(project.folder, layout, "case")["case"]:
        opened.cases.setdefault(steps["study"], {})[steps["id"]] = project.relative(path)
    return opened


def _load(opened: Opened, home: Home, file: str, address: Address, others: list[str], context: dict,
          given: dict[Address, str] | None = None, read: _Bytes | None = None) -> None:
    """One part, ``file`` of ``home`` — the project, or a global library — loaded on its own by its
    registered schema, or from the text ``given`` holds for it in place of its file's, which it
    takes; a folder part's other files read (`_hold`). Each finding names its file as ``home``
    shows it."""
    given, read = ({} if given is None else given), (read or _Bytes())
    k = opened.layout.kinds[address.kind]
    shown = home.shown(file)
    data, problems = None, []
    try:
        content = given.pop(address) if address in given else read.text(home.path(file))
        opened.texts[shown], opened.sha256[shown] = content, persist.digest(content)
        data = load_text(content, schemas.registered()[k.schema_], shown, context)
    except DefinitionError as exc:
        problems = exc.problems
    except UnicodeDecodeError as exc:                      # a part that cannot be read is a finding on it
        problems = [Problem("", say("this file is not UTF-8 text, from byte {at}", at=exc.start + 1))]
    except OSError as exc:
        problems = [Problem("", say("femkit cannot read this file: {why}",
                                    why=Sentence.plain(exc.strerror or str(exc))))]
    opened.issues += [Issue(severity="error", code=schemas.UNLOADABLE, subject=str(address), file=shown,
                            key=p.path or None, line=p.line if p.line is not None else line_of(opened, shown, p.path),
                            sentence=p.reason, right=p.right, choices=p.choices)
                      for p in problems]
    folder = str(PurePosixPath(file).parent) if k.shape == "folder" else None
    part = ProjectPart(address=address, file=shown, data=data, folder=None if folder is None else home.shown(folder))
    opened.parts[str(address)] = part
    if folder is not None or k.optional:
        _hold(opened, part, k, others, home, folder, given, read)


def _library(opened: Opened, kind: str, library: Library, context: dict,
             given: dict[Address, str] | None = None, read: _Bytes | None = None) -> None:
    """The global library of ``kind`` (materials.md § 4): whether the root holds it, the parts it
    holds and its record of femkit's copies; and each of its parts a loaded part of the project
    names, loaded as `GLOBAL/<name>` (`_take`)."""
    held = _held(opened, kind, library)
    opened.libraries[kind] = OpenedLibrary(library=library, there=library.place.is_dir(), names=tuple(sorted(held)),
                                    shipped=_record(opened, library))
    _take(opened, kind, _wanted(opened, kind), context, held, given, read)


def _held(opened: Opened, kind: str, library: Library) -> dict[str, tuple[str, list[str]]]:
    """Each part of ``kind`` a library holds, by name: its own file, and its folder's other files."""
    found, _, inside = _classify(opened.layout, _files(library.place, library.relative, opened.layout))
    return {name: (file, inside[file]) for file, (k, name) in found.items() if k == kind}


def _take(opened: Opened, kind: str, wanted: Iterable[str], context: dict,
          held: Mapping[str, tuple[str, list[str]]] | None = None, given: dict[Address, str] | None = None,
          read: _Bytes | None = None) -> None:
    """Each part ``wanted``, by its name in the library of ``kind``, that the library holds —
    ``held``, as `_held` reads it — and is not loaded yet: loaded as `GLOBAL/<name>` (`_load`),
    with the digest of its folder's files, as `shipped` digests femkit's, from the bytes read as it
    loaded."""
    listed = opened.libraries[kind]
    new = sorted(n for n in set(wanted)
                 if n in listed.names and str(Address(kind, names.GLOBAL + n)) not in opened.parts)
    held = held if held is not None or not new else _held(opened, kind, listed.library)
    for name in (n for n in new if n in held):                 # one gone since the library was listed is not
        file, others = held[name]
        address = Address(kind, names.GLOBAL + name)
        _load(opened, listed.library, file, address, others, context, given, read)
        listed.digests[name] = placed.digest(_loaded_digests(opened, listed.library, address,
                                                             str(PurePosixPath(file).parent), [file, *others]))


def seeding() -> Action:
    """What makes a projects root's global library, where it has none yet: the next `project new`,
    which makes it holding femkit's shipped parts (materials.md § 4)."""
    return actions.command(PROJECT_NEW, note="a new project makes your global library, with femkit's materials",
                           fills=[actions.Fill(field="name", label="the new project's name"),
                                  actions.Fill(field="source", label="a template, or a project to copy")])


def load_library(opened: Opened, kind: str, wanted: Iterable[str], units: Any) -> None:
    """Each part of the global library of ``kind`` ``wanted`` by its name there, that it holds and
    the project does not name, loaded as opening loads one the project names: a material a case
    holds, which the project no longer names (materials.md § 6). ``units``: the unit table
    opening reads numbers with."""
    if kind in opened.libraries:
        _take(opened, kind, wanted, {"units": units})


def _wanted(opened: Opened, kind: str) -> set[str]:
    """The name in its library of each part of ``kind`` a loaded part of the project cites by a
    field's `ref` (projects.md § 3): `GLOBAL/<name>`, or a name the project holds no part of."""
    out: set[str] = set()
    for part in [p for p in opened.parts.values() if p.data is not None and not p.library]:
        for _, ref, name, _ in cited(part.data):
            if kind == ref and (name.startswith(names.GLOBAL) or str(Address(kind, name)) not in opened.parts):
                out.add(name.removeprefix(names.GLOBAL))
    return out


def _record(opened: Opened, library: Library) -> dict[str, str]:
    """A library's record of femkit's copies — the one record of a copy femkit placed from its
    shipped data (`placed`, projects.md § 7) — each copy by its name with the digest of femkit's
    files it came from; none where it has none. One that does not read is a warning on it, and
    records none."""
    path = library.path(f"{library.folder}/{SHIPPED}")
    held = placed.read(path)
    if held.reads:
        return {name: copy.digest for name, copy in held.value.copied.items()}
    if held.there:
        opened.issues.append(Issue(severity="warning", code=schemas.UNLOADABLE, subject=str(path), file=str(path),
                                   sentence=say("femkit's record of the materials it copied into your library does "
                                                "not load, so no update of them is offered: {why}",
                                                why=held.problem)))
    return {}


def _stray(opened: Opened, file: str, why: Sentence) -> Issue:
    """A file femkit does not read (projects.md § 6): why, and where the person's own files go."""
    own = opened.layout.person_writes()
    return Issue(severity="warning", code="stray", subject=file, file=file,
                 sentence=say("{why}; put your own files in {folder}", why=why, folder=f"{own[0]}/") if own else why)


def _hold(opened: Opened, part: ProjectPart, kind: PartKind, others: list[str], home: Home, folder: str | None,
          given: dict[Address, str], read: _Bytes) -> None:
    """A part's other files (projects.md § 6): those its kind fixes, those it may hold where they
    are there, and — once its own file loads — those it declares by a `file` reference; each read
    once from ``folder`` of ``home`` — the project's top, for the project file, ``folder`` None —
    or taken from the text ``given`` holds for it, with its bytes and SHA-256. One fixed or
    declared that is missing, one unreadable or one outside the part's folder is a finding; once
    the part loads, a file of its folder neither fixes nor declares is a stray, never read — in the
    project's tree alone. A part that does not load declares nothing that can be known, so its
    folder's other files are neither read nor strays."""
    declared: dict[str, tuple[str, ...]] = {name: () for name in [*kind.files, *kind.optional]}
    if part.data is not None:
        for location, ref, name, _held in cited(part.data):
            if ref == FILE_REF:
                declared.setdefault(name, _citing(part, location).path)
    the = say("the {kind} {name}", kind=spoken(part.address.kind), name=part.address.name)
    for name, keys in declared.items():
        at = Address(part.address.kind, part.address.name, keys)
        relative = f"{folder}/{name}" if folder is not None else name
        path = home.shown(relative) if names.FILE.fullmatch(name) else relative

        def problem(code: str, sentence: Sentence) -> Issue:
            if keys:
                return finding(opened, at, code=code, sentence=sentence)
            return Issue(severity="error", code=code, subject=str(at), file=path, sentence=sentence)

        if not names.FILE.fullmatch(name):
            opened.issues.append(problem("outside-part", say("{name} is no file in the folder {folder}: name it by its "
                                                             "path in that folder, with letters, digits, `.`, `_` and "
                                                             "`-`, no step starting with `.` or `-`", name=name,
                                                             folder=f"{part.folder}/")))
            continue
        try:
            text = given.pop(Address(part.address.kind, part.address.name, file=name), None)
            data = text.encode("utf-8") if text is not None else read.bytes(home.path(relative))
        except OSError as exc:
            opened.issues.append(problem("unreadable", say("femkit cannot read {path}: {why}", path=Path(path),
                                                           why=Sentence.plain(exc.strerror or str(exc)))))
            continue
        if data is None:
            if name not in kind.optional:
                opened.issues.append(problem("missing-file", say("{path} is not there", path=Path(path)) if keys
                                             else say("{part} has no {name}: every {kind} holds one", part=the,
                                                      name=name, kind=spoken(part.address.kind))))
            continue
        opened.held[path] = Held(part=part.address, name=name, file=path, key=keys, data=data,
                                 sha256=persist.digest(data))
    if part.data is not None and home == opened.project:
        opened.issues += [_stray(opened, f, say("femkit ignores this file: {part} does not name it", part=the))
                          for f in others if f not in opened.held]


def _output(opened: Opened, relative: str) -> Path:
    """Where one of femkit's own outputs lies in the project (projects.md § 7), by its POSIX path
    from the project's folder: in a folder the layout declares femkit writes, never a file the
    person wrote. Refused otherwise: `UsageError`, code `not-femkits`, subject ``relative``."""
    top = PurePosixPath(relative).parts[0] if relative else ""
    folder = opened.layout.folders.get(top)
    if folder is None or folder.writer != "femkit" or relative == top:
        raise UsageError(say("{path} is not in a folder femkit writes: {folders}", path=relative,
                             folders=[f for f, v in opened.layout.folders.items() if v.writer == "femkit"]),
                         code="not-femkits", subject=relative)
    return opened.project.path(relative)


def sha256_of(opened: Opened, relative: str) -> str | None:
    """The SHA-256 of a file of the project, by its path from its folder, as the opened project read
    it — a part's own file, a folder part's file — read now only where opening did not read it, a
    file no part declares; none where it is not there. A side built with a text in place answers as
    the project as it is (`as_is`)."""
    opened = opened.as_is or opened
    held = opened.sha256.get(relative) or (opened.held[relative].sha256 if relative in opened.held else None)
    return held if held is not None else persist.sha256(opened.project.path(relative))


def read_output(opened: Opened, relative: str, *, binary: bool = False) -> str | bytes | None:
    """One of femkit's own outputs in the project read — a case's file; with ``binary``, a file
    of another program's format, a study's kept definitions — by its POSIX path from the project's
    folder (projects.md §§ 6, 7): its text, or its bytes; None when it is not there; refused,
    `not-femkits`, outside a folder femkit writes."""
    path = _output(opened, relative)
    return persist.read_bytes(path) if binary else persist.read_text(path)


def read_record(opened: Opened, relative: str, model: type) -> schema.Read:
    """One of femkit's own outputs in the project, by its model — a case's file, a study's kept
    definitions — read by the core's one reader of a file femkit writes (`schema.read_record`,
    core.md § 4), by its POSIX path from the project's folder, once for the opened project however
    often it is asked (projects.md § 6): absent, read, or why it does not; refused, `not-femkits`,
    outside a folder femkit writes (projects.md §§ 6, 7)."""
    path = _output(opened, relative)
    if (relative, model) not in opened.outputs:
        opened.outputs[(relative, model)] = schema.read_record(path, model)
    return opened.outputs[(relative, model)]


def write_output(opened: Opened, relative: str, data: Any) -> Path:
    """One of femkit's own outputs written into the project — a case's file — by its POSIX path
    from the project's folder, as JSON, atomically (core.md § 4; projects.md § 7); refused,
    `not-femkits`, outside a folder femkit writes, so never over a file the person wrote."""
    return persist.write_json(_output(opened, relative), data)


def copy_output(opened: Opened, relative: str, source: Path) -> Path:
    """One of femkit's own outputs that femkit made elsewhere — a study's kept definitions, made in
    femkit's cache — copied into the project whole, atomically, by its POSIX path from the
    project's folder (core.md § 4; projects.md § 7); refused, `not-femkits`, outside a folder
    femkit writes."""
    return persist.copy_file(source, _output(opened, relative))


#: What each step of a path the door forms may be (projects.md §§ 3, 5): a study, by its name; a
#: stage's kind, one step of the name rule; an ID, a SHA-256 in hexadecimal; a job's name, one step of
#: a file's path.
STEPS = {"study": names.NAME.pattern, "machine": names.FILE_STEP, "kind": names.STEP, "id": addresses.ID.pattern,
         "name": names.FILE_STEP, "moment": clock.NAME.pattern}


def _formed(opened: Opened, what: str, **steps: str) -> str:
    """The path, from the project's folder, of ``what`` the door forms — a stage's folder, a
    job's folder, a case's file — from ``steps``, as the layout declares it (projects.md § 6)."""
    return render(opened.layout.formed(what), steps)


def _named(opened: Opened, made: addresses.Made) -> None:
    """``made`` as its address reads back, whole: each of its steps keeps its grammar
    (projects.md § 5); refused, `UsageError` `bad-address`, otherwise."""
    if opened.layout.address(str(made), made=True) != made:
        raise UsageError(say("{made} reads back as another address: a step of it breaks its grammar", made=str(made)),
                         code="bad-address", subject=str(made))


def _machine(machine: str) -> None:
    """``machine`` as one step of a run folder's path (projects.md §§ 2, 5): a machine record's name;
    a `ValueError` otherwise — femkit's defect, since the jobs domain names the machine."""
    if not re.fullmatch(STEPS["machine"], machine) or machine in (".", ".."):
        raise ValueError(f"{machine!r} is no machine's name: one step of a file's path")


def run_folder(opened: Opened, study: str, machine: str) -> Path:
    """A study's run folder for one machine (projects.md § 2; jobs.md § 1): the steps of a stage's
    folder, as the layout declares it, up to the machine's — `runs/<study>/<machine>/`."""
    names.check(study, what="a study's name")
    _machine(machine)
    steps = opened.layout.formed("stage").split("/")
    upto = next(i for i, step in enumerate(steps) if any(p.name == "machine" for p in parsed(step)))
    return opened.project.path(render("/".join(steps[:upto + 1]), {"study": study, "machine": machine}))


def stage_folder(opened: Opened, study: str, machine: str, kind: str, id: str) -> Path:
    """A stage's folder (projects.md §§ 2, 6; workflow.md § 4), by its study, the machine
    whose run folder holds it, its kind and its ID, as the layout declares the folder that holds it:
    `runs/<study>/<machine>/<kind>/<id>/` (jobs.md § 1). Formed by the door alone; the jobs domain
    writes inside it (jobs.md § 1.1)."""
    _named(opened, addresses.Stage(study, kind, id))
    _machine(machine)
    return opened.project.path(_formed(opened, "stage", study=study, machine=machine, kind=kind, id=id))


def job_folder(opened: Opened, study: str, machine: str, name: str) -> Path:
    """A job's folder of a study (projects.md §§ 2, 6; jobs.md § 1.2), by its machine and its name,
    as the layout declares the folder that holds it: `runs/<study>/<machine>/jobs/<name>/`. Formed by
    the door alone; the jobs domain writes inside it."""
    _named(opened, addresses.Job(study, machine, name))
    _machine(machine)
    return opened.project.path(_formed(opened, "job", study=study, machine=machine, name=name))


def case_file(opened: Opened, study: str, id: str) -> str:
    """A study's case's file, from the project's folder (projects.md § 2; models.md § 5.3), by its
    study and its ID, as the layout declares the folder that holds it: `cases/<study>/<id>/case.json`
    — what `read_output` and `write_output` take."""
    names.check(study, what="a study's name")
    if not addresses.ID.fullmatch(id):
        raise ValueError(f"{id!r} is no case's ID: a SHA-256, in 64 hexadecimal digits")
    return _formed(opened, "case", study=study, id=id)


def definitions_file(opened: Opened, study: str) -> str:
    """A study's kept definitions, from the project's folder (projects.md § 2; models.md § 3), by
    its study, as the layout declares the folder that holds them: `computed/<study>/definitions.nc`
    — what `read_output` and `copy_output` take."""
    names.check(study, what="a study's name")
    return _formed(opened, "definitions", study=study)


def stubs_folder(layout: Layout) -> str:
    """femkit's folder of the module every script of the person's imports and its stub, from the
    project's folder (translation.md §§ 9, 10), as the layout declares the folder that holds it:
    `.femkit/python/project` — what `project stubs` writes, its parent the folder a script run by hand
    puts on Python's path."""
    return render(layout.formed("stubs"), {})


def held_back_file(layout: Layout, study: str) -> str:
    """A study's held-back record, from the project's folder (projects.md § 2; workflow.md § 6), by its
    study, as the layout declares the folder that holds it: `computed/<study>/held_back.json` — what
    `write_output` takes, and what a project's `path` reads it at, from a run folder opened with no
    project opened too (jobs.md § 1)."""
    names.check(study, what="a study's name")
    return render(layout.formed("held_back"), {"study": study})


def comment(opened: Opened, part: ProjectPart, keys: tuple[str, ...]) -> str | None:
    """The comment the person wrote directly above ``keys`` in ``part``'s file, as its text reads
    (`persist.key_comments`): what a definition or an observable is, in their words — the
    `long_name` the one store gives it (models.md § 3); none where none is written."""
    written = opened.texts.get(part.file) or ""
    return next((k.comment for k in persist.key_comments(written) if k.path == keys and k.comment), None)


def _compiled(path: str) -> re.Pattern:
    """The pattern of the paths a template of the layout forms (projects.md § 2): each step of it a
    group of its own, by its name."""
    pattern, at = [], 0
    for p in parsed(path):
        pattern += [re.escape(path[at:p.span[0]]), f"(?P<{p.name}>{STEPS[p.name]})"]
        at = p.span[1]
    return re.compile("".join(pattern) + re.escape(path[at:]))


def _at(ctx: Context, what: str, folder: Path) -> dict[str, str] | None:
    """The steps of ``what`` — a stage's folder, a job's folder — that ``folder`` is, by the pattern
    the layout forms it by, read in the context's layout: each step below the study's, by its name —
    the machine's and those below it — read from the folder's own last steps, so a run folder copied
    anywhere reads alike (jobs.md § 1); none for a folder that is no such folder."""
    steps = layouts.read_once(ctx).formed(what).split("/")
    below = next(i for i, step in enumerate(steps) if any(p.name == "study" for p in parsed(step))) + 1
    tail = steps[below:]
    held = Path(folder).parts[-len(tail):]
    found = _compiled("/".join(tail)).fullmatch("/".join(held)) if len(held) == len(tail) else None
    return found.groupdict() if found is not None else None


def stage_at(ctx: Context, folder: Path) -> tuple[str, str, str] | None:
    """The machine, the kind and the ID of the stage whose folder ``folder`` is — the inverse of
    `stage_folder`, by the same pattern (`found_by`): what a reader of a folder alone, with no project
    opened, names a stage by; none for a folder that is no stage's (projects.md § 6; jobs.md § 1)."""
    held = _at(ctx, "stage", folder)
    return (held["machine"], held["kind"], held["id"]) if held is not None else None


def job_at(ctx: Context, folder: Path) -> tuple[str, str] | None:
    """The machine and the name of the job whose folder ``folder`` is — the inverse of `job_folder`,
    by the same pattern (`found_by`); none for a folder that is no job's (projects.md § 6; jobs.md
    § 1.2)."""
    held = _at(ctx, "job", folder)
    return (held["machine"], held["name"]) if held is not None else None


def cases(opened: Opened) -> dict[str, dict[str, str]]:
    """Every case's file the project holds, by its study, then its ID, by its path from the project's
    folder: found by the layout's form as the project opened (`found_by`; projects.md §§ 4, 6)."""
    return opened.cases


# ------------------------------------------------------------------ what the door forms, found by its form

def _steps_of(form: str) -> list[str]:
    return form.split("/")


def _named_step(step: str) -> str | None:
    """The placeholder a step of a form is, by its name; none for a fixed step."""
    held = parsed(step)
    return held[0].name if held else None


#: Each folder one following listed, by its path: what it holds, by name.
Listed = dict[Path, dict[str, os.DirEntry]]


def _entries(folder: Path, listed: Listed) -> dict[str, os.DirEntry]:
    """What ``folder`` holds, by name, listed once in one following; nothing where no folder is there —
    looked at by listing it, never by asking whether it is there, so a read resting on its absence
    notes it (api.md § 2.4)."""
    if folder not in listed:
        try:
            with os.scandir(folder) as entries:
                listed[folder] = {e.name: e for e in entries}
        except (FileNotFoundError, NotADirectoryError):
            listed[folder] = {}
    return listed[folder]


def _subfolders(folder: Path, listed: Listed) -> list[str]:
    """The folders ``folder`` holds, by name — never a link — listed once in one following."""
    return sorted(name for name, e in _entries(folder, listed).items() if e.is_dir(follow_symlinks=False))


def _there(folder: Path, step: str, listed: Listed, file: bool = False) -> bool:
    """Whether ``step`` — a step's name, or a study's holding `/` — lies in ``folder``: a folder, or with
    ``file`` a file, a link followed; found by listing each folder on its way, never by asking whether
    it is there (projects.md § 4; api.md § 2.4)."""
    *way, last = step.split("/")
    for part in way:
        held = _entries(folder, listed).get(part)
        if held is None or not held.is_dir():
            return False
        folder = folder / part
    held = _entries(folder, listed).get(last)
    return held is not None and (held.is_file() if file else held.is_dir())


def _tail(folder: Path, steps: list[str], held: dict[str, str], fixed: Mapping[str, str],
          listed: Listed, ends: bool = True) -> Iterable[tuple[dict[str, str], Path, str | None]]:
    """Each place under ``folder`` that ``steps`` of a form name, with the steps it is formed from and
    the first step taken there: a fixed step the form ends with names a file — where ``ends``, the
    form ends with these steps — any other a folder; a placeholder's folders, by its step's rule
    (`STEPS`), or the one ``fixed`` gives — each found by listing its folder, and no folder below
    where the form ends is ever listed."""
    if not steps:
        yield held, folder, None
        return
    step, rest = steps[0], steps[1:]
    name = _named_step(step)
    if name is None:
        if _there(folder, step, listed, file=ends and not rest):
            for got, path, _ in _tail(folder / step, rest, held, fixed, listed, ends):
                yield got, path, step
        return
    pattern = re.compile(STEPS[name])
    for child in ([fixed[name]] if name in fixed else _subfolders(folder, listed)):
        if (name in fixed and not _there(folder, child, listed)) or not pattern.fullmatch(child):
            continue
        for got, path, _ in _tail(folder / child, rest, {**held, name: child}, fixed, listed, ends):
            yield got, path, child


def _studies(folder: Path, so_far: tuple[str, ...], tails: Mapping[str, list[str]], fixed: Mapping[str, str],
             listed: Listed) -> Iterable[tuple[str, dict[str, str], Path]]:
    """Each place under ``folder`` the forms ``tails`` name after a study's name, a study's name
    holding `/` among them (projects.md § 5): at each folder, the forms followed from there, each
    with the study the steps ``so_far`` name; each folder the forms did not take there, one more step
    of the study's name."""
    taken: set[str | None] = set()
    for what, steps in tails.items():
        for held, path, first in (_tail(folder, steps, {"study": "/".join(so_far)}, fixed, listed) if so_far else ()):
            taken.add(first)
            yield what, held, path
    for child in _subfolders(folder, listed):
        if child not in taken and re.fullmatch(names.STEP, child):
            yield from _studies(folder / child, (*so_far, child), tails, fixed, listed)


def _follow(top: Path, forms: Mapping[str, str], fixed: Mapping[str, str],
            listed: Listed) -> dict[str, list[tuple[dict[str, str], Path]]]:
    """Each place under ``top`` each of ``forms`` names, each form its path from ``top``, followed down
    to where it ends, known by what lies there (projects.md § 4)."""
    out: dict[str, list[tuple[dict[str, str], Path]]] = {what: [] for what in forms}
    studied: dict[tuple[str, ...], dict[str, list[str]]] = {}
    for what, form in forms.items():
        steps = _steps_of(form)
        at = next((i for i, step in enumerate(steps) if _named_step(step) == "study"), None)
        if at is None or "study" in fixed:
            out[what] += [(held, path) for held, path, _ in _tail(top, steps, {}, fixed, listed)]
        else:
            studied.setdefault(tuple(steps[:at]), {})[what] = steps[at + 1:]
    for before, tails in studied.items():
        for held, folder, _ in _tail(top, list(before), {}, fixed, listed, ends=False):
            for what, got, path in _studies(folder, (), tails, fixed, listed):
                out[what].append(({**held, **got}, path))
    return out


def found_by(top: Path, layout: Layout, *what: str, copies: bool = False,
             **fixed: str) -> dict[str, list[tuple[dict[str, str], Path]]]:
    """Each place the layout forms as each of ``what`` — a case's file, a stage's folder, a job's
    folder — under ``top``, a project's folder, by the steps it is formed from: its form followed down
    to where it ends, known by what the form says lies there, and nothing below it listed
    (projects.md § 4: "What the door forms, it finds by the same form"); each step ``fixed`` gives,
    as given. With ``copies``, in each old copy the layout declares too, its forms holding there as
    at the project's top (`copies`): what a job going under a folder is found in."""
    listed: Listed = {}
    forms = {w: layout.formed(w) for w in what}
    out = _follow(top, forms, fixed, listed)
    for folder, held in layout.folders.items() if copies else ():
        inside = {w: f for w, f in forms.items() if f.split("/", 1)[0] in held.copies}
        for formed, where in held.holds.items() if inside else ():
            for _, copy in _follow(top, {formed: f"{folder}/{where}"}, {}, listed)[formed]:
                for w, got in _follow(copy, inside, fixed, listed).items():
                    out[w] += got
    return out


def held_in(ctx: Context, run_folder: Path) -> dict[str, dict[tuple[str, ...], Path]]:
    """What a study's run folder for one machine holds, as the layout forms it there (jobs.md § 1):
    each stage's folder, by its kind and its ID, and each job's folder, by its name — each form's
    steps after its machine's, followed from the run folder down to where it ends, so a run folder
    copied anywhere is read alike, and nothing below a stage's or a job's folder is listed."""
    layout = layouts.read_once(ctx)
    tails = {}
    for what in ("stage", "job"):
        steps = _steps_of(layout.formed(what))
        at = next(i for i, step in enumerate(steps) if _named_step(step) == "machine")
        tails[what] = "/".join(steps[at + 1:])
    found = _follow(Path(run_folder), tails, {}, {})
    return {"stage": {(h["kind"], h["id"]): p for h, p in found["stage"]},
            "job": {(h["name"],): p for h, p in found["job"]}}


def run_folder_at(ctx: Context, folder: Path) -> tuple[Path, str] | None:
    """The study's run folder that a stage's or a job's folder ``folder`` lies in, and its machine, by
    the pattern the layout forms it by (`stage_at`, `job_at`): what a folder named alone is read in;
    none for a folder that is no stage's or job's (jobs.md § 1)."""
    layout = layouts.read_once(ctx)
    for what in ("stage", "job"):
        held = _at(ctx, what, folder)
        if held is not None:
            steps = _steps_of(layout.formed(what))
            below = len(steps) - 1 - next(i for i, step in enumerate(steps) if _named_step(step) == "machine")
            return Path(folder).parents[below - 1], held["machine"]
    return None


def study_at(project: Project, layout: Layout, run_folder: Path) -> str | None:
    """The study whose run folder ``run_folder`` is, in the project's folder — at its top, or in an
    old copy the layout declares (`copies`) — by the pattern the layout forms it by; none where it is
    no run folder of the project's (jobs.md § 1: "the study is known where a project holds the
    folder")."""
    try:
        relative = PurePosixPath(Path(run_folder).resolve().relative_to(project.folder.resolve()))
    except ValueError:
        return None
    steps = _steps_of(layout.formed("stage"))
    upto = next(i for i, step in enumerate(steps) if _named_step(step) == "machine")
    pattern = _compiled("/".join(steps[:upto + 1]))
    if found := pattern.fullmatch(relative.as_posix()):
        return found["study"]
    for folder, held in layout.folders.items():
        for inside in held.holds.values() if held.copies else ():
            copy = re.match(_compiled(f"{folder}/{inside}").pattern + "/", relative.as_posix())
            rest = relative.as_posix()[copy.end():] if copy is not None else ""
            if rest.split("/")[0] in held.copies and (found := pattern.fullmatch(rest)):
                return found["study"]
    return None


def save_text(ctx: Context, home: Home, address: Address, text: str, sha256: str) -> Path:
    """The file ``address`` names — a part's own file, or a folder part's file — written exactly as
    ``text``, its bytes its UTF-8, through the core's one writer (projects.md § 7: the page's text
    editor), where it lies and as it is refused (`unchanged`): nothing is written over a file whose
    SHA-256 is not ``sha256``. The operation that saves holds the project's lock."""
    path = unchanged(ctx, home, address, sha256)
    persist.write_stream(path, io.BytesIO(text.encode("utf-8")))
    return path


def unchanged(ctx: Context, home: Home, address: Address, sha256: str, opened: Opened | None = None) -> Path:
    """Where the file ``address`` names lies in ``home`` — a part's own file, or a folder part's
    file — as the layout, read once in the invocation ``ctx``, puts it, while its SHA-256 is still
    ``sha256``, the one it had when the page opened it (projects.md § 7): as the project ``opened``
    read it in the invocation, where it did — a save's plan — else as it is now, its write's.
    Refused, `Refused` · `file-changed`, naming it, where it changed since, or is gone; an address of a
    value, or of a part ``home`` does not hold, `UsageError` `bad-address`: what a save's plan and its
    write ask alike."""
    k = layouts.read_once(ctx).kinds[address.kind]
    if address.path or in_library(address) != isinstance(home, Library) or (address.file and k.shape != "folder"):
        raise UsageError(say("{address} is no file that can be saved: a part, or a file of a part's folder, in the "
                             "project or your global library", address=str(address)), code="bad-address",
                         subject=str(address))
    path = home.path(_where(k, address))
    now = sha256_of(opened, home.shown(_where(k, address))) if opened is not None else persist.sha256(path)
    if now != sha256:
        raise Refused(say("{path} {how} since you opened it, so it is not saved over: open it again", path=path,
                          how=say("is gone" if now is None else "changed")), code="file-changed", subject=str(address))
    return path


def _where(k: PartKind, address: Address) -> str:
    """Where the file ``address`` names lies, from its home, as the layout declares its kind ``k``: a
    part's own file, or a folder part's file by its path from the part's folder."""
    name = names.bare(address.name) if address.name is not None else None
    return {"single": PROJECT_FILE, "file": f"{k.folder}/{name}.toml",
            "folder": f"{k.folder}/{name}/{address.file or k.file}"}[k.shape]


def read_alone(project: Project, layout: Layout, address: Address) -> str | None:
    """The text of the one file ``address`` names in ``project`` — a part's own file — where
    ``layout`` puts it, read on its own, never the project opened (projects.md § 6): what a reader
    that needs one table of it alone, through that table's schema, takes it by — each project file's
    tables of packages, for `env install` (models.md § 2). None where it is not there; an `OSError`, or
    a `UnicodeDecodeError` for a file that is not UTF-8 text, for the reader to say."""
    return persist.read_text(project.path(_where(layout.kinds[address.kind], address)))


def new_part(home: Home, layout: Layout, kind: str, name: str) -> Path:
    """Where the new folder part ``name`` of ``kind`` goes in ``home`` — a project, or a global
    library (projects.md § 7; materials.md § 7): a folder nothing holds yet, its name the name
    rule's (`UsageError` `bad-name`). Refused, `Refused` with ``name`` its subject: `exists` where
    a file or folder is there already — a part or a group alike — or a file stands along it, since
    a new part never lands over one; `inside-part` where a folder along it is a part of ``kind``,
    since a new part is never made into one."""
    names.check(name, what=f"a {kind}'s name")
    k = layout.kinds[kind]
    if k.shape != "folder":
        raise ValueError(f"a {kind} is no folder part")
    steps = names.steps(name)
    for i in range(len(steps) + 1):
        relative = "/".join([k.folder, *steps[:i]])
        there = home.path(relative)
        if 0 < i < len(steps) and home.path(f"{relative}/{k.file}").is_file():
            raise Refused(say("{path} is the {kind} {part}: a new {kind} cannot go inside it", path=there,
                              kind=spoken(kind), part="/".join(steps[:i])), code="inside-part", subject=name)
        if there.is_symlink() or (there.exists() and (i == len(steps) or not there.is_dir())):
            raise Refused(say("{path} already exists; choose another name", path=there),
                          code="exists", subject=name)
    return home.path(f"{k.folder}/{name}")


def write_part(home: Home, layout: Layout, kind: str, name: str, files: Mapping[str, bytes]) -> Path:
    """The new folder part ``name`` of ``kind`` written into ``home`` whole, where `new_part` puts
    it and as it refuses: its folder holding ``files``, each by its path from it — its own file
    among them — built apart and moved into place (core.md § 4), never over or into a part there."""
    folder = new_part(home, layout, kind, name)
    outside = [f for f in files if not names.FILE.fullmatch(f)]
    if outside or layout.kinds[kind].file not in files:
        raise ValueError(f"a {kind}'s folder holds its own file, {layout.kinds[kind].file}, and files of its folder: "
                         f"{', '.join(outside) or 'not ' + layout.kinds[kind].file}")
    return persist.write_folder(folder, files)


def unloadable(opened: Opened, part: ProjectPart, why: Sentence, next: Iterable[Action] = (), *,
               subject: Address | None = None) -> UsageError:
    """The one refusal of a part that does not load, or cannot be read (projects.md § 6): `UsageError`
    `unloadable`, its subject the address asked for — the part's, by default — carrying the findings
    on the part that say why (core.md § 9), with ``next``."""
    return UsageError(say("{part} {why}", part=str(part.address), why=why), tuple(next), code=schemas.UNLOADABLE,
                      subject=str(subject or part.address),
                      issues=[i for i in opened.issues if opened.owner(i.subject) is part])


def loaded(opened: Opened, part: ProjectPart, next: Iterable[Action] = ()) -> ProjectPart:
    """``part``, or refused, `unloadable` (`unloadable`), where it does not load: what every command
    that needs a part's content asks, and nothing else does."""
    if part.data is None:
        raise unloadable(opened, part, say("does not load"), next)
    return part


def text(opened: Opened, address: Address) -> str:
    """The text of the file an address names, as the project read it, comments kept: a part's own
    file, or a folder part's file (`component:bowtie@geometry.py`, projects.md §§ 5, 6). Refused,
    `unloadable` (`unloadable`), for a file that could not be read, or is not UTF-8 text."""
    part = opened.part(address)
    if address.file is not None:
        held = opened.held_by(part.address).get(address.file)
        if held is None:
            raise unloadable(opened, part, say("holds no file {file} that could be read", file=address.file),
                             subject=address)
        try:
            return held.data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise unloadable(opened, part, say("holds {file}, which is not UTF-8 text, from byte {at}",
                                               file=address.file, at=exc.start + 1), subject=address) from None
    held = opened.texts.get(part.file)
    if held is None:
        raise unloadable(opened, part, say("could not be read"), subject=address)
    return held


def file(opened: Opened, address: Address) -> view.NodeFile:
    """The file ``address`` names — a part's own, or a folder part's file — as the project read it,
    once (projects.md § 6): its text and the SHA-256 of its bytes the opened project keeps, what a
    save sends back (§ 7); neither where it could not be read (web.md § 7.6); and its path as a
    finding names it (core.md § 10), so a finding is marked at its line: the part's file, or the
    folder part's file by its path from the part's folder; and the action that saves it, exactly as
    the person types it — `project save` of its address and that SHA-256, its text the one value to
    fill — none where it could not be read (`NodeFile.save`, projects.md § 7)."""
    part = opened.part(address)
    held = opened.held_by(part.address).get(address.file) if address.file is not None else None
    path = part.file if address.file is None else held.file if held is not None else f"{part.folder}/{address.file}"
    try:
        read = text(opened, Address(address.kind, address.name, file=address.file))
    except UsageError:
        return view.NodeFile(address=str(address), path=path)
    kept = held.sha256 if held is not None else opened.sha256[part.file]
    save = actions.command(PROJECT_SAVE, label=f"save {path}", note="saves it as typed, showing first what changes",
                           project=opened.project.name, address=str(address), sha256=kept,
                           fills=[actions.Fill(field="text", label="the file's new text, as typed")])
    return view.NodeFile(address=str(address), path=path, text=read, sha256=kept, save=save)


# ------------------------------------------------------------------ what a copy takes (projects.md §§ 4, 7)

def written(opened: Opened) -> tuple[list[str], list[Issue]]:
    """What the person writes, by its path from the project's folder (projects.md §§ 4, 7): each
    part of a kind the person writes with the files it fixes and declares — all its folder's, for
    a folder part that does not load, whose declarations cannot be read — and each folder the
    person writes; never what femkit or a run writes, nor a stray. And each file left out, as an
    `info` finding `not-copied` saying why — a folder femkit or a run writes once, with how many
    files it holds."""
    layout = opened.layout
    def writer(kind: str) -> str:
        return layout.kinds[kind].writer

    theirs = [p for p in opened.parts.values() if writer(p.address.kind) == "person" and not p.library]
    kept = {p.file for p in theirs} | {h.file for h in opened.held.values()
                                       if writer(h.part.kind) == "person" and not in_library(h.part)}
    unread = tuple(p.folder + "/" for p in theirs if p.folder is not None and p.data is None)
    kept |= {f for f in opened.files if unread and f.startswith(unread)}
    kept |= {f for f in opened.files if "/" in f and f.split("/")[0] in layout.person_writes()}
    kinds = {p.file: p.address.kind for p in opened.parts.values()} | {h.file: h.part.kind for h in opened.held.values()}
    left: list[Issue] = []
    # a folder femkit or a run writes is counted by a walk of its own, which a copy's plan names with how
    # many files it holds (projects.md § 7): opening the project never walks one
    folders = {top: n for top in sorted(layout.made())
               if (n := len(_files(opened.project.path(top), opened.project.relative, layout)))}
    for f in (f for f in opened.files if f not in kept):
        if "/" in f and f.split("/")[0] in layout.folders:
            continue
        why = (say("{writes} this file", writes=Sentence.plain(layout.writers[writer(kinds[f])])) if f in kinds
               else say("femkit ignores this file: it is no part of the project"))
        left.append(Issue(severity="info", code="not-copied", subject=f, file=f,
                          sentence=say("not copied: {why}", why=why)))
    left += [Issue(severity="info", code="not-copied", subject=f"{top}/", file=f"{top}/",
                   sentence=say("not copied: {writes} what this folder holds ({count})",
                                writes=Sentence.plain(layout.writers[layout.folders[top].writer]),
                                count=say(count(n, "file"))))
             for top, n in sorted(folders.items())]
    return sorted(kept), left


# ------------------------------------------------------------------ references

def _citations(opened: Opened) -> list[tuple[ProjectPart, tuple, str, Address]]:
    """Every citation of a part: (the citing part, the location, how it is held, the part cited,
    as `named` finds it — a global library's by its `GLOBAL/` name — or, where none is, the address
    it names: a citation naming no part). A `ref` that is no part kind — a group's — cites no part."""
    out = []
    for part in opened.parts.values():
        if part.data is None:
            continue
        for location, ref, name, held in cited(part.data):
            if ref in opened.layout.kinds:
                found = named(opened, ref, name)
                out.append((part, location, held, found.address if found is not None else Address(ref, name)))
    return out


def _citing(part: ProjectPart, location: tuple) -> Address:
    """The value that cites: a list's item by its list — entries are keyed by name, never by position."""
    keys = tuple(str(p) for p in location if not isinstance(p, int))
    return Address(part.address.kind, part.address.name, keys)


def references(opened: Opened) -> list[tuple[Address, Address]]:
    """Every citation: (the value that cites, the part it names)."""
    return [(_citing(part, location), target) for part, location, held, target in _citations(opened)]


# ------------------------------------------------------------------ femkit's shipped parts

@dataclass(frozen=True)
class Shipped:
    """One of femkit's shipped parts of a kind with a global library (materials.md § 4)."""

    name: str
    file: Path                   # its own file
    files: tuple[str, ...]       # every file of its folder, by its path from femkit's data
    digest: str                  # the digest of those files (`_digest`)


def shipped_library(root: Path, folder: str) -> Library:
    """femkit's shipped parts of the kind whose folder is ``folder``, under ``root``, the folder of
    definitions read (definitions.md § 2.2), read as a library is: `materials/`, femkit's shipped
    materials (materials.md § 4)."""
    return Library(root, folder)


def shipped(root: Path, layout: Layout, kind: str) -> dict[str, Shipped]:
    """femkit's shipped parts of ``kind`` under ``root``, each by its name: its own file, every file
    of its folder, and their digest — what a new library records it copied (materials.md § 4)."""
    library = shipped_library(root, layout.kinds[kind].folder)
    found, _, inside = _classify(layout, _files(library.place, library.relative, layout))
    out: dict[str, Shipped] = {}
    for file, (k, name) in sorted(found.items()):
        if k == kind:
            files = tuple(sorted([file, *inside.get(file, [])]))
            out[name] = Shipped(name=name, file=library.path(file), files=files,
                                digest=_digest(library, str(PurePosixPath(file).parent), files))
    return out


def _digest(library: Library, folder: str, files: Iterable[str]) -> str:
    """The digest of a part's files, the one record's (`placed.digest`): each file's SHA-256, by
    its path from the part's ``folder`` — so where the part lies changes nothing."""
    return placed.digest({PurePosixPath(f).relative_to(folder).as_posix(): persist.sha256(library.path(f))
                          for f in files})


def digests(opened: Opened, part: ProjectPart) -> dict[str, str | None]:
    """Each file of ``part`` as the opened project read it, by its path as the part's file is named,
    with its SHA-256: its own file's text, then each other file its folder holds (projects.md § 6) —
    what prep's basis holds of each part it rests on (workflow.md § 7), and a library part's digest
    is made from (`_loaded_digests`)."""
    return {part.file: opened.sha256.get(part.file),
            **{h.file: h.sha256 for h in opened.held_by(part.address).values()}}


def _loaded_digests(opened: Opened, library: Library, address: Address, folder: str,
                    files: Iterable[str]) -> dict[str, str | None]:
    """Each file of a library part just loaded, by its path from the part's ``folder``, with its
    SHA-256 as the opened project read it (`digests`), read again only where loading did not read it:
    what `_digest` reads from the files."""
    read = digests(opened, opened.parts[str(address)])
    return {PurePosixPath(f).relative_to(folder).as_posix(): read.get(library.shown(f))
            or persist.sha256(library.path(f)) for f in files}


def seed(library: Library, source: Library, files: Iterable[str], copied: Mapping[str, str]) -> None:
    """A new global library (materials.md § 4; projects.md § 7): ``files`` of ``source`` — femkit's
    shipped parts, each by its path from femkit's data — and its record of each part copied, by
    name, with the digest of femkit's files then and each placed file's SHA-256, in the one record
    shape (`placed`), written as ``library``'s folder, which is not there yet: one folder built
    apart and moved into place whole (core.md § 4), so an interruption leaves no library, never one
    without its record. Never over anything there: a folder there already is a `FileExistsError`; a
    file of ``files`` gone meanwhile, a `FileNotFoundError`."""
    written: dict[str, bytes] = {}
    held: dict[str, dict[str, str]] = {name: {} for name in copied}
    for f in files:
        data = persist.read_bytes(source.path(f))
        if data is None:
            raise FileNotFoundError(f"{source.path(f)} is gone")
        inside = PurePosixPath(f).relative_to(source.folder)
        written[inside.as_posix()] = data
        name = next((n for n in copied if inside.as_posix().startswith(f"{n}/")), None)
        if name is not None:
            held[name][inside.relative_to(name).as_posix()] = persist.digest(data)
    record = {name: placed.Copy(digest=digest, files=held[name]) for name, digest in copied.items()}
    persist.write_folder(library.place, {**written, SHIPPED: placed.text(record).encode("utf-8")})
