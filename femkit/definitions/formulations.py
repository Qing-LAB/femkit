"""`femkit/data/formulations/<id>.toml`: one physical problem, stated for every engine
(models.md § 4, definitions.md § 1)."""

from __future__ import annotations

from typing import Any, Literal, Mapping, NamedTuple

from pydantic import ConfigDict, Field, RootModel, ValidationInfo, model_validator

from femkit.core import dirs, persist
from femkit.core.markdown import headings
from femkit.core.schema import Measure, Model, Number, as_quantity, refuse
from femkit.core.sentence import Sentence, say
from femkit.core.units import UnitError
from femkit.definitions.properties import NAME
from femkit.engines.stages import documents

class Built(NamedTuple):
    """The function space an element family builds: its name, as a formulation's unknown states it,
    and its plain name, as a sentence says it."""
    name: str
    plain: str


#: The element families, each with the one function space it builds (models.md § 6.4): `lagrange`,
#: continuous across elements, builds H¹; `nedelec`, its tangential part alone continuous, builds
#: H(curl). The one list a formulation's unknown takes its space from and a study's
#: `numerics.element.family` its family, so no space is named twice.
FAMILIES = {"lagrange": Built("H1", "H¹"), "nedelec": Built("Hcurl", "H(curl)")}
Family = Literal[tuple(FAMILIES)]
Space = Literal[tuple(dict.fromkeys(b.name for b in FAMILIES.values()))]
#: A group's level, the stage programs' documents module's closed list (translation.md § 4): where a
#: condition or a source kind stands.
Level = Literal[documents.LEVELS]


def building(space: str) -> list[str]:
    """The element families that build ``space``, by its name, in the list's order (models.md
    § 6.4)."""
    return [family for family, built in FAMILIES.items() if built.name == space]


def spoken_space(space: str) -> str:
    """The plain name of the space named ``space``, as a sentence says it: `H¹`, `H(curl)`."""
    return next(built.plain for built in FAMILIES.values() if built.name == space)


class StepKind(Model):
    """One kind of calculation a study's step asks of a formulation family (models.md § 4.2), from
    `femkit/data/step_kinds.toml`: one list, closed, each kind read by its name."""

    description: str = Field(description="the calculation, in one plain sentence")
    supplies: list[str] = Field(default_factory=list, description="the variables it gives a value of, by name: "
                                                                  "what a material's data may vary with in it; "
                                                                  "none if none", json_schema_extra={"doc": "materials.md § 6"})

    @model_validator(mode="after")
    def _variables(self, info: ValidationInfo) -> "StepKind":
        refuse("StepKind", self.references(info.context or {}))
        return self

    def references(self, context: Mapping[str, Any]) -> list[tuple[tuple, Sentence]]:
        """Each variable it supplies one of the dispersion file's `variables`, where ``context`` gives
        them: a check between files (definitions.md § 2.2)."""
        variables = context.get("variables")
        return [(("supplies", i), say("{name} is none of the variables: {variables}", name=v, variables=sorted(variables)))
                for i, v in enumerate(self.supplies) if variables is not None and v not in variables]


class StepKindList(RootModel[dict[str, StepKind]]):
    """`step_kinds.toml`: each step kind by its name."""

    model_config = ConfigDict(frozen=True)

    @model_validator(mode="after")
    def _names(self) -> "StepKindList":
        refuse("StepKindList", [((name,), say("{name} is no step kind's name: its calculation, lowercase, with {mark}",
                                              name=name, mark="_"))
                                for name in self.root if not NAME.fullmatch(name)])
        return self


class Unknown(Model):
    """What the formulation solves for (models.md § 4.3): its name, its symbol, the function space an
    element family builds for it (§ 6.4) and its unit."""
    name: str = Field(description="its name (`potential`)")
    symbol: str = Field(description="its symbol, its science document's, as a kind's `defines` writes a quantity "
                                    "(`phi`): a kind whose `defines` names it fixes the unknown itself")
    space: Space = Field(description="its function space, one an element family builds",
                         json_schema_extra={"doc": "models.md § 6.4"})
    unit: str = Field(description="its unit")


class Described(Model):
    """What a person reads beside a choice — a tooltip, a hint, a line of a format page: one
    plain sentence, and the section of the science document that defines it."""
    description: str = Field(description="one plain sentence: what it is or states")
    section: str = Field(description="the science document's section that defines it, as its link anchor "
                                     "(`3-conditions-on-a-face`)")


