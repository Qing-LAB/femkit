# Electrostatics

**Role:** scientific background

**Status:** current

**Authority:** the `electrostatics` formulation's terms, equation, conditions,
dimensional meanings and derived quantities; how each is stated in a model is
[`../contracts/models.md`](../contracts/models.md) § 3–4

## Contents

1. Terms and symbols
2. The equation
3. Conditions on a face — `potential`, `insulating`, `surface_charge`,
   `normal_flux`, on an outer face or between two bodies, and the sign of
   each; a body held at a potential; where each kind stands
4. Between two domains — `interface`
5. Sources — `charge_density`
6. What each dimension means
7. Derived quantities — what an observable may compute
8. Validity
9. Benchmarks

## 1. Terms and symbols

Every symbol below is used with this meaning, and in these units, throughout.

| term or symbol | meaning | unit |
|---|---|---|
| domain, $\Omega$ | the part of space where the equation is solved: the union of the model's domain regions. A conductor is never part of it, whether it is left out of the drawing or drawn as a body held at a potential (§ 3.1) | — |
| outer boundary, $\partial\Omega$ | the surface (in 2-D, the curve) that encloses $\Omega$ | — |
| body | one of the model's regions of the frame's own dimension: a domain region, unless it is held at a potential (§ 3.1) | — |
| face, $F$ | a group one dimension below the frame's: part of $\partial\Omega$ (an outer face), or a surface inside $\Omega$ shared by two bodies | — |
| interface | a surface inside $\Omega$ shared by two domain regions | — |
| conductor | a body of metal outside $\Omega$, whose surface is part of $\partial\Omega$; the field inside it is zero. It is left out of the drawing, its surface named as faces, or drawn as a body and held at a potential (§ 3.1) | — |
| $\mathbf{n}$ | on $\partial\Omega$, the unit normal pointing **out of** $\Omega$ — on a conductor's surface, into the conductor | — |
| $\phi$ | the electric potential, the unknown, a function in $H^1(\Omega)$ | V |
| $\mathbf{E}=-\nabla\phi$ | the electric field | V/m |
| $\mathbf{D}=\epsilon_0\,\epsilon_r\,\mathbf{E}$ | the electric displacement | C/m² |
| $\epsilon_0$ | the vacuum permittivity, $8.8541878188\times10^{-12}$ (CODATA 2022) | F/m |
| $\epsilon_r$ | a material's relative permittivity: real, positive, one number per material | 1 |
| $\rho$ | the free charge density in $\Omega$, zero unless a source states it | C/m³ |
| $\mathbf{n}_i$ | on a face $F$, the unit normal pointing out of body $i$, one of the bodies that touch $F$ | — |
| $\Phi_F$ | the flux leaving the bodies that touch $F$, through $F$: $\sum_i \mathbf{n}_i\cdot\mathbf{D}_i$ (§ 3) | C/m² |
| $\sigma$ | the free charge per unit area on a face: a conductor's surface, or a charged sheet between two bodies | C/m² |
| $q$ | a prescribed flux leaving the bodies through a face, $\Phi_F$; on an outer face, $\mathbf{n}\cdot\mathbf{D}$ | C/m² |
| $w=\tfrac12\,\mathbf{E}\cdot\mathbf{D}$ | the energy density | J/m³ |

Coordinates are in metres.

## 2. The equation

In $\Omega$, the potential satisfies Gauss's law for $\mathbf{D}$:

$$
-\nabla\cdot\left(\epsilon_0\,\epsilon_r\,\nabla\phi\right)=\rho .
$$

One condition on each part of $\partial\Omega$ (§ 3) makes the solution unique;
where only flux conditions are stated, at least one `potential` must be, or
$\phi$ is fixed only up to a constant.

## 3. Conditions on a face

A condition stands on a face $F$: a group one dimension below the frame's.
The face may lie on the outer boundary $\partial\Omega$, or between two
domain regions, inside $\Omega$. Each kind means one thing on any face, so
no kind needs a direction to be chosen. `potential` may also stand on a
body, which it holds whole (§ 3.1). Where each kind stands, and why on no
other group, is § 3.2.

