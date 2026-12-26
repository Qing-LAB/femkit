"""A script of the person's, read without running it (translation.md § 9; models.md §§ 2, 3, 5.2;
geometry.md § 2; workflow.md § 2.4): `definitions.py` at the project's top, a component's
`geometry.py`, an observables part's `observe.py`, a translator's `translate.py` — each the file the
layout declares beside its part kind (`Layout.script`), with what it reads under `defs`
(`layout.defs.scripts`).

- **The project's own modules** (`own`): each module of each zip module in the project's folder of
  them (`Layout.modules`), read by the one reader of a zip (`persist.zip_members`), by the name a script
  imports it by — a `<name>.py` at the zip's top by its name, a package by its folder's, `pkg.sub` for
  `pkg/sub.py` — the first zip by its name giving a name two give (models.md § 2).
- **Read** (`read`): by the one static reader (`core/python.py`), handed the module femkit
  gives every script, `project.definitions` as `defs`, with its fault's code (`GIVEN`), what it may import — its environment's
  modules, its project's packages and own modules, and, where the layout lets it, any module of
  Python's standard library and the modules of femkit's its row names (translation.md § 9) — and
  whether it holds only imports and functions; each of the project's own modules it imports read the
  same way, a relative import in a package's module against its package. A module no package
  brings, one every run already holds (`HELD`), is said with no package to add.
- **What it reads** (`chains`): every chain of names under `defs` the file reads, and each module of
  the project's own it imports in turn — what its stage is handed, and what its stage's record holds
  the values of (workflow.md § 4); **the zip modules it imports** (`zips`), which its stage carries
  under its folder of them (`carried`) and its record holds by their SHA-256; **the modules of
  femkit's it imports** (`imports`), which its stage's request names and its zip carries
  (jobs.md §§ 1.1, 2); **the definitions a chain reads** (`definitions_of`,
  `definitions_read`), the one answer every reader of the reads takes: `defs.<name>` one,
  `defs.frame.<name>` one, `defs.frame` every length.
- **The check of its reads** (`held_to`): each chain held to where each name can be read, the
  layout's row of the script, and to the names each study it reads gives (`defs.tables`, which
  `defs.check` hands it): `read-not-here`, `no-such-definition`, `not-promised`, `no-such-name` —
  each at its line, or at the zip holding the module that reads it (translation.md § 9).
- **Its faults as findings** (`faults`): each at its line, of the file — its subject the file's
  address — or of a module of the project's own, at the zip that holds it, naming the module's path
  inside it. **A zip module a run would never import** (`reserved`): one named as a module the run
  already holds — Python's standard library, `project`, femkit's package, or a module of femkit's
  each runner's chain carries — `reserved-name` at the zip, naming the module.

Read once for each opened project and each part, kept on the opened project (`Opened.read`).
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any, Callable, Iterable, Iterator, Mapping

from femkit.core import persist
from femkit.core.issues import Issue
from femkit.core.schema import LENGTH, closest, meant
from femkit.core.sentence import Sentence, count, say
from femkit.core import python
from femkit.definitions.programs import PACKAGE, path_of
from femkit.programs.documents import ENGINE, FRAME, MODULES
from femkit.projects.addresses import Address
from femkit.projects.checking import at_line
from femkit.projects.door import Held, Opened, ProjectPart
from femkit.projects.layout import DEFINITIONS, ScriptReads

#: The module femkit gives every script of the person's, and the name it is imported as (translation.md
#: § 9).
MODULE, ALIAS = "project.definitions", "defs"
#: Its package, `project`: what `project stubs` writes it under, and a name every run holds.
MODULE_PACKAGE = MODULE.split(".")[0]
#: That module as the static reader takes it: with the code of a use of it that is no chain of names
#: written out (translation.md § 9).
GIVEN = python.Given(MODULE, ALIAS, "defs-not-a-chain")
#: Where a chain names a group, under one of femkit's tables: a group's name follows these
#: (translation.md § 9).
GROUPED = (("groups",), ("conditions",), (ENGINE, "groups"), (ENGINE, "conditions"))
#: The dimension of each kind of definition a script reads only some of as `defs.<name>`, by the word
#: the layout names it by (`layout.DIMENSIONS`; geometry.md § 2).
DIMENSIONS = {"angle": (("angle", 1),), "number": ()}
#: The module names a run of a script holds beside the standard library, whatever runs: the package of
#: the module every script imports, and femkit's, inside which every module of femkit's a run carries
#: lies (models.md § 2; framework.md § 1).
HELD = (MODULE_PACKAGE, PACKAGE)


@dataclass(frozen=True)
class Module:
    """A module of the project's own (models.md § 2): its name, as a script imports it; the zip module
    holding it, by its path in the project; its path inside the zip; its text; and whether it is a
    package's own module."""

    name: str
    zip: str
    member: str
    text: str
    package: bool = False


