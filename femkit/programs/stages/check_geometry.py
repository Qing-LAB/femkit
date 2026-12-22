"""The geometry stage's check (geometry.md §§ 3, 5; mesh.md § 3), run after the person's script, in the
`gmsh` environment:

    python check_geometry.py CONTRACT GEOMETRY GROUPS BREP CHECKED OUTPUTS [MESH]

A program run in the stage's job with `documents.py`, `mesh_report.py` and the message renderer,
`sentence.py`, travelling with it (framework.md § 1): it imports the standard library, Gmsh's Python module
and those alone.

CONTRACT is a `contract` document — the frame's dimension, the groups the component's contract
promises and the order of the mesh it declares the script writes too; MESH, given exactly when the
contract declares a mesh, is the mesh the script wrote; BREP is where the check writes the
geometry's shapes as BREP, with Gmsh, always, for a block that reads them — named beside it and
renamed in whole. GROUPS, written once GEOMETRY opens, is a `groups` document: what the geometry
holds, observed — each promised group's dimension and pieces, each piece with its centre and its
measure as Gmsh's OpenCASCADE kernel reads them, for the carry of the groups onto Netgen's shapes,
and each body piece with its faces, those on its surface (Gmsh's boundary of it) and those embedded
in it, each by its tag (geometry.md §§ 5, 5.1; mesh.md § 3; `documents.py` defines each). Each group the
script made that the contract does not promise — a name at another dimension than its promised one
among them — is listed as `unpromised`: reported, never used downstream; an unnamed one is named
`unnamed <dimension>-D group <tag>`. Its log says each pair of promised groups that share a piece,
by the one reading of it (`mesh_report.sharing`, geometry.md § 5.1, item 1).

It passes when every promised group is in the geometry at its dimension and holds a piece, and the
geometry holds nothing of a dimension above its frame's (geometry.md § 3); and, for a declared
mesh, when every promised group is a named group of it at its dimension holding elements. It
writes its two records (`documents.judged`): its verdict, CHECKED, and, when it passed, OUTPUTS,
the SHA-256 of GEOMETRY, GROUPS, BREP, and MESH where given (jobs.md § 2). It exits 0 when it passed,
otherwise 1, its last line the reason, naming each group that does not hold — its code `not-held`,
or `above-frame`, `not-written`, `unreadable` or `command-exited` (`documents.py`); a CONTRACT not
of its shape, or files given otherwise than it says, fail it with that reason, `malformed`, exit 2;
and a call naming no CHECKED exits 2, writing nothing.
"""

import os
import sys

import gmsh

from femkit.core.sentence import Sentence, numeral, say
from femkit.programs import documents, mesh_report

USAGE = "python check_geometry.py CONTRACT GEOMETRY GROUPS BREP CHECKED OUTPUTS [MESH]"


def main(argv: list[str]) -> int:
    if len(argv) < 6:
        return documents.stop(say("usage: {usage}", usage=USAGE), 2)
    contract_file, geometry, groups_file, brep, checked, outputs, *rest = argv
    try:
        contract = documents.read(contract_file, documents.CONTRACT)
        if len(rest) != (contract["mesh"] is not None):
            raise documents.Malformed(say("usage: {usage}: {mesh} given exactly when the contract declares a mesh",
                                          usage=USAGE, mesh="MESH"))
    except documents.Malformed as exc:
        return verdict(checked, outputs, (documents.MALFORMED, exc.sentence), [], 2)
    if documents.command_status():
        return verdict(checked, outputs, (documents.COMMAND_EXITED, say("the script exited {status}",
                                                                        status=documents.command_status())), [])
    mesh = rest[0] if contract["mesh"] is not None else None
    if not os.path.isfile(geometry):
        return verdict(checked, outputs, (documents.NOT_WRITTEN, say("the script wrote no {file}",
                                                                     file=os.path.basename(geometry))), [])

    # No option file of the person's is read, so the check sees what any run sees; Gmsh's own
    # messages stay out of the log, whose last line is the reason.
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        try:
            gmsh.open(geometry)
        except Exception as exc:
            return verdict(checked, outputs, (documents.UNREADABLE, say(
                "{file} does not open in Gmsh: {why}", file=os.path.basename(geometry), why=Sentence.plain(str(exc)))), [])
        made, above = observe(contract["dimension"])
        write_brep(brep)
        meshed = in_mesh(mesh, contract["groups"]) if mesh is not None else []
    finally:
        gmsh.finalize()

    promised = contract["groups"]
    problems = [(documents.ABOVE_FRAME, say("the geometry holds {dimension}-D pieces; its frame is {frame}-D",
                                            dimension=numeral(d), frame=numeral(contract["dimension"]))) for d in above]
    groups, unpromised = {}, []
    for (name, dimension), pieces in sorted(made.items()):
        if promised.get(name) == dimension:
            groups[name] = {"dimension": dimension, "pieces": pieces}
        else:
            unpromised.append({"name": name, "dimension": dimension, "pieces": pieces})
    for name, dimension in promised.items():
        if name in groups:
            if not groups[name]["pieces"]:
                problems.append((documents.NOT_HELD, say("{group} is in the geometry and holds nothing", group=name)))
            continue
        other = sorted(d for n, d in made if n == name)
        problems.append((documents.NOT_HELD, say(
            "{group} is a group of dimension {dimensions} in the geometry; its contract promises {promised}",
            group=name, dimensions=other, promised=dimension) if other else
            say("{group} is promised and not in the geometry", group=name)))

    built = documents.make(documents.GROUPS, dimension=contract["dimension"], groups=groups, unpromised=unpromised)
    documents.write(groups_file, documents.GROUPS, built)
    if unpromised:
        print(say("made by the script and not promised, so never used downstream: {groups}",
                  groups=[say("{group} ({dimension}-D)", group=g["name"], dimension=numeral(g["dimension"]))
                          for g in unpromised]), flush=True)
    for (first, second), shared in mesh_report.sharing(built).items():
        print(say("{first} and {second} share {pieces}", first=first, second=second, pieces=[
            say("{count} {dimension}-D {pieces}", count=numeral(n), dimension=numeral(d),
                pieces=say("piece" if n == 1 else "pieces"))
            for d in sorted({d for d, _ in shared}) for n in [sum(1 for e, _ in shared if e == d)]]), flush=True)
    return verdict(checked, outputs, documents.reason_of(problems + [(documents.NOT_HELD, m) for m in meshed]),
                   [f for f in (geometry, groups_file, mesh, brep) if f is not None])


