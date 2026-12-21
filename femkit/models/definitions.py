"""A project's definitions (models.md § 3; ADR 0021, amended by ADR 0022): each shared value of a
project, by its name in `project.toml`'s `[definitions]` — its address `project:definitions.<name>`
(projects.md § 5) — a typed number with its unit, written as its value or computed by a function
of the project's `definitions.py`.

- **The table** (`Definition`, which the project file's schema holds): a typed value (`Typed`,
  `femkit/models/typed.py`) — its `type` and its `unit`, the one rule of which is `unit_said`'s —
  and exactly one of `value`, a number of its type — a complex one `[real, imaginary]` — and
  `function`, the function that computes it.
- **`definitions.py`, read without running it** (by the one static reader of a script of the
  person's, `femkit/models/scripts.py`): its top level holds only imports and functions; it imports
  only `project.definitions`, as `defs`, the modules `model_prep` declares it provides, `math` and
  `cmath`, the project's own zip modules, and the modules of femkit's its row of the layout names
  (translation.md § 9); each function's line, whether it takes arguments, each
  `defs.<name>` it reads and each of the file's functions it calls — so each computed definition's
  reads, through every function it calls, give their order and their circles (`declared`). It reads
  the person's definitions alone: a name of femkit's tables under `defs`, `read-not-here`.
- **Resolved** (`declared`, `defined`): every constant in SI, exactly — an angle in degrees
  (core.md § 11) — and the computed ones in their order; for the check frame, every real value at
  hand by name, the computed ones computed where the operation computes them (`defined`).
- **Computed** (`Computing`): femkit's program in `model_prep`,
  `femkit/programs/runners/definitions.py`, as `programs.toml` declares it — its time limit — in the
  environment the run layer's table runs it in, as the registry hands it (`environment`;
  framework.md § 7.1) — run through the one door into it (envs.md § 5), where its state allows its
  use (§ 3.3), handed the document the program defines and its JSON lines read through `persist`,
  once per distinct request: its values kept in femkit's cache by the SHA-256 of what they rest
  on — `definitions.py`, the `[definitions]` table and the sets of constants, and the study they
  are kept for, and each zip module of the project's it imports — so a plan's preview and its apply
  run it once (api.md § 3). Each result is
  recorded as returned, by the one check of a typed value; a case reads it exactly. The program
  writes them through the one store's writer, with their metadata, what they rest on — the study,
  the SHA-256 of `definitions.py`, of each zip module it imports and of the `[definitions]` table —
  and their provenance, never
  compared: the environment that computed them with its install fingerprint, and when (`KeptValues`,
  read by the one reader, `schema.read_record`, core.md § 4).
- **Kept** (`Keeping`): a study's values as `study prep` keeps them, `computed/<study>/definitions.nc`,
  read where what they rest on — the study and the SHA-256s, never the install that computed them
  nor when — is that of now, and never otherwise: a computed value not kept in sync at a point is
  not at hand there, and the point's case waits for `study prep`. So a rebuilt `model_prep` leaves
  them in sync, and only a change to the definitions computes them again (the person, 2026-12-04:
  "kept values recompute only when definitions change").

Its findings, each an `Issue` (core.md § 10):
- at the definition's key, `definitions.<name>`: `bad-name`, a name a function cannot read as
  `defs.<name>`; `reserved-name`, a name femkit gives a table under `defs` (translation.md § 4);
  `value-or-function`, both or neither; `definition-circle`, definitions whose
  functions read each other in a circle; `function-failed`, a function that raised, returned no
  finite number of its type — an `int` a whole number, however written — or ran past the time
  limit — its file and line said;
- at `definitions.<name>.value`: `wrong-type`, a value not of its type, said in plain words — a
  number of its type, its unit written apart, in `unit`;
- at `definitions.<name>.unit`: `bad-unit`, a unit femkit does not read as one, or an `int`'s other
  than `1`;
- at `definitions.<name>.function`: `no-such-function`, a function `definitions.py` lacks — its
  functions the choices;
- at `definitions.py` and its line: `not-python`, a text Python does not read; `top-level`, a
  statement at its top level that is neither an import nor a function; `bad-import`, an import of
  anything else; `defs-not-a-chain`, a use of `defs` that is no chain of names; `takes-arguments`, a
  definition's function that takes any; `no-such-definition`, a `defs.<name>` naming no definition;
  `read-not-here`, a name of femkit's tables under `defs`; `function-failed`, the file failing as it
  is imported;
- the refusal of the one door into `model_prep`, its code and subject (error): a project with a
  computed definition, checked where `model_prep`'s state does not allow its use — `not-allowed`,
  with that state's own next steps, or the lock's `held` while another command holds it (envs.md
  § 2.2).
"""

from __future__ import annotations

import json
import keyword
from dataclasses import dataclass, field
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import Any, Iterable, Literal, Mapping, Protocol

from pydantic import Field

