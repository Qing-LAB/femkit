"""femkit's library for NGSolve (models.md § 9.1; translation.md § 12.3; ADR 0035 decision 4): one
API, through which femkit's main loop and every formulation's module build. The main loop calls
five of its functions, `load`, `mesh`, `setting`, `solve` and `export`; NGSolve's solve entry hands
it to the main loop. Each function takes the case, then the step and the physics where it reads
their tables, then the mesh, and builds one piece in NGSolve's own objects:

    load(path)                                       the case: the tables, its schema checked
    mesh(case)                                       the mesh, with every group's name, scaled
    setting(case, step, physics, key)                one setting of the case, a step or a physics
    space(case, step, physics, mesh, unknown)        the unknown's space, held on every fixed face and body
    coefficient(case, step, physics, mesh, property) a property, as a coefficient over the bodies
    constant(case, name)                             a constant's value
    fixed(case, step, physics, mesh, solution)       the unknown's field set to each fixed face's and body's value
    fluxes(case, step, physics, mesh, test)          the sum of each face's flux term
    sources(case, step, physics, mesh, test)         the sum of each body's source term
    solve(case, step, mesh, parts)                   the step's solve: its fields by name
    export(case, mesh, fields)                       each node's values, `nodes.npz`, the export of
                                                     femkit's program package (translation.md § 12.5)

Every value a function reads from the tables it reports through the reporting module, by its
section and key, spelled as the tables spell it: read back from NGSolve's objects where they hold
it, once applied, and otherwise as it was handed to NGSolve. A section with no entry reports
nothing. The library applies no unit and no sign: each value is in its row's unit, its row's sign
applied at prep. It never calls a formulation's module.

It solves inside NGSolve's task manager, which reads `NGS_NUM_THREADS`, the thread variable of the
environment it runs in, which the run script exports (measured 2026-12-09); it sets no count of its
own. Each group is NGSolve's region of its name, a body or a face; its name is matched whole, as
written. A `fixed` section of a body holds the body whole (models.md § 9.1): H1's Dirichlet
boundaries take boundary names alone, so its unknowns, `GetDofs` of its region, are taken out of the
space's free ones, which its `FreeDofs` holds and the solve reads (measured 2026-12-15 with NGSolve
6.2.2606: cleared there, in place, they stay cleared for every later read). A program module of
the `ngsolve` environment: it imports what that environment provides, the reporting module, the
tables' layout of femkit's program package and the message renderer, `sentence`, by which it says
what it refuses, beside it in a run (framework.md § 1).
"""

from __future__ import annotations

import os
import re
import tomllib
from dataclasses import dataclass

import ngsolve
import numpy
from netgen import meshing

if __package__:                              # femkit's own tree: the modules as femkit holds them
    from femkit.core.sentence import numeral, say
    from femkit.engines import reporting
    from femkit.engines.program import tables
else:                                        # in a run, the modules beside it
    import reporting
    import tables
    from sentence import numeral, say

#: The step kinds a step's solve takes, by the tables' word for each.
STATIONARY = "stationary"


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
    of another schema than the layout's."""
    with open(path, "rb") as f:
        case = tomllib.load(f)
    held = tables.table(case, tables.CASE).get(tables.SCHEMA_KEY)
    if held != tables.SCHEMA:
        raise ValueError(say("the tables are schema {stated}; this library reads schema {current}", stated=held,
                             current=tables.SCHEMA))
    _used(tables.heading(tables.CASE), tables.SCHEMA_KEY, held)
    return case


