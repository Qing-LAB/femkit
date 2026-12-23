"""femkit's library for NGSolve (models.md § 9.1; translation.md § 12.3; ADR 0035 decision 4): one
API, through which femkit's main loop and every formulation's module build. The main loop calls
five of its functions, `load`, `mesh`, `setting`, `solve` and `export`; NGSolve's solve entry hands
it to the main loop. Each function takes the case, then the step and the physics where it reads
their tables, then the mesh, and builds one piece in NGSolve's own objects:

    load(path)                                       the case: the tables, its schema checked
    mesh(case)                                       the mesh, with every group's name, read as it is
                                                     by its file's name, and bent to the geometry
                                                     order from the geometry's shapes where the case
                                                     names them; and its report, each group's regions
    setting(case, step, physics, key)                one setting of the case, a step or a physics
    space(case, step, physics, mesh, unknown)        the unknown's space, held on every fixed face and body
    coefficient(case, step, physics, mesh, property) a property, as a coefficient over the bodies, one
                                                     value on each region
    constant(case, name)                             a constant's value
    fixed(case, step, physics, mesh, solution)       the unknown's field set to each fixed face's and body's
                                                     value, one value on each region
    fluxes(case, step, physics, mesh, test)          the sum of each face's flux term over its regions
    sources(case, step, physics, mesh, test)         the sum of each body's source term over its regions
    solve(case, step, mesh, parts)                   the step's solve: its fields by name
    export(case, mesh, fields)                       each node's values and its coordinates in metres,
                                                     `nodes.npz`, the export of femkit's program
                                                     package (translation.md § 12.5)

Every value a function reads from the tables it reports through the reporting module, by its
section and key, spelled as the tables spell it: read back from NGSolve's objects where they hold
it, once applied, and otherwise as it was handed to NGSolve. Your own options for each of its calls
that takes them — `FESpace`, `BilinearForm`, `LinearForm` and the matrix's `Inverse`, by the names
NGSolve's `engine.toml` gives them in `[calls]` — it hands that call as keyword arguments after
femkit's own, so yours win, each reported as handed (`_own`). A section with no entry reports
nothing. The library applies no unit and no sign: each value is in its row's unit with each metre
your drawn unit, as the mesh is, its row's sign applied at prep (translation.md § 6.4); the export
alone writes each node's coordinates in metres, by `[case]`'s scaling. It never calls a
formulation's module.

It solves inside NGSolve's task manager, which reads `NGS_NUM_THREADS`, the thread variable of the
environment it runs in, which the run script exports (measured 2026-12-09); it sets no count of its
own. Each group is the union of its regions, as the mesh's report `[case]` names lists them — a piece
two groups share is a region of its own, named after both, `bottom_a+sides` (geometry.md § 5.1) —
selected by NGSolve's own selection of regions by name, a pattern: each region's name escaped, as
Python's `re.escape` does, joined by `|`. A group is a body or a face by its level, its regions the
mesh's bodies or its faces. On a region two groups share, a fixed value and a coefficient are one
value, the first group's by name — the groups check stops a run giving one region two (geometry.md
§ 5.1, item 4), so it is the value of each, or that of a body the physics holds, which reads none —
and a flux or a source is the sum of each group's term over its regions. A `fixed` section of a body
holds the body whole (models.md § 9.1): H1's Dirichlet
boundaries take boundary names alone, so its unknowns, `GetDofs` of its region, are taken out of the
space's free ones, which its `FreeDofs` holds and the solve reads (measured 2026-12-15 with NGSolve
6.2.2606: cleared there, in place, they stay cleared for every later read). A program module of
the `ngsolve` environment: it imports what that environment provides, the reporting module, the
tables' layout of femkit's program package, the documents, by which it reads the mesh's report, and
the message renderer, `sentence`, by which it says what it refuses, each by its full name, in a run
as at home (framework.md §§ 1, 1.1).
"""

from __future__ import annotations

import os
import re
import tomllib
from dataclasses import dataclass

import ngsolve
import numpy
from netgen import meshing, occ
from netgen.read_gmsh import ReadGmsh

from femkit.core.sentence import numeral, say
from femkit.programs import documents
from femkit.programs.engines import reporting
from femkit.programs.engines.program import tables