**The flux leaving the bodies that touch the face.** For each body $i$ that
touches $F$, let $\mathbf{n}_i$ be the unit normal on $F$ pointing out of
that body, and $\mathbf{D}_i$ the displacement on that body's side of $F$.
The flux leaving the bodies through $F$ is

$$
\Phi_F=\sum_i \mathbf{n}_i\cdot\mathbf{D}_i .
$$

- On an outer face, one body touches $F$, and $\mathbf{n}_1=\mathbf{n}$
  (§ 1). So $\Phi_F=\mathbf{n}\cdot\mathbf{D}$.
- On a face between two bodies, $\mathbf{n}_2=-\mathbf{n}_1$. So
  $\Phi_F=\mathbf{n}_1\cdot(\mathbf{D}_1-\mathbf{D}_2)$: the jump of the
  normal displacement across the face. Gauss's law over a thin pill-box
  across $F$ gives $\Phi_F=-\sigma$, where $\sigma$ is the free charge per
  unit area on $F$.

$\Phi_F$ is the one quantity the weak form carries on a face. Multiply the
equation of § 2 by a test function $v$, and integrate by parts over each
body. Each face then contributes $\int_F \Phi_F\, v\,\mathrm{d}s$ once,
whatever touches it. A flux condition states $\Phi_F$ there.

Each condition is one of these kinds:

| kind | what it states on a face $F$ | its parameter |
|---|---|---|
| `potential` | $\phi=\phi_D$ on $F$: the face is held at a potential (a Dirichlet condition) | `value`: $\phi_D$, in V |
| `insulating` | $\Phi_F=0$. On an outer face, $\mathbf{n}\cdot\mathbf{D}=0$: no field line crosses the boundary (the natural condition). On a face between two bodies, the normal displacement is continuous across $F$, as `interface` states (§ 4): the face does not cut the field | — |
| `surface_charge` | $\Phi_F=-\sigma$. On an outer face, the boundary is the surface of a conductor carrying free charge $\sigma$. On a face between two bodies, $\sigma$ is a free charge sitting on the face, a charged sheet | `value`: $\sigma$, in C/m² |
| `normal_flux` | $\Phi_F=q$: a known flux leaves the bodies through $F$. On an outer face, $\mathbf{n}\cdot\mathbf{D}=q$: a cut through a larger problem, say (a Neumann condition). On a face between two bodies, the normal displacement jumps by $q$ across $F$, as a sheet of charge $-q$ would make it | `value`: $q$, in C/m² |

What each kind fixes, as this table states it — the quantity, the normal it
is taken along and the sign its value takes — is declared once for femkit's
code as the kind's `defines` in `femkit/data/formulations/electrostatics.toml`,
the convention every engine's translation starts from
([`../contracts/translation.md`](../contracts/translation.md) § 7.1); the two
say the same, and this section says why. Its normal, `outward`, is the
normal out of each body that touches the face.

**The sign of `surface_charge`.** On a conductor's surface, $\mathbf{n}$ points
into the conductor (§ 1), and $\mathbf{D}=0$ inside it. Gauss's law over a thin
pill-box across the surface then gives $-\mathbf{n}\cdot\mathbf{D}=\sigma$.
So `surface_charge` takes the physical charge $\sigma$, and femkit writes
$\Phi_F=\mathbf{n}\cdot\mathbf{D}=-\sigma$ to the solver. On a charged sheet
between two bodies, the same pill-box gives $\Phi_F=-\sigma$ too.

For example, take a parallel-plate capacitor. $\Omega$ is the gap, and the left
plate carries $+\sigma$:
- the field leaves the positive plate, so in the gap $\mathbf{D}$ points to the
  right, $+x$;
- on the left plate's surface, $\mathbf{n}$ points into the plate, $-x$;
- so $\mathbf{n}\cdot\mathbf{D}=-\sigma$, as `surface_charge` with `value`
  $=+\sigma$ writes it.