from femkit.core import dirs, persist
from femkit.core.errors import Refusal, Refused
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.schema import Model, closest, meant, read_record
from femkit.core.sentence import Complex, Sentence, count, in_file, lines, number_text, numeral, say, stored, toml_line
from femkit.core.units import Dimension, Quantity, Units
from femkit.definitions import catalogue
from femkit.programs.runners import definitions
from femkit.core.python import Fault, Written
from femkit.programs import store
from femkit.envs import inside
from femkit.envs.state import facts, usable
from femkit.projects import checking, door, state
from femkit.projects.addresses import Address
from femkit.projects.schemas import NOTE, Note
from femkit.models import scripts
from femkit.models import study
from femkit.models.typed import ONE, StoredFile, Typed, unit_said

#: femkit's program that runs a project's `definitions.py`, by its name in `programs.toml`, which
#: declares its time limit; the run layer's table runs it in `model_prep` (models.md § 3; envs.md
#: § 5; jobs.md § 1.3).
DEFINITIONS = "definitions"
#: The file that program writes the values into, a file of the one store (models.md § 3).
VALUES = f"values{store.SUFFIX}"
#: The modules the file of the project's computed definitions' functions may import beside
#: `project.definitions`, its project's own, those `model_prep` declares and the modules of femkit's
#: its row of the layout names (models.md § 3; translation.md § 9).
ALWAYS = ("math", "cmath")
Plain = int | float | complex          # a value as a function reads it, and returns it: in SI


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
CALCULATED_SECTION = "3-write-each-part.md#a-value-you-calculate--definitionspy"


class Definition(Typed):
    """One definition (models.md § 3): a typed value — its number's type and its unit — written as
    its value or computed by its function; and the person's note on it, where they write one
    (web.md § 2.2)."""

    value: Any = Field(default=None, description="its value, in its unit; a `complex` as `[real, imaginary]`; else set "
                                                 "`function`")
    function: str | None = Field(default=None, description="else its function in `definitions.py`, which reads the "
                                                           "others as `defs.<name>`; SI units, angles in degrees",
                                 json_schema_extra={"manual": CALCULATED_SECTION})
    note: Note = None


# ------------------------------------------------------------------ the definitions, resolved

@dataclass(frozen=True)
class Declared:
    """A project's definitions as read and checked before anything runs (models.md § 3): the
    table; each definition's unit's dimension, where it reads; each real constant in SI exactly,
    each complex one as its real and imaginary parts, both exact; the computed ones that can be
    computed, in their order, each with every computed one it reads; `definitions.py` as held and
    as read, and the zip modules of the project's it imports, by their paths; each name with a finding of
    its own, or resting on one; and every finding."""

    table: dict[str, Definition] = field(default_factory=dict)
    dimensions: dict[str, Dimension] = field(default_factory=dict)
    exact: dict[str, Quantity] = field(default_factory=dict)
    complexes: dict[str, Complex] = field(default_factory=dict)     # each complex constant in SI, exactly
    order: tuple[str, ...] = ()
    needs: dict[str, tuple[str, ...]] = field(default_factory=dict)
    reads: dict[str, tuple[str, ...]] = field(default_factory=dict)     # every definition a computed one reads
    held: door.Held | None = None
    written: Written | None = None
    zips: dict[str, str] = field(default_factory=dict)      # each zip module it imports, by its path: its SHA-256
    broken: frozenset[str] = frozenset()
    issues: tuple[Issue, ...] = ()
    units: Units | None = None              # the unit table, each value handed as a function reads it by

    @property
    def whole(self) -> frozenset[str]:
        """Each definition declared an `int`: what a script is handed as a whole number, `constants` as
        a function reads it (translation.md § 9)."""
        return frozenset(n for n, t in self.table.items() if t.type == "int")

    def constants(self, at: Mapping[str, Quantity] | None = None) -> dict[str, Plain]:
        """A set of the constants as a function reads them, each a plain number of its type in
        SI: as written, but each ``at`` gives — a point's — in its place."""
        given = {**self.exact, **(at or {})}
        out: dict[str, Plain] = {n: (int(q.value) if n in self.whole else self.units.nearest(q, self.units.si(q.dimension)))
                                 for n, q in given.items() if n in self.table and n not in self.broken}
        out |= {n: complex(*(self.units.nearest(Quantity(x, self.dimensions[n]), self.units.si(self.dimensions[n]))
                             for x in (c.re, c.im))) for n, c in self.complexes.items()}
        return dict(sorted(out.items()))


def project_file(opened: door.Opened) -> Any:
    """The project file as loaded; None where it does not load."""
    part = opened.parts.get(opened.layout.project_kind)
    return part.data if part is not None else None


def held(opened: door.Opened) -> door.Held | None:
    """`definitions.py` as the project opened holds it — the one file the layout declares the
    project file may hold at the project's top (projects.md §§ 2, 4); None where it is not there."""
    return opened.held_by(Address(opened.layout.project_kind, None)).get(opened.layout.script(opened.layout.project_kind))


def environment(ctx: Context) -> str:
    """The environment a project's `definitions.py` runs in: where the run layer's table runs prep's
    definitions program, `model_prep`, as the run layer answers it through the registry (`checking.scripts`;
    models.md § 3; jobs.md § 1.3; framework.md § 7.1)."""
    return checking.scripts().definitions(ctx)


