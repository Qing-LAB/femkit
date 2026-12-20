"""The materials domain's request models: every input its operations take, apart from the code
that runs them, so a next step can name one without importing that code (web.md § 7.2)."""

from __future__ import annotations

from pydantic import Field

from femkit.core.actions import Verb
from femkit.core.commandline import ARGUMENT
from femkit.core.schema import Model


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
IMPORT_SECTION = "6-materials.md#importing-from-refractiveindexinfo--material-import"


class ImportRequest(Model):
    """A new material from another source's file, in the global library or a project's
    `materials/` (materials.md § 7): exactly one of the two, `library` or `project` (`either`),
    which the request's door holds (`operations.paired`)."""

    source: str = Field(description="where the file comes from",
                        json_schema_extra={**ARGUMENT, "doc": "materials.md § 7", "choices": "importers",
                                           "manual": IMPORT_SECTION})
    file: str = Field(description="the file to import, by its path",
                      json_schema_extra=ARGUMENT)
    name: str = Field(description="the new material's name: its path in the library or the project's `materials/`",
                      json_schema_extra={"cli": "--as", "manual": IMPORT_SECTION})
    library: bool = Field(default=False, description="put the new material in your global library",
                          json_schema_extra={"manual": IMPORT_SECTION, "either": "project"})
    project: str | None = Field(default=None, description="the project to put the new material in, by its path under "
                                                          "the projects root",
                                json_schema_extra={"manual": IMPORT_SECTION})


# ------------------------------------------------------------------ the operations these requests are for

MATERIAL_IMPORT = Verb("material.import", ImportRequest, on_machine=False, effect="changes", manual="6-materials.md")
