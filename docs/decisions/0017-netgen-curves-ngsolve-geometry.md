# ADR 0017: NGSolve's curved geometry — Netgen meshes it, in a step of its own in `ngsolve`

**Role:** ADR

**Status:** accepted (2026-11-25). The `ngsolve` environment was rebuilt
with OpenCASCADE that day (decision 5). It amends decision 1 of
[ADR 0012](0012-one-mesh-path.md) for a geometry order above 1 in NGSolve.
Built with plan § 4, checklist item 14g, at order 1, and with T, slice 2, at order 2. It is amended:

- by [ADR 0027](0027-the-translation.md) (decision 1), in decisions 1 and
  4: Netgen meshes for NGSolve at every geometry order, as NGSolve's plan
  says, and Gmsh's mesh reaches NGSolve only as a component's own, read by
  Netgen's reader. Decision 4's one discrete geometry, held again by
  [ADR 0025](0025-one-engine-per-study-observables-after.md) (decision 1)
  until then, gives way to each engine's own mesh of the one geometry. The
  route is no hand-over and no mesher's data of its own, but a route of
  NGSolve's plan ([`mesh.md`](../contracts/mesh.md) § 3;
  [`definitions.md`](../contracts/definitions.md) § 4). Each engine meshes
  its own way, so whether Elmer can take Netgen's mesh is no longer asked;
- by ADR 0027 decision 17, in its consequence on a mesh-convergence axis:
  femkit guarantees accuracy, never a convergence rate;
