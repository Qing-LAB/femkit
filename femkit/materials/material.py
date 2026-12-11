"""A material's file, `materials/<name>/material.toml` (materials.md § 3), its rules and its check.

A material holds each property by its name in the property list (§ 1), and each property one or
more datasets, each named by its source. A dataset is exactly one of three forms, told by the one
key of `FORMS` it states — one stating none, or several, does not load: a `value`, a real
constant; a `table`, a file beside this one with its digest, the variable its first column is
written in and how it is read between rows; a `model`, a dispersion model of femkit's list (§ 2)
with its parameters. Every dataset states its `convention`, `source` and `range` — `stated`
fields (core.md § 2): a file being written may lack them, and `project check` asks for each —
and, where they matter, the `temperature` its data holds at and the `uncertainty` its source
gives. Its value, its range's bounds, its temperature and its model's parameters are quantities
in the one form (core.md § 11) — `{value, unit}`, a plain number where it has no unit, a range's
two bounds `{value = [from, to], unit}` — naming no definition, since a material cites nothing
(projects.md § 3): the `quantity` kind `constant` (core.md § 2), read exactly by `quantity`. A
table's file is read by `rows`, the one reader of its shape.

A dataset held under an equivalent form answers the property it is a form of (§ 1): `answering`
is the one reading of which dataset answers which property, and `varies_with` of the variable a
dataset varies with (§ 6).

The rules a dataset keeps are written once, here, as `faults`: what `project check` finds on a
material, and what a case taking the dataset refuses (materials.md § 6; femkit/materials/data.py)
— the same rules, the same codes, never one trusting the other. Each fault is at its key from the
dataset's own (core.md § 10):
- `bad-quantity`: a value, a range, a temperature, a unit or a model's parameter that does not
  read as a quantity in the one form — a text saying the table to write — or a range of other than
  two bounds (core.md § 11);
- `wrong-dimension`: a value outside its property's dimension; a table's unit, a range, a
  temperature or a model's parameter outside the dimensions it may have — for a unit, the units
  of its variable's dimension its choices;
- `not-stated`: a dataset missing a stated field, or a table its `sha256` — the file's digest its
  right value — at that field's key;
- `bad-table`, at `table`: a table's file not of the shape § 3 states, naming its line (one not
  there, or that cannot be read, is the door's finding);
- `digest-differs`, at `sha256`: a table whose file's SHA-256 is not the one stated — the digest
  it has now its right value; said once the file reads, so the digest offered is that of a table
  that reads;
- `no-such-variable`, at `variable.name`: a variable its property's data does not vary with —
  the property's variables its choices;
- `outside-table`, at `range`: a table's range of `all`, or one beyond its first and last rows,
  naming the rows' extent; `range-reversed`, at `range`: a table's range whose first bound is not
  below its second, naming the rows' extent;
- `no-such-model`, at `model`: a model the list lacks, or one that gives another property than
  the one its dataset is held under — the models giving this property its choices;
- `parameter-missing`, `no-such-parameter`, at `parameters.<p>`: a parameter of its model not
  given; one its model does not have — its model's its choices;
- `wrong-convention`, at `convention`: a model's dataset stating another convention than its
  model is written in — the model's its right value.

The check of a material alone (models.md § 11.1) finds each, and `dataset-twice`, at
`properties.<form>.<dataset>`: one dataset's name held under a property and under its equivalent
form, naming both.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from fractions import Fraction
from typing import Annotated, Any, Iterator, Literal, Mapping, NamedTuple, Sequence, Union

from pydantic import BaseModel, Discriminator, Field, Tag, create_model

from femkit.core import persist
from femkit.core.text import count
from femkit.core.issues import Issue
from femkit.core.schema import (SHA256, DeclaredKey, Measure, Measured, Model, NumberOrName, as_quantity,
                                as_reference, closest, field_extras, matching, written_keys)
from femkit.core.units import Dimension, Quantity, UnitError, Units, decimal, number
from femkit.core.sentence import Sentence, in_file, one_of, say, spoken
from femkit.definitions.dispersion import CONDITIONS, REAL, Convention, Dispersion, DispersionModel, Parameter
from femkit.definitions.properties import Property
from femkit.projects.checking import Checking, Registration
from femkit.projects.door import Held, ProjectPart
from femkit.projects.layout import held as holding
from femkit.projects.schemas import PartFile

KEY = "materials.material"   # the key the layout names this schema by (projects.md § 4)
PROPERTIES = "properties"    # the table holding each property, by its name in the property list
PARAMETERS = "parameters"    # a model's dataset's table of its parameters, by name (materials.md § 3)

# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
DATASET_SECTION = "6-materials.md#a-dataset-a-value-a-table-or-a-formula"
TABLE_SECTION = "6-materials.md#a-table"
FORMULA_SECTION = "6-materials.md#a-formula"
PROPERTY_SECTION = "6-materials.md#refractive-index-or-permittivity"
VARYING_SECTION = "6-materials.md#data-that-varies-in-a-static-calculation"


#: What every dataset states, whatever its form (materials.md § 3), in this order: its convention,
#: source and range; the value of each variable its data holds at — a key for each of
#: `CONDITIONS`, named as its variable is (materials.md §§ 2, 3), made from that one declaration;
#: and the uncertainty its source gives.
Stated = create_model(
    "Stated", __base__=Model, __module__=__name__,
    __doc__="What every dataset states, whatever its form (materials.md § 3).",
    convention=(Convention | None, Field(default=None, description="the convention of the source's complex values",
                                         json_schema_extra={"stated": True, "manual": DATASET_SECTION})),
    source=(str | None, Field(default=None, description="where the data comes from: a citation, with its DOI where "
                                                        "it has one",
                              json_schema_extra={"stated": True})),
    range=(Literal["all"] | Measure[list[NumberOrName]] | None, as_quantity(
        "where the data holds: `all`, or `{value = [from, to], unit = \"…\"}` in its variable", "constant",
        default=None, extra={"stated": True, "manual": VARYING_SECTION})),
    **{name: (Measured | None, as_quantity(f"the {name} its data holds at, where it matters", "constant",
                                           default=None))
       for name in CONDITIONS},
    uncertainty=(str | None, Field(default=None, description="the uncertainty, as its source gives it")),
)


class ValueDataset(Stated):
    """A dataset that is a real constant (materials.md § 3)."""

    value: Measured = as_quantity("a real constant: `{value, unit}`, a plain number where it has no unit", "constant")


class TableVariable(Model):
    """A table's first column: the variable it is written in, and its unit (materials.md § 3)."""

    name: str = Field(description="the variable, by name, such as `wavelength`")
    unit: str = as_quantity("the unit of its column", "unit")


