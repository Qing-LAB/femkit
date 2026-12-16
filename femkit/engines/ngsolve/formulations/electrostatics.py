"""Electrostatics' weak form, in femkit's convention (docs/science/electrostatics.md §§ 2–5;
models.md § 9.1): find the potential φ, equal to each fixed face's value there and to each fixed
body's throughout it, such that for every test function v vanishing on those faces and bodies

    ∫_Ω ε₀ ε_r ∇φ · ∇v dx + Σ_F ∫_F Φ_F v ds = ∫_Ω ρ v dx,

Φ_F the flux leaving the bodies through the face F, n · D outward, as each face's `flux` section
holds it, and ρ each body's free charge, as its `source` section holds it. A face no section names,
or a `natural` one, carries Φ_F = 0. Integrating by parts over each body gives each face's term once
(science § 3). A fixed body is held whole, so no term over it counts, and the permittivity given
there, its map's placeholder, changes nothing (science § 3.1). In 2-D `per unit depth` and in 3-D
`full`, the equation is as written (science § 6).

It answers the one call of a formulation's module, `parts` (translation.md § 12.3), with femkit's
library for NGSolve; it is the same text for every case. NGSolve's solve entry hands it to femkit's
main loop, which calls it by the formulation the tables name. In a run it lies beside the library,
the tables' layout and the message renderer, imported as `femkit_ngsolve`, `tables` and
`sentence`.
"""

from __future__ import annotations

import ngsolve

if __package__:                              # femkit's own tree: the modules as femkit holds them
    from femkit.core.sentence import one_of, say
    from femkit.engines.ngsolve import femkit_ngsolve as library
    from femkit.engines.program import tables
else:                                        # in a run, beside it
    import femkit_ngsolve as library
    import tables
    from sentence import one_of, say

#: The meanings of a dimension, by femkit's words, whose weak form is the equation as written.
AS_WRITTEN = ("per unit depth", "full")


def parts(case: dict, step: str, physics: str, mesh, fields: dict) -> list:
    """The potential's part of ``step`` for ``physics``: its space, held on each fixed face and body;
    its field, holding those faces' and bodies' values, by the name the physics' tables give the unknown — its
    formulation's declared name, `potential`; its bilinear terms, ε₀ ε_r ∇φ · ∇v; and its load, each
    body's source less each face's flux. It takes no field of another step."""
    meaning = library.setting(case, step, physics, tables.MEANING)
    if meaning not in AS_WRITTEN:
        raise ValueError(say("electrostatics states its weak form here for {written}, not {meaning}",
                             written=one_of(AS_WRITTEN), meaning=meaning))
    unknown = library.setting(case, step, physics, tables.UNKNOWN)
    space = library.space(case, step, physics, mesh, unknown)
    phi, v = space.TnT()
    permittivity = library.constant(case, "vacuum_permittivity") \
        * library.coefficient(case, step, physics, mesh, "relative_permittivity")
    field = library.fixed(case, step, physics, mesh, ngsolve.GridFunction(space, name=unknown))
    return [library.Part(unknown=unknown, space=space, field=field,
                         form=permittivity * ngsolve.grad(phi) * ngsolve.grad(v) * ngsolve.dx,
                         load=library.sources(case, step, physics, mesh, v)
                         - library.fluxes(case, step, physics, mesh, v))]
