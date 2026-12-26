"""The one store (models.md § 3; framework.md §§ 1.1, 5), whole: its vocabulary, its rule of
coordinates, the one check of a typed value, its one writer and its one reader.

**The check** (`checked`) holds a returned value to its declaration — a definition's or an
observable's alike: a plain number of its declared type — an `int` a whole number, however returned
(`4` or `4.0`, kept as the integer it is), a `float` a finite real number, a whole one among them,
kept as the double it is, a `complex` a finite complex number, Python's or numpy's — or, for a value
declared over named dimensions, an xarray DataArray of its type over exactly those dimensions, a
coordinate for each and no other — xarray keeps one a selection leaves, `y` after `.sel(y=0.5)` —
every value finite. Never its physical dimension: that is the person's promise, written as its
unit. What does not hold is `Failed`, with the line of the person's file and why, a sentence made by
the message renderer: the value as Python writes it (`returned`), cut at its one length (core.md
§ 12). Before a part's file is written, `one_set` holds its observables to one set of coordinates
along each dimension two of them lie over (models.md § 5.2): xarray, left to itself, joins them and
fills the gaps with NaN.

**The check of a standard form** (`formed`) holds a dataset a parser's read or a translator returns
to the `form` of its form's row (workflow.md §§ 2.2, 2.4) — in `artifacts.toml`, or under the
translator's `gives`: its dimension, its coordinates with their units — an optional one where
present — each variable its `form` states, over the dimension in its unit; where its values lie in
groups, the coordinate of the groups' names and the membership over the dimension and the groups;
each other variable over the dimension with its `units`, at least one where its `form` states no
variable; every value finite.

**The vocabulary** (models.md § 3, "One vocabulary"): the names the store writes its attributes
under — `UNITS`, `DECLARED_UNIT`, `LONG_NAME`, `DECLARED_TYPE`, `COORDINATES`, `SCHEMA` — have their
one home here; every reader reads by them, and femkit's process builds what the writer is handed by
them. Beside them, the one rule of which variables are coordinates (`coordinates`) and of the
coordinates along each dimension of a variable (`along`), by the CF conventions; and the one walk of
an array as the reader gives it, nested lists, point by point with its coordinates there (`points`).

**The writer** (`write`, and `write_dataset` for a standard form, under its set's folder by
`write_form`) keeps every declared output
femkit keeps as netCDF, through xarray, inside the environment that computed it (models.md § 3,
"One store"): each variable over its named dimensions with the attributes it is handed, a table by
the vocabulary's names, and its `declared_type`; each coordinate with its own; each variable's
`coordinates` written by itself, in the order it is handed them — xarray, left to choose, writes them
in alphabetical order; the file its `schema` and its provenance as global attributes, as the caller
hands them. It writes to a name beside the file and renames it in, whole, leaving nothing where it
cannot write. It runs in a process of its own with one thread, so it holds no lock.

**The reader** (`read`) is handed a file's bytes, which `persist` read — only `persist` opens a file
in the control process (framework.md § 1, rule 1) — and gives its contents as plain data, through
netCDF4, which needs no xarray: `{"attributes": {...}, "variables": {name: {"dimensions": [...],
"attributes": {...}, "values": [...]}}}`, each value a plain number of its stored type, a complex one
by netCDF4's complex convention. It holds the one lock around the netCDF-C library while it reads
(`LOCK`, core.md § 4), so no two threads of femkit's process, the web server's, are inside the library
at once. Each file's model names it as its reader (`StoredFile.READER`, models.md § 3), and
`schema.read_record` hands it the bytes and validates what it gives into that model.

Standard library only at import, and the message renderer (framework.md §§ 1, 1.1): xarray, which
only the environments it writes in provide, is imported where it writes or checks an array; netCDF4
where it reads, and numpy in each function that uses it, for femkit's start-up time. So it travels with every program that writes the store, and femkit's own process imports it
by the same name.
"""