class TableDataset(Stated):
    """A dataset that is a table: a file beside the material's own (materials.md § 3)."""

    table: str = as_reference("its CSV file, by path in the material's folder: a header row, then a row per point, "
                              "the variable increasing", "file", extra={"manual": TABLE_SECTION})
    sha256: str | None = matching(SHA256, default=None, description="its file's SHA-256, so a changed table is "
                                                                     "noticed",
                                  json_schema_extra={"manual": TABLE_SECTION})
    variable: TableVariable = Field(description="the first column's variable and unit")
    interpolation: Literal["linear"] = Field(description="how it is read between two rows",
                                             json_schema_extra={"doc": "material-data.md § 5", "manual": TABLE_SECTION})


#: A dispersion model's parameter as a file writes it: a quantity in the one form, or, for a list of
#: terms the model sums, a list of tables of them.
ParameterValue = Union[Measured, list[dict[str, Measured]]]


class Modelled(Stated):
    """A dataset that is a dispersion model with its parameters (materials.md §§ 2, 3)."""

    model: str = Field(description="the dispersion model, by name",
                       json_schema_extra={"doc": "materials.md § 2", "manual": FORMULA_SECTION})
    parameters: dict[str, ParameterValue] = as_quantity(
        "its parameters, by name: each a quantity, or, for a sum of terms, a list of tables", "constant",
        default_factory=dict, extra={"manual": FORMULA_SECTION})


#: The three forms of a dataset, each by the key that states it: a dataset states exactly one.
FORMS: dict[str, type[Stated]] = {"value": ValueDataset, "table": TableDataset, "model": Modelled}


def _form(value: Any) -> str | None:
    """Which form a dataset is: the one key of `FORMS` it states; None for none or several."""
    given = [key for key in FORMS if holding(value, key) is not None]
    return given[0] if len(given) == 1 else None


Dataset = Annotated[Union[tuple(Annotated[model, Tag(key)] for key, model in FORMS.items())],
                    Discriminator(_form, custom_error_type="dataset-form",
                                  custom_error_message="a dataset has exactly one of `value`, `table` and `model`")]

#: Each field a dataset states, as its file writes it (core.md § 2, `stated`).
STATED = tuple(field.alias or name for name, field in Stated.model_fields.items() if field_extras(field).get("stated"))