def provided(ctx: Context) -> list[str]:
    """The modules `model_prep` provides, as its declaration lists them: what `definitions.py`
    may import beside `project.definitions`, `math`, `cmath` and the modules of femkit's its row of
    the layout names."""
    return list(catalogue.environments(ctx)[environment(ctx)].provides.modules)


def declared(opened: door.Opened, ctx: Context) -> Declared:
    """The project's definitions read and checked before anything runs (models.md § 3), once per
    invocation for ``opened``."""
    return ctx.cached(f"definitions {id(opened)}", lambda: _declared(opened, ctx))


def _declared(opened: door.Opened, ctx: Context) -> Declared:
    units = catalogue.units(ctx)
    data = project_file(opened)
    table: dict[str, Definition] = dict(data.definitions) if data is not None else {}
    kind = opened.layout.project_kind
    found: list[Issue] = []
    broken: set[str] = set()

    def at(name: str, *keys: str) -> Address:
        return Address(kind, None, (*opened.layout.objects[checking.DEFINITION].keys, name, *keys))

    def finding(name: str, *keys: str, code: str, sentence: Sentence, right: Any = None, choices: Iterable[Any] = ()
                ) -> None:
        found.append(door.finding(opened, at(name, *keys), code=code, sentence=sentence,
                                  right=None if right is None else toml_line(right),
                                  choices=[toml_line(c) for c in choices]))
        broken.add(name)

    dimensions: dict[str, Dimension] = {}
    exact: dict[str, Quantity] = {}
    complexes: dict[str, Complex] = {}
    tables = opened.layout.defs.tables
    for name, d in table.items():
        if name in tables:
            finding(name, code="reserved-name",
                    sentence=say("{name} is a name femkit gives under {defs}: {read} is its table, never a "
                                 "definition; give the definition another name", name=name, defs=scripts.ALIAS,
                                 read=f"{scripts.ALIAS}.{name}"))
        if not name.isidentifier() or keyword.iskeyword(name):
            finding(name, code="bad-name", sentence=say("{name} cannot be read as {read}: use letters, digits and "
                                                        "{mark}, not starting with a digit, and no Python keyword",
                                                        name=name, read=f"{scripts.ALIAS}.{name}", mark="_"))
        if (d.value is None) == (d.function is None):
            finding(name, code="value-or-function",
                    sentence=say("{name} sets {which} of {value} and {function}: set one of them", name=name,
                                 which=say("both" if d.value is not None else "neither"), value="value",
                                 function="function"))
        said = unit_said(units, d, name)
        if said.problem is not None:
            finding(name, "unit", code="bad-unit", right=said.right, sentence=said.problem)
        if said.dimension is None:
            continue
        dimensions[name] = said.dimension
        one = units.unit(d.unit)
        if d.value is None:
            continue
        held_value = _typed(d)
        if held_value is None:
            finding(name, "value", code="wrong-type",
                    sentence=say("{name}'s value is {value}, not {type}; write its unit apart, in {unit}", name=name,
                                 value=in_file(d.value), type=Sentence.plain(_TYPES[d.type]), unit="unit"))
        elif name not in broken:
            if d.type == "complex":
                complexes[name] = units.in_si(held_value, d.unit)
            else:
                exact[name] = Quantity(units.in_si(held_value, d.unit), one.dimension)
    held_file = held(opened)
    part = opened.parts.get(str(Address(kind, None)))
    read = scripts.read(opened, part, modules=provided(ctx), always=ALWAYS) if part is not None and held_file \
        else None
    script = read.written if read is not None else None
    if read is not None:
        found += list(scripts.faults(opened, read))
    functions = script.functions if script is not None else {}
    runs = script is not None and not script.faults and not any(w.faults for w in script.within.values())
                                                           # a file with a fault runs nothing
    for name, d in table.items():
        if d.function is None or d.value is not None:
            continue
        if not runs:
            broken.add(name)
        if d.function not in functions:
            finding(name, "function", code="no-such-function", choices=closest(d.function, sorted(functions)),
                    sentence=say("{file} holds no function {function}{meant}", file=held_file.name if held_file
                                 else opened.layout.script(opened.layout.project_kind), function=d.function, meant=meant(d.function, functions)))
        elif functions[d.function].takes:
            found.append(checking.at_line(opened, held_file, Fault(functions[d.function].line, "takes-arguments",
                                                          say("{function}, which computes {name}, takes no arguments: "
                                                              "it reads definitions as {read}", function=d.function,
                                                              name=name, read=f"{scripts.ALIAS}.<name>"))))
            broken.add(name)
    if read is not None:                    # each chain held to its row of `[defs.scripts]`, as every script's
        found += list(scripts.held_to(opened, read, defined=table, dimensions=dimensions,
                                     complexes=[n for n, d in table.items() if d.type == "complex"]))
    reads = {n: list(dict.fromkeys(r.split(".")[0] for r in script.reads(d.function))) for n, d in table.items()
             if d.function is not None and d.value is None and script is not None and d.function in functions}
    broken |= {n for n, r in reads.items() if set(r) - set(table)}     # it reads what no definition is
    order, circles = _ordered(reads)
    for circle in circles:
        finding(circle[0], code="definition-circle",
                sentence=say("the definitions {circle} are computed from each other in a circle",
                             circle=lines((say("{name}", name=n) for n in circle), " → ")))
    resting = {n for n in order if set(_all(reads, n)) & broken} | broken
    return Declared(table=table, dimensions=dimensions, exact=exact, complexes=complexes, units=units,
                    order=tuple(n for n in order if n not in resting),
                    needs={n: tuple(r for r in _all(reads, n) if r in reads) for n in order},
                    reads={n: tuple(_all(reads, n)) for n in reads},
                    held=held_file, written=script, broken=frozenset(resting), issues=tuple(found),
                    zips={z: opened.sha256[z] for z in scripts.zips(opened, part)}
                    if read is not None else {})


