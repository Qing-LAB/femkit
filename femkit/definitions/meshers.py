"""`femkit/data/meshers/<id>.toml` and `femkit/data/converters/<id>.toml` (workflow.md § 2.3;
geometry.md § 8): the tools of an engine's route to the mesh.

A mesher is the tool of a mesh stage and a converter of a convert stage, each declared once
(definitions.md § 1): its program and arguments, its check, the artifacts it reads and writes — each
by the name its program calls it — the geometry orders it makes, where its mesh's geometry order
comes from, and the levels of group it keeps in each frame's dimension (`keeps`, by the level words of
the stage programs' documents module, translation.md §§ 4, 5): a level names how far below its frame a
group lies, so what a tool keeps is said for each frame — never where it runs, which is the run layer's one table's
(jobs.md § 1.3). A mesher holds a row for each setting of the mesh recipe (`[recipe]`, translation.md
§ 6.5): its outcome, by the one vocabulary of a map's rows, and what the mesher does with the setting,
in words; every engine whose route uses the mesher shares them. Where its tool can give up and still
return, it states the start of each line the tool writes then, `gave_up`, and its check names the
run's log, `{log}`, which the check reads them from (workflow.md § 2.3). A converter says how it converts, and
what it gives through its run where it writes no mesh of its own; a conversion is the same whatever
the solve's process count, since the solve's own run cuts the mesh where the engine's route names a
cut (geometry.md § 8). Neither names an engine, and none is a default: an engine's route names them
(`definitions/engines.py`).

A mesher and a converter state only what is measured or cited, in `basis`; what is not known is left
out.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal, Mapping

from pydantic import Field, ValidationInfo, model_validator

from femkit.core.schema import Model, placeholders, refuse
from femkit.core.sentence import Sentence, one_of, parsed, say
from femkit.definitions.engines import Level, Outcome, outcome_problems
from femkit.definitions.stages import LOG, ArtifactType, Role, arguments_problem, ran, reserved
from femkit.programs import documents

Order = Literal[1, 2]   # a geometry order (geometry.md § 6)
FRAMES = (2, 3)         # a geometry's dimensions: 2, drawn in the x-y plane, or 3 (geometry.md § 3)


class ToolDefinition(Model):
    """A tool of a route's stage to the mesh, declared once (definitions.md § 1): its program and
    check, what it reads and writes, the geometry orders it makes and the levels it keeps — never
    where it runs. What it names of other
    files is checked between files (`references`), which its validation context may give:
    `artifacts`, `programs` — femkit's programs a stage runs, by their paths — and `documents`, those
    the stage whose tool it is is handed."""

    description: str = Field(description="one line")
    orders: list[Order] = Field(min_length=1, description="the geometry orders its mesh may have")
    program: str = Field(description="its program, by its path in `programs.toml`, run on its environment's own python")
    arguments: list[str] = Field(description="its program's arguments: each a document its stage is handed, "
                                             "one of its files named in `reads` or `writes`, or a value it "
                                             "declares, such as a tolerance")
    check: list[str] = Field(description="its check: `{python}`, a femkit program and its arguments; it writes "
                                         "the verdict, `{checked}`, and `{outputs}`")
    reads: dict[Role, ArtifactType] = Field(description="the artifacts it reads from the stage before it, each by the "
                                                        "name its program calls it")
    writes: dict[Role, ArtifactType] = Field(min_length=1, description="the artifacts it writes, each by the name its "
                                                                       "program and its check call it")
    keeps: dict[Literal["2", "3"], list[Level]] = Field(
        description="the levels of group it keeps in a frame of each dimension, by their names: those whose name the "
                    "mesh it gives holds there; a frame of both dimensions", json_schema_extra={"doc": "translation.md § 5"})
    basis: str = Field(description="where these facts come from: what was measured, on which version, or a citation")

    def kept(self, frame: int) -> list[str]:
        """The levels it keeps in a frame of dimension ``frame``."""
        return self.keeps.get(str(frame), [])

    def gives_from(self) -> dict[str, str]:
        """Each role it `gives`, a file it read and did not write, by the role it reads that file by
        (workflow.md § 2.3): none, but where a converter says so."""
        return {}

    def check_options(self) -> list[str]:
        """What its stage's check is handed after the check it declares (workflow.md § 2.3): none, but
        where a mesher states `gave_up`."""
        return []

    @model_validator(mode="after")
    def _references(self, info: ValidationInfo) -> "ToolDefinition":
        problems: list[tuple[tuple, Sentence]] = []
        problems += [(("keeps",), say("names the levels it keeps in a frame of dimension {frame}", frame=str(f)))
                     for f in FRAMES if str(f) not in self.keeps]
        problems += [(("reads", role), say("{role} names a file it writes too: one name, one file", role=role))
                     for role in sorted(set(self.reads) & set(self.writes))]
        why = self._arguments_problem()
        if why is not None:
            problems.append((("arguments",), why))
        why = arguments_problem(self.check)
        if why is not None:
            problems.append((("check",), why))
        refuse(type(self).__name__, problems + self.references(info.context or {}))
        return self

    def _arguments_problem(self) -> Sentence | None:
        """Why its program's arguments are not what it is handed, as far as its own file says: an
        argument list a stage runs, naming every file it writes, none optional."""
        why = arguments_problem(self.arguments, run=False)
        named = {p for a in self.arguments for p, _ in placeholders(a)}
        if why is None and set(self.writes) - named:
            why = say("its program is handed no {roles}: every file it writes is named",
                      roles=one_of("{%s}" % r for r in sorted(set(self.writes) - named)))
        optional = sorted({p.name for a in self.arguments for p in parsed(a) if p.optional})
        if why is None and optional:
            why = say("{roles}: every file it reads or writes is handed, none optional",
                      roles=["{%s?}" % r for r in optional])
        return why

    def references(self, context: Mapping[str, Any]) -> list[tuple[tuple, Sentence]]:
        """What it names of other files, against what ``context`` gives — each check left out where it
        gives none (definitions.md § 2.2): the `artifacts` and femkit's `programs` a stage runs, and
        the `documents` the stage whose tool it is is handed, and the files it takes by its kind's own
        roles, `taken`, as the catalogue loaded them."""
        artifacts = context.get("artifacts")
        programs, documents = context.get("programs"), context.get("documents")
        fixed = context.get("placeholders") or ()        # `stages.toml`'s closed list (workflow.md § 2.1)
        problems: list[tuple[tuple, Sentence]] = []
        for field, program in (("program", self.program), ("check", ran(self.check) if len(self.check) > 1 else "")):
            if programs is not None and program not in programs:
                problems.append(((field,), say("{program} is none of femkit's programs in `programs.toml`",
                                               program=program)))
        for table in ("reads", "writes"):
            for role, typ in getattr(self, table).items():
                if artifacts is not None and typ not in artifacts:
                    problems.append(((table, role), say("{type} is no artifact type `artifacts.toml` declares",
                                                        type=typ)))
        if documents is None:
            return problems
        problems += [((table, role), say("{role} names a document or a run's record: one placeholder, one file",
                                         role=role))
                     for table in ("reads", "writes")
                     for role in sorted(set(getattr(self, table)) & reserved(fixed, documents))]
        roles = {*self.reads, *self.writes}
        named = {p for a in self.arguments for p, _ in placeholders(a)}
        if self._arguments_problem() is None and named - roles - set(documents):
            problems.append((("arguments",), say("{names}: neither a file it reads or writes nor a document its stage "
                                                 "is handed", names=sorted(named - roles - set(documents)))))
        checked = {p.name for a in self.check for p in parsed(a)}
        unknown = checked - roles - reserved(fixed, documents) - set(context.get("taken") or ())
        if arguments_problem(self.check) is None and unknown:
            problems.append((("check",), say("{names}: neither a file it reads or writes, nor a document its stage is "
                                             "handed, nor a file its stage takes, nor a record its run writes",
                                             names=sorted(unknown))))
        return problems


class RecipeRow(Model):
    """A mesher's row for one setting of the mesh recipe (translation.md § 6.5): its outcome, by the
    one vocabulary of a map's rows, what the mesher does with the setting, in words, and its note or
    its reason where its outcome asks for one. A setting a mesher does not take is `left_out`: a mesh
    made without it still answers the problem written."""

    outcome: Outcome = Field(description="what becomes of the setting: `exact`, `approximated`, `left_out` or "
                                         "`unsupported`")
    setting: str = Field(min_length=1, description="what the mesher does with the setting, in words")
    note: str | None = Field(default=None, min_length=1, description="what was done, in one plain sentence; for "
                                                                     "`approximated` and `left_out`")
    why: str | None = Field(default=None, min_length=1, description="why the mesher cannot take it, in one plain "
                                                                    "sentence; for `unsupported`")

    @model_validator(mode="after")
    def _outcome(self) -> "RecipeRow":
        refuse(type(self).__name__, outcome_problems(self.outcome, None, self.note, self.why, sectioned=False))
        return self


class MesherDefinition(ToolDefinition):
    """One mesher, the tool of a mesh stage (workflow.md § 2.3)."""

    dimensions: list[Literal[FRAMES]] = Field(min_length=1, description="the dimensions it meshes")
    order: Literal["recipe", "contract"] = Field(description="where its mesh's geometry order comes from: the "
                                                             "recipe's `order`, or for a script's own mesh, the "
                                                             "component's")
    recipe: dict[str, RecipeRow] = Field(description="a row for each setting of the mesh recipe, by its key there: "
                                                     "what the mesher does with it",
                                         json_schema_extra={"doc": "translation.md § 6.5"})
    gave_up: list[Annotated[str, Field(min_length=1)]] = Field(
        default_factory=list, description="the start of each line its tool writes when it gave up meshing and still "
                                          "returned: its stage's check is handed each, and fails where the run's log "
                                          "holds such a line; its check then names the run's log",
        json_schema_extra={"doc": "workflow.md § 2.3"})

    def check_options(self) -> list[str]:
        """Each start of a line its tool writes when it gave up, `--gave-up=<start>`, which its stage's
        check is handed after the check it declares, so the words have one home, this declaration, and
        no stage's record holds them (workflow.md §§ 2.3, 4)."""
        return [f"{documents.GAVE_UP_OPTION}={start}" for start in self.gave_up]

    @model_validator(mode="after")
    def _gave_up_read(self) -> "MesherDefinition":
        """A mesher that states `gave_up` names the run's log in its check, which the check reads its
        tool's words from (workflow.md § 2.3)."""
        if self.gave_up and LOG not in {p.name for a in self.check for p in parsed(a)}:
            refuse(type(self).__name__, [(("gave_up",), say("its check names no {log}, the run's log, where its "
                                                            "tool's words are read", log="{%s}" % LOG))])
        return self


