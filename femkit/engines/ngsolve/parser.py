"""NGSolve's parser (models.md § 9.1; ADR 0027 decision 22; ADR 0035): the one module that knows
NGSolve's formats, by the one API of `femkit/engines/parsing.py`.

- `write(handed)` — a case's structure to the form of its tables, `tables.toml`, which femkit's main
  loop for NGSolve reads (`solve/main.py`): each section at the level NGSolve's definition declares
  it, placed for the case's step, its physics and each group by the tables' layout
  (`solve/tables.py`), each value spelled as the tables spell it. Each condition, source, material
  property and constant goes under its row's keyword in its row's section of NGSolve's definition's
  translation table, its row's sign applied; the dimension's meaning, the step's kind and the
  element under their rows' keywords, each in NGSolve's own word; the element's degree under the
  layout's key; a direct solve's solver, the declared default, where its row says. A condition kind
  with no parameter is its group's `natural` section alone, naming the group in its heading, as the
  weak form holds it with no term of its own. Each group is named in the heading of each section of
  it, its origin above. A condition goes on a face alone, and a material property or a source over
  a body alone, as femkit's library applies them (`ON`); one elsewhere is refused by name, as is
  anything stated on a group the engine's mesh does not keep, one with no row, an iterative solve,
  which the library does not build, and a physics named as a key of its step. It converts nothing
  and names no origin. Its command runs femkit's main loop on the tables, the run's messages its
  last argument.
- `status(run)` — the run's messages, which femkit's main loop and library wrote through the
  reporting module, to the run-status record: each step with its seconds; each value used, by its
  section and key; each solve's norm, iterations and convergence where they were reported; the
  run's error as its reason. A run whose messages never reach their end failed, stopped before it.
- `read(source)` — the nodes the main loop exported, `nodes.npz`, to `form/nodes`: each node's
  coordinates and the formulation's field, by its declared name, and each handed group's nodes from
  the export's `in_<region>` arrays, each group's regions as the engine's mesh report names them.
  NumPy and xarray, which the environment its read runs in provides (`postprocess`), are imported in
  it.

Standard library only at import.
"""

from __future__ import annotations

import sys

if __package__:                              # femkit's own process
    from femkit.core.sentence import Sentence, one_of, say
    from femkit.engines import form, parsing, reporting
    from femkit.engines.ngsolve.solve import tables
    from femkit.engines.stages import documents
else:                                        # in a stage's job, beside it
    import documents
    import form
    import parsing
    import reporting
    import tables
    from sentence import Sentence, one_of, say

#: The tables' file, the one file of NGSolve's input, its comment marker and the indent of an entry.
INPUT, COMMENT, INDENT = "tables.toml", "#", ""
#: The artifact type of the nodes the main loop exports.
NODES = "solve/ngsolve-npz"
#: The command that runs the solve: femkit's main loop on the tables, its messages its last argument
#: (models.md § 9.1), each placeholder filled when its folder is written.
COMMAND = ("{python}", "{solve}", INPUT, "{messages}")
#: Where femkit's library applies what each kind of statement on a group states — `fixed` and
#: `fluxes` on a face, `coefficient` and `sources` over a body (models.md § 9.1) — by the handle's
#: first word.
ON = {"condition": "boundary", "material": "body", "source": "body"}
#: The default that names a direct solve's solver, NGSolve's own name of its inverse.
DIRECT = "direct_method"


def _heading(handed: form.Handed, section: str, group: str | None = None) -> str:
    """The heading of ``section`` of the handed case's step and physics, and of ``group``'s, as the
    layout places it."""
    return tables.heading(section, handed.step_name, handed.physics_name, group)