class Material(PartFile):
    """`materials/<name>/material.toml`: a material — each property, by its name in the property
    list, holding its datasets by the names of their sources (materials.md § 3)."""

    display: str = Field(description="the name shown for it; other files name it by its folder's name")
    formula: str | None = Field(default=None, description="its chemical formula, as `Au` or `SiO2`")
    aliases: list[str] = Field(default_factory=list, description="other names it goes by, for you to read")
    properties: dict[str, dict[str, Dataset]] = Field(
        default_factory=dict, description="each property, by name, holding its datasets, each named after its "
                                          "source",
        json_schema_extra={"doc": "materials.md § 3", "manual": PROPERTY_SECTION})
    notes: dict[str, Any] = Field(default_factory=dict, description="anything you keep with the material; femkit "
                                                                 "ignores it")


# ------------------------------------------------------------------ a table's file

class TableError(ValueError):
    """A table's file not of the shape materials.md § 3 states: the line it is at, from 1, and why,
    a sentence with its values (core.md § 12)."""

    def __init__(self, line: int, why: Sentence):
        self.line, self.why = line, why
        self.sentence = say("line {line}: {why}", line=say(str(line)), why=why)
        super().__init__(self.sentence)


@dataclass(frozen=True)
class Rows:
    """A table's file as read (materials.md § 3): its columns' names, and each point — its
    variable, in its column's unit, then its value's columns in the property's unit: the value,
    or its real and imaginary parts in the dataset's convention — every number exact; and the
    line each point is on, from 1."""

    names: tuple[str, ...]
    points: tuple[tuple[Fraction, ...], ...]
    lines: tuple[int, ...]


def _numbers(row: list[str]) -> bool:
    """Whether every cell of ``row`` reads as a decimal number."""
    try:
        for cell in row:
            number(cell.strip())
    except UnitError:
        return False
    return True


def rows(data: bytes, convention: Convention | None) -> Rows:
    """A table's file read (materials.md § 3): UTF-8 text, comma-separated; a first row naming its
    columns — one of numbers is refused, since its point would be lost — then one row per point,
    its variable increasing strictly, blank lines at its end ignored; each value a decimal number,
    read exactly (core.md § 11); 2 columns for `real` data and 3 for complex — either, while its
    convention is not stated. A `TableError` naming the line otherwise."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TableError(data[:exc.start].count(b"\n") + 1, say("this is not UTF-8 text")) from None
    wanted = (2,) if convention == REAL else (3,) if convention is not None else (2, 3)
    shape = {2: say("2 — the variable and the value"), 3: say("3 — the variable, then the real and imaginary parts")}
    reader = csv.reader(io.StringIO(text, newline=""))
    names: tuple[str, ...] | None = None
    points: list[tuple[Fraction, ...]] = []
    lines: list[int] = []
    blank: int | None = None                                # the first blank line since the last row
    for row in reader:
        line = reader.line_num
        if not any(cell.strip() for cell in row):
            blank = line if blank is None else blank
            continue
        if blank is not None:
            raise TableError(blank, say("is empty, with rows after it: remove it"))
        if names is None:
            if len(row) not in wanted:
                raise TableError(line, say("names {count}; a table of {convention} data has {shapes}",
                                           count=say(count(len(row), "column")), convention=say(convention or "such"),
                                           shapes=one_of(shape[n] for n in wanted)))
            if _numbers(row):
                raise TableError(line, say("holds numbers; the first row names the columns, such as {example}",
                                           example="wavelength,n,k"))
            names = tuple(cell.strip() for cell in row)
            continue
        if len(row) != len(names):
            raise TableError(line, say("holds {count}, and the first row names {columns}",
                                       count=say(count(len(row), "value")), columns=say(count(len(names), "column"))))
        try:
            point = tuple(number(cell.strip()) for cell in row)
        except UnitError as exc:
            raise TableError(line, exc.sentence) from None
        if points and point[0] <= points[-1][0]:
            raise TableError(line, say("its variable does not increase from the row before"))
        points.append(point)
        lines.append(line)
    if names is None or not points:
        raise TableError(blank or reader.line_num + 1, say("a table needs a first row naming its columns, then a row "
                                                           "for each point"))
    return Rows(names, tuple(points), tuple(lines))


# ------------------------------------------------------------------ what a dataset answers

class Answer(NamedTuple):
    """A dataset as it answers a property (materials.md § 1): the property it is held under — the
    one it answers, or an equivalent form of it — and the dataset, as loaded."""

    form: str
    data: Any


def answering(properties: Mapping[str, Property], held: Mapping[str, Mapping[str, Any]]) -> dict[str, dict[str, Answer]]:
    """A material's datasets, by the property each answers and then by name (materials.md § 1):
    a property's own, and those held under each of its equivalent forms. One held under an
    equivalent is listed under the property it is a form of, never its own, since no formulation
    reads an equivalent form; where one name is held under both, the property's own answers, and
    the material's check finds it (`dataset-twice`)."""
    out: dict[str, dict[str, Answer]] = {}
    for form, sets in held.items():
        for prop in [p for p, listed in properties.items() if form in listed.equivalents] or [form]:
            mine = out.setdefault(prop, {})
            for name, data in sets.items():
                if name not in mine or form == prop:
                    mine[name] = Answer(form, data)
    return out