class PropertySpec(Model):
    """A material property the formulation reads, named by its key from the property list
    (materials.md § 1; models.md § 4.3): its sentence and its unit are the list's, never
    repeated here."""
    note: str | None = Field(default=None, description="what this formulation adds to the property list's sentence, "
                                                       "where it adds anything")
    section: str = Field(description="the science document's section that defines it, as its link anchor "
                                     "(`1-terms-and-symbols`)")
    complex: bool = Field(description="whether it allows complex values; false where it needs them real")


class ParameterSpec(Model):
    """One parameter of a condition or source."""
    unit: str = Field(description="its unit")
    description: str = Field(description="one plain sentence: what the value is")


class Defines(Model):
    """What a condition or source kind fixes, in femkit's convention — the one statement of it that
    every engine's translation starts from (models.md § 9.1) — as its science document's section
    explains it: the quantity, in that document's symbols; the normal it is taken along; and the
    sign its parameter's value takes, the quantity being the sign times the value — zero for a
    kind with no parameter."""

    quantity: str = Field(description="the quantity it fixes, in its science document's symbols: `phi`, `n.D`, "
                                      "`[n.D]` (its jump across a face), `rho`")
    normal: Literal["outward", "across", "none"] = Field(description="the normal the quantity is taken along: "
                                                                     "`outward` of each body that touches "
                                                                     "the face, `across` a face between two, "
                                                                     "or `none`")
    sign: Literal[1, -1] = Field(description="the sign its parameter's value takes: the quantity is the sign times "
                                             "the value, written out, `1` or `-1`")


class KindSpec(Described):
    """A condition or source kind: the levels of group it stands on, as its science document gives
    it a meaning there — on a group of another level it is an error of `project check`, `wrong-level`
    (models.md §§ 4.3, 5.1) — what it fixes in femkit's convention, and its parameters."""
    levels: list[Level] = Field(min_length=1, description="the levels of group it stands on, each a level's word: "
                                                          "`body`, `boundary`, `two_below` or `three_below`",
                                json_schema_extra={"doc": "models.md § 4.3"})
    defines: Defines = Field(description="what it fixes in femkit's convention: the quantity, the normal, the sign",
                             json_schema_extra={"doc": "models.md § 9.1"})
    parameters: dict[str, ParameterSpec] = Field(default_factory=dict, description="each parameter")

    @model_validator(mode="after")
    def _once(self) -> "KindSpec":
        refuse("KindSpec", [(("levels", i), say("{level} is written twice", level=level))
                            for i, level in enumerate(self.levels) if level in self.levels[:i]])
        return self


class DerivedSpec(Described):
    """A quantity the formulation derives from its unknown, which a later step may take."""
    unit: str = Field(description="its unit")


class EquationConstant(Described):
    """A physical constant the formulation's equation uses, as every engine must be given it."""
    value: Measure[Number] = as_quantity("its value, with its unit", "constant")


class Benchmark(Described):
    """A problem with a known answer (models.md § 4, § 6.3): a project of its own, and the
    exact value each of its observables must reproduce."""
    project: str = Field(description="its project: one of femkit's project templates, by its bare name, a folder of "
                                     "`femkit/data/templates/`", json_schema_extra={"doc": "projects.md § 7"})
    exercises: list[str] = Field(min_length=1, description="the formulation's condition, source and property "
                                                           "kinds it exercises")
    tolerance: Number = Field(description="the relative difference a run may show from each reference value; its "
                                          "basis is in the science document")
    reference: dict[str, Measure[Number]] = as_quantity("each observable of an observables part reading its "
                                                        "studies, by its name, and its exact value, with its unit",
                                                        "constant", min_length=1)


