"""`femkit/data/dispersion.toml`: the variables a material's data may vary with, and the
dispersion models (materials.md § 2) — two closed lists, declared as data. A property's
`depends_on` names its variables (materials.md § 1), a step kind the variables it supplies
(models.md § 4.2), a table the variable its first column is written in and a model's dataset its
model (materials.md § 3). What each means — the exact relations among the spectral variables,
the constants they are converted by, each model's formula and the convention it is written in —
is the science document it names (docs/science/material-data.md §§ 1, 4, 6); loading refuses a
section the document lacks, as a formulation's does (models.md § 4.3). The conventions and the
variables a dataset states the value its data holds at are declared here once each
(`CONVENTIONS`, `CONDITIONS`); loading refuses a list without a variable for each of those
conditions.

Its model lives here, beside the property list's, since the catalogue that loads it sits below
the `materials` package that owns the rule (framework.md § 1)."""

from __future__ import annotations

from fractions import Fraction
from typing import Any, Literal, Mapping

from pydantic import Field, ValidationInfo, model_validator

from femkit.core import paths, persist
from femkit.core.markdown import headings
from femkit.core.schema import Measure, Model, Number, as_quantity, refuse
from femkit.core.sentence import Sentence, say, spoken
from femkit.core.units import Quantity, UnitError, Units
from femkit.definitions.formulations import Described
from femkit.definitions.properties import NAME

REAL = "real"
#: The conventions data is written in (material-data.md § 2): `real` data, with no imaginary part,
#: and complex data by the sign of i omega t in its phasor's exponent. The one declaration:
#: `Convention` is its names.
CONVENTIONS: tuple[str, ...] = (REAL, "exp(-iwt)", "exp(+iwt)")
Convention = Literal[CONVENTIONS]

#: The variables a dataset states the value its data holds at, each as its field of that name
#: (materials.md § 3): the one declaration — a dataset's fields are made from it
#: (`Stated`, femkit/materials/material.py), and a source's condition may become only one of
#: them (`ImportedCondition`, femkit/definitions/importers.py).
CONDITIONS: tuple[str, ...] = ("temperature",)


class SpectralConstant(Described):
    """A physical constant the spectral variables are converted by (material-data.md § 1)."""

    value: Measure[Number] = as_quantity("its exact value, with its unit", "constant")


class Spectral(Model):
    """How a spectral variable states the spectral position: a constant times the frequency
    raised to a power (material-data.md § 4) — so each converts to the others exactly."""

    constant: str | None = Field(default=None, description="the constant, by its name among the constants; none "
                                                           "for the frequency itself")
    power: Literal[1, -1] = Field(description="the power the frequency is raised to: -1 for a variable inversely "
                                              "proportional to it, as the wavelength is")


class Variable(Model):
    """One variable a material's data may vary with (materials.md § 2)."""

    description: str = Field(description="what it is, in one plain sentence")
    unit: str = as_quantity("a unit of its dimension, as the unit table reads it; a dataset may write it in any unit "
                            "of that dimension", "unit")
    spectral: Spectral | None = Field(default=None, description="for one of the spectral variables — one spectral "
                                      "position stated three ways — how it states it",
                                      json_schema_extra={"doc": "material-data.md § 4"})


class Parameter(Model):
    """One parameter of a dispersion model, or of each term it sums."""

    description: str = Field(description="what it is, in one plain sentence")
    units: list[str] = as_quantity("a unit of each dimension it may have (`1` for a plain number); with two, the "
                                   "formula tells which by dimension",
                                   "unit", min_length=1)


class Sum(Model):
    """A list of terms a dispersion model sums, each term a table of its own parameters."""

    description: str = Field(description="what each term is, in one plain sentence")
    parameters: dict[str, Parameter] = Field(min_length=1, description="each term's parameters, by name")


class DispersionModel(Described):
    """One dispersion model (materials.md § 2): its formula is its section of the science
    document."""

    gives: str = Field(description="the property it gives, by its name in femkit's list of material properties")
    variable: str = Field(description="the variable its formula is written in, by its name among the variables")
    convention: Convention = Field(description="the convention its formula is written in")
    parameters: dict[str, Parameter] = Field(default_factory=dict, description="its parameters, by name; each is "
                                                                               "given")
    sums: dict[str, Sum] = Field(default_factory=dict, description="each list of terms it sums, by the key a dataset "
                                                                   "writes it under; a list may be empty")