Stated instead as `normal_flux`, the same plate would need `value` $=-\sigma$.
That is why the two are separate kinds: each takes the number a person has in
hand, and neither leaves a sign to remember.

Whether an engine applies a flux condition on a face between two bodies as
this section states is not measured yet. It is to be measured on a charged
sheet between two plates, whose answer is exact
([`../plans/plan.md`](../plans/plan.md) § 4, T, slice 5). Until then, each
engine's row for it is marked as not checked by a run, once the map is built
([`../contracts/translation.md`](../contracts/translation.md) § 5).

### 3.1 A body held at a potential

`potential` on a body $B$ states $\phi=\phi_D$ throughout $B$ and on its
surface. $B$ is then a conductor drawn as a body: it is no part of $\Omega$,
and its surface is part of $\partial\Omega$, held at $\phi_D$ (§ 1). Inside
it, $\mathbf{E}=-\nabla\phi=0$ and $\mathbf{D}=0$.

The weak form shows that this holds exactly. Every unknown of $B$, its
surface's among them, is held, so every test function $v$ vanishes on $B$
and on its surface. Each term over $B$, $\int_B \epsilon_0\epsilon_r\,
\nabla\phi\cdot\nabla v$ and $\int_B \rho\, v$, is then zero. So the
solution in $\Omega$ is the one of the same problem with $B$ cut out and its
surface held at $\phi_D$, on the same mesh outside $B$. It follows that:

- no material property of $B$ enters the equation: whatever fills $B$, its
  $\epsilon_r$ is never read. So one drawing serves an optical study, where
  the metal is a material, and an electrostatic one, where the same body is
  held at a potential;
- its surface is held with it, so nothing more needs stating there. A flux
  condition on a face of it changes nothing, since every $v$ vanishes on
  that face. A `potential` of another value there contradicts the body's.

This is how a conductor too intricate to cut out and name face by face,
such as an imported part, is stated.

### 3.2 Where each kind stands

| kind | stands on | what it states there |
|---|---|---|
| `potential` | a face; a body (§ 3.1) | $\phi$ held at its value |
| `insulating`, `surface_charge`, `normal_flux` | a face | the flux $\Phi_F$ leaving the bodies through the face (§ 3) |
| `interface` | a face | $\phi$ and $\mathbf{n}\cdot\mathbf{D}$ continuous across the face (§ 4) |
| `charge_density` | a body | $\rho$, a charge per unit volume (§ 5) |

On a group of any other dimension, a kind states nothing this equation
gives a meaning to:

- A flux kind states $\Phi_F$, a flux per unit area taken along a face's
  normals. Inside a body there is no such face, and an edge or a point has
  no area. `interface` states the continuity of $\mathbf{n}\cdot\mathbf{D}$
  across a face, so the same holds for it.
- $\rho$ is a charge per unit volume, and a face, an edge or a point holds
  no volume. A charge on a face is `surface_charge` (§ 3).
- A potential held on a set two or more dimensions below the frame — a
  point in 2-D, an edge or a point in 3-D — has no effect in the limit of a
  fine mesh. A function of finite energy, $\int|\nabla\phi|^2$, need have
  no value on such a set: in 2-D, $\ln\ln(1/r)$ near a point $r=0$ is one,
  its energy $2\pi\int_0^{1/e}\mathrm{d}r/(r\ln^2 r)=2\pi$ finite. In a
  solve, a point in 2-D, or an edge in 3-D, acts as a wire, and a point in
  3-D as a ball, each about as thin as the elements around it, of size
  $h$. The capacitance of each falls to zero with $h$: per unit length
  $2\pi\epsilon_0\epsilon_r/\ln(R/h)$ for a wire inside a coaxial surface
  of radius $R$, and $4\pi\epsilon_0\epsilon_r h$ for a ball. So the charge
  it holds, and the field it makes, depend on the mesh and vanish as the
  mesh is refined.

