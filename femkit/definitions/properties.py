"""`femkit/data/properties.toml`: the property list — every material property femkit knows,
named once, with its unit, its form, and its name in each source (materials.md § 1). The one
place a property is named: a formulation lists the names it reads, a material holds datasets
under them, an importer finds a property by its source's name here. An engine's keyword for a
property is a row of that engine's translation table (materials.md § 8).

Its model lives here, with the shipped definitions' others, since the catalogue that loads it
sits below the `materials` package that owns the rule (framework.md § 1)."""

from __future__ import annotations

import re
from typing import Any, Literal, Mapping

from pydantic import ConfigDict, Field, RootModel, ValidationInfo, model_validator

from femkit.core.schema import Model, as_quantity, refuse
from femkit.core.sentence import Sentence, say
from femkit.core.units import UnitError

NAME = re.compile(r"[a-z][a-z0-9_]*")   # a property's plain name with underscores; a symbol is never a name


class Property(Model):
    """One material property (materials.md § 1)."""

    description: str = Field(description="what it is, in one plain sentence")
    unit: str = as_quantity("its unit, as the unit table reads it; `1` for a plain number", "unit")
    values: Literal["real", "complex"] = Field(description="whether its values are real or may be complex")
    shape: Literal["scalar", "tensor"] = Field(description="one value, or a 3 x 3 tensor in the component's frame")
    depends_on: list[str] = Field(default_factory=list, description="the variables a dataset of it may vary with, "
                                  "each by its name in femkit's list of variables",
                                  json_schema_extra={"doc": "materials.md § 2"})
    equivalents: list[str] = Field(default_factory=list, description="the properties of this list convertible to "
                                                                     "it, by name; the science documents state "
                                                                     "each conversion")
    names: dict[str, str] = Field(default_factory=dict, description="its name in each source that has one, by the "
                                                                    "source's ID; an engine's keyword is in that "
                                                                    "engine's table", json_schema_extra={"doc": "materials.md § 8"})

    @model_validator(mode="after")
    def _unit(self, info: ValidationInfo) -> "Property":
        units = (info.context or {}).get("units")
        problems: list[tuple[tuple, Sentence]] = []
        if units is not None:
            try:
                units.unit(self.unit)
            except UnitError as exc:
                problems.append((("unit",), exc.sentence))
        problems += [(("depends_on", i), say("{name} is no variable's name", name=v))
                     for i, v in enumerate(self.depends_on) if not NAME.fullmatch(v)]
        problems += [(("names", k), say("{name} is no source's ID", name=k)) for k in self.names if not NAME.fullmatch(k)]
        refuse("Property", problems + self.references(info.context or {}))
        return self

    def references(self, context: Mapping[str, Any]) -> list[tuple[tuple, Sentence]]:
        """What it names of other files, where ``context`` gives them — a check between files
        (definitions.md § 2.2): each variable it depends on one of the dispersion file's `variables`
        (materials.md § 2), each source it names a name in a declared importer's, `sources`
        (materials.md § 7)."""
        variables, sources = context.get("variables"), context.get("sources")
        problems = [(("depends_on", i), say("{name} is none of the variables: {variables}", name=v,
                                            variables=sorted(variables)))
                    for i, v in enumerate(self.depends_on)
                    if variables is not None and NAME.fullmatch(v) and v not in variables]
        problems += [(("names", k), say("{name} is none of the sources: {sources}", name=k, sources=sorted(sources)))
                     for k in self.names if sources is not None and NAME.fullmatch(k) and k not in sources]
        return problems


class PropertyList(RootModel[dict[str, Property]]):
    """`properties.toml`: each property by its name."""

    model_config = ConfigDict(frozen=True)

    @model_validator(mode="after")
    def _names(self) -> "PropertyList":
        problems: list[tuple[tuple, Sentence]] = []
        for name, p in self.root.items():
            if not NAME.fullmatch(name):
                problems.append(((name,), say("{name} is no property's name: its plain name, lowercase, with {mark}",
                                              name=name, mark="_")))
            problems += [((name, "equivalents", i), say("{name} is itself", name=e) if e == name else
                          say("{name} is no property of this list", name=e))
                         for i, e in enumerate(p.equivalents) if e == name or e not in self.root]
        refuse("PropertyList", problems)
        return self
