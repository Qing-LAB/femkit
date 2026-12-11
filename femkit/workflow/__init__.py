"""The `workflow` domain (workflow.md): a case's stages, declared as data, between the project and
its jobs (framework.md § 1).

Its modules, each the one home of what it names:

- `graph`      — a study's workflow graph for the engine chosen, with no machine, from the cases
                 the study makes now: each case's stages as that engine's plan composes them —
                 its geometry, the study's own and every engine's, then the engine's own, keyed
                 by it — shared by their record within the study, their typed ports and wires,
                 each case a box; the finding at the study's `mesh` where the engine's plan makes
                 no mesh at a case's geometry order; the run facts of one machine's run folder
                 laid over it, and the folders there the study no longer makes (§§ 2.2, 3, 4, 7)
- `identity`   — a stage's record — `stage.json`, its model, written and read there alone — and
                 its ID (§ 4)
- `folder_writing` — a stage to a calculation folder's request and files, which `study prep`
                 writes through the jobs domain's one writer; a study's stages to its three jobs'
                 batches and sequences, each launch folder named by its batch or sequence, the
                 engine and the study (§§ 5, 7)
- `state`      — a stage's own states, and past them its folder's, by the rules
                 `femkit/data/states/stage.toml` declares; what `study prep` does in each, the
                 table's own tasks (§ 6)
- `impact`     — a change's impact: one file's new text against the project as it is, by the
                 table of comparisons, each its owner's — the file, the findings, a built
                 geometry's promise, each study's cases and workflow, the jobs going (§ 10)
- `operations` — `case list`, each study's cases alone, `case show`, `study flow` with each
                 stage's outputs and the lines that open them, `study prep`, its six steps one
                 table in the chain's order, which conducts folder writing, each of its jobs' next
                 steps, and `project save`, of the page alone, its plan the change's impact (§§ 5,
                 7, 8, 10)
- `requests`   — the requests of its operations and their verbs

The stage kinds, artifacts, meshers, converters and each engine's plan it reads are the shipped
definitions (`femkit/definitions/stages.py`, `meshers.py`); the programs a stage runs, by their
paths in `programs.toml`, under `femkit/engines/`. `project check` reads no stage: the models domain
declares it (models.md § 11.1). Not built yet: the translate stages and the held-back stages (plan
§ 4, T).
"""