def _typed(d: Definition) -> Any:
    """A written value as its type holds it, exactly — an `int` a whole number, `4` or `4.0`; a
    `float` a finite number, a whole one among them; a `complex` a pair of them — or None where it
    is not one: a text, a truth value, TOML's `inf` or `nan`, a list where one number belongs."""
    def real(v: Any) -> Fraction | None:
        return Fraction(v) if isinstance(v, (int, Decimal)) and not isinstance(v, bool) else None
    if d.type == "int":
        whole = real(d.value)
        return whole if whole is not None and whole.denominator == 1 else None
    if d.type == "float":
        return real(d.value)
    if isinstance(d.value, list) and len(d.value) == 2 and None not in (pair := [real(v) for v in d.value]):
        return Complex(*pair)
    return None


#: What a value of each type is, as a finding says it (models.md § 3).
_TYPES = {"int": "a whole number (`int`)", "float": "a real number (`float`)",
          "complex": "a pair `[real, imaginary]` (`complex`)"}


def _all(reads: Mapping[str, list[str]], name: str) -> list[str]:
    """Every definition ``name``'s function reads, through every computed one it reads."""
    out, walking = [], list(reads.get(name, []))
    while walking:
        now = walking.pop(0)
        if now not in out:
            out.append(now)
            walking += reads.get(now, [])
    return out


def _ordered(reads: Mapping[str, list[str]]) -> tuple[list[str], list[list[str]]]:
    """The computed definitions in the order their reads give — each after every computed one it
    reads, else as the table writes them — and each circle, from where it was met back to it."""
    order: list[str] = []
    circles: list[list[str]] = []
    walking: list[str] = []
    stuck: set[str] = set()

    def visit(name: str) -> None:
        if name in order or name in stuck:
            return
        if name in walking:
            circle = [*walking[walking.index(name):], name]
            circles.append(circle)
            stuck.update(circle)
            return
        walking.append(name)
        for used in reads[name]:
            if used in reads:
                visit(used)
        walking.pop()
        if name not in stuck and not any(u in stuck for u in reads[name]):
            order.append(name)
        else:
            stuck.add(name)

    for name in reads:
        visit(name)
    return order, circles


def defined(opened: door.Opened, ctx: Context, *, compute: bool) -> checking.Defined:
    """The project's definitions as the check frame holds them (projects.md § 6; models.md § 3):
    every real constant, and — with ``compute``, as `project check` and `study prep` compute them —
    every computed one as its function returns it for the constants as written, each failure a
    finding at its definition's key, its file and line said; `model_prep` not installed, a finding
    naming its install. Without, a computed one is not at hand: no other reader runs a function
    (models.md § 3)."""
    d = declared(opened, ctx)
    values = dict(d.exact)
    issues = list(d.issues)
    axes = axis_functions(opened, d)
    found_axes: dict[str, tuple] = {}
    failed_axes: dict[str, tuple] = {}
    if compute and (d.order or axes):
        try:
            ran = Computing(ctx, opened, d, axes={f: f for f in axes}).run([d.constants()])
        except Refusal as exc:   # model_prep may not be used here, or no manager enters it: a finding
            issues.append(Issue.of(exc, "error"))
        else:
            issues += ran.findings(opened, d)
            if ran.values:
                values |= quantities(d, ran.values[0])
            found_axes = {f: tuple(v) for f, v in ran.axes.items()}
            failed_axes = {f["axis"]: (f["line"], Sentence.of(f["reason"])) for f in ran.failures if f.get("axis")}
    real = {n for n, t in d.table.items() if t.type != "complex"}
    functions = {name: f.takes for name, f in d.written.functions.items()} if d.written is not None else {}
    return checking.Defined(values=values, dimensions=dict(d.dimensions), unresolved=frozenset(real - set(values)),
                   complex=frozenset(set(d.table) - real), whole=d.whole,
                   issues=tuple(issues), functions=functions,
                   reads=dict(d.reads), axes=found_axes, axis_failures=failed_axes)


