"""`femkit/data/meshers/<id>.toml`, `femkit/data/converters/<id>.toml` and an engine's `[plan]`
(workflow.md § 2.3; geometry.md § 8; definitions.md § 4): the fillers of the meshing blocks, and
the plan that composes them.

A mesher is the tool of a mesh block and a converter of a convert block, each declared once (definitions.md
§ 1): its program and arguments, its check, the artifacts it reads and writes — each by the name its
program calls it — and where its mesh's geometry order comes from, never where it runs, which is
the run layer's one table's (jobs.md § 1.3); a converter states besides the
groups it hands, by how far each one's dimension lies below the frame's (`hands`); a conversion is
the same whatever the solve's process count, since the solve's own run cuts the mesh where the
engine's plan names a cut (`Solving.cut`; geometry.md § 8). Neither names an engine, and none is a
default: an engine's plan names them.

An engine's plan (`EngineRoute`) is its routes for the mesh — one from the geometry, and one from a mesh
the component's script writes where it has one — each its blocks in order, at least one, each a
kind with its filler, and its recipe map: each key of the mesh recipe with its status and the
setting it becomes; and its solve: the kind that realises it, how it runs a case's loop, and, where
its engine reads a mesh cut into one part per process, the cut (definitions.md § 4). One function
reads it, `plan`, and
one chooses a case's route, `route`, for the graph, a stage's identity and folder writing
(workflow.md §§ 2–5). No code compares an engine's name.

A mesher, a converter and a plan state only what is measured or cited, in `basis`; what is not
known is left out.
"""

from __future__ import annotations

from typing import Any, Literal, Mapping

from pydantic import Field, ValidationInfo, field_validator, model_validator

from femkit.core.schema import Model, placeholders, refuse
from femkit.core.sentence import Sentence, one_of, parsed, say
from femkit.definitions.stages import ArtifactType, Role, arguments_problem, ran, reserved

Order = Literal[1, 2]   # a geometry order (geometry.md § 6)
FRAMES = (2, 3)         # a geometry's dimensions: 2, drawn in the x-y plane, or 3 (geometry.md § 3)


class ToolDefinition(Model):
    """A tool of a meshing block, declared once (definitions.md § 1): its program and check, what it
    reads and writes, and the geometry orders it makes — never where it runs. What it names of other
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
    reads: dict[Role, ArtifactType] = Field(description="the artifacts it reads from the block before it, each by the "
                                                        "name its program calls it")
    writes: dict[Role, ArtifactType] = Field(min_length=1, description="the artifacts it writes, each by the name its "
                                                                       "program and its check call it")
    basis: str = Field(description="where these facts come from: what was measured, on which version, or a citation")

    @model_validator(mode="after")
    def _references(self, info: ValidationInfo) -> "ToolDefinition":
        problems: list[tuple[tuple, Sentence]] = []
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
        the `documents` the stage whose tool it is is handed, as the catalogue loaded them."""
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
        if arguments_problem(self.check) is None and checked - roles - reserved(fixed, documents):
            problems.append((("check",), say("{names}: neither a file it reads or writes, nor a document its stage is "
                                             "handed, nor a record its run writes",
                                             names=sorted(checked - roles - reserved(fixed, documents)))))
        return problems


class MesherDefinition(ToolDefinition):
    """One mesher, the tool of a mesh block (workflow.md § 2.3)."""

    dimensions: list[Literal[FRAMES]] = Field(min_length=1, description="the dimensions it meshes")
    order: Literal["recipe", "contract"] = Field(description="where its mesh's geometry order comes from: the "
                                                             "recipe's `order`, or for a script's own mesh, the "
                                                             "component's")


class ConverterDefinition(ToolDefinition):
    """One converter, the tool of a convert block (geometry.md § 8): it turns a mesh into the
    engine's own, or reads it as it is, and writes its report."""

    hands: list[Literal[0, 1, 2, 3]] = Field(min_length=1, description="the groups it hands the engine, by how far "
                                             "each one's dimension lies below the frame's: 0 for a body, 1 for a face",
                                             json_schema_extra={"doc": "geometry.md § 8"})
    conversion: str = Field(description="how the mesh becomes the engine's, in words")
    gives: dict[Role, ArtifactType] = Field(default_factory=dict, description="what it gives through its run where "
                                            "it writes no mesh of its own: the mesh it read")


