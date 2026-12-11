"""`femkit/data/importers/<source>.toml`: how another library's files map onto femkit's material
format (materials.md § 7) — one file per source, its stem the source's ID, the key the property
list's `names` holds the source's name for a property under (materials.md § 1). Declared as data
and read by `femkit/materials/importer.py`: a new source is a new file, never a branch in code.

A declaration states every key a file may hold (materials.md § 7): the format its files are
written in; the variable their data is written in and the unit the source writes it in; where
each fact a dataset states stands in a file — its citation, its notes (under today's name or an
older one), its conditions, its records and each record's type and range; each other key a file
may hold at its top, which femkit does not map, with what it can state; the addresses a link to
a DOI opens with; each condition the source states, with the variable it is a value of and its
unit; and each record type it maps, onto a table — the property, by the source's name for it,
the key holding its rows, its columns and convention — or onto a dispersion model of femkit's
list — the key holding its coefficients, and the parameters they give, in order, each with the
unit the source writes it in. Loading refuses a variable, a model, a parameter or a unit that
the variables, the models or the unit table do not hold, a condition that is no field a dataset
states (`dispersion.CONDITIONS`), and a table's columns that do not fit its convention; the catalogue
refuses a table's property that the property list's `names` do not give the source exactly once
(`property_of`).

Its model lives here, beside the property list's and the dispersion list's, since the catalogue
that loads it sits below the `materials` package that owns the rule (framework.md § 1)."""

from __future__ import annotations

from typing import Annotated, Any, Literal, Mapping, Union

from pydantic import Discriminator, Field, Tag, ValidationInfo, model_validator

from femkit.core.schema import Model, as_quantity, refuse
from femkit.core.sentence import Sentence, say, spoken
from femkit.core.units import UnitError, Units
from femkit.definitions.dispersion import CONDITIONS, REAL, Convention, Dispersion
from femkit.definitions.properties import Property


class Keys(Model):
    """Where a file of the source states each fact a dataset holds (materials.md § 7)."""

    references: str = Field(description="the key, at the file's top, holding the source's citation, which becomes the "
                                        "dataset's `source`")
    notes: list[str] = Field(min_length=1, description="the keys at the file's top that may hold the source's "
                                                       "notes, which become the material's `[notes]`")
    conditions: str = Field(description="the key, at the file's top, holding the conditions the data holds at, each "
                                        "by its name")
    records: str = Field(description="the key, at the file's top, holding its records, a list; one import is one "
                                     "record")
    type: str = Field(description="the key, in each record, naming its type")
    range: str = Field(description="the key, in each record, holding where its data holds: two numbers of the "
                                   "variable, separated by space")


class ImportedValue(Model):
    """A value as the source writes it: the variable it is a value of, and its unit."""

    name: str = Field(description="the variable, by its name among the variables",
                      json_schema_extra={"doc": "materials.md § 2"})
    unit: str = as_quantity("the unit the source writes it in, of the variable's dimension", "unit")


class ImportedCondition(ImportedValue):
    """A condition as the source writes it: the dataset's field it becomes — a variable its data
    holds at — and its unit."""

    name: Literal[CONDITIONS] = Field(description="the variable, by its name among the variables: the field of a "
                                                  "dataset it becomes",
                                      json_schema_extra={"doc": "materials.md § 3"})


class TableRecord(Model):
    """A record type that becomes a table (materials.md § 3): one row per line, the variable then
    the values, each number separated by space."""

    property: str = Field(description="the property it gives, by the source's name for it in femkit's list of "
                                      "material properties",
                          json_schema_extra={"doc": "materials.md § 1"})
    data: str = Field(description="the key, in the record, holding its rows")
    columns: list[str] = Field(min_length=1, max_length=2,
                               description="each column after the variable, by its name in the table's first row: "
                                           "one for real data, two for complex")
    convention: Convention = Field(description="the convention its values are written in")
    interpolation: Literal["linear"] = Field(description="how the table is read between two rows",
                                             json_schema_extra={"doc": "material-data.md § 5"})

    def holds(self) -> tuple[str, ...]:
        """The keys a record of this type holds, besides its type and its range."""
        return (self.data,)


