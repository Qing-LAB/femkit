"""The one record of a copy femkit placed from its shipped data (projects.md § 7; materials.md § 4):
a demo's, `<demo>/.femkit/demo.json`, and the global library's seed, `materials/.femkit/shipped.json`
— one shape, one reader and one writer, here.

It holds what was copied, by its name — a template's, a material's — each with the digest of
femkit's files it came from (`digest`: the canonical SHA-256 of each file the copy takes, by its
path from the copy's folder, with that file's SHA-256) and each placed file's SHA-256, by the same
path. Nothing else: what a replacement moved aside is observed in the demo's folder, never listed
here. Its shape is 2: one stating another does not read, as no record femkit wrote of another
shape does (`schema.read_record`, core.md § 4).
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal, Mapping

from pydantic import Field

from femkit.core import persist, schema
from femkit.core.schema import SHA256, Model, matching

#: The shape this record is written in now.
SHAPE = 2


class Copy(Model):
    """One copy femkit placed: the digest of femkit's files it came from, and each placed file's
    SHA-256."""

    digest: str = matching(SHA256, description="the digest of femkit's files it was copied from: the canonical "
                                               "SHA-256 of each file's SHA-256, by its path from the copy's folder")
    files: dict[str, str] = Field(description="each file placed, by its path from the copy's folder, with its SHA-256 "
                                              "as placed")


class Placed(Model):
    """A record of the copies femkit placed from its shipped data (module docstring)."""

    schema_: Literal[SHAPE] = Field(alias="schema", description="the shape this file is written in, raised when it "
                                                                "changes")
    copied: dict[str, Copy] = Field(default_factory=dict, description="each copy placed, by its name")


def digest(files: Mapping[str, str | None]) -> str:
    """The digest of a copy's files: the canonical SHA-256 of each file's SHA-256, by its path from
    the copy's folder — so where the copy lies changes nothing (`persist.canonical_sha256`)."""
    return persist.canonical_sha256(dict(files))


def sha256s(folder: Path, files: list[str] | tuple[str, ...]) -> dict[str, str | None]:
    """Each of ``files``, by its path from ``folder``, with its SHA-256 now; none for one not there."""
    return {f: persist.sha256(folder.joinpath(*Path(f).parts)) for f in files}


def record(copied: Mapping[str, Copy]) -> dict:
    """The record of ``copied``, as its file holds it, in this shape."""
    return Placed(schema=SHAPE, copied=dict(copied)).model_dump(mode="json", by_alias=True)


def text(copied: Mapping[str, Copy]) -> str:
    """The record's text: what a folder written whole holds as its record (`persist.write_folder`)."""
    return persist.json_text(record(copied))


def write(path: Path, copied: Mapping[str, Copy]) -> Path:
    """The record written at ``path``, whole (core.md § 4)."""
    return persist.write_json(path, record(copied))


def read(path: Path) -> schema.Read:
    """The record at ``path``, by the one reader of a file femkit writes (`schema.read_record`):
    absent, read, or why it does not read."""
    return schema.read_record(path, Placed)