#: The step kinds a step's solve takes, by the tables' word for each.
STATIONARY = "stationary"
#: Each call that takes your own options, by the name NGSolve's `engine.toml` gives it in `[calls]`,
#: repeated here since a run cannot read the definitions (framework.md § 5).
SPACE, BILINEARFORM, LINEARFORM, INVERSE = "space", "bilinearform", "linearform", "inverse"
CALLS = (SPACE, BILINEARFORM, LINEARFORM, INVERSE)


@dataclass
class Part:
    """What a formulation's module gives a step's solve for one unknown (models.md § 9.1): its name,
    its space, its field holding its fixed values, its bilinear terms and its load."""

    unknown: str
    space: object
    field: object
    form: object
    load: object


# ------------------------------------------------------------------ the case and its mesh

def load(path: str) -> dict:
    """The case: the tables at ``path``, read by Python's `tomllib`. Refused, a ValueError: tables
    of another schema than the layout's; your own options for a call the library does not name, so a
    call `engine.toml` names that the library lacks stops the solve that states it, never left out."""
    with open(path, "rb") as f:
        case = tomllib.load(f)
    held = tables.table(case, tables.CASE).get(tables.SCHEMA_KEY)
    if held != tables.SCHEMA:
        raise ValueError(say("the tables are schema {stated}; this library reads schema {current}", stated=held,
                             current=tables.SCHEMA))
    other = sorted(set(case.get(tables.OPTIONS) or {}) - set(CALLS))
    if other:
        raise ValueError(say("the library hands your own options to {calls}, not to {other}", calls=list(CALLS),
                             other=other))
    _used(tables.heading(tables.CASE), tables.SCHEMA_KEY, held)
    return case


def _loaded(file: str):
    """Netgen's own mesh, `.vol`, loaded with every group's name."""
    held = meshing.Mesh()
    held.Load(file)
    return held


#: The library's readers of a mesh (models.md § 9.1): each mesh its route gives, by the name its file is linked
#: under in the run, as `artifacts.toml` declares the file of its type — Netgen's own mesh,
#: `mesh/netgen-vol`, loaded; Gmsh's MSH 2.2, `mesh/msh-2.2`, read by Netgen's reader of Gmsh's mesh,
#: `ReadGmsh`, which keeps every group's name (mesh.md § 3). Each gives Netgen's mesh.
MESH_READERS = {"mesh.vol": _loaded, "mesh.msh": ReadGmsh}


def mesh(case: dict):
    """The mesh `[case]` names, with every group's name, read as it is by the reader of its file's
    name (`MESH_READERS`); where `[case]` names the geometry's shapes, those shapes set as the mesh's
    geometry and the mesh bent to `[case]`'s geometry order by NGSolve's `Curve` (mesh.md § 3);
    and the mesh's report `[case]` names, each group's regions (`_reported`). Refused, a ValueError: a
    file no reader reads, a report that does not read, or a dimension, read back from the mesh, other
    than the tables'."""
    section = tables.heading(tables.CASE)
    file, dimension, order, report = (_key(case, None, None, k) for k in (tables.MESH, tables.DIMENSION,
                                                                          tables.GEOMETRY_ORDER, tables.REPORT))
    shapes = tables.table(case, tables.CASE).get(tables.SHAPES)     # where the route gives them
    _reported(case)
    reader = MESH_READERS.get(os.path.basename(file))
    if reader is None:
        raise ValueError(say("the library reads no mesh named {file}: it reads {files}", file=file,
                             files=sorted(MESH_READERS)))
    held = reader(file)
    if shapes is not None:
        held.SetGeometry(occ.OCCGeometry(shapes, dim=dimension))
    made = ngsolve.Mesh(held)
    if made.dim != dimension:
        raise ValueError(say("the mesh {file} is {dimension}-D; the tables say {stated}-D", file=file,
                             dimension=numeral(made.dim), stated=numeral(dimension)))
    _used(section, tables.MESH, file)
    _used(section, tables.REPORT, report)            # its regions read whole: as handed
    _used(section, tables.DIMENSION, made.dim)
    if shapes is None:
        _used(section, tables.GEOMETRY_ORDER, order)                    # a mesh read as it is: as handed
        return made
    made.Curve(order)
    _used(section, tables.GEOMETRY_ORDER, made.GetCurveOrder())         # read back from the mesh, once bent
    _used(section, tables.SHAPES, shapes)            # its shapes read whole: as handed
    return made