class ConverterDefinition(ToolDefinition):
    """One converter, the tool of a convert stage (geometry.md § 8): it turns a mesh into the
    engine's own, or reads it as it is, and writes its report; and the levels at which a piece two of
    its groups share reaches the engine in each of them, as measured (`keeps_shared`, geometry.md
    § 7.1), each among the levels it keeps."""

    conversion: str = Field(description="how the mesh becomes the engine's, in words")
    keeps_shared: dict[Literal["2", "3"], list[Level]] = Field(
        description="the levels at which a piece two of its groups share reaches the engine's solve in each of them, "
                    "in a frame of each dimension: each a level it keeps; a frame of both dimensions",
        json_schema_extra={"doc": "geometry.md § 7.1"})
    gives: dict[Role, ArtifactType] = Field(default_factory=dict, description="what it gives through its run where "
                                            "it writes no mesh of its own: the mesh it read, of a type it reads "
                                            "once, by a role it does not write")

    def gives_from(self) -> dict[str, str]:
        """Each role it `gives`, by the role it reads that file by: the one it reads of the same type
        (workflow.md § 2.3)."""
        return {role: next(r for r, t in self.reads.items() if t == ty) for role, ty in self.gives.items()}

    def kept_shared(self, frame: int) -> list[str]:
        """The levels at which a piece two of its groups share reaches the engine in each, in a frame
        of dimension ``frame`` (geometry.md § 7.1)."""
        return self.keeps_shared.get(str(frame), [])

    @model_validator(mode="after")
    def _gives_a_read(self) -> "ConverterDefinition":
        """What it `gives` is a file it reads, of a type it reads once, and none it writes (workflow.md
        § 2.3); its `keeps_shared` states each frame's dimension, each level one it keeps there
        (geometry.md § 7.1)."""
        problems = [
            (("gives", role), say("{role} gives a {type}: a file it reads, of a type it reads once, never one it "
                                  "writes", role=role, type=ty))
            for role, ty in self.gives.items()
            if list(self.reads.values()).count(ty) != 1 or role in self.writes]
        problems += [(("keeps_shared",), say("names the levels it keeps a shared piece at in a frame of dimension "
                                             "{frame}", frame=str(f))) for f in FRAMES if str(f) not in self.keeps_shared]
        problems += [(("keeps_shared", frame), say("{level} is no level it keeps in a frame of dimension {frame}",
                                                   level=level, frame=frame))
                     for frame, levels in self.keeps_shared.items() for level in levels
                     if level not in self.keeps.get(frame, [])]
        refuse(type(self).__name__, problems)
        return self
