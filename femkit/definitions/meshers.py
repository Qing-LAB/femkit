"""`femkit/data/meshers/<id>.toml`, `femkit/data/converters/<id>.toml` and an engine's `[plan]`
(workflow.md § 2.3; geometry.md § 8; definitions.md § 4.8): the fillers of the meshing blocks, and
the plan that composes them.

A mesher fills a mesh block and a converter a convert block: the environment that provides it,
its program and arguments, its check, the artifacts it reads and writes — each by the name its
program calls it — and where its mesh's geometry order comes from; a converter states besides the
places whose groups it hands, and whether it cuts the engine's mesh for the solve's rank count
(`partitions`). Neither names an engine, and none is a default: an engine's plan names them.

An engine's plan (`Plan`) is its routes for the mesh — one from the geometry, one from a mesh the
component's script writes — each its blocks in order, each a kind with its filler, and its recipe
map: each key of the mesh recipe with its status and the setting it becomes; and its solve, the
kind that realises it and the steps it merges into its own process. One function reads it,
`plan`, and one chooses a case's route, `route`, for the graph, a stage's identity, folder writing
and the `plan` filler rule (workflow.md §§ 2–5). No code compares an engine's name.

A mesher, a converter and a plan state only what is measured or cited, in `basis`; what is not
known is left out.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, ValidationInfo, model_validator

from femkit.core.schema import Model, parsed, placeholders, refuse
from femkit.definitions.places import FRAMES
from femkit.definitions.stages import ArtifactType, Role, arguments_problem, reserved

Order = Literal[1, 2]   # a geometry order (geometry.md § 6)


class Tolerance(Model):
    """How close two points must be for the mesher to merge them."""
    kind: Literal["absolute", "relative"] = Field(description="in the length unit geometry is handed over in, "
                                                              "or relative to the model's size")
    value: str = Field(description="a plain number")


class Block(Model):
    """A filler of a meshing block: the environment that provides it, its program and check, what it
    reads and writes, and the geometry orders it makes. Its validation context may hold
    `environments`, `artifacts`, `programs` — femkit's programs a stage runs, by their paths — and
    `documents`, those the stage it fills is handed: given, what it names is one of them."""

    description: str = Field(description="one line")
    provided_by: str = Field(description="the environment it runs in, which provides it")
    orders: list[Order] = Field(min_length=1, description="the geometry orders its mesh may have")
    program: str = Field(description="its program, by its path in `programs.toml`, run on its environment's own python")
    arguments: list[str] = Field(description="its program's arguments: each placeholder a document its stage is "
                                             "handed, or one of its files by its name in `reads` or `writes`")
    check: list[str] = Field(description="its check: `{python}`, a femkit program by its path, and its arguments; it "
                                         "writes the run's verdict, `{checked}`, and its outputs, `{outputs}`")
    reads: dict[Role, ArtifactType] = Field(description="the artifacts it reads from the block before it, each by the "
                                                        "name its program calls it")
    writes: dict[Role, ArtifactType] = Field(min_length=1, description="the artifacts it writes, each by the name its "
                                                                       "program and its check call it")
    basis: str = Field(description="where these facts come from: what was measured, on which version, or a citation")

    @model_validator(mode="after")
    def _references(self, info: ValidationInfo) -> "Block":
        context = info.context or {}
        environments, artifacts = context.get("environments"), context.get("artifacts")
        programs, documents = context.get("programs"), context.get("documents")
        problems: list[tuple[tuple, str]] = []
        if environments is not None and self.provided_by not in environments:
            problems.append((("provided_by",), f"{self.provided_by!r} is not an environment "
                                               f"(they are: {', '.join(sorted(environments))})"))
        for field, program in (("program", self.program), ("check", self.check[1] if len(self.check) > 1 else "")):
            if programs is not None and program not in programs:
                problems.append(((field,), f"{program!r} is none of femkit's programs in `programs.toml`"))
        for table in ("reads", "writes"):
            for role, typ in getattr(self, table).items():
                if artifacts is not None and typ not in artifacts:
                    problems.append(((table, role), f"{typ!r} is no artifact type `artifacts.toml` declares"))
        problems += [(("reads", role), f"`{role}` names a file it writes too: one name, one file")
                     for role in sorted(set(self.reads) & set(self.writes))]
        problems += [((table, role), f"`{role}` names a document or a run's record: one placeholder, one file")
                     for table in ("reads", "writes")
                     for role in sorted(set(getattr(self, table)) & reserved(documents or ()))]
        roles = {*self.reads, *self.writes}
        why = arguments_problem(self.arguments, run=False)
        named = {p for a in self.arguments for p, _ in placeholders(a)}
        if why is None and set(self.writes) - named:
            why = f"its program is handed no {', '.join('{%s}' % r for r in sorted(set(self.writes) - named))}: every " \
                  "file it writes is named"
        if why is None and documents is not None and named - roles - set(documents):
            why = f"{', '.join(sorted(named - roles - set(documents)))}: neither a file it reads or writes nor a " \
                  "document its stage is handed"
        optional = sorted({p.name for a in self.arguments for p in parsed(a) if p.optional})
        if why is None and optional:
            why = f"{', '.join('{%s?}' % r for r in optional)}: every file it reads or writes is handed, none optional"
        if why is not None:
            problems.append((("arguments",), why))
        why = arguments_problem(self.check)
        checked = {p.name for a in self.check for p in parsed(a)}
        if why is None and documents is not None and checked - roles - reserved(documents):
            why = f"{', '.join(sorted(checked - roles - reserved(documents)))}: neither a file it reads or writes, " \
                  "nor a document its stage is handed, nor a record its run writes"
        if why is not None:
            problems.append((("check",), why))
        refuse(type(self).__name__, problems)
        return self


class MesherDefinition(Block):
    """One mesher, the filler of a mesh block (workflow.md § 2.3)."""

    dimensions: list[Literal[FRAMES]] = Field(min_length=1, description="the dimensions it meshes")
    tolerance: Tolerance | None = Field(default=None, description="its geometric tolerance; absent: not known, "
                                                                  "and no feature can be checked against it")
    order: Literal["recipe", "contract"] = Field(description="where its mesh's geometry order comes from: the "
                                                             "recipe's `order`, or, for a mesh the script wrote, the "
                                                             "order the component's contract declares")


class ConverterDefinition(Block):
    """One converter, the filler of a convert block (geometry.md § 8): it turns a mesh into the
    engine's own, or reads it as it is, and writes its report."""

    names: list[str] = Field(min_length=1, description="the places whose groups it hands the engine, each by its "
                                                       "name (geometry.md § 7)")
    conversion: str = Field(description="how the mesh becomes the engine's, in words")
    partitions: bool = Field(default=False, description="whether it cuts the engine's mesh for the solve's rank "
                                                        "count, handed it as its `ranks` document")
    gives: dict[Role, ArtifactType] = Field(default_factory=dict, description="what it gives through its run where "
                                            "it writes no mesh of its own: the mesh it read")