def varies_with(dataset: Any, dispersion: Dispersion) -> str | None:
    """The variable a dataset varies with (materials.md § 6): a table's, a model's; None for a
    value, and for a model the list lacks — its own finding says why."""
    if isinstance(dataset, TableDataset):
        return dataset.variable.name
    if isinstance(dataset, Modelled) and dataset.model in dispersion.models:
        return dispersion.models[dataset.model].variable
    return None


# ------------------------------------------------------------------ the rules a dataset keeps

class DatasetFault(NamedTuple):
    """What is wrong at one key of a dataset (module docstring): its keys from the dataset's own,
    the code a finding of `project check` — or a case's refusal — carries, one sentence saying
    what is written and what would be right, and the one value, or the values, that would be —
    each a plain value, as the file would hold it."""

    keys: tuple[str, ...]
    code: str
    sentence: Sentence
    right: Any = None
    choices: tuple[str, ...] = ()


class Span(NamedTuple):
    """A range read (materials.md § 3): the variable its bounds are given in the forms of — None
    where no variable is known to hold them to — and its two bounds, as written, in order."""

    variable: str | None
    bounds: tuple[Quantity, Quantity]


def quantity(value: Any, units: Units) -> Quantity:
    """A value as a material's file writes it, read exactly by the units' one reader (core.md
    § 11): `{value, unit}`, or a plain number where it has no unit — naming no definition, since a
    material cites nothing. A `UnitError` saying what would be right for anything else — a text,
    the table to write; a binary float, TOML's `inf` or `nan`; a truth value, a list."""
    return units.measure(value)


def _a(words: str) -> Sentence:
    return say(("an " if words[0] in "aeiou" else "a ") + words)


def kind(dimension: Dimension, units: Units, dispersion: Dispersion) -> Sentence:
    """A dimension in a person's words, a sentence's part: a number with no unit; one of the unit
    table's base dimensions, or its square or cube — `a length squared`; else the variable of that
    dimension — `a photon energy`; else its base dimensions with their powers."""
    if not dimension:
        return say("a number with no unit")
    if len(dimension) == 1 and dimension[0][1] in (1, 2, 3):
        base, power = dimension[0]
        return _a(str(spoken(base)) + ("", "", " squared", " cubed")[power])
    named = next((v for v, held in dispersion.variables.items() if units.unit(held.unit).dimension == dimension), None)
    if named is not None:
        return _a(str(spoken(named)))
    return say("a quantity of {dimension}", dimension=" ".join(n if p == 1 else f"{n}^{p}" for n, p in dimension))


def key_said(key: str, where: Sentence | None = None) -> Sentence:
    """A key of a dataset as a fault's sentence names what the file writes there — `` `value` `` —
    with which term it is in, for a list's (`_walk`)."""
    return say("{key}{within}", key=key, within=say(" in {where}", where=where) if where else say(""))


def measured(value: Any, what: Sentence, allowed: Sequence[str], units: Units,
             dispersion: Dispersion) -> Quantity | DatasetFault:
    """``value``, what the file writes as ``what`` — a sentence's part naming it — read exactly and
    held to the dimensions of ``allowed`` — a unit of each its declaration gives it (materials.md §§ 2,
    3): the quantity, or the fault — `bad-quantity` or `wrong-dimension` — at no key of its own, its
    caller's."""
    try:
        found = quantity(value, units)
    except UnitError as exc:
        return DatasetFault((), "bad-quantity", say("{what}: {why}", what=what, why=exc.sentence), right=exc.right)
    dimensions = [units.unit(u).dimension for u in allowed]
    if found.dimension not in dimensions:
        needs = one_of(kind(d, units, dispersion) for d in dimensions)
        if not found.dimension and not isinstance(value, BaseModel):
            right = {"value": value, "unit": allowed[0]}
            return DatasetFault((), "wrong-dimension", say("{what} is {value}, a number with no unit; it needs {needs}, "
                                                           "as {right}", what=what, value=in_file(value), needs=needs,
                                                           right=in_file(right)), right=right)
        elif dimensions == [()]:
            said = say("{kind}; it needs a number with no unit", kind=kind(found.dimension, units, dispersion))
        else:
            said = say("{kind}; it needs {needs}, in {allowed}", kind=kind(found.dimension, units, dispersion),
                       needs=needs, allowed=one_of(allowed))
        return DatasetFault((), "wrong-dimension", say("{what} is {value}, {said}", what=what, value=in_file(value),
                                                       said=said))
    return found


