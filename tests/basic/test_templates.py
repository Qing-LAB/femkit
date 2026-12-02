"""femkit's templates (projects.md § 7; ADR 0015): each project template a whole, working project
that `project check` passes, as a copy `project new` makes of it does; every template file — each
part of each project template, and the settings file's — naming in its first comment the chapter
of the manual its kind declares, once, and carrying above each key its help as its schema, or the
declaration beside it, states it, and no comment citing a contract or the plan; and every chapter
a help names one the manual has (core.md § 2; docs/README.md § 3.1, M5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests import kit
from femkit.config import settings
from femkit.config.settings import UserConfig
from femkit.core.schema import Declared, DefinitionError, declared_by, help_findings, load_text, pointer
from femkit.definitions import catalogue
from femkit.materials import material
from femkit.projects import checking, door, layout, schemas

REPO = Path(__file__).resolve().parents[2]

TEMPLATES = ("laplace_square", "layered_capacitor")

#: What each template's `project check` cannot check before its geometry exists, by the key it is
#: at: whether the faces its conditions stand on are outer boundaries or interfaces (geometry.md
#: § 7) — said once, on the study that pairs the physics with the component.
NOT_CHECKED_YET = {
    "laplace_square": [("studies/potential_distribution.toml", "component")],
    "layered_capacitor": [("studies/potential_distribution.toml", "component")],
}


@pytest.mark.parametrize("template", TEMPLATES)
def test_each_template_and_its_copy_pass_project_check(tmp_path, template):
    """Fails if a template, or the copy `project new` makes of it, has a finding of `project
    check` — an error, a warning, or a note other than what needs its geometry built — or the two
    are checked otherwise (projects.md § 7: "Each passes `project check` in a test")."""
    templates = catalogue.templates(kit.ctx())[template].parent
    kit.set_root(templates)                                                     # the templates, as they ship
    shipped = kit.run("project.check", project=template)
    kit.copy_template(tmp_path / "projects", template)
    copied = kit.run("project.check", project=template)
    assert shipped.ok() and copied.ok() and copied.issues == shipped.issues and copied.parts == shipped.parts
    assert [(i.severity, i.code, i.file, i.key) for i in shipped.issues] == [
        ("info", door.UNCHECKED, file, key) for file, key in NOT_CHECKED_YET[template]]


def declared(opened: door.Opened, part: door.Part) -> Declared:
    """The help of each key of ``part``'s text a declaration beside its schema states — a
    physics' formulation, kinds and parameters; a study's step kinds; a material's properties and
    its models' parameters — as the declarations registered for its schema state them (core.md § 2;
    web.md § 8.3)."""
    return declared_by(checking.stated(checking.Checking.of(opened, kit.ctx(), checking.Defined()), part))


def helps_of(text: str) -> Declared:
    """The help of each key of a material's text the property list and the dispersion list state
    (`material.keys`): a material femkit ships, which no project holds."""
    ctx = kit.ctx()
    return declared_by(material.keys(catalogue.properties(ctx), catalogue.dispersion(ctx), text))


def test_the_comment_above_each_key_of_every_template_is_its_help():
    """Fails if, in any template file — every part of every project template, of every part kind,
    the settings file's template, and every material femkit ships — the first comment does not
    name the chapter of the manual its kind declares; the comment above a key is not that key's
    help as its schema states it — the chapter repeated after it among what differs — or, for a
    key a formulation, the property list or the dispersion list declares, as it states it; or a
    key its schema names is neither set nor shown commented out; or a part kind escapes the
    comparison (projects.md § 7: "the comment above each key is that key's help as its schema
    states it, held so by a test", "The manual's chapter, once, at its head"; materials.md § 4:
    femkit's shipped materials "each written as a template is, the comment above each key its
    help"; core.md § 2; config.md § 3.2)."""
    findings = {"config.toml": [str(f) for f in help_findings(settings.template_text(kit.ctx().definitions), UserConfig,
                                                              manual=settings.MANUAL)]}
    compared: set[str] = set()
    for name, folder in catalogue.templates(kit.ctx()).items():
        opened = kit.opened(folder)
        for part in opened.parts.values():
            kind = opened.layout.kinds[part.address.kind]
            model, text = schemas.registered()[kind.schema_], opened.texts[part.file]
            helps = declared(opened, part)
            findings[f"{name}/{part.file}"] = [str(f) for f in help_findings(text, model, helps, kind.manual)]
            compared.add(kind.schema_)
    materials = opened.layout.kinds[opened.layout.kind_of(material.KEY)]
    shipped = door.shipped(kit.ctx().definitions, opened.layout, opened.layout.kind_of(material.KEY))
    for name, held in shipped.items():
        text = held.file.read_text(encoding="utf-8")
        findings[str(held.file)] = [str(f) for f in help_findings(text, material.Material, helps_of(text),
                                                                   materials.manual)]
    assert shipped and {file: found for file, found in findings.items() if found} == {}
    assert compared == {k.schema_ for k in opened.layout.kinds.values()}
    vacuum = catalogue.templates(kit.ctx())["laplace_square"] / "materials/vacuum/material.toml"
    text = vacuum.read_text().replace("# the material's relative permittivity, in 1\n", "# its permittivity\n")
    assert [(f.key, f.problem) for f in help_findings(text, material.Material, helps_of(text), materials.manual)] \
        == [("properties.relative_permittivity",
             "its comment reads 'its permittivity'; its help is \"the material's relative permittivity, in 1\"")]


def test_every_script_of_every_template_opens_naming_its_chapter_once():
    """Fails if a script a template's part holds — a component's `geometry.py`, an observables
    part's `observe.py`, the project's `definitions.py` — does not name the chapter of the manual its
    kind declares in the prose it opens with, before its first blank line; or if a text's head is
    read from comment lines standing directly above a key, set or shown commented out, whose help
    they are (projects.md § 7: "The manual's chapter, once, at its head: the prose a file opens
    with, before its first blank line (`persist.head`)"; core.md § 4)."""
    from femkit.core import persist
    scripts, missing = 0, []
    for name, folder in catalogue.templates(kit.ctx()).items():
        opened = kit.opened(folder)
        for held in (h for h in opened.held.values() if h.file.endswith(".py")):
            scripts += 1
            chapter = pointer(opened.layout.kinds[held.part.kind].manual)
            if chapter not in held.data.decode("utf-8").split("\n\n", 1)[0]:
                missing.append(f"{name}/{held.file}")
    assert scripts >= 6 and missing == []
    assert persist.head("# the file (manual: x)\n\n# its help\nkey = 1\n") == "the file (manual: x)"
    assert persist.head("# its help\n# shown = 1\n\nkey = 2\n") == ""
    assert persist.head("# its help\nkey = 2\n") == ""


def test_each_template_holds_one_study_naming_no_engine_and_each_of_its_observables_parts_reads_it():
    """Fails if a template holds more than one study, or a study naming an engine — one per engine,
    written twice — or holds no observables part, or one reading other than that study: a study is
    the problem's design, the engine chosen when it is solved (ADR 0025 decision 1; projects.md § 7;
    models.md § 5.1)."""
    for folder in catalogue.templates(kit.ctx()).values():
        opened = kit.opened(folder)
        studies = [p for p in opened.parts.values() if p.address.kind == "study"]
        (study,) = studies
        assert "engine" not in type(study.data).model_fields
        readers = [p.data.studies for p in opened.parts.values() if p.address.kind == "observables"]
        assert readers and all(read == [study.address.name] for read in readers)


def test_every_keys_help_in_a_file_the_person_writes_is_one_short_sentence_in_their_words():
    """Fails if the help of a key of a file the person writes or edits — each part of a project, a
    material, the settings file, the theme, a job's request, a machine record — or the sentence a
    shipped list gives a key it names — a property, a formulation's parameter or kind, a step's
    kind, a dispersion model — is longer than `text.SENTENCE`, or holds a word of femkit's design,
    `text.INTERNAL` (docs/README.md § 3.2, T2, T4)."""
    import tomllib
    from femkit import registry
    from femkit.core import text
    from femkit.core.schema import classes, items_of, values_of
    from femkit.definitions import theme
    from femkit.jobs.record import Record
    from femkit.jobs.request import JobRequest
    seen: set = set()
    broken: list[str] = []

    def inside(annotation) -> list:
        return [*classes(annotation), *(m for held in (items_of(annotation), values_of(annotation))
                                        if held is not None for m in inside(held))]

    def walk(model) -> None:
        if model in seen:
            return
        seen.add(model)
        for name, field in model.model_fields.items():
            broken.extend(kit.unwritten(f"{model.__name__}.{name}", field.description or "", text.SENTENCE))
            for inner in inside(field.annotation):
                walk(inner)

    for model in [*registry.part_schemas().values(), UserConfig, theme.Theme, JobRequest, Record]:
        walk(model)

    def sentences(table, at: str) -> None:
        for key, value in table.items():
            if isinstance(value, dict):
                sentences(value, f"{at}.{key}")
            elif key == "description" and isinstance(value, str):
                broken.extend(kit.unwritten(at, value, text.SENTENCE))

    root = kit.ctx().definitions
    lists = [root / "properties.toml", root / "dispersion.toml", root / "step_kinds.toml",
             *sorted((root / "formulations").glob("*.toml"))]
    for listed in lists:
        sentences(tomllib.loads(listed.read_text(encoding="utf-8")), listed.name)
    assert len(seen) > 30 and all(p.is_file() for p in lists) and broken == []


#: A contract or the plan, as a text a person reads would cite it: `models.md § 2`, `plan § 4`.
CITED = re.compile(r"\b(?:" + "|".join(re.escape(p.stem) for p in (REPO / "docs" / "contracts").glob("*.md"))
                   + r"|plan)(?:\.md)? §")


def test_no_template_comment_cites_a_contract_or_the_plan():
    """Fails if a comment of any template — the settings file's, each file of each project
    template, each material femkit ships — cites a contract or the plan, where it points to the
    manual (docs/README.md § 3.1, M5: "never a contract or the plan"; core.md § 2)."""
    root = kit.ctx().definitions
    files = [p for folder in (catalogue.templates_dir(root), root / "materials")   # config.toml among them
             for p in folder.rglob("*") if p.is_file()]
    cited = [f"{p.relative_to(root)}:{n}: {line}" for p in files
             for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
             if line.lstrip().startswith("#") and CITED.search(line)]
    assert len(files) > 10 and cited == []


def test_every_chapter_a_help_names_is_one_the_manual_has():
    """Fails if a chapter of the manual a help or a template names — each part kind's the person
    writes, the settings file's, each command group's, each command's — is not declared, names no file of
    `docs/manual/`, or is shown by any title but that file's first heading; or a layout naming as a
    chapter what no chapter could be — a path, a file that is no Markdown — loads (core.md § 2: "a
    test holds every such chapter to one the manual has"; projects.md § 4; api.md §§ 2, 6)."""
    from femkit import registry
    from femkit.definitions import catalogue
    shipped = layout.read(kit.ctx().definitions)
    declared = {f"kinds.{k}": v.manual for k, v in shipped.kinds.items() if v.writer == "person"}
    declared |= {"settings": settings.MANUAL} | {f"group {g!r}": v.manual
                                                 for g, v in catalogue.groups(kit.ctx()).items()}
    declared |= {f"command {name}": op.verb.manual for name, op in registry.operations().items()}
    manual = REPO / "docs" / "manual"
    titles = {file: (manual / file).read_text(encoding="utf-8").splitlines()[0].removeprefix("# ")
              for file in set(declared.values()) if file is not None and (manual / file).is_file()}
    assert {at: titles.get(file) for at, file in declared.items() if titles.get(file) is None} == {}
    assert {file: pointer(file) for file in titles} == {file: f"(manual: {title})" for file, title in titles.items()}
    for wrong in ("../contracts/core.md", "README", "sub/6-materials.md"):
        file = layout.file(kit.ctx().definitions)
        text = file.read_text(encoding="utf-8").replace('manual = "6-materials.md"', f'manual = "{wrong}"')
        with pytest.raises(DefinitionError) as refused:
            load_text(text, layout.Layout, file)
        assert [p.path for p in refused.value.problems] == ["kinds.material.manual"]
