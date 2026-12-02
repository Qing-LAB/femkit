"""The one check of an engine's mesh report against the region map of the mesh it was made from
(geometry.md §§ 5, 8): `held`, which a converter's check runs with, and the mesh's check where its
mesher makes the engine's mesh and writes its report.

Every handed group in the report, with at least one region and one element there, and its measure
there within the recipe's `tolerance`, relative, of the region map's `measure` — a point's, which
has none, and one the report could not measure, null, aside. Standard library only: it lies beside
the programs that run with it in a job (framework.md § 1).
"""


def held(report: dict, regions: dict, handed: dict, tolerance: float) -> list[str]:
    """What does not hold of ``report`` against ``regions`` for the groups ``handed``, each naming
    its group; none when it holds."""
    problems = []
    mapped, held_ = regions["groups"], report["groups"]
    for name in sorted(handed):
        row = held_.get(name)
        if row is None:
            problems.append(f"`{name}` is handed and not in the engine's mesh report")
            continue
        if not row["regions"] or row["elements"] < 1:
            problems.append(f"`{name}` holds no region or no element in the engine's mesh")
            continue
        made = mapped.get(name, {}).get("measure")
        if made is None or row["measure"] is None:
            continue
        apart = abs(row["measure"] - made) / max(abs(made), 1e-300)
        if not apart <= tolerance:
            problems.append(f"`{name}` measures {row['measure']:.12g} in the engine's mesh and {made:.12g} in the mesh "
                            f"it was made from, {apart:.2e} apart, beyond the recipe's tolerance {tolerance:g}")
    return problems