def model_of(held: Modelled, prop: str, dispersion: Dispersion) -> DispersionModel | DatasetFault:
    """A model's dataset's model (materials.md § 2): one of the list, giving the property ``prop``
    its dataset is held under; else the fault at `model`, `no-such-model`, the models giving
    ``prop`` its choices."""
    model = dispersion.models.get(held.model)
    if model is None or model.gives != prop:
        giving = tuple(sorted(n for n, m in dispersion.models.items() if m.gives == prop))
        said = say("gives the {gives}, not the {property}", gives=spoken(model.gives), property=spoken(prop)) if model \
            else say("is not a dispersion model femkit has")
        return DatasetFault(("model",), "no-such-model", say("{model} {said}", model=held.model, said=said),
                            choices=tuple(closest(held.model, giving)))
    return model


def _walk(name: str, declared: Mapping[str, Parameter], given: Mapping[str, Any], units: Units,
          dispersion: Dispersion, where: Sentence | None = None) -> tuple[dict[str, Quantity], list[DatasetFault]]:
    """Each parameter ``declared`` given, in a dimension it declares, and none it does not
    declare: each that reads, and each fault, at the parameter's key; ``where`` says which term,
    for a list's."""
    read: dict[str, Quantity] = {}
    faults: list[DatasetFault] = []
    within = say(" in {where}", where=where) if where else say("")
    for key, value in given.items():
        if key not in declared:
            faults.append(DatasetFault((key,), "no-such-parameter", say("{model} has no parameter {key}", model=name,
                                                                        key=key_said(key, where)),
                                       choices=tuple(closest(key, declared))))
            continue
        spec = declared[key]
        found = measured(value, key_said(key, where), spec.units, units, dispersion)
        if isinstance(found, DatasetFault):
            faults.append(found._replace(keys=(key,)))
        else:
            read[key] = found
    faults += [DatasetFault((key,), "parameter-missing", say("{model} needs the parameter {key} ({description}){within}; "
                                                             "it is not given", model=name, key=key,
                                                             description=Sentence.plain(declared[key].description),
                                                             within=within))
               for key in declared if key not in given]
    return read, faults


def parameters(held: Modelled, model: DispersionModel, units: Units,
               dispersion: Dispersion) -> tuple[dict[str, Any], list[DatasetFault]]:
    """A model's dataset's parameters (materials.md §§ 2, 3), read and held to its model's
    declaration: each parameter it declares given, in a dimension it declares; none it does not
    declare; each list of terms it sums a list of tables of the terms' own. What
    reads — each parameter a `Quantity`, each list of terms a list of tables of them, a list not
    given empty — and each fault, at its key from `parameters`: a term's at its list's key, its
    sentence saying which term, since an entry is keyed by name, never by position
    (projects.md § 5)."""
    lead = {k: v for k, v in held.parameters.items() if k not in model.sums}
    read, faults = _walk(held.model, model.parameters, lead, units, dispersion)
    faults = [f._replace(choices=tuple(closest(f.keys[0], (*model.parameters, *model.sums))))
              if f.code == "no-such-parameter" else f
              for f in faults]
    sums: dict[str, list[dict[str, Quantity]]] = {s: [] for s in model.sums}
    for key, terms in held.parameters.items():
        if key not in model.sums:
            continue
        if not isinstance(terms, list):
            faults.append(DatasetFault((key,), "bad-quantity", say("{key} is {value}; it is a list of tables, one per "
                                                                   "term", key=key, value=in_file(terms))))
            continue
        for i, term in enumerate(terms, start=1):
            each, found = _walk(held.model, model.sums[key].parameters, term, units, dispersion,
                                say("term {n} of {key}", n=say(str(i)), key=key))
            sums[key].append(each)
            faults += [f._replace(keys=(key,)) for f in found]
    order = list(held.parameters)
    faults.sort(key=lambda f: order.index(f.keys[0]) if f.keys[0] in order else len(order))
    return {**read, **sums}, faults


