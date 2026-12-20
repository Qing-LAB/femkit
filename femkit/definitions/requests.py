"""The requests of the operations over the shipped definitions, `schema check` and `schema docs`
(definitions.md § 2.3): declared beside the definitions they check, so a refusal about them
names its next step without reaching above this domain (web.md § 7.2). Beside `schema docs`' verb
lies the one slot the operation itself is handed down by, to the operations that run its plan
within their own (`provide_docs`, api.md §§ 2, 6)."""

from __future__ import annotations

from typing import TYPE_CHECKING


from femkit.core.actions import Verb
from femkit.core.schema import Model

if TYPE_CHECKING:
    from femkit.core.operations import Operation


class CheckRequest(Model):
    """No inputs."""


class DocsRequest(Model):
    """No inputs."""


# ------------------------------------------------------------------ the operations these requests are for

SCHEMA_CHECK = Verb("schema.check", CheckRequest, on_machine=False, effect="reads", manual="1-install.md")
SCHEMA_DOCS = Verb("schema.docs", DocsRequest, on_machine=False, effect="changes", manual="1-install.md")
DOCS_SUBJECT = "schema-docs"   # held alone by `schema docs` while it writes, and by `web build`, which writes and builds from its files

#: The operation `schema docs`, as the registry handed it at femkit's start: it lies in `reference.py`,
#: above every domain, so the operations that run its plan within their own — `env bootstrap`
#: (`jobs/setup.py`) and the page's (`server/build.py`) — read it here, the one slot (api.md § 6).
_DOCS: list[Operation] = []


def provide_docs(docs: Operation) -> None:
    """Hand down the operation `schema docs` (api.md § 6): the registry's binding, made once, at
    femkit's start."""
    _DOCS[:] = [docs]


def schema_docs() -> Operation:
    """The operation `schema docs`, as femkit's start handed it, for an operation that runs its plan
    within its own (api.md §§ 2, 3); asked before it, a defect."""
    if not _DOCS:
        raise RuntimeError("`schema docs` is asked before femkit's start handed it (registry.operations, api.md § 6)")
    return _DOCS[0]
