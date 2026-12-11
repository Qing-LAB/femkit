"""The command groups (api.md § 6): one table of data, `femkit/data/groups.toml` — each group of
operations by its name, in the order of work, with what the command line says of it and what the
page draws it by. The command line and the page read it alike; `schema check` holds it to the
operations one to one, which it is handed as its validation context (`operations`)."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import Field, ValidationInfo, field_validator, model_validator

from femkit.core.schema import MANUAL_DIR, Model, chapter_name, refuse
from femkit.core.sentence import say

#: A group's name: the first word of its commands, or `""` — femkit's own, the group of the commands
#: that have none (`doctor`) and the help of `femkit` itself.
NAME = r"|[a-z][a-z0-9-]*"


class CommandGroup(Model):
    """One command group: what the command line says of it, and what the page draws it by."""

    title: str = Field(description="what the page bands it under")
    sentence: str = Field(description="its one sentence, as `femkit --help` lists it")
    manual: str = Field(description=f"the chapter of the user manual that explains the group, by its file's name in "
                                    f"{MANUAL_DIR}/: what the group's help ends with",
                        json_schema_extra={"doc": "api.md § 4"})
    icon: str = Field(description="its icon on the page, by the icon set's name")
    accent: str = Field(description="the design token of its accent on the page, which sets it apart wherever it is "
                                    "listed: a colour of the theme", json_schema_extra={"doc": "web.md § 10.1"})

    @field_validator("manual")
    @classmethod
    def _chapter(cls, value: str) -> str:
        if not chapter_name(value):
            raise ValueError(say("{value} is no chapter of the manual: a file's name in {folder}, ending in {suffix}",
                                 value=value, folder=f"{MANUAL_DIR}/", suffix=".md"))
        return value


class Groups(Model):
    """`femkit/data/groups.toml`: every command group (api.md § 6). Its validation context may hold
    `operations`, the name of every registered operation — `schema check`'s — and is then held to
    them one to one: a group no operation has, or an operation of no group, refused."""

    schema_: Literal[1] = Field(alias="schema", description="this file's shape; raised when it changes")
    groups: dict[str, CommandGroup] = Field(min_length=1, description="each command group by its name — the first word of "
                                     "its commands, `\"\"` femkit's own — in the order of work, the order the page "
                                     "lists them in")

    @field_validator("groups")
    @classmethod
    def _names(cls, value: dict[str, CommandGroup]) -> dict[str, CommandGroup]:
        bad = [name for name in value if not re.fullmatch(NAME, name)]
        if bad:
            raise ValueError(say("{bad}: a group's name is the first word of its commands, lowercase, or {own} for "
                                 "femkit's own", bad=bad, own='""'))
        return value

    @model_validator(mode="after")
    def _operations(self, info: ValidationInfo) -> "Groups":
        operations = (info.context or {}).get("operations")
        if operations is None:
            return self
        named = {group_name(name) for name in operations}
        refuse("Groups", [(("groups",), say("the operations of the group {group} have no row here", group=g))
                          for g in sorted(named) if g not in self.groups]
               + [(("groups", g), say("no operation is of this group")) for g in self.groups if g not in named])
        return self


def group_name(operation: str) -> str:
    """The name of the command group the operation ``operation``, by its name, belongs to: its name's
    prefix, `""` for femkit's own — what the command line and the page group it by."""
    return operation.rpartition(".")[0]