class Status(Model):
    """A recipe key's status on a route (definitions.md § 4): how exactly the route honours it."""

    status: Literal["exact", "approximated", "unsupported"] = Field(description="how the route honours the key")
    setting: str = Field(description="the setting it becomes, in words")
    basis: str | None = Field(default=None, description="for an approximated key, the approximation's basis")


class PlannedBlock(Model):
    """One block of a route: a kind with its filler."""

    kind: str = Field(description="the stage kind, one `stages.toml` declares the plan composes")
    filler: str = Field(description="its filler, by name")


class Route(Model):
    """A route for the mesh: its blocks in order, at least one, and its recipe map."""

    blocks: list[PlannedBlock] = Field(description="the blocks that realise the mesh, in order: at least one")
    recipe: dict[str, Status] = Field(description="each key of the mesh recipe, with its status and the setting it "
                                                  "becomes on this route")

    @model_validator(mode="after")
    def _one_block(self) -> "Route":
        refuse("Route", [(("blocks",), say("a route has at least one block: each block is its own stage, and no plan "
                                           "places the mesh inside another"))] if not self.blocks else [])
        return self


class Routes(Model):
    geometry: Route = Field(description="the route for a mesh from the geometry")
    given: Route | None = Field(default=None, description="the route for a mesh the component's script writes; "
                                                          "absent: a study whose component writes its own mesh is "
                                                          "refused in this engine")


class Solving(Model):
    """The solve of an engine's route (definitions.md § 4): the kind that realises it, how it runs its
    case's loop, and, for an engine that reads a mesh cut into one part per process, the cut."""

    kind: str = Field(description="the stage kind that realises the solve, one `stages.toml` declares")
    loop: Literal["femkit", "engine"] = Field(description="how it runs its case's loop: `femkit`, the engine run on "
                                              "each set in turn, a run of sets; `engine`, its own solve looping",
                                              json_schema_extra={"doc": "definitions.md § 4"})
    cut: list[str] | None = Field(default=None, min_length=1, description="the command that cuts the solve's mesh for "
                                  "the process count prep fixed, run in the solve's own run where it runs on more than "
                                  "one process; none: its mesh is read whole", json_schema_extra={"doc": "jobs.md § 4"})

    @field_validator("loop")
    @classmethod
    def _loop(cls, value: str) -> str:
        """`engine` is declared only where measured: until a solve that loops by itself is built, a
        route declaring it does not load (definitions.md § 4)."""
        if value == "engine":
            raise ValueError(say("{engine}: a solve that loops by itself is not built yet; declare {femkit}, the "
                                 "engine run on each set in turn", engine="engine", femkit="femkit"))
        return value


class EngineRoute(Model):
    """An engine's plan (definitions.md § 4): its routes for the mesh, and its solve."""

    mesh: Routes = Field(description="how this engine realises the mesh")
    solve: Solving = Field(description="the solve: the kind that realises it")


def plan(definition) -> EngineRoute | None:
    """The plan an engine's environment definition declares — the one reader of a plan
    (definitions.md § 4); None for a definition that declares none, an engine with no plan yet."""
    return getattr(definition, "plan", None)


def route(p: EngineRoute, given: bool) -> Route | None:
    """The route of ``p`` a case's mesh takes: for a mesh the component's script writes where
    ``given``, else from the geometry (geometry.md §§ 3, 8); None where the plan has no route for
    a mesh the component's script writes (definitions.md § 4)."""
    return p.mesh.given if given else p.mesh.geometry


def blocks(p: EngineRoute, step: str, given: bool) -> tuple[list[tuple[str, str | None]], bool]:
    """The blocks ``p`` composes for the conceptual step ``step`` — the plan's table of that name
    (definitions.md § 4) — and whether they realise the study's mesh recipe: for the mesh, the
    route the case's mesh takes, each block a kind with its filler, which realises the recipe, none
    where the plan has no such route; for the solve, its kind, filled by the request."""
    held = getattr(p, step)
    if isinstance(held, Routes):
        taken = route(p, given)
        return [(b.kind, b.filler) for b in (taken.blocks if taken is not None else [])], True
    return [(held.kind, None)], False