def write_brep(brep: str) -> None:
    """The open geometry's shapes written as BREP, for a mesher that reads them (mesh.md § 3):
    by Gmsh, whose format it is, to a name beside BREP carrying its extension, renamed in whole."""
    part = os.path.join(os.path.dirname(os.path.abspath(brep)), ".geometry.part.brep")
    gmsh.write(part)
    os.replace(part, brep)


def in_mesh(mesh: str, promised: dict) -> list[Sentence]:
    """What does not hold of the mesh the script wrote (geometry.md § 3): every promised group a
    named group of it at its promised dimension, holding elements — each that does not, named, by
    the one rule of a mesh's groups (`mesh_report.held`) over the mesh's region map, each name's group at
    its promised dimension where it has one."""
    if not os.path.isfile(mesh):
        return [say("the script wrote no {file}, which its contract declares", file=os.path.basename(mesh))]
    gmsh.clear()   # the geometry, observed, leaves; the mesh is read alone
    try:
        gmsh.open(mesh)
    except Exception as exc:
        return [say("{file} does not open in Gmsh: {why}", file=os.path.basename(mesh), why=Sentence.plain(str(exc)))]
    elements: dict[tuple[str, int], int] = {}
    for d, tag in gmsh.model.getPhysicalGroups():
        key = (gmsh.model.getPhysicalName(d, tag), d)
        elements[key] = elements.get(key, 0) + sum(
            len(ts) for e in gmsh.model.getEntitiesForPhysicalGroup(d, tag) for ts in gmsh.model.mesh.getElements(d, e)[1])
    rows: dict[str, dict] = {}
    for (name, d), count in sorted(elements.items()):
        if name not in rows or d == promised.get(name):
            rows[name] = {"dimension": d, "elements": count}
    return list(mesh_report.held({"groups": rows}, promised, "the script's mesh").values())


def verdict(checked: str, outputs: str, reason: "tuple[str, Sentence] | None", files: list[str],
            status: int = 1) -> int:
    """The check's two records written — its verdict and, when it passed, each output's SHA-256
    (`documents.judged`) — and its exit status: 0 when it passed, else ``status``, the reason its
    last line."""
    documents.judged(checked, outputs, reason, files)
    return 0 if reason is None else documents.stop(reason[1], status)


def observe(dimension: int) -> tuple[dict[tuple[str, int], list[dict]], list[int]]:
    """What the open geometry holds: each group by name and dimension with its pieces, each with
    its centre and measure, and a body's with its faces (`piece`), and each dimension it holds pieces
    of above the frame's, ``dimension``."""
    made: dict[tuple[str, int], list[dict]] = {}
    for d, tag in gmsh.model.getPhysicalGroups():
        name = gmsh.model.getPhysicalName(d, tag) or f"unnamed {d}-D group {tag}"
        pieces = made.setdefault((name, d), [])
        for entity in gmsh.model.getEntitiesForPhysicalGroup(d, tag):
            pieces.append(piece(d, int(entity), dimension))
    return made, sorted({d for d, _ in gmsh.model.getEntities() if d > dimension})


def piece(d: int, tag: int, frame: int) -> dict:
    """One piece of the open geometry: its dimension and tag, its centre and its measure — its
    length, area or volume — as the OpenCASCADE kernel computes them (geometry.md § 5). A point's
    centre is where it lies and its measure 0: the kernel gives a point neither (measured
    2026-12-09, Gmsh 4.15.2: the origin, and 0). A piece of the frame's dimension, a body, with its
    faces, each by its tag, in order: those on its surface, Gmsh's boundary of it, and those embedded
    in it — a face Gmsh's fragment made inside a body is embedded in it, not on its boundary
    (measured 2026-12-18, Gmsh 4.15.2; geometry.md § 5.1)."""
    if d == 0:
        centre, measure = [float(x) for x in gmsh.model.getValue(0, tag, [])], 0.0
    else:
        centre, measure = [float(x) for x in gmsh.model.occ.getCenterOfMass(d, tag)], gmsh.model.occ.getMass(d, tag)
    out = {"dimension": d, "tag": tag, "centre": centre, "measure": float(measure)}
    if d == frame:
        surface = {int(t) for _, t in gmsh.model.getBoundary([(d, tag)], combined=False, oriented=False)}
        inside = {int(t) for e, t in gmsh.model.mesh.getEmbedded(d, tag) if e == d - 1}
        out["faces"] = sorted(surface | inside)
    return out


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
