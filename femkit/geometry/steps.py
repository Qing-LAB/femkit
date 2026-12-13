"""What femkit's control process reads of a built geometry and hands each engine (geometry.md §§ 7,
8): the groups a converter hands its engine (`handed`), the converter the engine's plan names; where the
stage programs are and what is copied beside them is the jobs domain's catalogue (jobs.md § 1.1).

The programs themselves run inside an environment — `femkit/engines/stages/` and each engine's
conversion — and import nothing of femkit's but what is copied beside them; this module reads for
them the definitions they cannot (framework.md § 1). What a finished geometry stage built is read
back here too: its run's `groups.json`, the document its check wrote (`built`), and each group a
contract promises that it holds not (`unheld`) — what a change's impact says of a built geometry
(workflow.md § 10).
"""

from __future__ import annotations

from pathlib import Path
from typing import Mapping

from femkit.core import persist
from femkit.core.operations import Context
from femkit.definitions import catalogue
from femkit.definitions.meshers import ConverterDefinition
from femkit.engines.stages import documents
from femkit.definitions.stages import document

#: The artifact type whose document, `documents.GROUPS`, says what a built geometry holds — each
#: promised group's pieces, and each group it made unpromised (workflow.md § 2.2; geometry.md § 7).
GROUPS = "geometry/groups"


def built(ctx: Context, run: Path) -> dict | None:
    """What the geometry built in ``run`` holds, as its check wrote it (geometry.md § 7): its
    `groups.json`, by the model of the stage programs' document (`stages.document`), as the
    document's plain values; None where it is not there, or does not read. The run is the run
    layer's to find and hand here: the geometry reads it, and imports nothing of the run layer
    (framework.md § 7.1)."""
    held = persist.read_record(run / catalogue.artifacts(ctx)[GROUPS].file, document(documents.GROUPS))
    return held.value.model_dump(mode="json", by_alias=True) if held.reads else None


def unheld(promised: Mapping[str, int], observed: dict) -> list[str]:
    """Each group ``promised`` — by its name, with its dimension — that the built geometry
    ``observed`` holds not: no group of that name and dimension with pieces, among those it was
    promised or those it made unpromised (geometry.md § 7)."""
    held = {(name, group["dimension"]) for name, group in observed["groups"].items() if group["pieces"]}
    held |= {(group["name"], group["dimension"]) for group in observed["unpromised"] if group["pieces"]}
    return [name for name, dimension in promised.items() if (name, dimension) not in held]


def handed(converter: ConverterDefinition, frame: int, groups: Mapping[str, int]) -> dict[str, int]:
    """The promised ``groups`` — each by name with its dimension — that a ``converter`` hands its
    engine (geometry.md § 8): those whose dimension lies below ``frame``'s, the geometry's, by one of
    the numbers in its `hands` (`documents.codimension`) — 0 a body, 1 a face."""
    return {name: d for name, d in groups.items() if documents.codimension(d, frame) in converter.hands}
