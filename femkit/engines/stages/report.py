"""The one check of an engine's mesh report against the groups it was handed (geometry.md §§ 5, 8):
`held`, which a converter's check runs with — and the mesh's check is to, where its mesher makes
the engine's mesh and writes its report, which none does before slice 2 (plan § 4, T).

Every handed group must be in the report, with at least one region and one element there: a
converter may drop a group's name silently (ElmerGrid, measured 2026-11-25, geometry.md § 8).
Standard library only: it lies beside the programs that run with it in a job (framework.md § 1).
"""


def held(report: dict, handed: dict) -> list[str]:
    """What does not hold of ``report`` for the groups ``handed``, each naming its group; none when
    it holds."""
    problems = []
    held_ = report["groups"]
    for name in sorted(handed):
        row = held_.get(name)
        if row is None:
            problems.append(f"`{name}` is not in the engine's mesh: its conversion did not keep the name")
        elif not row["regions"] or row["elements"] < 1:
            problems.append(f"`{name}` holds no element in the engine's mesh")
    return problems