def axis_functions(opened: door.Opened, d: Declared) -> list[str]:
    """Every function of `definitions.py` an axis of a study names that can run (models.md §§ 3,
    5.1): one the file holds, taking no arguments, in a file with no fault — each once, in the
    studies' order; what each study's check says of the others."""
    if d.written is None or d.written.faults:
        return []
    kind = opened.layout.kind_of(study.KEY)
    found = [axis.function for part in sorted(opened.parts.values(), key=lambda p: p.file)
             if part.address.kind == kind and part.data is not None for axis in part.data.axes.values()
             if axis.function is not None]
    return [f for f in dict.fromkeys(found) if f in d.written.functions and not d.written.functions[f].takes]


def study_axes(opened: door.Opened, d: Declared, name: str) -> dict[str, str]:
    """Each axis of the study ``name`` whose function computes its values, by its address, with that
    function, where it can run (`axis_functions`): what its kept values rest on beside the
    definitions (models.md § 3)."""
    part = opened.parts.get(str(Address(opened.layout.kind_of(study.KEY), name)))
    can = set(axis_functions(opened, d))
    return {key: axis.function for key, axis in (part.data.axes.items() if part is not None and part.data else ())
            if axis.function in can}


def quantities(d: Declared, values: Mapping[str, Plain]) -> dict[str, Quantity]:
    """Each computed real definition's value, as its function returned it, in SI, read exactly by the
    one rule of a number the store holds, its shortest decimal — a value computed as `0.1` reads as a
    written `0.1` does (models.md § 3; core.md § 12, `stored`)."""
    return {n: Quantity(stored(v), d.dimensions[n]) for n, v in values.items()
            if n in d.order and d.table[n].type != "complex" and n in d.dimensions}


def shown(units: Units, d: Declared, name: str, value: Plain | Fraction | Complex) -> str:
    """A definition's value as a person reads it, in the unit it was declared in (models.md § 3,
    "Shown to a person"): its value in SI — a number as a function reads it, read exactly by the one
    rule of a stored number, or an exact one — converted, then written by the one writer of a number,
    `5 nm`, a complex one `1.5 - 0.25i V` (core.md § 12, `number_text`)."""
    unit = d.table[name].unit
    one = units.unit(unit)
    held = value if isinstance(value, (Fraction, Complex)) else stored(value)
    if isinstance(held, Complex):
        return number_text(Complex(held.re / one.value, held.im / one.value), unit)
    return units.shown(Quantity(held, one.dimension), (unit,))


# ------------------------------------------------------------------ computed in model_prep

class Values(Protocol):
    """Where a study's computed values come from, for each point's set of constants: computed
    (`Computing`), or kept (`Keeping`) — each set's values, every constant and computed definition
    by name, or None where they are not at hand; each computed axis's values, by its address, None
    where they are not at hand (models.md § 3); the project's definitions as declared, ``d``."""

    d: Declared

    def at(self, sets: list[dict[str, Plain]]) -> list[dict[str, Plain] | None]: ...

    def axis(self, key: str) -> list[Plain] | None: ...


def digest(d: Declared) -> str:
    """The SHA-256 of the `[definitions]` table, as the project file writes it (models.md § 3) —
    each definition's note left out, the person's words, which no value rests on (web.md § 2.2)."""
    return persist.canonical_sha256({n: t.model_dump(mode="json", exclude={NOTE}) for n, t in d.table.items()})


def fingerprint(ctx: Context) -> str | None:
    """`model_prep`'s install fingerprint, as its manifest records the install — None where it has
    none (envs.md §§ 6.1, 4.3): never read from its state, so one another command holds — a validate
    — is the install it is."""
    f = facts(ctx, environment(ctx))
    return f.manifest.install_fingerprint if f.manifest is not None else None


def attributes(ctx: Context, d: Declared, name: str | None, axes: Mapping[str, str] | None = None) -> RestsOn:
    """What a study's values rest on now, as their file's attributes say it (models.md § 3): the
    study they are kept for, ``name`` — none for `project check`'s, which keeps nothing — its axes'
    functions, each axis by its address, ``axes``; and the SHA-256 of `definitions.py`, the script
    that computes them, of each zip module of the project's it imports, and of the `[definitions]`
    table."""
    return RestsOn(study=name or "", axes=json.dumps(dict(axes or {}), sort_keys=True),
                   script_sha256=d.held.sha256 if d.held is not None else "",
                   modules_sha256=persist.canonical_sha256(d.zips) if d.zips else "",
                   definitions_sha256=digest(d))


def provenance(ctx: Context) -> dict[str, str]:
    """Where a run of the program computes values, as their file records it beside what they rest
    on and never compares (models.md § 3): `model_prep` by its name, with its install fingerprint."""
    return {"environment": environment(ctx), "fingerprint": fingerprint(ctx) or ""}


def described(opened: door.Opened, name: str) -> str:
    """What a definition is, as its file says it (models.md § 3): the comment above its table, else
    its name — the `long_name` its kept values carry."""
    part = opened.parts.get(opened.layout.project_kind)
    found = door.comment(opened, part, (*opened.layout.objects[checking.DEFINITION].keys, name)) if part is not None else None
    return found or name