class ModelRecord(Model):
    """A record type that becomes a dispersion model's dataset (materials.md §§ 2, 3): its
    coefficients, numbers separated by space, give the model's parameters in order, then each
    term of a list it sums, term after term."""

    model: str = Field(description="the dispersion model it becomes, by its name in femkit's list of models",
                       json_schema_extra={"doc": "materials.md § 2"})
    coefficients: str = Field(description="the key, in the record, holding its coefficients")
    parameters: dict[str, str] = as_quantity("the model's parameters the first coefficients give, in order, each with "
                                             "the unit the source writes it in", "unit")
    sum: str = Field(description="the list of terms the coefficients after them give, by its key in the model")
    term: dict[str, str] = as_quantity("each term's parameters, in the order its coefficients give them, each with "
                                       "the unit the source writes it in", "unit", min_length=1)

    def holds(self) -> tuple[str, ...]:
        """The keys a record of this type holds, besides its type and its range."""
        return (self.coefficients,)


#: The two forms a record type maps onto, each by the key that states it.
MAPS: dict[str, type[Model]] = {"property": TableRecord, "model": ModelRecord}


def _maps(value: Any) -> str | None:
    """Which form a record type maps onto: the one key of `MAPS` it states; None for none or both."""
    given = [key for key in MAPS if (key in value if isinstance(value, dict) else hasattr(value, key))]
    return given[0] if len(given) == 1 else None


Record = Annotated[Union[tuple(Annotated[model, Tag(key)] for key, model in MAPS.items())],
                   Discriminator(_maps, custom_error_type="record-form",
                                 custom_error_message="a record type maps onto a table, stating `property`, or onto "
                                                      "a model, stating `model`: give one of them")]


class Importer(Model):
    """`importers/<source>.toml`: one source's files and how they map onto femkit's material format
    (materials.md § 7)."""

    description: str = Field(description="the source and its files, in one plain sentence")
    format: Literal["yaml"] = Field(description="the format its files are written in")
    variable: ImportedValue = Field(description="the variable its data is written in, and the unit it writes it in")
    keys: Keys = Field(description="where a file states each fact a dataset holds")
    unmapped: dict[str, str] = Field(default_factory=dict, description="each other key a file may hold at its "
                                                                       "top, which femkit does not map: a file "
                                                                       "holding one is refused, naming it")
    doi: list[str] = Field(default_factory=list, description="the addresses a link to a DOI opens with: such a link "
                                                             "is kept as its DOI, every other as its text alone")
    conditions: dict[str, ImportedCondition] = Field(default_factory=dict, description="each condition a file may state, "
                                                                               "by its key: the variable it is a "
                                                                               "value of, and its unit; any other "
                                                                               "is refused")
    records: dict[str, Record] = Field(description="each record type it maps, by the name a record's type gives it; "
                                                   "a record of another is refused")

    @property
    def mapped(self) -> tuple[str, ...]:
        """The keys a file may hold at its top that femkit maps, in the order `keys` gives them."""
        k = self.keys
        return (k.references, *k.notes, k.conditions, k.records)

    @model_validator(mode="after")
    def _declared(self, info: ValidationInfo) -> "Importer":
        """Each unit one the unit table reads, and a table's columns fit its convention (module
        docstring); what it names of the dispersion file, a check between files (`references`)."""
        units: Units | None = (info.context or {}).get("units")
        problems: list[tuple[tuple, Sentence]] = []
        for at, w in self._written():
            problems += _unit_read(at, w, units)
        for kind, record in self.records.items():
            if isinstance(record, TableRecord) and (len(record.columns) == 1) != (record.convention == REAL):
                problems.append(((*_record_at(kind, record), "columns"),
                                 say("{convention} data has {columns} after the variable", convention=record.convention,
                                     columns=say("one column" if record.convention == REAL else "two columns"))))
        refuse("Importer", problems + self.references(info.context or {}))
        return self

    def _written(self) -> list[tuple[tuple, "ImportedValue"]]:
        """Each variable it writes data in, with its key: its own, and each condition's."""
        return [(("variable",), self.variable)] + [(("conditions", k), w) for k, w in self.conditions.items()]

    def references(self, context: Mapping[str, Any]) -> list[tuple[tuple, Sentence]]:
        """What it names of the dispersion file, where ``context`` gives it, `dispersion`, with the
        `units` its units are read by — a check between files (definitions.md § 2.2): each variable one
        of its variables, in a unit of its dimension; each model one of its models, every parameter and
        term given and no other, in a unit of a dimension the model allows (materials.md § 7)."""
        units: Units | None = context.get("units")
        dispersion: Dispersion | None = context.get("dispersion")
        if dispersion is None:
            return []
        problems: list[tuple[tuple, Sentence]] = []
        for at, w in self._written():
            problems += _named(at, w, units, dispersion)
        for kind, record in self.records.items():
            if not isinstance(record, TableRecord):
                problems += _model(_record_at(kind, record), record, units, dispersion)
        return problems


