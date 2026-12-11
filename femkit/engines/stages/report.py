"""An engine's mesh report, and the one rule of a mesh's groups (geometry.md §§ 5, 8): `write`, the
one writer of a report, with which the block that makes the engine's mesh writes it, a mesher or a
converter; and `held`, the
one rule a region map and a report are each held to, which the mesh's check and a converter's check
run.

Every group must be in the document, at its dimension where the document states one, with at least
one element there, and a region where it names them: a converter may drop a group's name silently
(ElmerGrid, measured 2026-11-25, geometry.md § 8), and a mesher may keep no group of edges or
points. Standard library and `documents` only: it lies beside the programs that run with it in a job
(framework.md § 1).
"""

import documents


def held(document: dict, groups: dict, where: str) -> dict[str, str]:
    """Each group of ``groups`` — by name, with its dimension — that ``document``, a region map or a
    report, does not hold, with why, naming the group and ``where`` it was looked for; none when
    every one holds."""
    out = {}
    for name in sorted(groups):
        row = document["groups"].get(name)
        if row is None:
            out[name] = f"`{name}` is not in {where}"
        elif row.get("dimension", groups[name]) != groups[name]:
            out[name] = f"`{name}` is a group of dimension {row['dimension']} in {where}; its contract promises " \
                        f"{groups[name]}"
        elif row["elements"] < 1 or row.get("regions") == []:
            out[name] = f"`{name}` holds no element in {where}"
    return out


def write(path: str, groups: dict) -> None:
    """The report of an engine's mesh written to ``path`` (geometry.md § 8): ``groups``, each group
    the engine's mesh holds, by name, with its `regions` as the engine names them and its number of
    `elements` there."""
    documents.write(path, "report", documents.make("report", groups=groups))