class RestsOn(Model):
    """What a file of kept values rests on (models.md § 3): the values are in sync where all of it
    is that of now — the definitions alone, never the install that computed them."""

    study: str = Field(description="the study it is kept for; none for a run that keeps nothing")
    axes: str = Field(description="its axes' functions, each axis by its address, as JSON")
    script_sha256: str = Field(description="the SHA-256 of `definitions.py`, the script that computed it")
    modules_sha256: str = Field(default="", description="the SHA-256 of the zip modules of the project's "
                                "`definitions.py` imports, each by its path, as canonical JSON; none where it "
                                "imports none")
    definitions_sha256: str = Field(description="the SHA-256 of the project file's `[definitions]` table")


class KeptAttributes(RestsOn):
    """What a file of kept values says of itself (models.md § 3): its shape, what it rests on, and
    its provenance — the environment that computed its values, with its install fingerprint, and
    when — never compared."""

    environment: str = Field(description="the environment its script ran in: provenance alone, never compared")
    fingerprint: str = Field(description="that environment's install fingerprint: provenance alone, never compared")

    schema_: Literal[definitions.SHAPE] = Field(alias=store.SCHEMA,
                                            description="the shape of the file, raised when it changes",
                                            json_schema_extra={"doc": "models.md § 2"})
    created: str = Field(alias=definitions.CREATED, description="when its values were computed, UTC: provenance alone, "
                                                            "never compared")


class KeptValues(StoredFile):
    """A file of a project's computed definitions' values — `computed/<study>/definitions.nc`, or a
    run's in femkit's cache — read by the one reader (`schema.read_record`, core.md § 4), on the one
    typed model of a stored variable (models.md § 3): each definition, constant or computed, along
    `set`, and each computed axis along a dimension of its own, by its address."""

    attributes: KeptAttributes = Field(description="its shape and provenance")

    def entries(self) -> list[dict[str, Plain]]:
        """Each set's values, every definition by its name as a plain number of its type."""
        along = {name: v for name, v in self.variables.items() if v.dimensions == [definitions.DIMENSION]}
        n = len(next(iter(along.values())).values) if along else 0
        return [{name: v.values[i] for name, v in along.items()} for i in range(n)]

    def axes(self) -> dict[str, list[Plain]]:
        """Each computed axis's values, by its address, as its function returned them, in SI."""
        return {name: list(v.values) for name, v in self.variables.items() if v.dimensions != [definitions.DIMENSION]}

    def rests_on(self) -> RestsOn:
        """What it is kept for and rests on, of its attributes; never when its values were computed,
        provenance alone (models.md § 3): values computed earlier, kept in femkit's cache, are in
        sync as new ones are."""
        return RestsOn.model_validate(self.attributes.model_dump(include=set(RestsOn.model_fields)))

    def digest(self) -> str:
        """Its digest as it is compared (`kept_digest`)."""
        return kept_digest(self.entries(), self.rests_on(), self.axes())


def kept_digest(values: list[dict[str, Plain]], rests_on: RestsOn, axes: Mapping[str, list] | None = None) -> str:
    """The one digest of a study's kept values as they are compared (models.md § 3): each set's
    values, a `complex` as `[real, imaginary]`, each computed axis's values, and what they rest on —
    never when they were computed, nor their file's bytes."""
    return persist.canonical_sha256({"values": [_plain(s) for s in values], "axes": dict(axes or {}),
                                     "rests_on": rests_on.model_dump()})


@dataclass(frozen=True)
class Ran:
    """What a run gave, or the cache held: each set's values — every constant and every computed
    definition, a plain number of its type in SI — and the file in femkit's cache holding them; or
    each failure, as the program says it."""

    values: list[dict[str, Plain]] = field(default_factory=list)
    file: Path | None = None
    failures: list[dict[str, Any]] = field(default_factory=list)
    axes: dict[str, list[Plain]] = field(default_factory=dict)      # each computed axis's values, by its key

    def findings(self, opened: door.Opened, d: Declared, points: list[Sentence] | None = None) -> list[Issue]:
        """Each failure as a finding (models.md § 3): at its definition's key, its file and line
        said, and, given ``points`` — each set as a person names it — the point it failed at; one
        failing as the file is imported, at the file and its line. Each failure's reason is the
        sentence the program wrote, its template and its values, read back whole (core.md § 12)."""
        out = []
        for f in self.failures:
            reason = Sentence.of(f["reason"])
            if f.get("axis"):
                continue                     # an axis's function: its study's check says it, at its key
            if f["definition"] is None:
                out.append(checking.at_line(opened, d.held, Fault(f["line"], "function-failed",
                                                         say("{file} {reason}", file=d.held.name if d.held
                                                             else opened.layout.script(opened.layout.project_kind), reason=reason))))
                continue
            name = f["definition"]
            where = say(" at {point}", point=points[f["point"]]) if points and f.get("point") is not None else say("")
            line = say(", line {line}", line=numeral(f["line"])) if f.get("line") else say("")
            out.append(door.finding(opened, Address(opened.layout.project_kind, None,
                                                    (*opened.layout.objects[checking.DEFINITION].keys, name)),
                                    code="function-failed",
                                    sentence=say("{function}, which computes {name}, {reason}{where} ({file}{line})",
                                                 function=d.table[name].function, name=name, reason=reason,
                                                 where=where, file=d.held.file if d.held else opened.layout.script(opened.layout.project_kind),
                                                 line=line)))
        return out


