"""The held-back record (workflow.md § 6): `computed/<study>/held_back.json`, its model, its one writer
and its one reader. Prep alone decides it: each stage of its engine a finding of its holds back, by its
ID, with the findings that hold it back — each its code, its subject and its message, never a next
step, which is the stage table's (jobs.md § 5.5) — its record, what it is made from, since no folder
holds it (§ 4), and, for a solve, the other engines whose map takes every line of its case, which its
next steps offer. Each prep writes the entries of its own engine, and keeps every other (`kept`). The
opened run folder reads it for a stage's state, and `case show` for a stage no folder holds. A
record that does not read is a warning, `unreadable`, at its file (`unreadable`), and holds nothing
back until the next prep writes it anew.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal, Mapping

from pydantic import Field

from femkit.core import persist
from femkit.core.issues import Issue
from femkit.core.schema import Model
from femkit.core.sentence import say
from femkit.workflow.identity import Record

#: The shape `held_back.json` is written in (models.md § 2): a file of another does not read.
SHAPE = 1
#: The code of the warning of a held-back record that does not read (workflow.md § 6), as a `stage.json`
#: that does not read gets (§ 4).
UNREADABLE = "unreadable"


class HeldStage(Model):
    """One stage prep held back: what it is made from, the findings that hold it back, and the other
    engines that can solve its case."""

    record: Record = Field(description="what it is made from, whose canonical SHA-256 is its ID",
                           json_schema_extra={"doc": "workflow.md § 4"})
    findings: list[Issue] = Field(description="each finding that holds it back: its code, its subject and its message")
    solvers: list[str] = Field(default_factory=list, description="for a solve, each other engine whose map takes every "
                                                                 "line of its case, which its next steps offer",
                               json_schema_extra={"doc": "jobs.md § 5.5"})


class HeldFile(Model):
    """`held_back.json`: each stage prep held back, by its ID (workflow.md § 6)."""

    schema_: Literal[SHAPE] = Field(alias="schema", description="the shape of this file",
                                    json_schema_extra={"doc": "models.md § 2"})
    stages: dict[str, HeldStage] = Field(default_factory=dict, description="each stage held back, by its ID")


def read(file: Path) -> persist.Read:
    """The held-back record at ``file``, read by its model: there or not, and why it does not read."""
    return persist.read_record(file, HeldFile)


def stages_of(held: persist.Read) -> dict[str, HeldStage]:
    """Each stage a held-back record holds back, by its ID; none where it is not there or does not read
    — its stages then read by their own facts until the next prep writes it anew."""
    return dict(held.value.stages) if held.reads else {}


def unreadable(file: Path, held: persist.Read) -> Issue | None:
    """The warning of a held-back record that is there and does not read, at its file (workflow.md
    § 6); none for one that reads or is not there."""
    if not held.there or held.reads:
        return None
    return Issue(severity="warning", code=UNREADABLE, subject=str(file),
                 sentence=say("{file} {why}, so no stage reads held back until the next prep writes it anew",
                              file=Path(file), why=held.problem))


def kept(was: Mapping[str, HeldStage], engine: str, decided: Mapping[str, HeldStage]) -> dict[str, HeldStage]:
    """The record a prep in ``engine`` writes: every entry ``was`` holds of another engine, kept, and
    the stages it ``decided``, in place of every entry of its own engine (workflow.md § 6)."""
    return {**{sid: h for sid, h in was.items() if h.record.engine != engine}, **decided}


def data(stages: Mapping[str, HeldStage]) -> dict:
    """The record as its file holds it, the findings without their next steps."""
    held = HeldFile(schema=SHAPE, stages={sid: h.model_copy(update={"findings": [
        f.model_copy(update={"next": ()}) for f in h.findings]}) for sid, h in sorted(stages.items())})
    return held.model_dump(mode="json", by_alias=True)