class FormulationDefinition(Model):
    """One physical problem, stated without reference to any engine (models.md § 4)."""
    description: str = Field(description="one line: what it solves")
    science: str = Field(description="its science document, from the checkout's root")
    kinds: list[str] = Field(min_length=1, description="the step kinds it supports, each by its name in the list of "
                                                       "step kinds", json_schema_extra={"doc": "models.md § 4.2"})
    unknown: Unknown = Field(description="what it solves for")
    meanings: dict[Literal["2", "3"], list[str]] = Field(description="what a model may take each dimension to "
                                                                        "mean, choosing one, by the dimension")
    conventions: list[Literal["phasor", "amplitude"]] = Field(default_factory=list,
                                                               description="the conventions a model must choose")
    constants: dict[str, EquationConstant] = Field(default_factory=dict, description="the physical constants its equation "
                                           "uses, each given to every engine as stated here")
    properties: dict[str, PropertySpec] = Field(description="the material properties it reads, each by its name in "
                                                "femkit's list of material properties",
                                                json_schema_extra={"doc": "materials.md § 1"})
    conditions: dict[str, KindSpec] = Field(description="the condition kinds it allows")
    sources: dict[str, KindSpec] = Field(default_factory=dict, description="the source kinds it allows")
    derived: dict[str, DerivedSpec] = Field(description="each quantity it derives, which a later step of a study may "
                                                         "take from the step that solves it")
    benchmarks: dict[str, Benchmark] = Field(default_factory=dict, description="its benchmark set: problems with "
                                             "known answers", json_schema_extra={"doc": "models.md § 6.3"})

    @model_validator(mode="after")
    def _units_and_science(self, info: ValidationInfo) -> "FormulationDefinition":
        units = (info.context or {}).get("units")
        problems: list[tuple[tuple, Sentence]] = []
        science = persist.read_text(dirs.checkout() / self.science)
        if science is None:
            problems.append((("science",), say("{science} does not exist", science=self.science)))
        texts = [(("unknown", "unit"), self.unknown.unit)]
        texts += [((table, k, "parameters", p, "unit"), spec.unit) for table in ("conditions", "sources")
                  for k, kind in getattr(self, table).items() for p, spec in kind.parameters.items()]
        texts += [(("derived", n, "unit"), d.unit) for n, d in self.derived.items()]
        texts += [(("constants", n, "value", "unit"), c.value.unit) for n, c in self.constants.items()]
        texts += [(("benchmarks", b, "reference", o, "unit"), v.unit) for b, spec in self.benchmarks.items()
                  for o, v in spec.reference.items()]
        for at, text in texts if units is not None else []:
            try:
                units.unit(text)
            except UnitError as exc:
                problems.append((at, exc.sentence))
        if self.unknown.name not in self.derived:
            problems.append((("derived",), say("names the unknown, {name}, as a step taking it does",
                                               name=self.unknown.name)))
        anchors = {h.anchor for h in headings(science)} if science is not None else set()
        described = [((t, k), d) for t in ("constants", "properties", "conditions", "sources", "derived",
                                            "benchmarks")
                     for k, d in getattr(self, t).items()]
        kinds = set(self.conditions) | set(self.sources) | set(self.properties)
        for name, b in self.benchmarks.items():
            problems += [(("benchmarks", name, "exercises", i), say("{name} is none of this formulation's kinds or "
                                                                    "properties", name=e))
                         for i, e in enumerate(b.exercises) if e not in kinds]
        for at, d in described if anchors else []:
            if d.section not in anchors:
                problems.append(((*at, "section"), say("{science} has no section {section}", science=self.science,
                                                       section=f"#{d.section}")))
        refuse("FormulationDefinition", problems + self.references(info.context or {}))
        return self

    def references(self, context: Mapping[str, Any]) -> list[tuple[tuple, Sentence]]:
        """What it names of other files, where ``context`` gives them — a check between files
        (definitions.md § 2.2): each step kind it supports one of the `kinds`, each property it reads
        one of the property list's `properties` (materials.md § 1), each benchmark's project one of
        the project `templates`."""
        declared, listed, templates = context.get("kinds"), context.get("properties"), context.get("templates")
        problems = [(("kinds", i), say("{name} is no step kind: {kinds}", name=k, kinds=sorted(declared)))
                    for i, k in enumerate(self.kinds) if declared is not None and k not in declared]
        problems += [(("properties", p), say("{name} is no property of femkit's list: {properties}", name=p,
                                             properties=sorted(listed)))
                     for p in self.properties if listed is not None and p not in listed]
        problems += [(("benchmarks", name, "project"), say("{name} is none of femkit's project templates: {templates}",
                                                           name=b.project, templates=sorted(templates)))
                     for name, b in self.benchmarks.items() if templates is not None and b.project not in templates]
        return problems

