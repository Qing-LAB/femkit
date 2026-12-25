"""The `workflow` domain (workflow.md): a case's stages, declared as data, between the project and
its jobs — the design layer's top, with no machine (framework.md §§ 1, 7.1).

Its modules, each the one home of what it names:

- `graph`      — a study's workflow graph for the engine chosen, with no machine, from the cases
                 the study makes now: each case's stages as that engine's route composes them —
                 its geometry, the study's own and every engine's, then the engine's own, keyed
                 by it — shared by their record within the study, their typed ports and wires,
                 each case a box; the finding at the study's `mesh` where the engine has no route
                 to it (§§ 2.2, 3, 4)
- `identity`   — a stage's record — `stage.json`, its model, written and read there alone — and
                 its ID (§ 4)
- `held_back`  — the study's held-back record: each stage prep held back, with the findings that
                 hold it back and its record (§ 6)
- `chosen`     — what a command on one study's stages chooses first: the engine, and the study's
                 stages in it (§ 7)
- `impact`     — a change's impact, the comparisons that read no run: one file's new text
                 against the project as it is, each comparison its owner's — the file, the
                 findings, each study's cases, and each study's stages paired by their records
                 (§ 10)
- `operations` — `case list`, each study's cases alone (§ 7)
- `requests`   — the requests of its operations and their verbs

The run layer, `femkit/jobs/`, imports this package and none of it imports the run layer: a
stage's folder in a machine's run folder and its state, `study prep`, `study flow`, `case show`, and
`project save`, which says each line of a change's impact with the run facts it reads — a built
geometry's promise, a finished run no longer used, a job still going — are the run layer's
(framework.md § 7.1).

The stage kinds, artifacts, meshers, converters and each engine's route it reads are the shipped
definitions (`femkit/definitions/stages.py`, `meshers.py`); the programs a stage runs, by their
paths in `programs.toml`, under `femkit/programs/`. `project check` reads no stage: the models domain
declares it (models.md § 11.1). Not built yet: the translate stages, and a stage held back by a form
no chain of output translators reaches (plan § 4, T, slice 3, step 4).
"""