from __future__ import annotations

import cmath
import itertools
import math
import os
import threading
from typing import Any, Iterator, Mapping, Sequence

from femkit.core.sentence import Sentence, returned, say

#: How each declared type is held in a file of the store: netCDF's 64-bit integer, its double, and
#: netCDF4's complex convention.
DTYPES = {"int": "i8", "float": "f8", "complex": "c16"}
#: The names the store writes its attributes under, their one home (models.md § 3, "One vocabulary"):
#: a file's shape, which its reader checks (core.md § 4); a variable's `units`, the unit its values are
#: in — SI, spelt as `Units.coherent` spells it — and `declared_unit`, the unit it was declared in; a
#: value's description, `long_name`, and its declared type, `declared_type`; and, by the CF
#: conventions, the coordinates a variable lies on beside its dimensions' own, `coordinates`.
SCHEMA = "schema"
UNITS, DECLARED_UNIT = "units", "declared_unit"
LONG_NAME, DECLARED_TYPE = "long_name", "declared_type"
COORDINATES = "coordinates"
#: A file of the one store — a study's kept definitions, a case's observables, what an output
#: translator gives — is netCDF, and named so (models.md § 3).
SUFFIX = ".nc"
#: Held around every call into the netCDF-C library in a process, so no two threads — the web
#: server's — are inside it at once (core.md § 4): its reader holds it; its writer runs in a process
#: of its own with one thread.
LOCK = threading.Lock()


class Failed(Exception):
    """A returned value that does not hold to its declaration: the line of the person's file, and
    why, a sentence (core.md § 12)."""

    def __init__(self, line: int | None, reason: Sentence):
        super().__init__(reason)
        self.line, self.reason = line, reason


def checked(kind: str, value: Any, line: int | None, dims: Mapping[str, Any] | None = None) -> Any:
    """``value``, a function's result, as its declaration holds it: a plain number of the type
    ``kind`` — or, given ``dims``, the dimensions it is declared over by name, an xarray DataArray of
    that type over exactly them, a coordinate for each and no other, every value finite; else
    `Failed`, saying what it is instead, at ``line``."""
    if dims:
        return _array(kind, value, line, dims)
    # inside: start-up time, femkit's start importing this module (framework.md § 1.1, rule 1)
    import numpy
    real = (float, numpy.floating, int, numpy.integer)       # a whole number is a float's value too
    if kind in ("int", "float") and isinstance(value, real) and not isinstance(value, (bool, numpy.bool_)):
        whole = isinstance(value, (int, numpy.integer))
        if not whole and not math.isfinite(value):
            raise Failed(line, say("returned {value}, which is no finite number", value=returned(value)))
        if kind == "float":
            return float(value)
        if whole or float(value).is_integer():          # an `int` holds a whole number, 4 and 4.0 alike
            return int(value)
        raise Failed(line, say("returned {value}, which is no whole number, and an {int} is one", value=returned(value),
                               int="int"))
    if kind == "complex" and isinstance(value, (complex, numpy.complexfloating)):
        if not cmath.isfinite(value):
            raise Failed(line, say("returned {value}, which is no finite number", value=returned(value)))
        return complex(value)
    raise Failed(line, say("returned {value}, of type {type}, which is no {kind}", value=returned(value),
                           type=type(value).__name__, kind=kind))