def mesh(case: dict):
    """The mesh `[case]` names, Netgen's own, with every group's name, its coordinates multiplied by
    the coordinates' scaling into the engine's length unit (Netgen's `Scale`, measured 2026-12-09:
    it multiplies each coordinate). Its dimension, read back from the mesh, is refused, a
    ValueError, where it is not the tables'."""
    section = tables.heading(tables.CASE)
    file, dimension, scaling = (_key(case, None, None, k) for k in (tables.MESH, tables.DIMENSION, tables.SCALING))
    held = meshing.Mesh()
    held.Load(file)
    held.Scale(scaling)
    made = ngsolve.Mesh(held)
    if made.dim != dimension:
        raise ValueError(say("the mesh {file} is {dimension}-D; the tables say {stated}-D", file=file,
                             dimension=numeral(made.dim), stated=numeral(dimension)))
    _used(section, tables.MESH, file)
    _used(section, tables.DIMENSION, made.dim)
    _used(section, tables.SCALING, scaling)          # Netgen's mesh keeps no factor: as handed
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
    faces, bodies = _fixed(mesh, tables.groups(case, tables.FIXED, step, physics))
    made = ngsolve.FESpace(numerics[tables.ELEMENT], mesh, order=numerics[tables.DEGREE],
                           **({"dirichlet": _pattern(mesh, ngsolve.BND, faces)} if faces else {}))
    if bodies:
        free = made.FreeDofs()
        free &= ~made.GetDofs(ngsolve.Region(mesh, ngsolve.VOL, _pattern(mesh, ngsolve.VOL, bodies)))
    _used(section, tables.ELEMENT, made.type)
    _used(section, tables.DEGREE, made.globalorder)
    return made


def _fixed(mesh, held: dict) -> tuple[dict, dict]:
    """The groups of a `fixed` section, ``held``, each with its table: those that are faces, and those
    that are bodies of the mesh — a group a body region of its name, the rest held as faces, whose
    pattern refuses one that is no face."""
    bodies = set(_regions(mesh)[ngsolve.VOL])
    return ({g: t for g, t in held.items() if g not in bodies}, {g: t for g, t in held.items() if g in bodies})


def coefficient(case: dict, step: str, physics: str, mesh, property: str):
    """The property ``property`` as a coefficient over the bodies: each body's value, from its
    `coefficient` section. Each read back from the coefficient at a point of its body. Refused, a
    LookupError: a group that is no body of the mesh, or a body of the mesh with no value."""
    held = {g: t[property] for g, t in tables.groups(case, tables.COEFFICIENT, step, physics).items()
            if property in t}
    _pattern(mesh, ngsolve.VOL, held)
    bare = sorted(set(mesh.GetMaterials()) - set(held))
    if bare:
        raise LookupError(say("{property} has no value on the bodies {bodies}", property=property, bodies=bare))
    made = mesh.MaterialCF(held)
    for group in held:
        _used(tables.heading(tables.COEFFICIENT, step, physics, group), property,
              made(_point(mesh, ngsolve.VOL, group)))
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
    faces, bodies = _fixed(mesh, _values(case, tables.FIXED, step, physics))
    for vb, held, cf in ((ngsolve.BND, faces, mesh.BoundaryCF), (ngsolve.VOL, bodies, mesh.MaterialCF)):
        if not held:
            continue
        solution.Set(cf(held), vb, dual=True, definedon=ngsolve.Region(mesh, vb, _pattern(mesh, vb, held)))
        values = solution.vec.FV().NumPy()
        for group, value in held.items():
            found = {float(values[solution.space.GetDofNrs(ngsolve.NodeId(ngsolve.VERTEX, v))[0]])
                     for v in _nodes(mesh, vb, group)}
            _used(tables.heading(tables.FIXED, step, physics, group), tables.VALUE,
                  found.pop() if len(found) == 1 else value)    # a value varying along it: as handed
    return solution


def fluxes(case: dict, step: str, physics: str, mesh, test):
    """The sum of each face's flux term, its value times ``test`` over the face, from its `flux`
    section — zero where none has one. Each value read back from the term's coefficient at a point
    of its face."""
    held = _values(case, tables.FLUX, step, physics)
    if not held:
        return 0 * test * ngsolve.dx
    made = mesh.BoundaryCF(held)
    for group in held:
        _used(tables.heading(tables.FLUX, step, physics, group), tables.VALUE,
              made(_point(mesh, ngsolve.BND, group)))
    return made * test * ngsolve.ds(definedon=ngsolve.Region(mesh, ngsolve.BND, _pattern(mesh, ngsolve.BND, held)))