def setting(case: dict, step: str | None, physics: str | None, key: str):
    """One setting, ``key``, of the section of the level named: the case's, `[case]`, where neither
    the step nor the physics is; ``step``'s own; or ``physics``'s own in ``step``, such as the
    meaning of its dimension — reported as read, since NGSolve holds none. Refused, a LookupError: a
    key the section lacks."""
    value = _key(case, step, physics, key)
    _used(tables.heading(_level(step, physics), step, physics), key, value)
    return value


def _level(step: str | None, physics: str | None) -> str:
    """The section a setting is read from: the case's, a step's or a physics'."""
    return tables.CASE if step is None else tables.STEP if physics is None else tables.PHYSICS


def _key(case: dict, step: str | None, physics: str | None, key: str):
    """``key`` of the section ``setting`` reads, unreported. Refused, a LookupError: a key it lacks."""
    section = _level(step, physics)
    held = tables.table(case, section, step, physics)
    if key not in held:
        raise LookupError(say("{section} has no {key}", section=f"[{tables.heading(section, step, physics)}]", key=key))
    return held[key]


# ------------------------------------------------------------------ a physics' pieces

def space(case: dict, step: str, physics: str, mesh, unknown: str):
    """The space of ``unknown``: the element and the order the step's numerics name, in NGSolve's
    words — `FESpace`'s own name of the space, `h1ho` — held on every face a `fixed` section names, its
    Dirichlet boundaries, and on every body one names, the body's unknowns, its surface's among them,
    taken out of its free ones (`_fixed`). Each read back from the space."""
    section = tables.heading(tables.NUMERICS, step)
    numerics = tables.table(case, tables.NUMERICS, step)
    missing = [k for k in (tables.ELEMENT, tables.DEGREE) if k not in numerics]
    if missing:
        raise LookupError(say("{section} has no {keys}: the element of {unknown}", section=f"[{section}]",
                              keys=missing, unknown=unknown))
    faces, bodies = _fixed(case, mesh, tables.groups(case, tables.FIXED, step, physics))
    made = ngsolve.FESpace(numerics[tables.ELEMENT], mesh, **{
        "order": numerics[tables.DEGREE], **({"dirichlet": _pattern(_union(faces))} if faces else {}),
        **_own(case, SPACE)})
    if bodies:
        free = made.FreeDofs()
        free &= ~made.GetDofs(_region(mesh, ngsolve.VOL, _union(bodies)))
    _used(section, tables.ELEMENT, made.type)
    _used(section, tables.DEGREE, made.globalorder)
    return made


def _fixed(case: dict, mesh, held: dict) -> tuple[dict, dict]:
    """The groups of a `fixed` section, ``held``, each with its regions, by its level: those that are
    faces, and those that are bodies of the mesh — a group whose regions are bodies a body, the rest
    faces, whose regions are refused where they are no faces of the mesh (`_of`)."""
    reported, bodies = _reported(case), set(_regions(mesh)[ngsolve.VOL])
    body = {g for g in held if reported.get(g) and set(reported[g]) <= bodies}
    return (_of(case, mesh, ngsolve.BND, [g for g in held if g not in body]),
            _of(case, mesh, ngsolve.VOL, [g for g in held if g in body]))


def coefficient(case: dict, step: str, physics: str, mesh, property: str):
    """The property ``property`` as a coefficient over the bodies: each body's value, from its
    `coefficient` section. Each read back from the coefficient at a point of its body. Refused, a
    LookupError: a group that is no body of the mesh, or a body of the mesh with no value."""
    held = {g: t[property] for g, t in tables.groups(case, tables.COEFFICIENT, step, physics).items()
            if property in t}
    regions = _of(case, mesh, ngsolve.VOL, held)
    bare = sorted(set(_regions(mesh)[ngsolve.VOL]) - set(_union(regions)))
    if bare:
        raise LookupError(say("{property} has no value on the bodies {bodies}", property=property, bodies=bare))
    made = _piecewise(mesh, ngsolve.VOL, {g: (regions[g], value) for g, value in held.items()})
    for group in held:
        _used(tables.heading(tables.COEFFICIENT, step, physics, group), property,
              made(_point(mesh, ngsolve.VOL, regions[group])))
    return made