@dataclass(frozen=True)
class Script:
    """A script of the person's as read (module docstring): the file, what the layout says it reads
    under `defs`, and the file read."""

    held: Held
    rule: ScriptReads
    written: python.Written


def own(opened: Opened) -> dict[str, Module]:
    """Each module of the project's own zip modules, by the name a script imports it by (module
    docstring); a zip that does not read, or a module that is not UTF-8 text, gives none."""
    key = ("own",)
    if key not in opened.read:
        out: dict[str, Module] = {}
        for path, data in sorted(opened.modules.items()):
            for member, held in (persist.zip_members(data) or {}).items():
                p = PurePosixPath(member)
                if p.suffix != ".py":
                    continue
                parts = list(p.with_suffix("").parts)
                package = parts[-1] == "__init__"
                parts = parts[:-1] if package else parts
                if not parts or not all(x.isidentifier() for x in parts):
                    continue
                try:
                    text = held.decode("utf-8")
                except UnicodeDecodeError:
                    continue
                out.setdefault(".".join(parts), Module(".".join(parts), path, member, text, package))
        opened.read[key] = out
    return opened.read[key]


def held_of(opened: Opened, part: ProjectPart) -> Held | None:
    """``part``'s script, as the project opened holds it (`Layout.script`); None where it holds none."""
    file = opened.layout.script(part.address.kind)
    return opened.held_by(part.address).get(file) if file is not None else None


def read(opened: Opened, part: ProjectPart, *, modules: Iterable[str] = (), always: Iterable[str] = (),
         beyond: Callable[[str], Sentence] | None = None) -> Script | None:
    """``part``'s script read without running it (module docstring), allowed to import ``modules`` —
    its environment's and its project's packages — ``always`` beside them, the project's own modules,
    and, where the layout lets it, the standard library and the modules of femkit's its row names;
    None where it holds none. What would let it import a module is ``beyond``'s to say, but for one
    every run already holds (`HELD`), which no package brings."""
    held = held_of(opened, part)
    if held is None or held.name not in opened.layout.defs.scripts:
        return None
    key = ("script", held.file, tuple(sorted(modules)), tuple(always), beyond is not None)
    if key not in opened.read:
        rule = opened.layout.defs.scripts[held.name]
        always = [*always, *rule.femkit]
        said = None if beyond is None else (lambda top: None if top in HELD else beyond(top))
        modules_ = own(opened)
        try:
            text = held.data.decode("utf-8")
        except UnicodeDecodeError as exc:
            fault = python.Fault(None, "not-python", say("{script} is not UTF-8 text, from byte {at}",
                                                         script=held.name, at=exc.start + 1))
            written = python.Written({}, (fault,))
        else:
            written = python.read(text, name=held.name, modules=modules, gives=GIVEN, always=always,
                                  stdlib=rule.stdlib, functions_only=rule.functions,
                                  own={n: m.text for n, m in modules_.items()},
                                  packages=[n for n, m in modules_.items() if m.package], beyond=said)
        opened.read[key] = Script(held=held, rule=rule, written=written)
    return opened.read[key]


def chains(opened: Opened, part: ProjectPart) -> dict[str, int]:
    """Every chain of names under `defs` ``part``'s script reads, and each module of the project's own
    it imports in turn, with its first line (translation.md § 9); none for a part holding no script."""
    found = read(opened, part)
    return found.written.every() if found is not None else {}