class Status(Model):
    """A recipe key's status on a route (definitions.md § 4.8): how exactly the route honours it."""

    status: Literal["exact", "approximated", "unsupported"] = Field(description="how the route honours the key")
    setting: str = Field(description="the setting it becomes, in words")
    basis: str | None = Field(default=None, description="for an approximated key, the approximation's basis")


class PlannedBlock(Model):
    """One block of a route: a kind with its filler."""

    kind: str = Field(description="the stage kind, one `stages.toml` declares the plan composes")
    filler: str = Field(description="its filler, by its declaration's name")


class Route(Model):
    """A route for the mesh: its blocks in order, and its recipe map."""

    blocks: list[PlannedBlock] = Field(description="the blocks that realise the mesh, in order; none where the "
                                                   "solve merges the meshing into its own process")
    recipe: dict[str, Status] = Field(description="each key of the mesh recipe, with its status and the setting it "
                                                  "becomes on this route")


class Routes(Model):
    geometry: Route = Field(description="the route for a mesh from the geometry")
    given: Route = Field(description="the route for a mesh the component's script writes")


class Solving(Model):
    kind: str = Field(description="the stage kind that realises the solve, one `stages.toml` declares")
    merges: list[str] = Field(default_factory=list, description="the conceptual steps it merges into its own process")


class Plan(Model):
    """An engine's plan (definitions.md § 4.8): its routes for the mesh, and its solve."""

    mesh: Routes = Field(description="how this engine realises the mesh")
    solve: Solving = Field(description="the solve, and any step merged into it")


def plan(definition) -> Plan | None:
    """The plan an engine's environment definition declares — the one reader of a plan
    (definitions.md § 4.8); None for a definition that declares none, an engine with no plan yet."""
    return getattr(definition, "plan", None)


def route(p: Plan, given: bool) -> Route:
    """The route of ``p`` a case's mesh takes: for a mesh the component's script writes where
    ``given``, else from the geometry (geometry.md §§ 3, 8)."""
    return p.mesh.given if given else p.mesh.geometry


def blocks(p: Plan, step: str, given: bool) -> tuple[list[tuple[str, str | None]], bool]:
    """The blocks ``p`` composes for the conceptual step ``step`` — the plan's table of that name
    (definitions.md § 4.8) — and whether they realise the study's mesh recipe: for the mesh, the
    route the case's mesh takes, each block a kind with its filler, which realises the recipe; for
    the solve, its kind, filled by the request."""
    held = getattr(p, step)
    if isinstance(held, Routes):
        return [(b.kind, b.filler) for b in route(p, given).blocks], True
    return [(held.kind, None)], False