@dataclass
class Computing:
    """A project's computed definitions computed in `model_prep` by femkit's program there
    (models.md § 3), each distinct request once, kept in femkit's cache."""

    ctx: Context
    opened: door.Opened
    d: Declared
    ran: Ran | None = None      # the last run `at` asked for: what a study keeps (models.md § 3)
    study: str | None = field(default=None, kw_only=True)   # the study its values are kept for, if any
    axes: dict[str, str] = field(default_factory=dict, kw_only=True)   # each axis whose function it runs, by
    #   its key — its study's, by its address — with that function (models.md § 3)
    units: dict[str, str] = field(default_factory=dict, kw_only=True)  # each such axis's SI unit, by its key
    known: dict[str, list[Plain]] = field(default_factory=dict, kw_only=True)   # each such axis's values as the
    #   check ran them, by its key: what its cases' points are formed from before any point is (models.md § 3)

    def document(self, sets: list[dict[str, Plain]]) -> dict:
        """What the program is handed, in the shape it defines (`definitions.document`): each
        definition, the order, the sets, each axis whose function it runs, the constants as written
        it runs them at, and what its values rest on."""
        units = catalogue.units(self.ctx)
        written = self.d.written
        each_definition = {}
        for name, t in self.d.table.items():
            if name in self.d.broken or name not in self.d.dimensions:
                continue
            entry: dict[str, Any] = {"type": t.type, "attributes": {
                store.UNITS: units.coherent(t.unit, self.d.dimensions[name]), store.DECLARED_UNIT: t.unit,
                store.LONG_NAME: described(self.opened, name)}}
            if name in self.d.order:
                entry |= {"function": t.function, "line": written.functions[t.function].line,
                         "needs": list(self.d.needs[name])}
            each_definition[name] = entry
        axes = {key: {"function": f, "line": written.functions[f].line,
                      "attributes": {store.UNITS: self.units.get(key, ONE), store.DECLARED_UNIT: self.units.get(key, ONE),
                                     store.LONG_NAME: key},
                      "needs": [n for n in dict.fromkeys(r for read in written.reads(f)
                                                         for r in (read, *self.d.reads.get(read, ())))
                                if n in self.d.order]}
                for key, f in self.axes.items()}
        return definitions.document(self.d.held.name, each_definition, list(self.d.order),
                                [_plain(s) for s in sets],
                                attributes(self.ctx, self.d, self.study, self.axes).model_dump(),
                                axes=axes, written=_plain(self.d.constants()))

    def run(self, sets: list[dict[str, Plain]]) -> Ran:
        """The values at each of ``sets`` (models.md § 3): from femkit's cache where a run of the
        same request kept them — `model_prep` never asked, as kept values are computed again only when
        what they rest on changes — else from a run of the program in `model_prep`, through the one
        door into it, within its declared time limit (envs.md § 5). Refused, to compute them, where
        `model_prep`'s state does not allow its use, with that state's own next steps (envs.md § 2.2)."""
        document = self.document(sets)
        key = persist.canonical_sha256(document)
        kept = dirs.folder("definitions") / f"{key}{store.SUFFIX}"
        return self.ctx.cached(f"definitions run {key}", lambda: self._ran(document, kept))

    def _ran(self, document: dict, kept: Path) -> Ran:
        """A run's values: as femkit's cache keeps them by what they rest on, or computed where
        `model_prep`'s state allows its use, the file handed the run's provenance beside what they rest
        on (`provenance`)."""
        held = read_record(kept, KeptValues)
        if held.reads:
            return Ran(values=held.value.entries(), file=kept, axes=held.value.axes())
        usable(self.ctx, environment(self.ctx), "the project's computed definitions")
        work = kept.with_suffix(".work")
        persist.remove(work)
        handed = {**document, "attributes": {**document["attributes"], **provenance(self.ctx)}}
        persist.write_folder(work, {self.d.held.name: self.d.held.data,
                                    "document.json": persist.json_text(handed).encode("utf-8"),
                                    **scripts.carried(self.opened, self.d.zips)})
        declared, running = inside.program(self.ctx, DEFINITIONS), environment(self.ctx)
        where = inside.entered(self.ctx, running)
        result = where.run(where.program(declared, "document.json", VALUES), declared=declared, cwd=work,
                           log=work / "definitions.log")
        said = [line for line in (_json(t) for t in result.stdout.splitlines()) if line is not None]
        if result.timed_out:
            last = next((s for s in reversed(said) if definitions.COMPUTING in s), None)
            persist.remove(work)
            return Ran(failures=[{"definition": last[definitions.COMPUTING] if last else None,
                                  "point": last[definitions.POINT] if last else None, "line": None,
                                  "reason": say("did not return within {limit}, the time limit of femkit's "
                                                "program in {environment}", limit=number_text(declared.timeout, "s"),
                                                environment=running).data()}])
        failures = next((s[definitions.FAILURES] for s in reversed(said) if definitions.FAILURES in s), None)
        if failures is None or (result.ok and failures):
            raise RuntimeError(f"femkit's program in {running} ended with {result.returncode} and said "
                               f"nothing of its definitions: its log is {work / 'definitions.log'}")
        if failures:
            persist.remove(work)
            return Ran(failures=list(failures))
        persist.move(work / VALUES, kept)
        persist.remove(work)
        held = read_record(kept, KeptValues)
        if not held.reads:
            raise RuntimeError(f"femkit's program in {running} wrote values that do not read: "
                               f"{held.problem}")
        return Ran(values=held.value.entries(), file=kept, axes=held.value.axes())

    def at(self, sets: list[dict[str, Plain]]) -> list[dict[str, Plain] | None]:
        """Each set's values, every set computed in one run; refused, `has-findings`, at the first
        definition that failed, its file and line said (workflow.md § 7). With no computed
        definition and no axis whose function it runs, each set as it is: nothing runs."""
        if not self.d.order and not self.axes:
            return [dict(s) for s in sets]
        ran = self.ran = self.run(_distinct(sets))
        if ran.failures:   # every finding it rests on carried, shown before its sentence (core.md § 9)
            found = ran.findings(self.opened, self.d, [_point(self.d, s) for s in _distinct(sets)])
            raise Refused(say("{count} failed", count=say(count(len(found), "computed definition"))),
                          tuple(state.checking(self.ctx, self.opened.project.root, self.opened.layout,
                                                    self.opened.project, self.opened)),
                          code="has-findings", subject=found[0].subject, issues=found)
        by_set = {_key(self.d, v): v for v in ran.values}
        return [by_set.get(_key(self.d, s)) for s in sets]

    def axis(self, key: str) -> list[Plain] | None:
        """A computed axis's values, as the check ran its function (models.md § 3)."""
        return self.known.get(key)


