"""`femkit/data/jobs/tools.toml` (jobs.md § 1.3; ADR 0037 decisions 2–3): the run layer's one table
of where each tool runs. A tool's place is a family of environments, by its name, or `engine`
(`ENGINE`), a reserved name: the family of the engine the study is prepared for. A family is the
environments one definition makes, named as its file (envs.md § 3.5); which of them a stage runs in
is its job's, folder writing's one choice. Nothing else says where a tool runs, so moving a tool is
changing one name here, and it changes no stage, no record and no stage ID.

It holds, for each stage kind, the study's table its stages ask their resources of, whether a stage
of it runs one process, and, where its tool is the kind itself or the engine, where it runs; for
each mesher and converter an engine's route names, where it runs; for each engine, the family it
runs in; and for each of femkit's own programs that runs in an environment, where it runs. What it
names of other files is checked between files, by the catalogue (definitions.md § 2.2).

The model lives here, with the shipped definitions' others, since the catalogue that loads it sits
below every domain that reads it (framework.md § 1).
"""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from femkit.core.locks import SUBJECT
from femkit.core.schema import Model, whole

#: The reserved place: the family of the engine the study is prepared for (jobs.md § 1.3).
ENGINE = "engine"

#: A tool's place: a family's name, as a lock subject can hold it (envs.md § 3.1), or `engine`.
Place = Annotated[str, Field(pattern=whole(SUBJECT.pattern))]


class KindRow(Model):
    """One stage kind's row (jobs.md §§ 1.1–1.3): the study's table its stages ask their resources
    of, whether a stage of it runs one process, and where its tool runs where the kind is its own
    tool or its tool is the engine."""

    runs: Place | None = Field(default=None, description="where its tool runs, where the kind is its own tool or its "
                                                         "tool is the engine: a family's name, or `engine`; none "
                                                         "for a kind whose tool an engine's route names, which runs "
                                                         "where its row among the meshers or the converters says")
    resources: str = Field(description="the study's table its stages ask their resources of, by the field the study's "
                                       "schema declares — `meshing.resources`", json_schema_extra={"doc": "jobs.md § 1.2"})
    one_process: bool = Field(default=False, description="whether a stage of it runs as one process, `ranks = 1`, "
                                                         "whatever its job holds", json_schema_extra={"doc": "jobs.md § 1.1"})
    wall: bool = Field(default=True, description="whether a stage of it adds its table's wall to its job's, once for "
                                                 "each set it runs; a read's is covered by its solve's, which is one "
                                                 "set's solve and its read together", json_schema_extra={
                                                     "doc": "jobs.md § 1.2"})


class ToolsTable(Model):
    """`jobs/tools.toml`: where each tool runs, and each stage kind's resources (jobs.md § 1.3)."""

    kinds: dict[str, KindRow] = Field(description="each stage kind, by its name in `stages.toml`")
    meshers: dict[str, Place] = Field(default_factory=dict, description="each mesher, by its name, with where it runs")
    converters: dict[str, Place] = Field(default_factory=dict, description="each converter, by its name, with where it "
                                                                           "runs")
    engines: dict[str, Place] = Field(description="each engine, by the ID its adapter registers, with the family it "
                                                  "runs in, by its name", json_schema_extra={"doc": "jobs.md § 1.3"})
    programs: dict[str, Place] = Field(default_factory=dict, description="each of femkit's own programs that runs in "
                                       "an environment, by its name in `programs.toml`, with where it runs")

    def routed(self, declarations: str) -> dict[str, str]:
        """Where each tool an engine's route names among the declarations of the catalogue's type
        ``declarations`` — `meshers`, `converters` — runs: the section of that name."""
        return getattr(self, declarations)

    def place(self, kind: str, declarations: str | None, tool: str | None) -> str:
        """Where the tool of a stage of ``kind`` runs: its kind's row's, or, for a tool an engine's route
        names among the declarations of the type ``declarations``, ``tool``'s row there — a family's
        name, or `engine`."""
        runs = self.kinds[kind].runs
        return runs if runs is not None else self.routed(declarations)[tool]

    def family(self, place: str, engine: str | None) -> str:
        """The family ``place`` names: itself, or, for `engine`, the family of ``engine``."""
        return self.engines[engine] if place == ENGINE else place

    def engine_of(self, family: str) -> str | None:
        """The engine whose family is ``family``; None for a family no engine runs in, a tool's (envs.md
        § 3.6)."""
        return next((e for e, runs in self.engines.items() if runs == family), None)
