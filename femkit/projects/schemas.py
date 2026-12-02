"""The part schemas (projects.md § 6): the layout names each part kind's schema by a key; the
package that owns the schema declares it, and the registry registers it here when femkit starts
(api.md § 6), so the door, a lower layer, imports no package above it. A test registers its own
through the registry, under a name of its own, and that name with nothing after (testing.md § 2.1).

Every part schema is a `PartFile`: its first key, `schema`, states the shape its file is written
in (models.md § 2) — one field, here, which every part kind's package imports, a kind at another
shape declaring its own. Every part's file — and a project's definition, in its table — may hold a
note of the person's own (`Note`, web.md § 2.2), declared here once."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Annotated, Any, Literal

from pydantic import Field

from femkit.core.schema import Model

_REGISTERED: dict[str, type[Model]] = {}

#: A note of the person's own on a part or a definition (web.md § 2.2): written in its file like any
#: key, never by femkit; carried to its node and drawn under its card's title. Declared once, here,
#: and held by every part schema (`PartFile`) and by a project's definition.
Note = Annotated[str | None, Field(description="your note about it, shown on its card on the page")]
#: The key a note is written at.
NOTE = "note"
#: The help of every part's `schema` key, said once.
VERSION = "the version of this file's format"


def note_of(value: Any) -> str | None:
    """The note ``value`` holds — a part's data, an object's entry — where its schema declares one
    (`Note`); none otherwise."""
    return getattr(value, NOTE) if isinstance(value, Model) and NOTE in type(value).model_fields else None


class PartFile(Model):
    """A part's file (models.md § 2): its first key, `schema`, the number of its part kind's
    shape, and the person's note on it, where they write one (`Note`). A kind at another shape
    states it, `schema_: Literal[<n>]`."""

    schema_: Literal[1] = Field(alias="schema", description=VERSION,
                                json_schema_extra={"doc": "models.md § 2"})
    note: Note = None


def provide(models: Mapping[str, type[Model]]) -> None:
    """Each part schema by the key the layout calls it, as the registry hands them, every module's
    together (api.md § 6): what was handed before replaced whole, so the door holds no registration
    of its own."""
    _REGISTERED.clear()
    _REGISTERED.update(models)


def registered() -> dict[str, type[Model]]:
    return dict(_REGISTERED)


UNLOADABLE = "unloadable"           # the finding of a part whose own file does not load (projects.md § 6)