def constant(case: dict, name: str):
    """The constant ``name``'s value, from `[constants]`; reported as handed, since NGSolve holds it
    in no object of its own."""
    held = tables.table(case, tables.CONSTANTS)
    if name not in held:
        raise LookupError(say("{section} has no {name}", section=f"[{tables.heading(tables.CONSTANTS)}]", name=name))
    _used(tables.heading(tables.CONSTANTS), name, held[name])
    return held[name]


def fixed(case: dict, step: str, physics: str, mesh, solution):
    """``solution``, the unknown's field, set to each fixed face's value on that face, and to each
    fixed body's value throughout that body — at each of its nodes, by NGSolve's own interpolation
    (`Set`, `dual`) — and returned. Each value read back from the field at the group's nodes."""
    values = _values(case, tables.FIXED, step, physics)
    faces, bodies = _fixed(case, mesh, values)
    for vb, held in ((ngsolve.BND, faces), (ngsolve.VOL, bodies)):
        if not held:
            continue
        solution.Set(_piecewise(mesh, vb, {g: (regions, values[g]) for g, regions in held.items()}), vb, dual=True,
                     definedon=_region(mesh, vb, _union(held)))
        at = solution.vec.FV().NumPy()
        for group, regions in held.items():
            found = {float(at[solution.space.GetDofNrs(ngsolve.NodeId(ngsolve.VERTEX, v))[0]])
                     for v in _nodes(mesh, vb, regions)}
            _used(tables.heading(tables.FIXED, step, physics, group), tables.VALUE,
                  found.pop() if len(found) == 1 else values[group])    # a value varying along it: as handed
    return solution


def fluxes(case: dict, step: str, physics: str, mesh, test):
    """The sum of each face's flux term, its value times ``test`` over the face, from its `flux`
    section — zero where none has one. Each value read back from the term's coefficient at a point
    of its face."""
    return _terms(case, tables.FLUX, step, physics, mesh, test, ngsolve.BND, ngsolve.ds)


def sources(case: dict, step: str, physics: str, mesh, test):
    """The sum of each body's source term, its value times ``test`` over the body, from its
    `source` section — zero where none has one. Each value read back from the term's coefficient at
    a point of its body."""
    return _terms(case, tables.SOURCE, step, physics, mesh, test, ngsolve.VOL, ngsolve.dx)


def _terms(case: dict, section: str, step: str, physics: str, mesh, test, vb, measure):
    """The sum of each group's term of ``section``, its value times ``test`` over its regions, by
    ``measure`` — zero where none has one: on a region two groups share, both terms. Each value read
    back from its term's coefficient at a point of its group's regions."""
    held = _values(case, section, step, physics)
    if not held:
        return 0 * test * ngsolve.dx
    regions = _of(case, mesh, vb, held)
    total = None
    for group, value in held.items():
        made = _piecewise(mesh, vb, {group: (regions[group], value)})
        _used(tables.heading(section, step, physics, group), tables.VALUE, made(_point(mesh, vb, regions[group])))
        term = made * test * measure(definedon=_region(mesh, vb, regions[group]))
        total = term if total is None else total + term
    return total


# ------------------------------------------------------------------ a step's solve

def solve(case: dict, step: str, mesh, parts: list[Part]) -> dict:
    """``step`` solved, as its kind says, with the solver its numerics name — NGSolve's own name of
    its inverse, `sparsecholesky` or `umfpack` — from the parts its physics' modules gave, inside
    NGSolve's task manager: its fields, by their names. A `stationary` step assembles its system and
    solves it once. Refused, a ValueError: a kind it does not solve, and several unknowns in one
    step, which couplings join (models.md § 4.5; not built)."""
    kind = setting(case, step, None, tables.KIND)
    if kind not in SOLVES:
        raise ValueError(say("the library solves no {kind} step: it solves {solves}", kind=kind, solves=list(SOLVES)))
    if len(parts) != 1:
        raise ValueError(say("the step {step} has {count} unknowns: several are solved together with couplings, not "
                             "built yet", step=step, count=len(parts)))
    numerics = tables.table(case, tables.NUMERICS, step)
    if tables.SOLVER not in numerics:
        raise LookupError(say("{section} has no {key}", section=f"[{tables.heading(tables.NUMERICS, step)}]",
                              key=tables.SOLVER))
    solver = numerics[tables.SOLVER]
    with ngsolve.TaskManager():
        return SOLVES[kind](case, step, parts[0], solver)