class _Tables:
    """The tables being written: each section's entries, by its section and its group, and the
    handles its heading spells; its parameters rows and what it refuses."""

    def __init__(self, handed: form.Handed) -> None:
        self.handed = handed
        self.entries: dict[tuple[str, str | None], list[form.Entry]] = {}
        self.named: dict[tuple[str, str | None], tuple[str, ...]] = {}
        self.keys: dict[tuple[str, str | None], set[str]] = {}
        self.rows: list[form.Row] = []
        self.refused: list[tuple[str, Sentence]] = []

    def at(self, section: str, group: form.Group | None) -> tuple[str, str | None]:
        """Where a line of ``section`` goes: of ``group`` where the section lies at a group."""
        return section, group.name if group is not None and self.handed.sections.get(section) == "group" else None

    def section(self, section: str, group: form.Group | None = None) -> None:
        """The section ``section`` held, of ``group`` where it lies at a group, its name in the
        heading."""
        at = self.at(section, group)
        self.entries.setdefault(at, [])
        if at[1] is not None:
            self.named[at] = (group.value.handle,)

    def put(self, section: str, key: str, spelled: str, handles: tuple[str, ...], group: form.Group | None = None,
            row: form.Value | None = None, default: str | None = None) -> None:
        """The line `key = spelled` in ``section``, spelling ``handles``, with the parameters row of
        ``row`` where one is named; a second line of the same key in a section refused by name."""
        at = self.at(section, group)
        if key in self.keys.setdefault(at, set()):
            self.refused += [(h, say("two values of {key} in {section}: the tables hold one", key=key,
                                     section=f"[{_heading(self.handed, section, at[1])}]")) for h in handles]
            return
        self.section(section, group)
        self.keys[at].add(key)
        self.entries[at].append(form.Entry(line=f"{tables.named(key)} = {spelled}", handles=handles))
        if row is not None:
            self.rows.append(form.Row(handle=row.handle, section=_heading(self.handed, section, at[1]), keyword=key,
                                      default=default, asked=spelled))

    def fixed(self, section: str, key: str, value) -> None:
        """A line of the layout's that spells no handed value."""
        at = (section, None)
        self.section(section)
        self.keys.setdefault(at, set()).add(key)
        self.entries[at].append(form.Entry(line=f"{tables.named(key)} = {tables.spell(value)}"))

    def members(self) -> tuple[form.Section, ...]:
        """Each section held, in the order of the sections NGSolve's definition declares, a group's
        by the group's name."""
        order = list(self.handed.sections)
        held = sorted(self.entries, key=lambda at: (order.index(at[0]) if at[0] in order else len(order), at[1] or ""))
        return tuple(form.Section(heading=f"[{_heading(self.handed, section, group)}]",
                                  entries=tuple(self.entries[(section, group)]),
                                  handles=self.named.get((section, group), ()))
                     for section, group in held)


def write(handed: form.Handed) -> form.Form:
    """The form of NGSolve's tables for ``handed`` (models.md § 9.1); a formulation NGSolve's
    definition declares no solve of — none whose module femkit's main loop runs with — refused by
    name."""
    if NODES not in handed.writes:
        return form.Form(files={}, command=(), writes=(), refused=((handed.formulation, say(
            "NGSolve's definition declares no solve of {formulation}: femkit's main loop for NGSolve has no module of "
            "it", formulation=handed.formulation)),))
    t = _Tables(handed)
    _case(t)
    _step(t)
    _physics(t)
    _numerics(t)
    _constants(t)
    _groups(t)
    return form.Form(files={INPUT: form.File(members=t.members(), comment=COMMENT, indent=INDENT)},
                     command=COMMAND, writes=(NODES,), parameters=tuple(t.rows), refused=tuple(t.refused))


def _case(t: _Tables) -> None:
    """`[case]`: the schema, the mesh's file, the dimension, the coordinates' scaling, the steps in
    their order and the file the solve exports to."""
    h = t.handed
    t.fixed(tables.CASE, tables.SCHEMA_KEY, tables.SCHEMA)
    t.put(tables.CASE, tables.MESH, tables.spell(h.mesh.value), (h.mesh.handle,), row=h.mesh)
    t.fixed(tables.CASE, tables.DIMENSION, h.dimension)
    t.put(tables.CASE, tables.SCALING, tables.spell(float(h.scaling.value)), (h.scaling.handle,), row=h.scaling)
    t.fixed(tables.CASE, tables.ORDER, [h.step_name])
    export = h.writes[NODES]
    t.put(tables.CASE, tables.EXPORT, tables.spell(export.value), (export.handle,), row=export)