def column(held: TableDataset, prop: str, listed: Property, units: Units, dispersion: Dispersion) -> list[DatasetFault]:
    """A table's variable (materials.md § 3): one its property ``prop``'s data varies with, and
    its column's unit one of that variable's dimension; else each fault, at `variable.name` or
    `variable.unit` — a unit of another variable the property varies with naming that one."""
    variable = held.variable
    if variable.name not in listed.depends_on or variable.name not in dispersion.variables:
        return [DatasetFault(("variable", "name"), "no-such-variable",
                             say("the {property} of a material varies with no variable called {name}",
                                 property=spoken(prop), name=variable.name),
                             choices=tuple(closest(variable.name, listed.depends_on)))]
    try:
        unit = units.unit(variable.unit)
    except UnitError as exc:
        return [DatasetFault(("variable", "unit"), "bad-quantity", say("the unit {unit} does not read: {why}",
                                                                       unit=in_file(variable.unit), why=exc.sentence))]
    wanted = units.unit(dispersion.variables[variable.name].unit).dimension
    if unit.dimension == wanted:
        return []
    other = next((v for v in listed.depends_on if v in dispersion.variables
                  and units.unit(dispersion.variables[v].unit).dimension == unit.dimension), None)
    then = say("; a column written in it is of the {other}: {line}", other=spoken(other), line=f'name = "{other}"') \
        if other is not None else say("; the {variable} is {kind}", variable=spoken(variable.name),
                                      kind=kind(wanted, units, dispersion))
    said = say("{unit} is a unit of {kind}, not of the {variable}{then}", unit=variable.unit,
               kind=kind(unit.dimension, units, dispersion), variable=spoken(variable.name), then=then)
    return [DatasetFault(("variable", "unit"), "wrong-dimension", said,
                  choices=tuple(sorted(units.of(wanted), key=lambda u: (units.unit(u).value, u))))]


def bounds(held: Stated, variables: Sequence[str], unit: str | None, units: Units,
           dispersion: Dispersion) -> Span | DatasetFault | None:
    """A range read (materials.md § 3): its two bounds under its one unit, `{value = [from, to],
    unit}`, in the forms of one of ``variables`` — the dataset's own, or, for a value, those its
    property depends on — ``unit`` the one a fault's example writes them in. The span — its
    variable None where ``variables`` is empty; None for a range of `all`, or none; else the
    fault at `range`."""
    if not isinstance(held.range, Measure):
        return None
    if len(held.range.value) != 2:
        return DatasetFault(("range",), "bad-quantity", say("the range is {range}: it is two bounds, {form}",
                                                            range=in_file(held.range),
                                                            form='{value = [from, to], unit = "…"}'))
    try:
        low, high = quantity(held.range, units)
    except UnitError as exc:
        return DatasetFault(("range",), "bad-quantity", say("the range is {range}, which does not read: {why}",
                                                            range=in_file(held.range), why=exc.sentence))
    span = (low, high)
    if not variables:
        return Span(None, span)
    variable = next((v for v in variables if all(dispersion.form(b, v, units) for b in span)), None)
    if variable is not None:
        return Span(variable, span)
    names = one_of(spoken(v) for v in variables)
    if not low.dimension:
        example = {"value": held.range.value, "unit": unit} if unit else None
        return DatasetFault(("range",), "wrong-dimension",
                            say("the range is {range}, with no unit; it needs a unit of the {names}{example}",
                                range=in_file(held.range), names=names,
                                example=say(", as {example}", example=in_file(example)) if example else say("")),
                            right=example)
    forms = [f for v in variables for f in dispersion.forms(v)]
    needs = one_of(kind(units.unit(dispersion.variables[f].unit).dimension, units, dispersion) for f in forms)
    given = kind(low.dimension, units, dispersion)
    return DatasetFault(("range",), "wrong-dimension", say("the range is {range}, {given}; its bounds are of the "
                                                           "{names}: each {needs}", range=in_file(held.range),
                                                           given=given, names=names, needs=needs))