How the formulation declares these levels for femkit's code, and how a
kind on another group is told, is
[`../contracts/models.md`](../contracts/models.md) §§ 4.3 and 5.1's. This
section says why.

## 4. Between two domains

The potential is continuous across an interface by the function space. The
normal displacement is continuous too where no free surface charge lies: in the
weak form, $\mathbf{n}\cdot\mathbf{D}$ jumps by the surface charge on the face,
and by nothing where none is stated. A face between two domains is therefore
continuous without being named. Named as an interface region, it carries
`interface`, which states that continuity
([`../contracts/models.md`](../contracts/models.md) § 3).

A condition of § 3 may stand on such a face too. `insulating` there states
the same continuity as `interface`: no flux leaves the two bodies through the
face. `surface_charge` and `normal_flux` there state a jump of the normal
displacement across the face (§ 3), and `potential` holds the face at a
potential.

## 5. Sources

`charge_density`, in a domain region: $\rho$ there, its `value` in C/m³.
It stands in a body alone (§ 3.2).

## 6. What each dimension means

- **3-D, `full`**: the equation as written.
- **2-D, `per unit depth`**: nothing varies along $z$. The domain is a
  cross-section, and every extensive quantity is per metre of depth: a charge
  per unit length in C/m, an energy per unit length in J/m.
- **2-D, `axisymmetric`**: nothing varies with the angle about the $z$ axis.
  Coordinates are $(r, z)$ with $r\ge0$, and the equation becomes
  $-\frac1r\partial_r\!\left(r\,\epsilon_0\epsilon_r\,\partial_r\phi\right)
  -\partial_z\!\left(\epsilon_0\epsilon_r\,\partial_z\phi\right)=\rho$. On
  the axis $r=0$, the regularity of $\phi$ is the natural condition, and a
  boundary on the axis is stated `insulating`, which is that condition.

  A face of the drawing lying on the axis stands for a line of the solid,
  two dimensions below it. So a `potential` there has no effect in the
  limit of a fine mesh: it acts as a wire on the axis, whose capacitance
  falls to zero with the mesh (§ 3.2). A flux there has no effect at all,
  since the face's area in the solid, $2\pi r$ per unit length, is zero.
  `insulating` states there what holds anyway, the natural condition above.
  The levels of § 3.2 do not tell such a face apart: in the drawing it is a
  face like any other, and only where it lies makes it a line.

## 7. Derived quantities

What follows from $\phi$, each by its name and in its unit — what an
observable's function may compute from a solve's output
([`../contracts/models.md`](../contracts/models.md) § 5.2):

| name | quantity | unit |
|---|---|---|
| `potential` | $\phi$ | V |
| `electric_field` | $\mathbf{E}$ | V/m |
| `displacement` | $\mathbf{D}$ | C/m² |
| `energy_density` | $w$ | J/m³ |

## 8. Validity

The equation is static: no current flows and nothing changes in time.
Materials are linear, isotropic and non-dispersive, so $\epsilon_r$ is one real
number per material. A conductor is not a domain: it is a boundary held at a
potential (`potential`) or carrying a charge (`surface_charge`), or a body
held at a potential (§ 3.1).

## 9. Benchmarks

A benchmark is a problem with a known answer that an environment's input
writer and solve must reproduce before the rows of its engine's map it exercises count as proven
([`../contracts/models.md`](../contracts/models.md) § 6.3). Each is chosen so
that the error it guards against would show: $\phi=x$ on a square, say, is
reproduced exactly by first-order elements whatever $\epsilon_r$ is taken to
be, and proves nothing about materials. The formulation lists each
(`femkit/data/formulations/electrostatics.toml`, `[benchmarks]`) with its
project — its one study, which every engine solves, and the observables
parts that read it — and its reference values. Each is an easy problem
whose exact answer is known, solved on one stated, reasonable mesh, and
what it shows is **accuracy**: each engine's result within the benchmark's
tolerance of the exact answer, the tolerance's basis stated in its section
— the solver's rounding where the elements hold the exact solution, the
discretization's error on the stated mesh where they do not. No benchmark
measures a convergence rate: that is the engine's work, and a convergence
study, mesh sizes on a study's axis, the person's
([`../contracts/models.md`](../contracts/models.md) § 4.3). An easy
problem whose source and boundary values are each a field's formula
([`../contracts/core.md`](../contracts/core.md) § 11.1), and the same
problem with its field given as data, held within a tolerance that includes
the interpolation's error, follow with T
([`../plans/plan.md`](../plans/plan.md) § 4, T).

