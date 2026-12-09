"""The schema of femkit's home rule, `femkit/data/home.toml` (config.md § 2; core.md § 3): one model,
loaded by the core's one TOML reader — by `dirs.rule` from the checkout, when the rule is first
asked, and by the catalogue under a context's definitions, for `schema check` and the reference.

`dirs` imports this module where it first reads the rule, never at its top: the web server's
supervisor imports `dirs` (web.md § 4). The install script reads what it needs of the rule from its
generated data (envs.md § 8)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field

from femkit.core import dirs
from femkit.core.schema import Model, load_toml, matching

#: A shell variable's name, as the rule names one: the home's.
VARIABLE = r"[A-Z_][A-Z0-9_]*"


class HomeFolders(Model):
    """Each folder of the home, by its name, at its place under the home."""

    config: str = Field(description="your settings and the machine records")
    locks: str = Field(description="locks held while commands run, and saved package lists")
    cache: str = Field(description="what femkit can make or fetch again")
    state: str = Field(description="command logs, server logs and the jobs launched from here")
    run: str = Field(description="a running server's files, by host")


#: A folder of the home, by its name.
Folder = Literal[tuple(HomeFolders.model_fields)]


class HomeRule(Model):
    """`femkit/data/home.toml`: femkit's home, and every folder derived from it (config.md § 2)."""

    variable: str = matching(VARIABLE, description="the variable that names femkit's home")
    default: str = Field(description="the home where the variable is unset: this folder under the home folder")
    folders: HomeFolders = Field(description="each folder of the home, at its place under the home")
    every_file: list[Folder] = Field(description="the folders `config path` lists every file of; of the others, "
                                                 "it lists what their top level holds")


def load(root: Path) -> HomeRule:
    """The home rule in the folder of definitions ``root``, by its model, through the one TOML reader
    (core.md § 2)."""
    return load_toml(root / dirs.HOME_RULE, HomeRule)