def _json(text: str) -> dict | None:
    """One line the program says, a JSON object, read through `persist`; None for any other line of
    its log."""
    try:
        found = persist.json_value(text)
    except ValueError:
        return None
    return found if isinstance(found, dict) else None


def _distinct(sets: list[dict[str, Plain]]) -> list[dict[str, Plain]]:
    """Each distinct set, in the order they first come."""
    out: dict[str, dict[str, Plain]] = {}
    for s in sets:
        out.setdefault(persist.canonical_sha256(_plain(s)), s)
    return list(out.values())


def _plain(s: Mapping[str, Plain]) -> dict:
    return {n: [v.real, v.imag] if isinstance(v, complex) else v for n, v in s.items()}


def _key(d: Declared, values: Mapping[str, Plain]) -> str:
    """A set of the constants as a key: each constant's value, the computed ones left out."""
    return persist.canonical_sha256(_plain({n: v for n, v in values.items() if n not in d.order and n in d.table}))


def _point(d: Declared, values: Mapping[str, Plain]) -> Sentence:
    """A set of the constants as a person names it, each differing from its written value, a
    sentence's part."""
    constants = d.constants()
    differs = {n: v for n, v in values.items() if n in constants and constants[n] != v}
    return lines((say("{name} = {value} in SI", name=n, value=v) for n, v in differs.items()), ", ") \
        if differs else say("the constants as written")


# ------------------------------------------------------------------ kept by `study prep`

@dataclass
class Keeping:
    """A study's computed values as `study prep` keeps them (models.md § 3): each set's, where its
    file's SHA-256s are those of now — whatever install computed them; none otherwise — never a
    value used silently."""

    ctx: Context
    opened: door.Opened
    d: Declared
    study: str

    def kept(self) -> KeptValues | None:
        """The study's kept values, where they read and are in sync — kept for this study, its axes'
        functions those of now, resting on the script and the table of now; None otherwise."""
        held = door.read_record(self.opened, door.definitions_file(self.opened, self.study), KeptValues)
        if not held.reads:
            return None
        now = attributes(self.ctx, self.d, self.study, study_axes(self.opened, self.d, self.study))
        return held.value if held.value.rests_on() == now else None

    def entries(self) -> list[dict[str, Plain]] | None:
        """The kept values, each set's; None where there are none, they do not read, or they are not
        in sync."""
        held = self.kept()
        return held.entries() if held is not None else None

    def at(self, sets: list[dict[str, Plain]]) -> list[dict[str, Plain] | None]:
        """Each set's values as kept in sync; None for a set they do not hold. With no computed
        definition, each set as it is: nothing is kept for them."""
        if not self.d.order:
            return [dict(s) for s in sets]
        entries = self.entries() or []
        by_set = {_key(self.d, v): v for v in entries}
        return [by_set.get(_key(self.d, s)) for s in sets]

    def axis(self, key: str) -> list[Plain] | None:
        """A computed axis's values as kept in sync, by its address; None where they are not."""
        held = self.kept()
        return held.axes().get(key) if held is not None else None

