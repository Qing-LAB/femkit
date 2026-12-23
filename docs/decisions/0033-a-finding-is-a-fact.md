# ADR 0033: femkit sets up the room — a finding is a fact about the person's files

**Role:** ADR

**Status:** accepted (2026-12-02), the person's. It amends
[ADR 0008](0008-one-model-declared-abilities.md): decisions 3–5. It withdraws the places
of [`geometry.md`](../contracts/geometry.md) § 5 as a rule, with the place
[ADR 0025](0025-one-engine-per-study-observables-after.md) decision 8 hands
each group and the one
[ADR 0016](0016-every-step-runs-from-a-run-folder.md)'s consequences have
`project check` observe; the "not checked yet" state; femkit's own
measuring of a mesh, in [ADR 0027](0027-the-translation.md) decision 1; the
axis classes of [ADR 0019](0019-section-order-block-states-axes-together.md);
the loss sign of [`materials.md`](../contracts/materials.md); and the solve
held back in [ADR 0027](0027-the-translation.md) decision 12. Decisions 2 and 3 are amended by [ADR 0034](0034-the-translation-is-a-map.md) (2026-12-03, the person's): a key femkit has no row for is femkit's defect, never a finding, and the map's rows for each level decide what is written on a body or a boundary.
Decision 3 is amended on 2026-12-15, the person's: "those keywords are not
applicable to volume at all and therefore should be an error rather than
unsupported". A condition or a source stands on any group the component
promises at a level its kind stands on, as its formulation declares from
its science document. A kind on a group of another level is an error of
`project check`, never an engine's `unsupported` line. A group's level is a
fact of its declared dimension, so this is a fact of the files, never a
judgment of the geometry, and the places of decision 4 stay withdrawn.
`potential` stands on a face or on a body, the person's too: an imported
conductor of complicated shape, or one geometry serving an optical study,
where the metal is a material, and an electrostatic one, is held as a body,
never cut out with its faces named. So the consequence that a condition on
a body is an `unsupported` line in Elmer goes: `potential` on a body is
written, and any other condition on a body is that error, `wrong-level`.
Part of the same decision: an element family that cannot build the space
of the formulation's unknown, such as a Nédélec element in electrostatics,
is an error of `project check` too, `wrong-element`, never an
`unsupported` line. Built with step 4b of checklist item 14e
([`models.md`](../contracts/models.md) §§ 4.3, 5.1, 6.4).

**Authority:** the reasons only. [`models.md`](../contracts/models.md),
[`geometry.md`](../contracts/geometry.md),
[`mesh.md`](../contracts/mesh.md),
[`materials.md`](../contracts/materials.md),
[`projects.md`](../contracts/projects.md),
[`web.md`](../contracts/web.md), [`workflow.md`](../contracts/workflow.md)
and [`../process/conventions.md`](../process/conventions.md) § 2 own the
rules.

## Context

The Laplace demo's study showed "waiting", and `project check` said:
"whether left, right and sides are each an outer boundary is checked once
the geometry of square is built". femkit had grown rules about the
person's design. It decided which faces a condition may stand on, which
groups a material may fill, whether a drawing may cross its axis, which
sign a material's loss must have, and which sweeps may be crossed and why.
It measured each mesh itself and refused it against the recipe's
tolerance and quality. A further rule was designed but not built: a solve
would not be written until its engine was proven.

The person, 2026-12-02: "how the fuck could you ever tell a user if a
geometry is right or wrong?"; "you can say that you detected missing
components, missing function/scripts, grammar problem, etc"; "you are not
writing a fucking engine"; "we are not rewriting elmer or ngsolve"; "what
we need is a clear presentation of whatever the fuck the user set up and
show their dependency/connection through the UI, and provide a way to edit
them"; "you are fucking setting up the fucking room". On the mesh: "isn't
that all inlcuded by the engine already?"

## Decision

1. **What femkit does.** It shows the person's parts and how they connect,
   lets the person edit them, installs the tools, writes each engine's
   input from the parts, runs the jobs, and keeps and shows the results.
2. **A finding is a fact about the person's files.** It is one of these:
   - something missing: a part, a file, a function, a package, a value, or
     a group the geometry's script promised and did not make;
   - a name that points at nothing;
   - a file or a value of the wrong form: bad TOML, a bad unit, a key no
     schema has, a value outside the range its field takes;
   - something asked for that femkit has no translation for;
   - data with no value where a value is asked for.

   Nothing else is a finding.
3. **femkit never judges the geometry, the physics, the material data or
   the design.** A group is its name and its dimension. A condition or a
   source may stand on any group the component promises, and a material
   may fill any group the component promises. The translation decides
   from a group's dimension whether it goes into an engine's input as a
   body or as a boundary. If the engine refuses something, that is the
   card's error, in the engine's words.
4. **Withdrawn, and built until now:**
   - the places: `geometry/kinds.toml`, a formulation's `on`, a field's
     `group:<place>`, the places document handed to the geometry's check,
     and each group's `place` in `groups.json`;
   - `wrong-place`, and the dimension check of `not-a-body`. Its other
     half stays: a group the component does not promise;
   - the state `unchecked`, its word "waiting", its notes, and dashed
     wires;
   - the check that a drawing crosses its axis of revolution;
   - femkit's own measuring of a mesh: a group's measure held to the
     geometry's within the recipe's `tolerance`, and its elements'
     quality. The mesher checks its own mesh. *Amended 2026-12-22:*
     a validation the person adds may measure a mesh, and
     reports what it measured for information alone
     ([ADR 0038](0038-validation-is-information-you-ask-for.md));
   - a material's loss sign: `wrong-sign`, `active`, and a dispersion
     parameter's `sign`;
   - an axis's `class`, `[crossing]`, a `together` group's `reason`, and
     their findings.
5. **Withdrawn, designed but not built:**
   - each group's place read back from the built geometry;
   - refusing a material on an outer face;
   - requiring every body to be filled once, every outer face to carry
     one condition, and a data grid to cover its groups;
   - holding the smallest feature to the mesher's tolerance;
   - holding back a solve because a line is `approximated` or `unproven`,
     the decisions that released it, and their staleness.
6. **The translation's tables stay** ([ADR 0027](0027-the-translation.md)).
   Each element has a line in each engine. An `unsupported` line means
   femkit has no translation for what was asked: the solves it concerns
   are not written, and prep names the line. Any other line is shown in
   the solve's preview, and the solve is written. `formulation verify`
   stays as femkit's own check of its input writers on problems whose
   exact answer is known. It never decides whether a person's solve is
   written.

## Consequences

- Every demo's study reads `complete`. `project check` says nothing about
  a geometry that is not built yet, and every wire is drawn solid.
- femkit's own checks no longer refuse a potential on an interface, a
  material on a face, a lossy table of either sign, a mesh-size axis
  crossed with a wavelength axis, or a drawing over its axis.
- Where femkit has no translation of something for an engine, the
  engine's map says so by name, as an `unsupported` line, and the match
  gives it (decision 6; [ADR 0034](0034-the-translation-is-a-map.md)). A
  line the engine's input has no place for, while the rest stands, is
  `left_out`, with its note: in Elmer, a material on a face.
- What the engine does not take of what is written, the engine says, in
  its own words.
- The code, documents and tests of the withdrawn rules are removed, with
  every text that names them. The mesh recipe's `tolerance` and `quality`
  are removed with femkit's measuring of a mesh, since nothing else reads
  them. The mesh check keeps only one rule: every promised group is in the
  mesh by name, at its dimension, with elements.
- A withdrawn check may come back only as a **hint**, from a module of its
  own that runs after prep, once the values, the built geometry and the
  engine are known. A hint is never a finding, a refusal or a state, and
  it computes nothing an engine computes (the person, 2026-12-02:
  "SUGGESTION/HINT, rather than DECISION"; "if it actually takes
  calculation - that's engine's job"; plan § 4, H). *Amended
  2026-12-22:* it comes back as a validation, which the person
  adds to a study's validation card; its stage takes from the stage it
  looks at, stops nothing, and reports notices for information alone
  ([ADR 0038](0038-validation-is-information-you-ask-for.md)).

## Departures from the earlier tool

None. The earlier tool also refuses an input it cannot write correctly, as
femkit's match refuses a line its engine's map gives `unsupported`. Until T
holds back only the solve such a line concerns, it refuses the whole
`study prep`, as it did before this decision
([`models.md`](../contracts/models.md) § 7).