def _array(kind: str, value: Any, line: int | None, dims: Mapping[str, Any]) -> Any:
    """An array declared over ``dims``, as `checked` holds it."""
    # inside: xarray only the environment a run enters provides, and femkit's own process imports this
    # module too; numpy for start-up time, femkit's start importing this module
    import numpy
    import xarray
    over = [str(d) for d in dims]
    if not isinstance(value, xarray.DataArray):
        raise Failed(line, say("returned {value}, of type {type}, but it is listed as a {kind} array over {dims}: "
                               "return an xarray DataArray", value=returned(value), type=type(value).__name__,
                               kind=kind, dims=over))
    if set(value.dims) != set(dims) or len(value.dims) != len(dims):
        raise Failed(line, say("returned an array over {held}, but it is listed over {dims}",
                               held=[str(d) for d in value.dims] or say("no dimension"), dims=over))
    lacking = [str(d) for d in dims if d not in value.coords]
    if lacking:
        raise Failed(line, say("returned an array with no coordinate for {dims}: give each dimension one", dims=lacking))
    other = [str(c) for c in value.coords if c not in dims]
    if other:
        raise Failed(line, say("returned an array with a coordinate its declaration does not name, {coordinates}: "
                               "drop it, as {drop} does", coordinates=other, drop=".drop_vars(...)"))
    held = value.dtype.kind
    takes = {"int": "iu", "float": "iuf", "complex": "c"}[kind]
    if held not in takes and not (kind == "int" and held == "f"):
        raise Failed(line, say("returned an array of {dtype}, which holds no {kind}", dtype=str(value.dtype), kind=kind))
    data = numpy.asarray(value.values)
    if not numpy.all(numpy.isfinite(data)):
        raise Failed(line, say("returned an array holding a value that is no finite number"))
    if kind == "int" and held == "f" and not numpy.all(numpy.equal(numpy.mod(data, 1), 0)):
        raise Failed(line, say("returned an array holding a number that is no whole number, and an {int} is one",
                               int="int"))
    return value.astype(DTYPES[kind])


def one_set(arrays: Mapping[str, Any]) -> list[tuple[str, Sentence]]:
    """Each observable of ``arrays`` — a part's, by its name, each a number or an xarray DataArray
    over the loop's dimensions and its own — that lies over a dimension an earlier one lies over with
    other coordinates along it, and why, naming both and the dimension (models.md § 5.2): one file
    holds one set of coordinates along each dimension, and xarray, left to itself, would join them
    and fill the gaps with NaN. None where they agree."""
    # inside: xarray only the environment a run enters provides, and femkit's own process imports this
    # module too; numpy for start-up time, femkit's start importing this module
    import numpy
    import xarray
    seen: dict[str, tuple[str, dict[str, Any]]] = {}       # each dimension: the first observable over it, its coordinates
    out: list[tuple[str, Sentence]] = []
    for name, value in arrays.items():
        if not isinstance(value, xarray.DataArray):
            continue
        for dim in value.dims:
            held = {str(c): value.coords[c].values for c in value.coords if value.coords[c].dims == (dim,)}
            first = seen.setdefault(str(dim), (name, held))
            if first[0] == name:
                continue
            if set(first[1]) != set(held) or not all(numpy.array_equal(first[1][c], held[c]) for c in held):
                out.append((name, say("{observable} and {other} lie over {dimension} with different coordinates "
                                      "along it: return one set of coordinates for {dimension}", observable=first[0],
                                      other=name, dimension=str(dim))))
    return out


def coordinates(dims: Mapping[str, Any], attributes: Mapping[str, Mapping[str, Any]]) -> set[str]:
    """Each variable of a file that is a coordinate, by the CF conventions (models.md § 3): one a
    dimension of the file is named as, or one another variable's `coordinates` names — ``dims`` each
    variable's dimensions, ``attributes`` its attributes, each by its name. The one rule every
    reader takes."""
    over = {str(d) for held in dims.values() for d in held}
    named = {n for a in attributes.values() for n in str(a.get(COORDINATES, "")).split()}
    return {n for n in dims if n in over or n in named}


def along(name: str, dims: Mapping[str, Any], attributes: Mapping[str, Mapping[str, Any]]) -> list[list[str]]:
    """The coordinates along each dimension of the variable ``name``, in its dimensions' order
    (models.md § 3): that dimension's own, where the file has one; else each coordinate its
    `coordinates` names that lies along that dimension alone, in the order it lists them — a group
    stepping together's axes, in the order `[together]` lists them. An empty list for a dimension
    with none."""
    named = str(attributes.get(name, {}).get(COORDINATES, "")).split()
    return [[str(d)] if d in dims else [n for n in named if [str(x) for x in dims.get(n, ())] == [str(d)]]
            for d in dims[name]]