def group_of(chain: str) -> str | None:
    """The group a chain of names under `defs` names: the name that follows one of femkit's tables a
    group's name follows (`GROUPED`; translation.md § 9); none for any other chain."""
    names = chain.split(".")
    return next((names[len(g)] for g in GROUPED if tuple(names[:len(g)]) == g and len(names) > len(g)), None)


def groups_read(opened: Opened, part: ProjectPart) -> list[str]:
    """Each group ``part``'s script reads under `defs`, once, in the order of the chains naming it
    (`chains`, `group_of`; translation.md § 9): the groups whose mesh `result compare` shows beside
    each engine's values (models.md § 11.1)."""
    return list(dict.fromkeys(g for chain in chains(opened, part) if (g := group_of(chain)) is not None))


@dataclass(frozen=True)
class Miscalled:
    """What is wrong with a function femkit calls (`called`): its code and its sentence; the function's
    line, where the script holds it; and, where it holds none, the script's functions, the closest
    first, the finding's choices."""

    code: str
    sentence: Sentence
    line: int | None = None
    choices: tuple[str, ...] = ()


def called(functions: Mapping[str, python.Function], script: str, name: str, arguments: int, rule: Sentence,
           faults: Iterable[python.Fault] = ()) -> Miscalled | None:
    """What is wrong with the function ``name`` of the script ``script``, its ``functions`` as the one
    static reader found them, that femkit calls with ``arguments`` arguments — a computed definition's
    or an axis's with none (models.md § 3), an observable's with `case`, a translator's with `source`
    (models.md § 5.2; workflow.md § 2.4): `no-such-function`, the script holds none, unless its file is
    no Python, which its own fault among ``faults`` says; `takes-arguments`, it takes other than
    ``arguments``, ``rule`` saying how many. None where it is right. The one check of a function femkit
    calls, its finding each caller's to place at its own key."""
    f = functions.get(name)
    if f is None:
        if any(x.code == "not-python" for x in faults):
            return None
        return Miscalled("no-such-function", say("{script} has no function {function}{meant}", script=script,
                                                 function=name, meant=meant(name, sorted(functions))),
                         choices=tuple(closest(name, sorted(functions))))
    if f.arguments != arguments:
        took = say("other arguments") if f.arguments is None else say(count(f.arguments, "argument"))
        return Miscalled("takes-arguments", say("{function} takes {took}; {rule}", function=name, took=took,
                                                rule=rule), f.line)
    return None


def zips(opened: Opened, part: ProjectPart) -> list[str]:
    """The zip modules of the project's own ``part``'s script imports, each by its path in the project,
    in order (models.md § 2): what its stage carries, and its record holds by their SHA-256."""
    found = read(opened, part)
    held = own(opened)
    return sorted({held[n].zip for n in found.written.within} if found is not None else set())


def imports(opened: Opened, part: ProjectPart) -> list[str]:
    """The modules of femkit's ``part``'s script imports, or a module of the project's own it imports
    in turn, each by its path in femkit's table of its programs, in the order its row of the layout
    names them (translation.md § 9): what its stage's request names, `imports`, and its zip carries
    (jobs.md §§ 1.1, 2); none for a part holding no script."""
    found = read(opened, part)
    if found is None:
        return []
    imported = found.written.every_import()
    return [path_of(m) for m in found.rule.femkit if m in imported]


def carried(opened: Opened, paths: Iterable[str]) -> dict[str, bytes]:
    """The zip modules ``paths``, each by its path in the project, as a stage carries them: each under
    the stage's folder of them (`documents.MODULES`), by its file's name, which femkit's program for the
    script puts on Python's path (`binding.put_on_path`; models.md § 2)."""
    return {f"{MODULES}/{PurePosixPath(p).name}": opened.modules[p] for p in paths}


# ------------------------------------------------------------------ the definitions a chain reads

def definitions_of(chain: str, tables: Iterable[str], lengths: Iterable[str]) -> list[str]:
    """The project's definitions the chain ``chain`` reads under `defs`, of ``tables`` femkit's and
    ``lengths`` the definitions that are lengths (translation.md § 9): `<name>`, that one;
    `frame.<name>`, that one; `frame` whole, every length; one of femkit's other tables, none."""
    names = chain.split(".")
    if names[0] == FRAME:
        return [names[1]] if len(names) > 1 else sorted(lengths)
    return [] if names[0] in set(tables) else [names[0]]


