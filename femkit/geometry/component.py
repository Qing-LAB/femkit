"""A component's contract, `components/<name>/component.toml`, and its check.

The contract wraps the person's geometry script: the frame it draws in, the files it reads, the mesh
it writes too where it meshes as well, and the named groups it promises — the only groups every other
part may name. What the script reads of the project's definitions is read from its code, through
`defs`: the check of that, and of what the script imports, is the models domain's
(`femkit/models/defs.py`), registered for this schema after the assignment's. Its `[assign]` table,
and that table's check, are the `materials` package's (`femkit/materials/assign.py`), registered for
this schema after this check.

The check of a component alone finds, each at its key:
- `not-a-length-unit`: a frame's unit that is no unit of length — the lengths of the unit table
  its choices, smallest first;
- `symmetry-not-2d`: an axis of revolution in a frame that is not 2-D;
- `impossible-dimension`: a group whose dimension is below 0 or above the frame's — 0 to the
  frame's its choices;
- `digest-differs`: an input file whose SHA-256 is not the one declared — the digest it has
  now its right value (a file not there is the door's finding).
Whether a 2-D frame states the axis an axisymmetric physics revolves it about is the pairing's,
a study's check.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterator, Literal

from pydantic import Field

from femkit.core.issues import Issue
from femkit.core.schema import LENGTH, Model, as_quantity, as_reference, closest
from femkit.core.sentence import Sentence, say
from femkit.definitions.meshers import FRAMES, Order
from femkit.geometry.recipe import CURVED_SECTION
from femkit.materials.assign import COMPONENT, Assignment, table
from femkit.projects.checking import Checking, Registration
from femkit.projects.door import ProjectPart
from femkit.projects.schemas import VERSION, PartFile

KEY = COMPONENT   # the key the layout names this schema by

#: The meaning of a 2-D physics that revolves the drawing about an axis: a component a study pairs
#: with one states that axis, `[frame.symmetry]`.
AXISYMMETRIC = "axisymmetric"


# Where the manual explains this module's fields: a chapter's file and section (`manual`).
COMPONENT_SECTION = "3-write-each-part.md#a-component--componentsname"


class Symmetry(Model):
    """The axis a 2-D geometry is revolved about, for an axisymmetric physics."""

    axis: Literal["x", "y"] = Field(description="the axis of revolution, in the drawing's plane")


class Frame(Model):
    """The script's space: its dimension and its unit; its origin is where the script's
    coordinates are zero; for an axisymmetric physics, the axis it is revolved about."""

    dimension: Literal[FRAMES] = Field(description="the geometry's dimension, drawn in the x-y plane when 2")
    unit: str = as_quantity("the length unit of the script's numbers, and of the lengths it is handed", "unit")
    symmetry: Symmetry | None = Field(default=None, description="for an axisymmetric 2-D geometry, the axis it turns "
                                                                "about")


class Inputs(Model):
    """The files the script reads beside its own numbers; what it reads of the project's definitions
    is read from its code."""

    files: dict[str, str] = as_reference("the files the script reads, by path in the component's folder, each with "
                                         "its SHA-256", {"key": "file"}, default_factory=dict,
                                         extra={"manual": COMPONENT_SECTION})


class DeclaredMesh(Model):
    """A mesh the script writes too: its geometry order."""

    order: Order = Field(description="its geometry order, as a mesh recipe's — 2 for elements bent to follow a "
                                     "curved surface",
                         json_schema_extra={"manual": CURVED_SECTION})


class Outputs(Model):
    """What the script writes beside the geometry."""

    mesh: DeclaredMesh | None = Field(default=None, description="a mesh the script writes too, naming every group, "
                                      "for one no recipe can describe; engines use it unchanged",
                                      json_schema_extra={"manual": COMPONENT_SECTION})


class Component(PartFile):
    """`components/<name>/component.toml`: the contract of the geometry script beside it, and the
    material of each group it assigns one."""

    schema_: Literal[2] = Field(alias="schema", description=VERSION)
    frame: Frame = Field(description="the space the script draws in: its dimension and unit; other files' points "
                                     "are measured from its origin",
                         json_schema_extra={"manual": COMPONENT_SECTION})
    inputs: Inputs = Field(default_factory=Inputs, description="the files the script reads beside its own numbers")
    outputs: Outputs = Field(default_factory=Outputs, description="what the script writes beside the geometry: a "
                             "mesh, only for a script that meshes too",
                             json_schema_extra={"manual": COMPONENT_SECTION})
    groups: dict[str, int] = Field(description="the groups the script promises, each with its dimension: the "
                                               "frame's for a body, one less for a face, 0 for a point",
                                   json_schema_extra={"manual": COMPONENT_SECTION})
    assign: dict[str, Assignment] = table()


def check(checking: Checking, part: ProjectPart) -> Iterator[Issue]:
    """The findings on a component alone (module docstring), from the check frame: the project
    as opened, the unit table and the project's definitions resolved."""
    component: Component = part.data
    frame = component.frame
    lengths = checking.units.of(LENGTH)
    if frame.unit not in lengths:
        yield checking.issue(part, "frame", "unit", code="not-a-length-unit",
                             choices=closest(frame.unit,
                                             sorted(lengths, key=lambda u: (checking.units.unit(u).value, u))),
                             sentence=say("the frame's unit {unit} is not a length, such as `nm` or `m`",
                                          unit=frame.unit))
    if frame.symmetry is not None and frame.dimension != 2:
        yield checking.issue(part, "frame", "symmetry", code="symmetry-not-2d",
                             sentence=say("only a 2-D frame has an axis of revolution; this frame is {frame}",
                                          frame=Sentence.plain(f"{frame.dimension}-D")))
    for group, dimension in component.groups.items():
        if not 0 <= dimension <= frame.dimension:
            yield checking.issue(part, "groups", group, code="impossible-dimension",
                                 choices=list(range(frame.dimension + 1)),
                                 sentence=say("the group {group} has dimension {dimension}, which a {frame} geometry "
                                              "does not have", group=group, dimension=dimension,
                                              frame=Sentence.plain(f"{frame.dimension}-D")))
    held = checking.opened.held_by(part.address)
    for path, digest in component.inputs.files.items():
        if path in held and held[path].sha256 != digest:
            yield checking.issue(part, "inputs", "files", path, code="digest-differs", right=held[path].sha256,
                                 sentence=say("{file} changed: its SHA-256 is not the one written here",
                                              file=Path(held[path].file)))


REGISTERS = Registration(schemas={KEY: Component}, checks={KEY: check})
