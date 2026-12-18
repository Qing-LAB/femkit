"""The carry of a built geometry's groups onto a mesher's own reading of its shapes (geometry.md
§ 8): each piece of each group, as `groups.json` gives it — its dimension, its centre and its
measure, as Gmsh read them from the geometry — matched to the shape of its dimension, among the
distinct shapes the mesher read from the geometry's BREP, whose centre and measure are the same,
never by their order: Gmsh's BREP keeps no group's name, and a mesher lists the shapes in an order
of its own.

Two values are the same where they differ by at most the tolerance times the geometry's extent, the
diagonal of its bounding box: each coordinate of a centre, and, for a measure, the tolerance times
the extent raised to the piece's dimension. So a geometry drawn in any unit is carried alike. The
tolerance is the mesher's declaration's, with what it was measured on
(`femkit/data/meshers/netgen.toml`).

A piece the same as no shape, or as more than one, is not carried: the mesher refuses it, naming it
with its values. A shape two groups' pieces are the same as is named once by the mesher, which says
so.

Standard library and the message renderer, `sentence`, only: it lies beside the programs that run
with it in a job (framework.md § 1).
"""

try:                                     # femkit's own process
    from femkit.core.sentence import Sentence, number_text, numeral, say
except ImportError:                      # in a run: beside it
    from sentence import Sentence, number_text, numeral, say


def carried(groups: dict, shapes: dict, tolerance: float, extent: float) -> tuple[dict, list[Sentence]]:
    """``groups`` — each group of a `groups` document by name, with its pieces — carried onto
    ``shapes``, the mesher's: by dimension, each distinct shape's centre and measure, in its order.
    Returns the groups each shape is a piece of, sorted, by its dimension and its place in that
    order; and each piece the same as no shape of its dimension, or as more than one, a sentence naming
    its group, `group`, with its values."""
    names: dict[tuple[int, int], list[str]] = {}
    problems = []
    for name in sorted(groups):
        for piece in groups[name]["pieces"]:
            d = piece["dimension"]
            same = [i for i, (centre, measure) in enumerate(shapes.get(d, ())) if
                    alike(piece, centre, measure, tolerance, extent)]
            if len(same) == 1:
                names.setdefault((d, same[0]), []).append(name)
                continue
            centre = ", ".join(number_text(x) for x in piece["centre"])
            problems.append(say("{group}'s {dimension}-D piece {tag}, centre {centre} and measure {measure}, is the "
                                "same as {count} of the {dimension}-D shapes the mesher read", group=name,
                                dimension=numeral(d), tag=piece["tag"], centre=f"({centre})",
                                measure=number_text(piece["measure"]), count=numeral(len(same)) if same else say("none")))
    return names, problems


def alike(piece: dict, centre, measure: float, tolerance: float, extent: float) -> bool:
    """Whether a shape of ``centre`` and ``measure`` is ``piece``: each coordinate of its centre, and
    its measure, within the tolerance of the piece's, at the geometry's ``extent``."""
    near = tolerance * extent
    return len(centre) == len(piece["centre"]) and all(abs(a - b) <= near for a, b in zip(centre, piece["centre"])) \
        and abs(measure - piece["measure"]) <= tolerance * extent ** piece["dimension"]