### 9.1 `layered_capacitor`: two dielectrics in series

**The problem.** In 2-D, per unit depth (§ 6), $\Omega$ is the unit square
$0\le x\le 1$ m, $0\le y\le 1$ m, split at $x=a=\tfrac12$ m into two domains:
`low` ($x<a$), with $\epsilon_{r,1}=1$, and `high` ($x>a$), with
$\epsilon_{r,2}=4$. The face between them is named as an interface and
carries `interface`. The left side is held at $\phi=0$, the right side at
$\phi=V=1$ V (`potential`), and the top and bottom are `insulating`.

**The exact solution.** Nothing varies with $y$, so $\mathbf{D}=D\,\hat{\mathbf{x}}$
with $D$ the same in both layers (§ 4: no charge on the interface), and
$\phi$ is linear in each layer:

$$
D=\frac{\epsilon_0\,V}{a/\epsilon_{r,1}+(1-a)/\epsilon_{r,2}}
=\frac{\epsilon_0\cdot 1}{0.5+0.125}=1.6\,\epsilon_0\ \mathrm{C/m^2},
$$

$$
\phi(x)=\frac{D\,x}{\epsilon_0\epsilon_{r,1}}\ \ (x\le a),\qquad
\phi(x)=\phi(a)+\frac{D\,(x-a)}{\epsilon_0\epsilon_{r,2}}\ \ (x\ge a),
$$

so the field is 1.6 V/m in `low` and 0.4 V/m in `high`.

**Reference values**, each an observable of one of the project's two
observables parts — the potentials of `layer_potentials`, the energies of
`layer_energies` — computed by its function from each study's solution
([`../contracts/models.md`](../contracts/models.md) § 5.2):

| observable | where | value |
|---|---|---|
| `potential_low` | $\phi(0.25, 0.5)$ | $\tfrac25$ V |
| `potential_middle` | $\phi(0.5, 0.5)$, on the interface | $\tfrac45$ V |
| `potential_high` | $\phi(0.75, 0.5)$ | $\tfrac{9}{10}$ V |
| `energy_low` | $\int_{\text{low}} w$ | $\tfrac12\,\epsilon_0\,(1.6)^2\cdot\tfrac12=0.64\,\epsilon_0$ J/m |
| `energy_high` | $\int_{\text{high}} w$ | $\tfrac12\,4\epsilon_0\,(0.4)^2\cdot\tfrac12=0.16\,\epsilon_0$ J/m |

The energies sum to $0.8\,\epsilon_0=\tfrac12 C V^2$, with $C=D/V=1.6\,\epsilon_0$
F/m per unit depth, as they must. In the formulation they are written with
$\epsilon_0$ of § 1.

**What it catches.** An input writer that ignores $\epsilon_r$ gives
$\phi(a)=\tfrac12$ V; one that swaps the materials, $\tfrac15$ V; one that
loses the interface's continuity, a jump there. It does not catch an input
writer's $\epsilon_0$: no charge drives this problem, so $\epsilon_0$ does
not enter $\phi$, and the observables compute the energies from $\phi$ with
$\epsilon_0$ as § 1 states it.

**Tolerance.** The solution is piecewise linear, and a mesh with a node line
on the interface — every mesh of this geometry, as the interface is a face —
holds it exactly in first-order elements; what remains is the linear solver's
rounding. The reference values must be reproduced to a relative $10^{-9}$.
