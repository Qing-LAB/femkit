"""Electrostatics' weak form, in femkit's convention: find the potential φ, equal to each fixed
face's value there and to each fixed body's throughout it, such that for every test function v
vanishing on those faces and bodies

    ∫_Ω ε₀ ε_r ∇φ · ∇v dx + Σ_F ∫_F Φ_F v ds = ∫_Ω ρ v dx,

Φ_F the flux leaving the bodies through the face F, n · D outward, as each face's `flux` section
holds it, and ρ each body's free charge, as its `source` section holds it. A face no section names,
or a `natural` one, carries Φ_F = 0. Integrating by parts over each body gives each face's term
once, whatever touches it: on an outer face Φ_F = n · D, and on a face between two bodies the sum
of n · D out of each, n₁ · (D₁ − D₂), the jump of the normal displacement. A fixed body is held
whole, so no term over it counts — every test function vanishes on it and on its surface — and
the permittivity given there, its map's placeholder, changes nothing. In 2-D `per unit depth` and
in 3-D `full`, the equation is as written: per unit depth, nothing varies along z, and every
extensive quantity is per metre of depth. `axisymmetric`, whose equation in (r, z) carries a
factor r, is not written here.

It answers the one call of a formulation's module, `parts`, with femkit's library for NGSolve; it
is the same text for every case. NGSolve's solve entry hands it to femkit's main loop, which calls
it by the formulation the tables name. In a run it travels with the library, the tables' layout and
the message renderer, each imported by its full name.
"""

from __future__ import annotations

import ngsolve

from femkit.core.sentence import one_of, say
from femkit.programs.engines.ngsolve import femkit_ngsolve
from femkit.programs.engines.program import tables

#: The meanings of a dimension, by femkit's words, whose weak form is the equation as written.
AS_WRITTEN = ("per unit depth", "full")


def parts(case: dict, step: str, physics: str, mesh, fields: dict) -> list:
    """The potential's part of ``step`` for ``physics``: its space, held on each fixed face and body;
    its field, holding those faces' and bodies' values, by the name the physics' tables give the unknown — its
    formulation's declared name, `potential`; its bilinear terms, ε₀ ε_r ∇φ · ∇v; and its load, each
    body's source less each face's flux. It takes no field of another step."""
    meaning = femkit_ngsolve.setting(case, step, physics, tables.MEANING)
    if meaning not in AS_WRITTEN:
        raise ValueError(say("electrostatics states its weak form here for {written}, not {meaning}",
                             written=one_of(AS_WRITTEN), meaning=meaning))
    unknown = femkit_ngsolve.setting(case, step, physics, tables.UNKNOWN)
    space = femkit_ngsolve.space(case, step, physics, mesh, unknown)
    phi, v = space.TnT()
    permittivity = femkit_ngsolve.constant(case, "vacuum_permittivity") \
        * femkit_ngsolve.coefficient(case, step, physics, mesh, "relative_permittivity")
    field = femkit_ngsolve.fixed(case, step, physics, mesh, ngsolve.GridFunction(space, name=unknown))
    return [femkit_ngsolve.Part(unknown=unknown, space=space, field=field,
                         form=permittivity * ngsolve.grad(phi) * ngsolve.grad(v) * ngsolve.dx,
                         load=femkit_ngsolve.sources(case, step, physics, mesh, v)
                         - femkit_ngsolve.fluxes(case, step, physics, mesh, v))]