- by [ADR 0035](0035-an-engine-script-is-a-library-and-tables.md)
  (2026-12-03, the person's, decisions 10 and 11): Netgen meshes in a block
  of its own in NGSolve's plan, run in `ngsolve`, never inside the solve;
- by the person, 2026-12-17 ("your recommendations, go ahead", the answer
  to how femkit hands Netgen a growth it cannot mesh): decision 6 and its
  alternatives, below;
- by the person, 2026-12-21 ("acknowledge that you know nothing better than
  the user, and expose this all as options/parameters as standard interface
  for the user to figure out and setup"; "those errors are fine by
  themselves but so what? user will detect them and will do something about
  it"), in decision 6: Netgen is handed `sizes` and `growth` as written,
  with no row and no outcome, and its words of giving up are left in the
  run's log for the person to read; and in its consequences, a component's
  own mesh at order 2 is no longer refused in NGSolve ([`mesh.md`](../contracts/mesh.md) §§ 1, 3);
- by the person, 2026-12-21 ("provide a standard workflow to go from
  geometry to a mesh that will be understood by the corresponding engine"),
  in decision 1: Netgen gives the geometry's shapes on with its mesh, and
  NGSolve's solve reads the mesh as it is, sets the shapes as its geometry
  and bends it to the case's geometry order, at every order; NGSolve takes
  every value in the drawn unit, so its mesh is never rescaled
  ([`mesh.md`](../contracts/mesh.md) § 3;
  [`translation.md`](../contracts/translation.md) § 6.4).

**Authority:** the reasons and the alternatives only;
[`mesh.md`](../contracts/mesh.md) § 3 owns the rules

## Context

The bowtie's field enhancement is set at its rounded metal tips: a mesh
whose faces cut straight across a curved surface changes the very geometry
the study measures. A mesh recipe's `order = 2` asks for elements bent onto
the true surface ([`mesh.md`](../contracts/mesh.md) § 1), and ADR 0012
left open whether each engine's route keeps it.

Measured on this workstation on 2026-11-25 (Gmsh 4.15.2, Elmer 26.2, NGSolve
and Netgen 6.2.2606):

- **Gmsh curves.** A unit disk meshed at order 2 has its area within 3.1e-6
  of π, relative (|a − π|/π); at order 1, 6.4e-3.
- **Elmer keeps it.** ElmerGrid converts Gmsh's MSH 2.2 with every name, and
  keeps the six-node triangles and three-node edges Elmer reads as curved.
- **NGSolve does not, from Gmsh.** Its own reader (`netgen.read_gmsh`) read
  the order-2 disk with no name and an area of 0. femkit's own layer, building
  NGSolve's mesh from Gmsh's nodes, kept every name, but the mesh is not
  curved — the disk's area off by 2.0e-3, relative — and asking NGSolve to curve it
  (`Mesh.Curve`) ends the process with a segmentation fault: NGSolve curves an
  element from the geometry behind it, and an outside mesh has none. A report
  on NGSolve's forum (NGSolve 6.2.2404) finds `Curve` wrong on imported meshes
  too.
- **NGSolve curves its own meshes well.** Measured for ADR 0012 on
  2026-11-23: `Mesh.Curve` at orders 1–4 on Netgen's own disk gave area errors
  of 1.4e-1, 9.0e-4, 1.1e-4 and 1.2e-6.
- **Netgen is its own library and Python module**, built inside the
  `ngsolve` environment from its own pinned source — but without CAD support
  (`USE_OCC = false`), so `netgen.occ` refuses to load and Netgen cannot read
  the geometry step's file.

## Decision

1. **When a case asks NGSolve for a geometry order above 1, Netgen meshes
   the geometry again, in a meshing step of its own run in the `ngsolve`
   environment**, from the geometry step's shapes and the same recipe; the
   solve loads that mesh, reads the same shapes again, and curves the mesh to
   the recipe's order from the true geometry (person, 2026-11-25: an
   engine-specific meshing task runs in that engine's environment, the
   framework's description supporting it). Measured that day, NGSolve and
   Netgen 6.2.2606 with OpenCASCADE 7.9.3: a unit disk meshed by Netgen in one
   process and saved, then loaded in another with its shapes read again and
   curved, has the same area as one meshed and curved in a single process —
   relative errors 6.8e-3, 1.1e-5 and 3.0e-6 at orders 1, 2 and 3 — from a
   BREP or a STEP file Gmsh wrote.
2. **Every meshing task runs in the environment that provides its mesher**
   (person, 2026-11-25), as each mesher's definition names it — Gmsh's in
   `gmsh`, Netgen's in `ngsolve` — never in one environment gathering every
   mesher.
3. **It is femkit's own route, declared as data** — NGSolve's route in the
   meshers' data, beside the route that hands it Gmsh's mesh — not a
   customization of the person's: it is the same for every person and every
   project.
4. **At geometry order 1, NGSolve keeps receiving Gmsh's mesh** through
   femkit's layer, so the two engines still solve one discrete geometry
   wherever no curvature is asked for.
5. **The `ngsolve` environment is rebuilt with OpenCASCADE**, by the person's
   choice of 2026-11-25, and was that day: Netgen's `USE_OCC`, and conda-forge's
   OpenCASCADE held to the 7.9 series, since Netgen 6.2.2606 tests the
   version's minor alone in places (`OCC_VERSION_MAJOR>=7 &&
   OCC_VERSION_MINOR>=6`) and would take its oldest paths on 8.0.

6. **Netgen takes the recipe's local sizes and growth, the growth as
   written** (2026-12-17). Each group's size of `sizes` is Netgen's `maxh`
   on the group's shapes, and `growth` is Netgen's `grading`, which its
   source shows to mean the size added per unit of distance
   (`libsrc/meshing/localh.cpp`). Both are `approximated`, by their
   measurement. femkit hands Netgen the growth as the person wrote it, and
   changes no value. Netgen meshes only below a growth of 1. At 1 or more
   it gives up on a face, raising nothing in 2-D and writing its own words
   to its output, or it stops refining at a group, with no words at all
   (measured 2026-12-17, Netgen 6.2.2606). So the row's note says that
   Netgen meshes only below a growth of 1. Where Netgen writes that it gave
   up, the mesh stage fails with Netgen's words, read from the run's log by
   the mesh's check, and no stage takes the mesh: a broken mesh never gets
   through ([`mesh.md`](../contracts/mesh.md) §§ 1, 3). *Amended
   2026-12-21:* both are handed as written, with no row and no outcome; no
   check reads Netgen's words, which stay in the run's log for the person
   to read, and the mesh stage ends as Netgen exits (above).

## Alternatives not chosen

- **Straight-sided elements in NGSolve.** Each curved surface would be a
  polygon in one engine and curved in the other, and the cross-check would
  compare different geometries without saying so.
- **femkit building curved elements for NGSolve from Gmsh's nodes.**
  Measured above: NGSolve takes the nodes but not the curvature, and curving
  needs a geometry behind the mesh that an outside mesh lacks.
- **Netgen as the mesher for both engines.** It would undo ADR 0012 for
  Elmer, whose route already keeps Gmsh's curved mesh, and the mesh recipe —
  size fields that grow from named groups, extruded layers — is written in
  Gmsh's terms.
- **Netgen in an environment of its own, or added to `gmsh`.** A second
  Netgen, either built again from the same pinned source or taken from another
  build whose mesh files need not match the solver's; the `ngsolve`
  environment already holds the Netgen NGSolve solves with.
- **The person's own `step` customization**
  ([`models.md`](../contracts/models.md) § 8). That kind is for a person's
  additions; a route every curved case in NGSolve needs belongs to femkit.

- **Holding Netgen's grading below 1, with a note** (2026-12-17). Netgen
  would always mesh, but femkit would change a value the person wrote, and
  the mesh would follow another growth than the recipe states.
- **Refusing a growth of 1 or more at prep, for NGSolve.** femkit would
  refuse on Netgen's behalf a value the recipe allows, where the person
  may change the recipe or choose Elmer themselves.
- **Reading Netgen's words by redirecting the mesher's own output into a
  file of its own.** A second way beside the run's log, which already holds
  every program's output, and the check, which is the run's one verdict.

## Consequences

- **With curvature, the two engines solve different meshes of one
  geometry**, so their cross-check compares answers each converged on its own
  mesh ladder, not two solutions on one mesh; ADR 0012's reason for one mesh
  path holds for order 1. A study that compares the engines on a curved
  geometry carries a mesh-convergence axis for each.
- A recipe value Netgen takes another way than the recipe means — a size on
  a group, or how fast sizes grow from it (decision 6) — is a match line,
  `approximated` ([`models.md`](../contracts/models.md) § 6.2), shown before
  anything runs. *Amended 2026-12-21:* Netgen is handed both as written, the
  sizes as `maxh` on each group's shapes and the growth as `grading`, with
  no row and no outcome (above).
- Measured 2026-11-25: Netgen 6.2.2606 builds against OpenCASCADE 7.9.3 and
  `netgen.occ` loads; it reads STEP, BREP and IGES, not `.xao` ("Valid formats
  are: step, stp, brep, iges"), and Gmsh's BREP and STEP keep no group names.
  So the geometry step also writes its shapes as BREP, and the route carries
  every group's name onto Netgen's shapes from the geometry step's
  `groups.json` — by each piece's centre and measure, measured that day to
  match one for one where Netgen's own order does not
  ([`mesh.md`](../contracts/mesh.md) § 3).
- Netgen's mesh is made at order 1, and the solve bends it to the
  geometry order: it takes the geometry's shapes, which Netgen gives on,
  from the run its mesh was made from
  ([`workflow.md`](../contracts/workflow.md) § 2.1;
  [`mesh.md`](../contracts/mesh.md) § 3).
- The rebuild changed `ngsolve`'s install fingerprint: it was validated again
  that day, every check passing.