def definitions_read(read: Iterable[str], tables: Iterable[str], lengths: Iterable[str]) -> dict[str, str]:
    """Each project definition the chains ``read`` read, with how a geometry script is handed it: a
    length in the frame's unit, under `frame`; any other as `defs.<name>` (`definitions_of`) — the one
    answer of what a script reads, which a component's case, its axes, its graph and a stage's values
    take (translation.md § 9; models.md § 5.3)."""
    tables, lengths = list(tables), set(lengths)
    out: dict[str, str] = {}
    for chain in read:
        for name in definitions_of(chain, tables, lengths):
            out.setdefault(name, FRAME if name in lengths else ALIAS)
    return dict(sorted(out.items()))


# ------------------------------------------------------------------ what a script can read

#: Why a script cannot read a name under `defs` (translation.md § 9's table, the layout's
#: `[defs.scripts]`): its table is none it reads; a name under `frame` that is no length; a length
#: read as `defs.<name>` where lengths are the frame's; a definition of another dimension than those it
#: reads; a complex one where it reads real numbers alone.
TABLE, NOT_A_LENGTH, IN_METRES, NOT_ITS_DIMENSION, COMPLEX = (
    "table", "not-a-length", "in-metres", "not-its-dimension", "complex")


def refusal(rule: ScriptReads, table: str, *, dimension: Any = None, complex_: bool = False) -> str | None:
    """Why the script whose row of the layout is ``rule`` cannot read a name under ``table`` — the
    person's definitions, `DEFINITIONS`; the frame, `FRAME`; or another of femkit's tables — of a
    definition of ``dimension``, complex where ``complex_``; none where it can: the one rule of where
    each name can be read, which the check words at the line and the list of names reads
    (translation.md §§ 9, 10)."""
    if table not in rule.reads:
        return TABLE
    if table == FRAME:
        if dimension != LENGTH:
            return NOT_A_LENGTH
        return COMPLEX if rule.real and complex_ else None
    if table == DEFINITIONS and rule.dimensions is not None:
        if dimension == LENGTH:
            return IN_METRES
        if dimension is not None and dimension not in [DIMENSIONS[d] for d in rule.dimensions]:
            return NOT_ITS_DIMENSION
    return COMPLEX if table == DEFINITIONS and rule.real and complex_ else None


# ------------------------------------------------------------------ the check of what a script reads

def missing(tree: Any, names: list[str]) -> int | None:
    """Where the chain ``names`` first names nothing in ``tree``, by its index; None where it reaches a
    value, or a table, every name of it there."""
    for i, name in enumerate(names):
        if not isinstance(tree, dict):
            return None                       # past a value: what follows is read of the value itself
        if name not in tree:
            return i
        tree = tree[name]
    return None


def held_to(opened: Opened, found: Script, *, defined: Iterable[str], dimensions: Mapping[str, Any],
            complexes: Iterable[str], known: bool = True,
            named: Iterable[tuple[str, Mapping[str, Any]]] = ()) -> Iterator[Issue]:
    """Each chain ``found`` reads, held to where each name can be read — its row of the layout's
    `[defs.scripts]` — and to what each study it reads names, ``named``, each study's name with its
    names (`defs.tables`), at its line (translation.md § 9): the project's definitions ``defined``, of
    ``dimensions`` and ``complexes``, where ``known`` — the project file loads."""
    tables, rule = opened.layout.defs.tables, found.rule
    defined, complexes, named = sorted(defined), frozenset(complexes), list(named)
    for chain in found.written.every():
        names = chain.split(".")
        first = names[0]
        if first in tables:
            if refusal(rule, first) == TABLE:
                yield _not_here(opened, found, chain, first)
            elif first == FRAME and known:
                for name in [names[1]] if len(names) > 1 else [n for n in defined if dimensions.get(n) == LENGTH]:
                    yield from _frame(opened, found, chain, name, defined, dimensions, complexes)
            elif first != FRAME:
                yield from _named(opened, found, chain, names, named)
        elif refusal(rule, DEFINITIONS) == TABLE:
            yield _not_here(opened, found, chain, DEFINITIONS)
        elif known and first not in defined:
            yield at(opened, found, chain, "no-such-definition",
                     say("{read} names no definition{meant}", read=f"{ALIAS}.{first}",
                         meant=meant(first, defined, shown=lambda n: f"{ALIAS}.{n}")),
                     choices=closest(first, defined), label=first)
        elif known:
            yield from _only_some(opened, found, chain, first, dimensions, complexes)


