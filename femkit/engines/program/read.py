"""The read of a run of femkit's main loop (translation.md § 12.5; models.md § 9.1), a module of
femkit's one program package, shared by every engine whose input is a program: its parser names it
as its own `read`, so the read stage runs it through `parsing.py`'s one command line.

It takes the export the engine's library wrote at the main loop's end, `nodes.npz`, of the type
`NODES`, the package's — one file of one form for every such engine — and gives the standard form
`form/nodes` from it by `parsing.nodes`: each node's coordinates and the formulation's field, by
its declared name, and each handed group's nodes from the export's `in_<region>` arrays, each
group's regions as the engine's mesh report names them. NumPy, which the environment its read runs
in provides (`postprocess`), is imported in it.

Standard library only at import: in a run it lies beside the parser that names it, with
`parsing.py` (framework.md § 1).
"""

from __future__ import annotations

if __package__:                              # femkit's own process
    from femkit.engines import parsing
else:                                        # in a stage's job, beside the parser that names it
    import parsing

#: The artifact type of the export the engine's library writes for the read, the package's: the one
#: form every engine whose input is a program exports (translation.md § 12.5).
NODES = "solve/nodes-npz"


def read(source: "parsing.Source"):
    """`form/nodes` from the nodes the main loop exported (models.md § 9.1; workflow.md § 2.4)."""
    import numpy

    doc = source.read
    with numpy.load(str(source.files[parsing.shared(NODES)])) as held:
        arrays = {name: numpy.asarray(held[name]) for name in held.files}
    names = sorted(source.groups)
    points = numpy.column_stack([arrays[axis] for axis in parsing.axes(doc)])
    member = numpy.zeros((len(points), len(names)), dtype="i1")
    for j, name in enumerate(names):
        for region in source.groups[name]:
            member[arrays[f"in_{region}"].astype(bool), j] = 1
    return parsing.nodes(doc, points, arrays[doc["field"]], names, member)