def _word(t: _Tables, row: form.Word | None, v: form.Value, what: str, *also: form.Value) -> None:
    """The line spelling the handed word ``v`` by its row, in NGSolve's own word; none, refused by
    name, where its definition's table has no row for it."""
    if row is None:
        t.refused.append((v.handle, say("femkit has no translation of the {what} {value} for NGSolve", what=say(what),
                                        value=v.value)))
        return
    t.put(row.section, row.keyword, tables.spell(row.word), (v.handle, *(a.handle for a in also)), row=v)


def _step(t: _Tables) -> None:
    """The step's section: its kind and its physics."""
    h = t.handed
    _word(t, h.steps.get(h.step.value), h.step, "step kind")
    if h.physics_name in tables.taken:
        t.refused.append((f"physics:{h.physics_name}", say("a physics named {physics} cannot lie in its step's "
                                                           "tables, which name {taken} as their own: rename the physics",
                                                           physics=h.physics_name, taken=sorted(tables.taken))))
        return
    t.fixed(tables.STEP, tables.PHYSICS_KEY, [h.physics_name])


def _physics(t: _Tables) -> None:
    """The physics' section: its formulation, its unknown's name and the meaning of its dimension."""
    h = t.handed
    t.fixed(tables.PHYSICS, tables.FORMULATION, h.formulation)
    t.fixed(tables.PHYSICS, tables.UNKNOWN, h.unknown)
    _word(t, h.meanings.get(h.meaning.value), h.meaning, "meaning")


def _numerics(t: _Tables) -> None:
    """The step's numerics: its element by its row, the degree under the layout's key, and a direct
    solve's solver, the declared default where its row says; an iterative solve refused by name."""
    h = t.handed
    family, degree = h.numerics["element.family"], h.numerics["element.degree"]
    degrees = h.elements.get(family.value)
    if degrees is None:
        t.refused.append((family.handle, say("femkit has no translation of the element family {family} for NGSolve: "
                                             "it writes {families}", family=family.value, families=list(h.elements))))
    elif degree.value not in degrees:
        t.refused.append((degree.handle, say("femkit has no translation of {family} elements of degree {degree} for "
                                             "NGSolve: it writes degree {degrees}", family=family.value,
                                             degree=degree.value, degrees=one_of(degrees))))
    else:
        _word(t, degrees[degree.value], family, "element family", degree)
        t.put(tables.NUMERICS, tables.DEGREE, tables.spell(degree.value), (degree.handle,), row=degree)
    kind = h.numerics["solver.kind"]
    if kind.value != "direct":
        t.refused += [(v.handle, say("femkit's library for NGSolve solves a step directly alone: a {kind} solve is "
                                     "not built", kind=kind.value))
                      for v in (kind, h.numerics.get("solver.tolerance")) if v is not None]
        return
    d, place = h.defaults[DIRECT], h.default_rows[DIRECT]
    spelled = tables.spell(d.value)
    t.put(place.section, place.keyword, spelled, (kind.handle, d.handle), row=d, default=spelled)


def _translated(row: form.Translation, v: form.Value) -> str:
    """A handed value as its row's keyword takes it: its row's sign applied (translation.md § 6.2)."""
    return tables.spell(v.value if row.sign == 1 else -v.value)


def _constants(t: _Tables) -> None:
    """Each constant under its row's keyword in its row's section; one with no row refused by name."""
    h = t.handed
    for name, v in h.constants.items():
        row = h.constant_rows.get(name)
        if row is None:
            t.refused.append((v.handle, say("femkit has no translation of the constant {name} for NGSolve",
                                            name=name)))
            continue
        t.put(row.section, row.keyword, _translated(row, v), (v.handle,), row=v)