def _where(opened: Opened, table: str) -> list[str]:
    """The scripts that can read ``table`` under `defs`, by their files, as the layout declares them."""
    return [f for f, r in opened.layout.defs.scripts.items() if table in r.reads]


def _not_here(opened: Opened, found: Script, chain: str, table: str) -> Issue:
    """A name read where its script cannot read it, `read-not-here`, saying where it can be."""
    read_ = f"{ALIAS}.{chain}"
    if table == DEFINITIONS:
        return at(opened, found, chain, "read-not-here",
                  say("{file} cannot read {read}: a definition is read in {scripts}", file=found.held.name,
                      read=read_, scripts=_where(opened, table)))
    return at(opened, found, chain, "read-not-here",
              say("{file} cannot read {read}: {table} is read in {scripts}", file=found.held.name, read=read_,
                  table=f"{ALIAS}.{table}", scripts=_where(opened, table)))


def _frame(opened: Opened, found: Script, chain: str, name: str, defined: list[str],
           dimensions: Mapping[str, Any], complexes: frozenset[str]) -> Iterator[Issue]:
    """`defs.frame.<name>`, or one of the lengths `defs.frame` read whole holds: a length definition, a
    real one where the script reads real numbers alone (the layout's `real`), the one rule of what
    `frame` holds, which its stage is handed by (`definitions_of`); one the project lacks,
    `no-such-definition`; one that is no length, read as `defs.<name>`, or complex where only real
    ones are read, `read-not-here`."""
    if name not in defined:
        yield at(opened, found, chain, "no-such-definition",
                 say("{read} names no definition{meant}", read=f"{ALIAS}.{FRAME}.{name}",
                     meant=meant(name, defined, shown=lambda n: f"{ALIAS}.{FRAME}.{n}")),
                 choices=closest(name, defined), label=name)
    elif (why := refusal(found.rule, FRAME, dimension=dimensions.get(name), complex_=name in complexes)) \
            == NOT_A_LENGTH:
        yield at(opened, found, chain, "read-not-here",
                 say("{read} holds lengths alone, and {name} is no length: read it as {right}",
                     read=f"{ALIAS}.{FRAME}", name=name, right=f"{ALIAS}.{name}"), right=f"{ALIAS}.{name}")
    elif why == COMPLEX:
        yield at(opened, found, chain, "read-not-here",
                 say("{file} reads a real number, and {name} is a complex definition", file=found.held.name,
                     name=name))


def _only_some(opened: Opened, found: Script, chain: str, name: str, dimensions: Mapping[str, Any],
               complexes: frozenset[str]) -> Iterator[Issue]:
    """A definition read as `defs.<name>` where its script reads only some (the layout's `dimensions`
    and `real`): a length, read in the frame's unit as `defs.frame.<name>`; another dimension, or a
    complex number, `read-not-here`."""
    why = refusal(found.rule, DEFINITIONS, dimension=dimensions.get(name), complex_=name in complexes)
    if why == IN_METRES:
        yield at(opened, found, chain, "read-not-here",
                 say("{file} reads a length in its frame's unit: {read} is in metres; read {right}",
                     file=found.held.name, read=f"{ALIAS}.{name}", right=f"{ALIAS}.{FRAME}.{name}"),
                 right=f"{ALIAS}.{FRAME}.{name}")
    elif why == NOT_ITS_DIMENSION:
        yield at(opened, found, chain, "read-not-here",
                 say("{file} reads a length, an angle or a number, and {name} is none of them",
                     file=found.held.name, name=name))
    elif why == COMPLEX:
        yield at(opened, found, chain, "read-not-here",
                 say("{file} reads a real number, and {name} is a complex definition", file=found.held.name,
                     name=name))