class Dispersion(Model):
    """`dispersion.toml`: the variables a material's data may vary with, and the dispersion
    models (materials.md § 2)."""

    science: str = Field(description="the science document that states what each means, from the checkout's root")
    constants: dict[str, SpectralConstant] = Field(default_factory=dict, description="the exact constants the spectral "
                                                                             "variables are converted by")
    variables: dict[str, Variable] = Field(description="the variables, by name")
    models: dict[str, DispersionModel] = Field(description="the dispersion models, by name: a closed list")

    @model_validator(mode="after")
    def _declared(self, info: ValidationInfo) -> "Dispersion":
        units = (info.context or {}).get("units")
        problems: list[tuple[tuple, Sentence]] = []
        science = persist.read_text(paths.checkout() / self.science)
        if science is None:
            problems.append((("science",), say("{science} does not exist", science=self.science)))
        anchors = {h.anchor for h in headings(science)} if science is not None else set()
        for table in ("constants", "variables", "models"):
            problems += [((table, n), say("{name} is no name: its plain name, lowercase, with {mark}", name=n, mark="_"))
                         for n in getattr(self, table) if not NAME.fullmatch(n)]
        problems += [(("variables",), say("no variable {name}: a dataset states the {words} its data holds at as a "
                                          "value of it", name=n, words=spoken(n)))
                     for n in CONDITIONS if n not in self.variables]
        problems += [((t, n, "section"), say("{science} has no section {section}", science=self.science,
                                             section=f"#{d.section}"))
                     for t in ("constants", "models")
                     for n, d in getattr(self, t).items() if anchors and d.section not in anchors]
        for name, v in self.variables.items():
            if v.spectral is not None and v.spectral.constant is not None and v.spectral.constant not in self.constants:
                problems.append((("variables", name, "spectral", "constant"),
                                 say("{name} is none of the constants: {constants}", name=v.spectral.constant,
                                     constants=list(self.constants))))
        bases = [n for n, v in self.variables.items() if v.spectral and v.spectral == Spectral(power=1)]
        if any(v.spectral for v in self.variables.values()) and len(bases) != 1:
            problems.append((("variables",), say("exactly one spectral variable is the frequency itself — no constant, "
                                                 "power 1 — and the others are stated from it")))
        for name, m in self.models.items():
            if m.variable not in self.variables:
                problems.append((("models", name, "variable"), say("{name} is none of the variables: {variables}",
                                                                   name=m.variable, variables=list(self.variables))))
            problems += [(("models", name, "sums", s), say("{name} is also one of its parameters", name=s))
                         for s in m.sums if s in m.parameters]
        if units is not None and not problems:
            problems += self._dimensions(units, bases[0] if bases else None)
        refuse("Dispersion", problems + self.references(info.context or {}))
        return self

    def references(self, context: Mapping[str, Any]) -> list[tuple[tuple, Sentence]]:
        """Each model's property one of the property list's `properties`, where ``context`` gives
        them: a check between files (definitions.md § 2.2; materials.md § 2)."""
        properties = context.get("properties")
        return [(("models", name, "gives"), say("{name} is no property of femkit's list: {properties}", name=m.gives,
                                                properties=sorted(properties)))
                for name, m in self.models.items() if properties is not None and m.gives not in properties]

    def _dimensions(self, units: Units, base: str | None) -> list[tuple[tuple, Sentence]]:
        """Every value and unit read by the unit table, and each spectral variable's unit of the
        dimension its relation to the frequency gives it."""
        problems: list[tuple[tuple, Sentence]] = []
        texts = [(("constants", n, "value", "unit"), c.value.unit) for n, c in self.constants.items()]
        texts += [(("variables", n, "unit"), v.unit) for n, v in self.variables.items()]
        texts += [(("models", n, "parameters", p, "units", i), u) for n, m in self.models.items()
                  for p, spec in m.parameters.items() for i, u in enumerate(spec.units)]
        texts += [(("models", n, "sums", s, "parameters", p, "units", i), u) for n, m in self.models.items()
                  for s, terms in m.sums.items() for p, spec in terms.parameters.items() for i, u in enumerate(spec.units)]
        for at, text in texts:
            try:
                units.unit(text)
            except UnitError as exc:
                problems.append((at, exc.sentence))
        if problems or base is None:
            return problems
        frequency = units.unit(self.variables[base].unit)
        for name, v in self.variables.items():
            if v.spectral is not None:
                given = self.constant(v.spectral, units) * Quantity(Fraction(1), frequency.dimension) ** v.spectral.power
                if units.unit(v.unit).dimension != given.dimension:
                    problems.append((("variables", name, "unit"), say("{unit} is not of the dimension its relation to "
                                                                      "the frequency, {base}, gives it", unit=v.unit,
                                                                      base=base)))
        return problems

    # ------------------------------------------------------------ the spectral variables

    def constant(self, spectral: Spectral, units: Units) -> Quantity:
        """The constant a spectral variable is the frequency's multiple of: 1 for the frequency."""
        return units.measure(self.constants[spectral.constant].value) if spectral.constant else Quantity(Fraction(1))

    def forms(self, variable: str) -> list[str]:
        """The variables a value of ``variable`` may be stated as (materials.md § 3, `range`): every
        spectral variable for a spectral one, since they state one position three ways; else the
        variable alone."""
        if self.variables[variable].spectral is None:
            return [variable]
        return [n for n, v in self.variables.items() if v.spectral is not None]

    def form(self, value: Quantity, variable: str, units: Units) -> str | None:
        """The form of ``variable`` that ``value`` is stated as, told by its dimension; None for a
        value in none of them."""
        return next((f for f in self.forms(variable) if units.unit(self.variables[f].unit).dimension == value.dimension),
                    None)

    def stated_as(self, value: Quantity, variable: str, units: Units) -> Quantity | None:
        """``value``, stated as any form of ``variable``, stated as ``variable`` itself, exactly: a
        spectral position converted among the spectral variables — each a constant ``k`` times the
        frequency to the power ``p``, ``p`` being 1 or -1, so the frequency is ``(value / k) ** p``
        (material-data.md § 4); any other value as it is. None for a value in none of its forms; a
        `ZeroDivisionError` for a spectral position of zero, which no variable states."""
        source = self.form(value, variable, units)
        if source is None or source == variable:
            return None if source is None else value
        given, wanted = self.variables[source].spectral, self.variables[variable].spectral
        frequency = (value / self.constant(given, units)) ** given.power
        return self.constant(wanted, units) * frequency ** wanted.power