def _groups(t: _Tables) -> None:
    """Each group's sections: each material property, condition and source stated on it, under its
    row's keyword in its row's section, its row's sign applied; a condition kind with no parameter,
    its `natural` section alone. Refused by name: anything stated on a group the mesh does not keep,
    or on a group of the dimension its function does not apply it on (`ON`), and anything with no
    row."""
    h = t.handed
    groups = {g.name: g for g in h.groups}
    stated: list[tuple[str, form.Group, str, dict[str, form.Value], dict | None]] = []
    for name, props in h.materials.items():
        stated.append(("material", groups[name], "material", props, h.properties))
    for c in h.conditions:
        stated.append(("condition", groups[c.group], c.kind, c.values, h.translation.get(c.kind)))
    for s in h.sources:
        stated.append(("source", groups[s.group], s.kind, s.values, h.translation.get(s.kind)))
    for what, g, kind, values, rows in stated:
        handles = [v.handle for v in values.values()] or [g.value.handle]
        if not g.kept:
            t.refused.append((g.value.handle, say("NGSolve's mesh keeps no name of {group}, of dimension {dimension}, "
                                                  "so nothing can be written on it; state it on a group the mesh keeps",
                                                  group=g.name, dimension=g.dimension)))
            t.refused += [(hd, say("it stands on {group}", group=g.name)) for hd in handles if hd != g.value.handle]
            continue
        if documents.placed(g.dimension, h.dimension) != ON[what]:
            t.refused += [(hd, say("femkit's library for NGSolve applies a {what} {where} alone, and {group} is of "
                                   "dimension {dimension} in a {frame}-D frame", what=say(what),
                                   where=say("on a face" if ON[what] == "boundary" else "over a body"), group=g.name,
                                   dimension=g.dimension, frame=say(str(h.dimension))))
                          for hd in handles]
            continue
        if rows is None:
            t.refused += [(hd, say("femkit has no translation of the {what} {kind} for NGSolve", what=say(what),
                                   kind=kind)) for hd in handles]
            continue
        if not values:                 # a kind with no parameter: its natural section alone
            t.section(tables.NATURAL, g)
            continue
        for name, v in values.items():
            row = rows.get(name)
            if row is None:
                t.refused.append((v.handle, say("femkit has no translation of {kind}'s {name} for NGSolve", kind=kind,
                                                name=name) if what != "material" else
                                  say("femkit has no translation of the property {name} for NGSolve", name=name)))
                continue
            t.put(row.section, row.keyword, _translated(row, v), (v.handle,), group=g, row=v)


# ------------------------------------------------------------------ status

def status(run: "parsing.Run") -> dict:
    """The run-status record of an NGSolve run from its messages and its exit (models.md § 9.1)."""
    held = run.messages
    steps = reporting.steps(held)
    used, iterations, converged, norm = {}, [], {}, {}
    errors, done, running = [], False, None
    for r in held:
        kind = r.get("kind")
        if kind == reporting.STEP:
            running = r.get("name")
        elif kind == reporting.VALUES:
            used |= {parsing.used(e["section"], e["key"]): e["value"] for e in r.get("values", ())}
        elif kind == reporting.ITERATION:
            iterations.append({"solve": r.get("solve") or running, "n": r["n"], "residual": r["residual"]})
        elif kind == reporting.CONVERGED:
            converged[r.get("solve") or running] = r["converged"]
        elif kind == reporting.NORM:
            norm[r.get("solve") or running] = r["norm"]
        elif kind == reporting.ERROR:
            errors.append(Sentence.of(r["sentence"]))          # the error's own sentence, back whole
        elif kind == reporting.DONE:
            done = True
    exited = say(", and it exited {status}", status=run.exit) if run.exit not in (0, None) else say("")
    if errors:
        why = errors[0]
    elif not held:
        why = say("the main loop wrote no messages{exited}", exited=exited)
    elif not done:
        why = say("the run stopped before its end, during {step}{exited}", step=running or say("its start"),
                  exited=exited)
    elif run.exit not in (0, None):
        why = say("the main loop reached its end, but its command exited {status}", status=run.exit)
    else:
        why = None
    if why is not None:
        return parsing.record(parsing.FAILED, run.exit, why, steps, iterations, converged, used, norm)
    outcome = parsing.NOT_CONVERGED if any(c is False for c in converged.values()) else parsing.FINISHED
    return parsing.record(outcome, run.exit, None, steps, iterations, converged, used, norm)


# ------------------------------------------------------------------ read