def shape(values: Any) -> list[int]:
    """How many values an array as the reader gives it, nested lists, holds along each of its
    dimensions."""
    out = []
    while isinstance(values, list):
        out.append(len(values))
        values = values[0] if values else None
    return out


def points(values: Any, along: Sequence[Mapping[str, Sequence[Any]]]) -> Iterator[tuple[dict[str, Any], Any]]:
    """Each point of an array as the reader gives it, nested lists, in its order: its coordinates —
    along each of its dimensions, each coordinate ``along`` holds there by its name, with its value at
    the point — and its value."""
    for index in itertools.product(*(range(n) for n in shape(values))):
        value = values
        for i in index:
            value = value[i]
        yield {n: held[i] for there, i in zip(along, index) for n, held in there.items()}, value


def write(path: str, variables: Mapping[str, Mapping[str, Any]], attributes: Mapping[str, Any]) -> None:
    """The file ``path`` of the one store, written whole, through xarray: each of ``variables`` by its
    name — its `type`, its `values` (a list along its `dims`, or a DataArray), its `attributes`, a
    table by the vocabulary's names, with its `declared_type` beside them; and, for a DataArray,
    `coordinates`, each coordinate by its name with its attributes, put on it, those its dimensions
    are not named as written as its `coordinates` in the order they are handed (models.md § 3) — and
    ``attributes``, its `schema` and its provenance, as the file's own."""
    # inside: xarray only the environment a run enters provides, and femkit's own process imports this
    # module too; numpy for start-up time, femkit's start importing this module
    import numpy
    import xarray
    data, beside = {}, {}
    for name, spec in variables.items():
        values = spec["values"]
        named = dict(spec.get("coordinates") or {})
        if isinstance(values, xarray.DataArray):
            held = values.astype(DTYPES[spec["type"]])
            for coordinate, attrs in named.items():
                held.coords[coordinate].attrs.update(attrs)
        else:
            held = xarray.DataArray(numpy.array(values, dtype=DTYPES[spec["type"]]), dims=tuple(spec["dims"]))
        held.attrs = {**spec["attributes"], DECLARED_TYPE: spec["type"]}
        data[name] = held
        beside[name] = [c for c in named if c not in held.dims]
    dataset = xarray.Dataset(data, attrs=dict(attributes))
    for name, named in beside.items():           # its own order: xarray, left to choose, writes them alphabetically
        if named:
            dataset[name].encoding[COORDINATES] = " ".join(named)
    part = path + ".part"
    dataset.to_netcdf(part, engine="netcdf4", auto_complex=True,           # one thread: the writer's own process
                      encoding={name: {"_FillValue": None} for name in [*data, *dataset.coords]})
    os.replace(part, path)


