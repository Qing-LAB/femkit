"""An engine's mesh report, the one rule of a mesh's groups, and the one reading of which groups
share a piece (mesh.md §§ 2, 3; geometry.md § 5.1): `write`, the one writer of a report, with which the block
that makes the engine's mesh writes it, a mesher or a converter; `held`, the one rule a region map and
a report are each held to, which the mesh's check and a converter's check run; `sharing`, which
groups of the built geometry share a piece, each piece known by its dimension and its tag, which the
geometry's check says, a converter's check holds to its converter's `keeps_shared` and the solve's
groups check compares two values on; and beside it, what a group fixing a value covers, `covered`:
its pieces, and each face of a body it holds.

Every group must be in the document, at its dimension where the document states one, with at least
one element there, and a region where it names them: a converter may drop a group's name silently
(ElmerGrid, measured 2026-11-25, mesh.md § 3), and a mesher may keep no group of edges or
points. Standard library, `documents` and the message renderer, `sentence`, only: it travels with
the programs that run with it in a job, and they and femkit's process import it by one name
(framework.md §§ 1, 1.1).
"""

from femkit.core.sentence import Sentence, say
from femkit.programs import documents


def held(document: dict, groups: dict, where: str) -> dict[str, Sentence]:
    """Each group of ``groups`` — by name, with its dimension — that ``document``, a region map or a
    report, does not hold, with why: a sentence naming the group, `group`, and ``where`` it was
    looked for, in words; none when every one holds."""
    out = {}
    for name in sorted(groups):
        row = document["groups"].get(name)
        if row is None:
            out[name] = say("{group} is not in {where}", group=name, where=say(where))
        elif row.get("dimension", groups[name]) != groups[name]:
            out[name] = say("{group} is a group of dimension {dimension} in {where}; its contract promises {promised}",
                            group=name, dimension=row["dimension"], where=say(where), promised=groups[name])
        elif row["elements"] < 1 or row.get("regions") == []:
            out[name] = say("{group} holds no element in {where}", group=name, where=say(where))
    return out


def pieces(groups: dict, name: str) -> set[tuple[int, int]]:
    """The pieces of the group ``name`` of a `groups` document — the built geometry's — each by its
    dimension and its tag (geometry.md § 5)."""
    return {(p["dimension"], p["tag"]) for p in groups["groups"][name]["pieces"]}


def sharing(groups: dict, names=None) -> dict[tuple[str, str], set[tuple[int, int]]]:
    """Each pair of groups of a `groups` document — the built geometry's, of ``names`` where given,
    else every one — that share a piece, the two in the order of their names, with the pieces they
    share, each by its dimension and its tag (geometry.md § 5.1, item 1): whatever the order the
    script named them in. Groups that only meet share none."""
    named = sorted(groups["groups"] if names is None else (n for n in names if n in groups["groups"]))
    held = {g: pieces(groups, g) for g in named}
    return {(a, b): held[a] & held[b] for i, a in enumerate(named) for b in named[i + 1:] if held[a] & held[b]}


def covered(groups: dict, name: str) -> set[tuple[int, int]]:
    """What the group ``name`` of a `groups` document covers where it fixes a value (geometry.md
    § 5.1, item 4): each of its pieces, and each face of a body among them, on its surface and
    embedded in it, each by its dimension and its tag."""
    out = pieces(groups, name)
    for p in groups["groups"][name]["pieces"]:
        out |= {(p["dimension"] - 1, face) for face in p.get("faces", [])}
    return out


def write(path: str, groups: dict) -> None:
    """The report of an engine's mesh written to ``path`` (mesh.md § 3): ``groups``, each group
    the engine's mesh holds, by name, with its `regions` as the engine names them and its number of
    `elements` there."""
    documents.write(path, documents.REPORT, documents.make(documents.REPORT, groups=groups))
