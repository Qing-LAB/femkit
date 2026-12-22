"""The `geometry` domain (geometry.md; mesh.md): a component's contract, the mesh recipes, and what femkit's
control process reads of the stages.

Its modules, each the one home of what it names:

- `component` — `components/<name>/component.toml`, the contract wrapping the person's geometry
                script: its frame, its inputs, the groups it promises, the mesh it writes too; the
                material assignment in it is the `materials` package's (geometry.md § 3; projects.md § 2)
- `recipe`    — `mesh/<name>.toml`, a mesh recipe on named groups (mesh.md § 1)
- `steps`     — what a built geometry holds (geometry.md § 5), and the groups a converter hands its
                engine (mesh.md § 3)

The programs a stage runs inside an environment — the geometry's check, Gmsh's meshing, the
pass-through, the mesh's check, the `gmsh` environment's check — are `femkit/programs/stages/`, and
each engine's conversion its engine package's (framework.md § 1). Writing and running the stages
from a study is the workflow's (workflow.md; plan § 4, T and J).
"""