def extent(held: TableDataset, table: Rows, span: Span | None, units: Units, dispersion: Dispersion) -> DatasetFault | None:
    """A table's range (materials.md § 3): `[from, to]`, from below to, within its first and last
    rows — a table is never extrapolated (material-data.md § 5). A range of `all`, one reversed
    and one beyond the rows are each a fault at `range` naming the rows' extent in the table's
    unit."""
    unit = held.variable.unit
    first, last = table.points[0][0], table.points[-1][0]
    rows_said = say("its rows run from {first} to {last}", first=f"{decimal(first)} {unit}",
                    last=f"{decimal(last)} {unit}")
    if held.range == "all":
        return DatasetFault(("range",), "outside-table", say("a table is never extrapolated, so its range cannot be "
                                                             "{all}: {rows}", all="all", rows=rows_said))
    if span is None or span.variable is None:
        return None
    low, high = span.bounds
    try:
        form = dispersion.form(low, span.variable, units)
        if not low.value < dispersion.stated_as(high, form, units).value:
            return DatasetFault(("range",), "range-reversed", say("the range is {range}, its first bound not below its "
                                                                  "second; {rows}", range=in_file(held.range),
                                                                  rows=rows_said))
        stated = sorted(dispersion.stated_as(b, span.variable, units).value for b in span.bounds)
    except ZeroDivisionError:
        forms = one_of(spoken(f) for f in dispersion.forms(span.variable))
        return DatasetFault(("range",), "bad-quantity", say("the range is {range}, and a spectral position of zero is "
                                                            "no {forms}", range=in_file(held.range), forms=forms))
    scale = units.unit(unit).value
    if stated[0] < first * scale or stated[1] > last * scale:
        return DatasetFault(("range",), "outside-table", say("the range {range} reaches beyond the table, which is "
                                                             "never extrapolated: {rows}", range=in_file(held.range),
                                                             rows=rows_said))
    return None


def faults(held: ValueDataset | TableDataset | Modelled, prop: str, listed: Property, file: bytes | None, units: Units,
           dispersion: Dispersion) -> Iterator[DatasetFault]:
    """Every rule a dataset held under ``prop`` keeps (module docstring), each fault at its key from
    the dataset's own, in the order a person fixes them (materials.md § 3): its form's — a value's;
    a table's variable, its file's shape, its digest and its range; a model's,
    its parameters and its convention — then the value of each variable it holds at (`CONDITIONS`),
    then what it does not state.
    ``file`` is a table's file, as the door read it; None where it is not there — the door's
    finding — and its rules wait. The one rule `project check` finds and a case refuses."""
    if isinstance(held, ValueDataset):
        found = measured(held.value, key_said("value"), [listed.unit], units, dispersion)
        if isinstance(found, DatasetFault):
            yield found._replace(keys=("value",))
        variables = [v for v in listed.depends_on if v in dispersion.variables]
        span = bounds(held, variables, dispersion.variables[variables[0]].unit if variables else None, units,
                      dispersion)
        if isinstance(span, DatasetFault):
            yield span
    elif isinstance(held, TableDataset):
        wrong = column(held, prop, listed, units, dispersion)
        yield from wrong
        span = bounds(held, [] if wrong else [held.variable.name], None if wrong else held.variable.unit, units,
                      dispersion)
        if isinstance(span, DatasetFault):
            yield span
        if file is not None:
            try:
                table = rows(file, held.convention)
            except TableError as exc:
                yield DatasetFault(("table",), "bad-table", say("{table}, {why}", table=held.table, why=exc.sentence))
                table = None
            if table is not None:
                digest = persist.digest(file)
                if held.sha256 is None:
                    yield DatasetFault(("sha256",), "not-stated", say("the table {table} has no {key}, so no case can "
                                                                      "use it yet", table=held.table, key="sha256"),
                                       right=digest)
                elif held.sha256 != digest:
                    yield DatasetFault(("sha256",), "digest-differs", say("{table} changed: its SHA-256 is {digest}, not "
                                                                          "the one written here", table=held.table,
                                                                          digest=digest), right=digest)
            if table is not None and not wrong and not isinstance(span, DatasetFault):
                out = extent(held, table, span, units, dispersion)
                if out is not None:
                    yield out
    else:
        model = model_of(held, prop, dispersion)
        if isinstance(model, DatasetFault):
            yield model
            span = bounds(held, [], None, units, dispersion)
        else:
            yield from (f._replace(keys=(PARAMETERS, *f.keys)) for f in parameters(held, model, units, dispersion)[1])
            if held.convention is not None and held.convention != model.convention:
                yield DatasetFault(("convention",), "wrong-convention",
                                   say("the convention is {convention}, but {model} is written in {its}",
                                       convention=in_file(held.convention), model=held.model,
                                       its=in_file(model.convention)), right=model.convention)
            span = bounds(held, [model.variable], dispersion.variables[model.variable].unit, units, dispersion)
        if isinstance(span, DatasetFault):
            yield span
    for name in CONDITIONS:                     # each a variable: the dispersion list refuses to load otherwise
        given = getattr(held, name)
        if given is not None:
            found = measured(given, say("the {variable}", variable=spoken(name)), [dispersion.variables[name].unit],
                             units, dispersion)
            if isinstance(found, DatasetFault):
                yield found._replace(keys=(name,))
    for key in STATED:
        if getattr(held, key) is None:
            yield DatasetFault((key,), "not-stated", say("the dataset has no {key}, so no case can use it yet", key=key))