def _stationary(case: dict, step: str, part: Part, solver: str) -> dict:
    """One assembly and one direct solve, the field's fixed values kept: the free values solve
    A u = f less what the fixed ones give."""
    reporting.step(f"{step}: assemble")
    a = ngsolve.BilinearForm(part.space, **_own(case, BILINEARFORM))
    a += part.form
    a.Assemble()
    f = ngsolve.LinearForm(part.space, **_own(case, LINEARFORM))
    f += part.load
    f.Assemble()
    reporting.step(f"{step}: solve")
    rest = f.vec.CreateVector()
    rest.data = f.vec - a.mat * part.field.vec
    handed = {"inverse": solver, **_own(case, INVERSE)}
    # An inverse keeps no name: the one handed, yours where you name one.
    _used(tables.heading(tables.NUMERICS, step), tables.SOLVER, handed["inverse"])
    part.field.vec.data += a.mat.Inverse(part.space.FreeDofs(), **handed) * rest
    reporting.norm(ngsolve.Norm(part.field.vec), solve=step)
    return {part.unknown: part.field}


#: How a step of each kind is solved, by the tables' word for its kind.
SOLVES = {STATIONARY: _stationary}


# ------------------------------------------------------------------ the export

def export(case: dict, mesh, fields: dict) -> None:
    """Each node's values into the file `[case]` names, `nodes.npz`, the export of femkit's program
    package in its one form (translation.md § 12.5, its one home), which the package's read takes:
    `x`, `y` and, in 3-D, `z`, each node's coordinate in metres, the mesh's times `[case]`'s scaling
    from your drawn unit; one array for
    each field, by its name, its value at each node; and `in_<region>` for each region of the mesh,
    whether each node lies in it. Written by NumPy to a name beside it, then renamed whole
    into place. Refused, a ValueError: a field of more than one component, or named as a
    coordinate."""
    file, scaling = (setting(case, None, None, k) for k in (tables.EXPORT, tables.SCALING))
    points = mesh.ngmesh.Coordinates() * scaling
    arrays = {axis: numpy.ascontiguousarray(points[:, i]) for i, axis in enumerate("xyz"[:mesh.dim])}
    for name, field in fields.items():
        if field.dim != 1 or name in arrays:
            raise ValueError(say("the field {name} is exported at each node as one number, by a name no coordinate has",
                                 name=name))
        values = field.vec.FV().NumPy()
        arrays[name] = numpy.array([values[field.space.GetDofNrs(ngsolve.NodeId(ngsolve.VERTEX, v))[0]]
                                    for v in range(mesh.nv)])
    for vb, names in _regions(mesh).items():
        for name in names:
            inside = arrays.setdefault(f"in_{name}", numpy.zeros(mesh.nv, dtype=bool))
            inside[sorted(_nodes(mesh, vb, [name]))] = True
    part = f"{file}.part"
    with open(part, "wb") as f:
        numpy.savez(f, **arrays)
    os.replace(part, file)


# ------------------------------------------------------------------ the regions

def _regions(mesh) -> dict:
    """Each region's name of the mesh, by its kind: bodies, faces, and the lower ones."""
    held = {ngsolve.VOL: mesh.GetMaterials(), ngsolve.BND: mesh.GetBoundaries(),
            ngsolve.BBND: mesh.GetBBoundaries()}
    if mesh.dim == 3:
        held[ngsolve.BBBND] = mesh.GetBBBoundaries()
    return {vb: sorted(set(names) - {""}) for vb, names in held.items()}


#: Each mesh report read, by its file: each group's regions (`_reported`). Read once, by `mesh`, where
#: the run stands; each set of a loop the engine runs then solves in its own folder, where the
#: report's file is not, and finds it here (translation.md § 12.2).
_REPORTS: dict[str, dict[str, list[str]]] = {}


