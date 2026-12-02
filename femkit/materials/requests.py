"""The materials domain's request models: every input its operations take, apart from the code
that runs them, so a next step can name one without importing that code (web.md § 7.2)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from femkit.core.commandline import ARGUMENT
from femkit.core.schema import Model
from femkit.core.view import Verb


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
IMPORT_SECTION = "6-materials.md#importing-from-refractiveindexinfo--material-import"


class ImportRequest(Model):
    """A new material from another source's file, in the global library or a project's
    `materials/` (materials.md § 7)."""

    source: str = Field(description="where the file comes from",
                        json_schema_extra={**ARGUMENT, "doc": "materials.md § 7", "choices": "importers",
                                           "manual": IMPORT_SECTION})
    file: str = Field(description="the file to import, by its path",
                      json_schema_extra=ARGUMENT)
    name: str = Field(description="the new material's name: its path in the library or the project's `materials/`",
                      json_schema_extra={"cli": "--as"})
    into: Literal["library", "project"] = Field(description="where the new material goes: your global library, or the "
                                                            "project's `materials/`",
                                                json_schema_extra={"manual": IMPORT_SECTION})
    project: str | None = Field(default=None, description="with `--into project`, the project, by its path under the "
                                                          "projects root; default: the project you are in",
                                json_schema_extra={"context": "project"})


# ------------------------------------------------------------------ the operations these requests are for

MATERIAL_IMPORT = Verb("material.import", ImportRequest, on_machine=False, effect="changes", manual="6-materials.md")