def read(source: "parsing.Source"):
    """`form/nodes` from the nodes the main loop exported (models.md § 9.1; workflow.md § 2.4)."""
    import numpy
    import xarray

    doc = source.read
    with numpy.load(str(source.files[parsing.shared(NODES)])) as held:
        arrays = {name: numpy.asarray(held[name]) for name in held.files}
    names = sorted(source.groups)
    nodes = arrays["x"].size
    member = numpy.zeros((nodes, len(names)), dtype="i1")
    for j, name in enumerate(names):
        for region in source.groups[name]:
            member[arrays[f"in_{region}"].astype(bool), j] = 1
    field = doc["field"]
    data = {field: xarray.DataArray(arrays[field].reshape(-1), dims=("node",), attrs={"units": doc["unit"]}),
            "in_group": xarray.DataArray(member, dims=("node", "group"), attrs={"units": "1"})}
    unit = {**doc["form"]["coordinates"], **doc["form"]["optional"]}   # each coordinate's, as the form declares it
    axes = ("x", "y", "z")[:doc["dimension"]]
    coords = {axis: ("node", arrays[axis], {"units": unit[axis]}) for axis in axes}
    coords["group"] = ("group", numpy.array(names, dtype=object))
    return xarray.Dataset(data, coords=coords)


#: What the one generic test of every parser runs this one on, each fixture's files in `fixtures/`
#: beside it (models.md § 9.1): a handed case and the entries its form must hold, each section's by
#: its heading; the runs that measured each row of its definition's translation table; and the
#: messages and nodes runs of femkit's main loop wrote, 2026-12-09 with NGSolve 6.2.2606 — the
#: Laplace demo's solve at 0.1 m through femkit, finished; one whose tables name a face its mesh
#: lacks, ended by its error, run again 2026-12-11 on the same tables and mesh by the main loop as it
#: now writes an error, its sentence whole; and the finished run's messages cut inside the record
#: after its solve step, as a run stopped while writing it leaves them.
FIXTURES = (
    parsing.Fixture("write", {"measured": "measured.json"}, {}),
    parsing.Fixture("write", {"handed": "handed.json"},
                    {"[case]": ['mesh = "mesh.vol"', 'export = "nodes.npz"'],
                     "[steps.potential.numerics]": ['element = "h1ho"', "order = 1", 'solver = "sparsecholesky"'],
                     "[steps.potential.electrostatics]": ['meaning = "per unit depth"'],
                     "[steps.potential.electrostatics.coefficient.square]": ["relative_permittivity = 1.0"],
                     "[steps.potential.electrostatics.fixed.left]": ["value = 0.0"],
                     "[steps.potential.electrostatics.flux.right]": ["value = -1e-09"],
                     "[steps.potential.electrostatics.flux.top]": ["value = 1e-09"]}),
    parsing.Fixture("status", {"messages": "finished.jsonl", "exit": 0},
                    {"outcome": "finished", "converged": {}, "norm": {"potential": 6.863765937277635},
                     "used.steps.potential.electrostatics.fixed.right :: value": "1.0"}),
    parsing.Fixture("status", {"messages": "failed.jsonl", "exit": 1},
                    {"outcome": "failed", "reason": say("{missing}: no {kind} of the mesh of that name (it has: "
                                                        "{held})", missing=["top"], kind=say("face"),
                                                        held=["left", "right", "sides"]).data()}),
    parsing.Fixture("status", {"messages": "stopped.jsonl", "exit": 143},
                    {"outcome": "failed", "reason": say("the run stopped before its end, during {step}{exited}",
                                                        step="potential: solve",
                                                        exited=say(", and it exited {status}", status=143)).data()}),
    parsing.Fixture("read", {"files": {"outputs.ngsolve_npz": "nodes.npz"}, "messages": "finished.jsonl", "exit": 0,
                             "formulation": "electrostatics", "dimension": 2,
                             "groups": {"domain": ["domain"], "left": ["left"], "right": ["right"],
                                        "sides": ["sides"]}},
                    {"nodes": 136, "groups": ["domain", "left", "right", "sides"], "left.x.max": 0.0,
                     "right.x.min": 1.0}),
)


if __name__ == "__main__":
    sys.exit(parsing.main(sys.modules[__name__], sys.argv[1:]))