def _named(opened: Opened, found: Script, chain: str, names: list[str],
           named: list[tuple[str, Mapping[str, Any]]]) -> Iterator[Issue]:
    """A chain under one of femkit's tables but `frame`, held to the names of each study the script
    reads: a group no component of them promises, `not-promised`; any other name naming nothing,
    `no-such-name`; one finding naming every study where it names nothing."""
    lacking: dict[str, list[str]] = {}
    promised: list[str] = []
    group = None
    for study, tree in named:
        i = missing(tree, names)
        if i is None:
            continue
        grouped = tuple(names[:i]) in GROUPED and names[i] not in tree["groups"]
        if grouped:
            group = names[i]
            promised = promised or list(tree["groups"])
        lacking.setdefault("not-promised" if grouped else "no-such-name", []).append(study)
    read_ = f"{ALIAS}.{chain}"
    for code, studies in lacking.items():
        said = say("the study {studies}", studies=studies) if len(studies) == 1 else \
            say("the studies {studies}", studies=studies)
        if code == "not-promised":
            yield at(opened, found, chain, code,
                     say("{read} names the group {group}, which no component of {said} promises{meant}",
                         read=read_, group=group, said=said, meant=meant(group, promised)),
                     choices=closest(group, promised), label=group)
        else:
            yield at(opened, found, chain, code, say("{read} names nothing in {said}", read=read_, said=said),
                     label=chain)


# ------------------------------------------------------------------ findings

def faults(opened: Opened, found: Script) -> Iterator[Issue]:
    """Each fault the static reader finds in a script and each module of the project's own it imports,
    as a finding (module docstring)."""
    yield from (at_line(opened, found.held, f) for f in found.written.faults)
    held = own(opened)
    for name, written in found.written.within.items():
        yield from (in_zip(held[name], f.line, f.code, f.sentence, f.right) for f in written.faults)


def reserved(opened: Opened) -> Iterator[Issue]:
    """Each module of the project's own zip modules named as a module a run of a script already holds —
    Python's standard library and `HELD` — `reserved-name` at the zip, naming the module (models.md
    § 2): a run would import the module it holds in its place."""
    taken = {*sys.stdlib_module_names, *HELD}
    for module in own(opened).values():
        top = module.name.split(".")[0]
        if top in taken and module.name == top:
            yield in_zip(module, None, "reserved-name",
                         say("the module {module} is named as one every run of a script already holds: name it "
                             "otherwise", module=top))


def in_zip(module: Module, line: int | None, code: str, sentence: Sentence, right: str | None = None) -> Issue:
    """A finding in a module of the project's own: at the zip module holding it, naming the module's
    path inside it, and its line (translation.md § 9)."""
    return Issue(severity="error", code=code, subject=module.zip, file=module.zip, line=line, right=right,
                 sentence=say("{member}: {sentence}", member=module.member, sentence=sentence))


def where(opened: Opened, found: Script, chain: str) -> tuple[Held | Module, int | None]:
    """Where a chain a script reads stands: in the file, at its first line, or in a module of the
    project's own it imports."""
    if chain in found.written.chains:
        return found.held, found.written.chains[chain]
    held = own(opened)
    for name, written in found.written.within.items():
        if chain in written.chains:
            return held[name], written.chains[chain]
    return found.held, None


def at(opened: Opened, found: Script, chain: str, code: str, sentence: Sentence, *, right: str | None = None,
       choices: Iterable[str] = (), label: str | None = None) -> Issue:
    """A finding at the line a chain a script reads stands at (`where`), its subject the file's address,
    or the zip holding the module that reads it."""
    place, line = where(opened, found, chain)
    if isinstance(place, Module):
        return in_zip(place, line, code, sentence, right)
    return Issue(severity="error", code=code, subject=str(Address(place.part.kind, place.part.name, file=place.name)),
                 sentence=sentence, file=place.file, line=line, right=right, choices=tuple(choices),
                 label=label)