def _record_at(kind: str, record: "Record") -> tuple:
    """A record's location as pydantic's own would be: the member of the union it is, by its tag."""
    return "records", kind, next(tag for tag, form in MAPS.items() if isinstance(record, form))


def _unit_read(at: tuple, w: ImportedValue, units: Units | None) -> list[tuple[tuple, Sentence]]:
    """A unit the unit table reads."""
    if units is None:
        return []
    try:
        units.unit(w.unit)
    except UnitError as exc:
        return [((*at, "unit"), exc.sentence)]
    return []


def _named(at: tuple, w: ImportedValue, units: Units | None, dispersion: Dispersion) -> list[tuple[tuple, Sentence]]:
    """A variable the variables hold, and, its unit read, a unit of its dimension."""
    if w.name not in dispersion.variables:
        return [((*at, "name"), say("{name} is none of the variables: {variables}", name=w.name,
                                    variables=list(dispersion.variables)))]
    try:
        given = units.unit(w.unit) if units is not None else None
    except UnitError:
        return []                                     # said by its own loading
    if given is not None and given.dimension != units.unit(dispersion.variables[w.name].unit).dimension:
        return [((*at, "unit"), say("{unit} is no unit of the {variable}", unit=w.unit, variable=spoken(w.name)))]
    return []


def _model(at: tuple, record: ModelRecord, units: Units | None, dispersion: Dispersion) -> list[tuple[tuple, Sentence]]:
    """A model the list holds; its every parameter given and no other, each term's likewise, in a
    unit of a dimension the model's declaration allows it."""
    model = dispersion.models.get(record.model)
    if model is None:
        return [((*at, "model"), say("{model} is no model of femkit's list: {models}", model=record.model,
                                     models=list(dispersion.models)))]
    if record.sum not in model.sums:
        return [((*at, "sum"), say("{model} sums no list {sum}: {sums}", model=record.model, sum=record.sum,
                                   sums=list(model.sums)))]
    problems: list[tuple[tuple, Sentence]] = []
    for key, declared, given in (("parameters", model.parameters, record.parameters),
                                 ("term", model.sums[record.sum].parameters, record.term)):
        if set(given) != set(declared):
            problems.append(((*at, key), say("{model} takes {declared} here, each once", model=record.model,
                                             declared=list(declared))))
            continue
        for name, unit in given.items():
            if units is None:
                continue
            try:
                dimension = units.unit(unit).dimension
            except UnitError as exc:
                problems.append(((*at, key, name), exc.sentence))
                continue
            if dimension not in [units.unit(u).dimension for u in declared[name].units]:
                problems.append(((*at, key, name), say("{unit} is in none of the dimensions of {units}", unit=unit,
                                                       units=list(declared[name].units))))
    return problems


def property_of(properties: Mapping[str, Property], source: str, name: str) -> list[str]:
    """Every property the property list's `names` gives ``source``'s name ``name`` (materials.md
    § 1): the one an importer's table gives, when there is exactly one."""
    return [p for p, listed in properties.items() if listed.names.get(source) == name]