def sources(case: dict, step: str, physics: str, mesh, test):
    """The sum of each body's source term, its value times ``test`` over the body, from its
    `source` section — zero where none has one. Each value read back from the term's coefficient at
    a point of its body."""
    held = _values(case, tables.SOURCE, step, physics)
    if not held:
        return 0 * test * ngsolve.dx
    made = mesh.MaterialCF(held)
    for group in held:
        _used(tables.heading(tables.SOURCE, step, physics, group), tables.VALUE,
              made(_point(mesh, ngsolve.VOL, group)))
    return made * test * ngsolve.dx(definedon=ngsolve.Region(mesh, ngsolve.VOL, _pattern(mesh, ngsolve.VOL, held)))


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
    _used(tables.heading(tables.NUMERICS, step), tables.SOLVER, solver)   # an inverse keeps no name: as handed
    with ngsolve.TaskManager():
        return SOLVES[kind](step, parts[0], solver)


def _stationary(step: str, part: Part, solver: str) -> dict:
    """One assembly and one direct solve, the field's fixed values kept: the free values solve
    A u = f less what the fixed ones give."""
    reporting.step(f"{step}: assemble")
    a = ngsolve.BilinearForm(part.space)
    a += part.form
    a.Assemble()
    f = ngsolve.LinearForm(part.space)
    f += part.load
    f.Assemble()
    reporting.step(f"{step}: solve")
    rest = f.vec.CreateVector()
    rest.data = f.vec - a.mat * part.field.vec
    part.field.vec.data += a.mat.Inverse(part.space.FreeDofs(), inverse=solver) * rest
    reporting.norm(ngsolve.Norm(part.field.vec), solve=step)
    return {part.unknown: part.field}


#: How a step of each kind is solved, by the tables' word for its kind.
SOLVES = {STATIONARY: _stationary}


# ------------------------------------------------------------------ the export

def export(case: dict, mesh, fields: dict) -> None:
    """Each node's values into the file `[case]` names, `nodes.npz`, the export of femkit's program
    package in its one form (translation.md § 12.5, its one home), which the package's read takes:
    `x`, `y` and, in 3-D, `z`, each node's coordinate in the engine's length unit; one array for
    each field, by its name, its value at each node; and `in_<region>` for each region of the mesh,
    whether each node lies in it. Written by NumPy to a name beside it, then renamed whole
    into place. Refused, a ValueError: a field of more than one component, or named as a
    coordinate."""
    file = setting(case, None, None, tables.EXPORT)
    points = mesh.ngmesh.Coordinates()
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
            inside[sorted(_nodes(mesh, vb, name))] = True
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


def _pattern(mesh, vb, groups) -> str:
    """The pattern NGSolve selects the regions ``groups`` by, each matched whole, as written.
    Refused, a LookupError: a group that is no region of that kind in the mesh."""
    held = set(_regions(mesh).get(vb, ()))
    missing = [g for g in groups if g not in held]
    if missing:
        kind = {ngsolve.VOL: "body", ngsolve.BND: "face"}.get(vb, "region")
        raise LookupError(say("{missing}: no {kind} of the mesh of that name (it has: {held})", missing=missing,
                              kind=say(kind), held=sorted(held)))
    return "|".join(re.escape(g) for g in groups)


def _elements(mesh, vb, group):
    return ngsolve.Region(mesh, vb, _pattern(mesh, vb, [group])).Elements()


def _point(mesh, vb, group):
    """A point inside an element of ``group``: its vertices' centre, as NGSolve maps it."""
    points = mesh.ngmesh.Coordinates()
    element = next(iter(_elements(mesh, vb, group)))
    centre = points[[v.nr for v in element.vertices]].mean(axis=0)
    return mesh(*centre, VOL_or_BND=vb)


def _nodes(mesh, vb, group) -> set[int]:
    """The nodes of ``group``'s elements."""
    return {v.nr for element in _elements(mesh, vb, group) for v in element.vertices}


def _values(case: dict, section: str, step: str, physics: str) -> dict:
    """Each group's `value` in ``section``. Refused, a LookupError: a group section with none."""
    held = tables.groups(case, section, step, physics)
    bare = [g for g, t in held.items() if tables.VALUE not in t]
    if bare:
        raise LookupError(say("{sections} has no {key}", sections=[f"[{tables.heading(section, step, physics, g)}]"
                                                                   for g in bare], key=tables.VALUE))
    return {g: t[tables.VALUE] for g, t in held.items()}


def _used(section: str, key: str, value) -> None:
    """One value used, reported by its section and key, spelled as the tables spell it."""
    if isinstance(value, numpy.generic):
        value = value.item()
    reporting.values([(section, key, tables.spell(value))])