def formed(dataset: Any, form: Mapping[str, Any]) -> Sentence | None:
    """Why ``dataset`` is not of the standard form ``form`` declares, a sentence, or None
    (workflow.md § 2.4)."""
    # inside: xarray only the environment a run enters provides, and femkit's own process imports this
    # module too; numpy for start-up time, femkit's start importing this module
    import numpy
    import xarray
    if not isinstance(dataset, xarray.Dataset):
        return say("returned {value}, of type {type}: an xarray Dataset", value=returned(dataset),
                   type=type(dataset).__name__)
    over, groups, member = form["over"], form.get("groups"), form.get("membership")
    variables = form.get("variables") or {}
    for name, unit in {**form["coordinates"], **{k: v for k, v in form.get("optional", {}).items()
                                                  if k in dataset.variables}}.items():
        if name not in dataset.variables:
            return say("it holds no coordinate {name}", name=name)
        if dataset[name].dims != (over,) or dataset[name].attrs.get(UNITS) != unit:
            return say("{name} is not over {over} in {unit}", name=name, over=over, unit=unit)
    for name, unit in variables.items():
        if name not in dataset.data_vars:
            return say("it holds no variable {name}", name=name)
        if dataset[name].dims != (over,) or dataset[name].attrs.get(UNITS) != unit:
            return say("{name} is not over {over} in {unit}", name=name, over=over, unit=unit)
    if groups is not None and (groups not in dataset.variables or dataset[groups].dims != (groups,)):
        return say("it holds no coordinate {groups} of the groups' names", groups=groups)
    if groups is not None and (member not in dataset.variables or set(dataset[member].dims) != {over, groups}):
        return say("it holds no {member} over {over} and {groups}", member=member, over=over, groups=groups)
    known = {*form["coordinates"], *form.get("optional", {}), *variables, groups, member}
    fields = [v for v in dataset.data_vars if v not in known]
    if not fields and not variables:
        return say("it holds no field")
    for name in fields:
        held = dataset[name]
        if held.dims != (over,) or UNITS not in held.attrs:
            return say("the field {name} is not over {over} with its units", name=str(name), over=over)
    for name in [*variables, *fields]:
        if not numpy.all(numpy.isfinite(numpy.asarray(dataset[name].values))):
            return say("the field {name} holds a value that is no finite number", name=str(name))
    return None


def write_dataset(path: str, dataset: Any, attributes: Mapping[str, Any]) -> None:
    """A standard form's file of the one store, written whole, through xarray: ``dataset`` with
    ``attributes``, its provenance, as the file's own; nothing left where it cannot be written."""
    held = dataset.copy()
    held.attrs = {**held.attrs, **dict(attributes)}
    part = path + ".part"
    try:
        held.to_netcdf(part, engine="netcdf4", encoding={name: {"_FillValue": None}
                                                         for name in [*held.data_vars, *held.coords]
                                                         if held[name].dtype.kind != "O"})
    except BaseException:
        if os.path.exists(part):
            os.remove(part)
        raise
    os.replace(part, path)


def write_form(set_name: str | None, file: str, dataset: Any, attributes: Mapping[str, Any]) -> str:
    """One set's standard form, ``dataset`` written as ``file`` with ``attributes`` (`write_dataset`),
    under its set's folder, ``set_name``, where the case has a loop (jobs.md § 5.6): the file written,
    by its path. What the read and a translate stage write alike (workflow.md § 2.4)."""
    written = os.path.join(set_name, file) if set_name else file
    os.makedirs(os.path.dirname(written) or ".", exist_ok=True)
    write_dataset(written, dataset, attributes)
    return written


def read(data: bytes, name: str = "") -> dict[str, Any]:
    """A file of the one store, handed as its bytes, ``name`` the file's own, as plain data
    (models.md § 3): its global attributes, and each variable's dimensions, attributes and values, each
    value a plain number of its stored type, an attribute a numpy number gave as its value — read
    through netCDF4, without xarray, under `LOCK`. An `OSError` where the bytes are no netCDF."""
    # inside: start-up time, femkit's start importing this module (framework.md § 1.1, rule 1)
    import netCDF4
    import numpy
    with LOCK, netCDF4.Dataset(name or f"store{SUFFIX}", memory=data, auto_complex=True) as ds:
        return {"attributes": {k: _plain(ds.getncattr(k)) for k in ds.ncattrs()},
                "variables": {n: {"dimensions": list(v.dimensions),
                                  "attributes": {k: _plain(v.getncattr(k)) for k in v.ncattrs()},
                                  "values": numpy.ma.getdata(v[:]).tolist()}
                              for n, v in ds.variables.items()}}


def _plain(value: Any) -> Any:
    """An attribute as netCDF4 gives it, as plain Python: a numpy number its value."""
    return value.item() if hasattr(value, "item") and getattr(value, "shape", None) == () else value