def _reported(case: dict) -> dict[str, list[str]]:
    """Each group's regions, as the mesh's report `[case]` names lists them (geometry.md § 5.1; mesh.md § 3),
    read once. Refused, a ValueError: a report that does not read."""
    file = _key(case, None, None, tables.REPORT)
    if file not in _REPORTS:
        try:
            held = documents.read(file, documents.REPORT)
        except documents.Malformed as exc:
            raise ValueError(exc.sentence) from None
        _REPORTS[file] = {g: [str(r) for r in row["regions"]] for g, row in held["groups"].items()}
    return _REPORTS[file]


def _of(case: dict, mesh, vb, groups) -> dict[str, list[str]]:
    """Each of ``groups`` with its regions, as the report lists them. Refused, a LookupError: a group
    the report holds no region of, or whose regions are no regions of that kind in the mesh."""
    reported, held = _reported(case), set(_regions(mesh).get(vb, ()))
    missing = [g for g in groups if not reported.get(g) or not set(reported[g]) <= held]
    if missing:
        kind = {ngsolve.VOL: "body", ngsolve.BND: "face"}.get(vb, "region")
        raise LookupError(say("{missing}: no {kind} of the mesh of that name (it has: {held})", missing=missing,
                              kind=say(kind), held=sorted(held)))
    return {g: reported[g] for g in groups}


def _union(regions: dict) -> list[str]:
    """Every region of each group of ``regions``, once, in order."""
    return list(dict.fromkeys(r for held in regions.values() for r in held))


def _pattern(regions) -> str:
    """The pattern NGSolve selects ``regions`` by, each matched whole as written: each name escaped, as
    Python's `re.escape` does — `+`, which joins a shared region's groups, has a meaning of its own
    there — joined by `|` (measured 2026-12-18, geometry.md § 5.1)."""
    return "|".join(re.escape(r) for r in regions)


def _region(mesh, vb, regions):
    """NGSolve's region of ``regions``, of the kind ``vb``."""
    return ngsolve.Region(mesh, vb, _pattern(regions))


def _piecewise(mesh, vb, held: dict):
    """A coefficient of one value on each region of the kind ``vb`` — the first group's by name holding
    it, of ``held``, each group with its regions and its value — and 0 on any other: by the region's
    number, as NGSolve numbers the bodies or the faces."""
    value: dict[str, object] = {}
    for group in sorted(held):
        regions, given = held[group]
        for r in regions:
            value.setdefault(r, given)
    names = mesh.GetMaterials() if vb == ngsolve.VOL else mesh.GetBoundaries()
    return ngsolve.CoefficientFunction([value.get(name, 0) for name in names])


def _elements(mesh, vb, regions):
    return _region(mesh, vb, regions).Elements()


def _point(mesh, vb, regions):
    """A point inside an element of ``regions``: its vertices' centre, as NGSolve maps it."""
    points = mesh.ngmesh.Coordinates()
    element = next(iter(_elements(mesh, vb, regions)))
    centre = points[[v.nr for v in element.vertices]].mean(axis=0)
    return mesh(*centre, VOL_or_BND=vb)


def _nodes(mesh, vb, regions) -> set[int]:
    """The nodes of the elements of ``regions``."""
    return {v.nr for element in _elements(mesh, vb, regions) for v in element.vertices}


def _values(case: dict, section: str, step: str, physics: str) -> dict:
    """Each group's `value` in ``section``. Refused, a LookupError: a group section with none."""
    held = tables.groups(case, section, step, physics)
    bare = [g for g, t in held.items() if tables.VALUE not in t]
    if bare:
        raise LookupError(say("{sections} has no {key}", sections=[f"[{tables.heading(section, step, physics, g)}]"
                                                                   for g in bare], key=tables.VALUE))
    return {g: t[tables.VALUE] for g, t in held.items()}


def _own(case: dict, call: str) -> dict:
    """Your own options for ``call``, as the tables hold them, each reported as handed: the keyword
    arguments the call takes after femkit's own."""
    held = tables.options(case, call)
    for key, value in held.items():
        _used(tables.options_heading(call), key, value)
    return held


def _used(section: str, key: str, value) -> None:
    """One value used, reported by its section and key, spelled as the tables spell it."""
    if isinstance(value, numpy.generic):
        value = value.item()
    reporting.values([(section, key, tables.spell(value))])