# ------------------------------------------------------------------ the check

def check(c: Checking, part: ProjectPart) -> Iterator[Issue]:
    """The findings on a material alone (module docstring), from the check frame's property list,
    dispersion list and unit table, and the files the door read beside it (projects.md § 6): each
    dataset's `faults`, at its key, and the names held twice."""
    material: Material = part.data
    files: Mapping[str, Held] = c.opened.held_by(part.address)
    for name, datasets in material.properties.items():
        listed = c.properties.get(name)
        if listed is None:
            yield c.issue(part, PROPERTIES, name, code="no-such-property", choices=closest(name, sorted(c.properties)),
                          sentence=say("{name} is not a material property femkit has", name=name))
            continue
        for dataset, held in datasets.items():
            file = files.get(held.table) if isinstance(held, TableDataset) else None
            for fault in faults(held, name, listed, file.data if file is not None else None, c.units, c.dispersion):
                yield c.issue(part, PROPERTIES, name, dataset, *fault.keys, code=fault.code, sentence=fault.sentence,
                              right=fault.right, choices=fault.choices,
                              label=held.model if fault.code == "no-such-model" else None)
    yield from _twice(c, part, material)


def _twice(c: Checking, part: ProjectPart, material: Material) -> Iterator[Issue]:
    """One dataset's name held under a property and under an equivalent form of it (materials.md
    § 1): it answers the property twice."""
    for name, sets in material.properties.items():
        listed = c.properties.get(name)
        for form in listed.equivalents if listed is not None else ():
            for dataset in sorted(set(sets) & set(material.properties.get(form, {}))):
                yield c.issue(part, PROPERTIES, form, dataset, code="dataset-twice", label=dataset,
                              sentence=say("the dataset {dataset} is under both {name} and {form}, an equivalent "
                                           "form: rename one, as an assignment naming it could mean either",
                                           dataset=dataset, name=name, form=form))


def keys(properties: Mapping[str, Property], dispersion: Dispersion, text: str) -> list[DeclaredKey]:
    """The keys of a material's file ``text`` that the property list or the dispersion list declares,
    not its schema (core.md § 2; projects.md § 7; web.md § 8.3): each property's own key,
    `properties.<name>`, as the list states it — its sentence and its unit — a key like any other,
    written or not; and, for each dataset the text writes, its model's parameters,
    `….parameters.<p>`, as its model states them — a parameter's sentence and its units, a list of
    terms' sentence alone, and each term's parameters as a parameter's, at
    `….parameters.<list>.<p>`. A dataset's model is read from the text as it writes it, set or shown
    commented out; a dataset whose model the text does not write holds each parameter every model
    declaring it agrees on, if they do."""
    written = written_keys(text)
    out = [DeclaredKey((PROPERTIES, name), listed.description, units=(listed.unit,))
           for name, listed in properties.items()]
    for at in sorted({p[:3] for p in written if len(p) > 2 and p[0] == PROPERTIES}):
        model = written.get((*at, "model"))
        named = dispersion.models.get(model) if isinstance(model, str) else None
        found: dict[tuple[str, ...], set[tuple[str, tuple[str, ...], bool]]] = {}
        for m in [named] if named is not None else list(dispersion.models.values()):
            for name, spec in m.parameters.items():
                found.setdefault((name,), set()).add((spec.description, tuple(spec.units), True))
            for name, listed in m.sums.items():
                found.setdefault((name,), set()).add((listed.description, (), False))
                for term, spec in listed.parameters.items():
                    found.setdefault((name, term), set()).add((spec.description, tuple(spec.units), True))
        out += [DeclaredKey((*at, PARAMETERS, *tail), sentence, units=units, required=required)
                for tail, agreed in found.items() if len(agreed) == 1 for sentence, units, required in agreed]
    return out


def _stated(c: Checking, text: str) -> list[DeclaredKey]:
    """The keys the property list and the dispersion list state beside a material's schema
    (`keys`), as the frame hands them."""
    return keys(c.properties, c.dispersion, text)


REGISTERS = Registration(schemas={KEY: Material}, checks={KEY: check}, keys={KEY: _stated})
