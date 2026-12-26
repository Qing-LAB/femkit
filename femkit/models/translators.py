"""An output translator of the person's, `translators/<t>/` (workflow.md § 2.4; projects.md § 3): its
file, `translator.toml`, and its script, `translate.py` — the `models.translator` part schema, its
check, and the chain of translators from `form/nodes`.

Its file states the standard forms it `takes`, each by its type, and declares the one form it
`gives` under `gives`, keyed by the form's type, `form/<name>`, by the one row an artifact type is
declared by (`definitions.stages.Artifact`), held to the one rule of a row, a standard form's
(`row_problems`; workflow.md § 2.2), its `file` a path in its run among them: a file that breaks it
does not load. Its script holds one function, `translate(source)`; its check, the one static
reader's, what it reads under `defs` held to the studies it serves, is the defs module's, registered
for this schema as a component's script's is (`defs.translator`).

**The chain** (workflow.md § 2.4) is found by types alone, so it is the same in every engine. One
translator of the project's gives each form: the first that gives it in the chain's order (projects.md
§ 4), never a form femkit declares, which the read gives (`givers`). A form is reached where femkit
declares it, as `form/nodes`, which every engine's read gives, or where its translator takes forms
each reached in turn (`reached`); a circle reaches nothing. The
translators a part reading a study needs are the one giving each form it takes, after those giving
each form that one takes in turn (`needed`): one translate stage for each in each of its cases, each
after the one it takes from (workflow.md § 2.1, `per = translator`). A translator serves each study
read by a part that takes the form it gives, or a form a translator taking from it gives, whatever
else gives that form too (`serving`): so an error on a second translator giving a form, or on one
giving a form femkit declares, refuses the prep of each study that needs the form.

Its findings, each at its key, once per key and code (core.md § 10; models.md § 13):
- `no-such-form` (error), at its `takes`, and at an observables part's `observables.<n>.takes.forms`
  (`unreached`): the forms at that key no chain of translators reaches from `form/nodes`, in one
  finding — no read and no translator gives one, or the translator that gives it takes a form not
  reached in turn, one fact, one code. A form a translator gives is spelled right, so nothing is
  offered for it, nor for any while a translator of the project's does not load, which may give it;
  for the others, misspelt, its right value is the list with each put right where each has one
  reached form near it, else the reached forms are its choices;
- at `gives."<type>"`: `reserved-name` (error), a type femkit declares, which a read gives;
  `chain-twice` (error), a type a translator before it in the chain's order gives too, naming it.
An error on it refuses the prep of each study it serves (`cases.stopping`), as an observables
part's refuses its studies'.
"""

from __future__ import annotations

from typing import Container, Iterable, Iterator, Mapping

from pydantic import Field, model_validator

from femkit.core.issues import Issue
from femkit.core.schema import closest, meant, nearest, refuse
from femkit.core.sentence import lines, say
from femkit.definitions.stages import Artifact, FormType, row_problems
from femkit.models import study
from femkit.projects.checking import Checking, Registration
from femkit.projects.door import Opened, ProjectPart
from femkit.projects.schemas import PartFile

KEY = "models.translator"   # the key the layout names this schema by (projects.md § 4)
#: The one function of its script, `translate(source)` (workflow.md § 2.4): read by its check
#: (`scripts.called`) and handed to femkit's runner in its stage's document.
FUNCTION = "translate"


class Taking(PartFile):
    """A part whose script takes standard forms, by the keys that name them (`taken`): an observables
    part, a translator. The forms it takes, each once, are derived from them (`forms`)."""

    def taken(self) -> list[tuple[tuple[str, ...], list[str]]]:
        """Each key naming forms it takes, with those forms."""
        raise NotImplementedError

    @property
    def forms(self) -> list[str]:
        """The standard forms it takes, each once, in the order its keys name them: what a stage bringing
        it takes (workflow.md § 2.1, `brings`)."""
        return list(dict.fromkeys(f for _, forms in self.taken() for f in forms))


class TranslatorPart(Taking):
    """`translators/<t>/translator.toml`: the standard forms it takes, and the one it gives, declared by
    the one row of an artifact type (workflow.md §§ 2.2, 2.4); its function in `translate.py` beside
    it."""

    takes: list[str] = Field(min_length=1, description="the standard forms its function reads, each by its "
                                  "type: `form/nodes`, the values at the mesh's nodes, as "
                                  "`source.forms[\"form/nodes\"]`, or one another translator gives",
                                  json_schema_extra={"doc": "workflow.md § 2.4"})
    gives: dict[FormType, Artifact] = Field(min_length=1, max_length=1, description="the one standard form it gives, "
                                            "by its type, `form/<name>`: its file, its format, what a person calls "
                                            "it, and its `form`, what a dataset of it holds",
                                            json_schema_extra={"doc": "workflow.md § 2.2"})

    @model_validator(mode="after")
    def _standard(self) -> "TranslatorPart":
        refuse("TranslatorPart", [(("gives", *at), why) for name, row in self.gives.items()
                                  for at, why in row_problems(name, row)])
        return self

    def taken(self) -> list[tuple[tuple[str, ...], list[str]]]:
        """Each key naming forms it takes, with those forms: its `takes`."""
        return [(("takes",), list(self.takes))]


def _loaded(opened: Opened, key: str) -> list[ProjectPart]:
    """Each part of the kind the layout names by ``key`` that loads, in the chain's order (projects.md
    § 4)."""
    kind = opened.layout.kind_of(key)
    return sorted((p for p in opened.parts.values() if p.address.kind == kind and p.data is not None),
                  key=lambda p: opened.layout.chain(p.address.kind, p.address.name))


def translators(opened: Opened) -> list[ProjectPart]:
    """Each translator of the project's that loads, in the chain's order (projects.md § 4)."""
    return _loaded(opened, KEY)


def givers(opened: Opened, declared: Container[str]) -> dict[str, ProjectPart]:
    """Each form a translator of the project's gives, by its type, with the one that gives it: the
    first in the chain's order — never a form femkit declares (``declared``), which the read gives
    (workflow.md § 2.4)."""
    out: dict[str, ProjectPart] = {}
    for t in translators(opened):
        for form in t.data.gives:
            if form not in declared:
                out.setdefault(form, t)
    return out


def artifacts(opened: Opened, shipped: Mapping[str, Artifact]) -> dict[str, Artifact]:
    """Every artifact type a stage of the project's studies may take or give, by its type, with its row
    (workflow.md § 2.2): femkit's, ``shipped``, `artifacts.toml`'s, and each form a translator of the
    project's gives, from that translator's row (`givers`)."""
    return {**shipped, **{form: t.data.gives[form] for form, t in givers(opened, shipped).items()}}


def said(opened: Opened, declared: Container[str], types: Iterable[str]) -> dict[str, str]:
    """Each of ``types`` a translator of the project's gives and femkit does not declare (``declared``),
    with its words, its row's `says`: what a graph carrying it says of it, its one home that translator's
    declaration (web.md §§ 7.6, 8.1)."""
    given = givers(opened, declared)
    return {t: given[t].data.gives[t].says for t in dict.fromkeys(types) if t in given}


def reached(opened: Opened, start: Iterable[str]) -> set[str]:
    """Each form reached from ``start``, the standard forms femkit declares, through the translators
    of the project's: one whose translator takes forms each reached in turn (workflow.md § 2.4). A
    circle reaches nothing."""
    held = set(start)
    given = givers(opened, held)
    grown = True
    while grown:
        grown = False
        for form, t in given.items():
            if form not in held and all(f in held for f in t.data.takes):
                held.add(form)
                grown = True
    return held


def needed(opened: Opened, declared: Container[str], wanted: Iterable[str]) -> list[ProjectPart]:
    """The translators of the project's that a part taking the forms ``wanted`` needs, each once, each
    after the ones giving the forms it takes (workflow.md § 2.4): for each form, its translator
    (`givers`, femkit's forms ``declared``), after those of the forms that translator takes, in turn;
    none for a form no translator gives — a read gives it, or its own finding says no chain reaches
    it."""
    given = givers(opened, declared)
    out: dict[str, ProjectPart] = {}
    seen: set[str] = set()

    def visit(form: str) -> None:
        if form in seen or form not in given:
            return
        seen.add(form)
        t = given[form]
        for taken in t.data.takes:
            visit(taken)
        out.setdefault(str(t.address), t)

    for form in wanted:
        visit(form)
    return list(out.values())


def serving(opened: Opened, study_part: ProjectPart) -> list[ProjectPart]:
    """Each translator of the project's that serves the study ``study_part``, in the chain's order
    (workflow.md § 2.4): each that gives a form a part reading it takes, or a form a translator serving
    it takes, through any number of translators — every one that gives it, whatever else gives it too,
    the read or another translator. Read from the opened project alone."""
    every = translators(opened)
    wanted = {f for p in study.readers(opened, study_part) for f in p.data.forms}
    out: set[str] = set()
    grown = True
    while grown:
        grown = False
        for t in every:
            if str(t.address) not in out and wanted.intersection(t.data.gives):
                out.add(str(t.address))
                wanted.update(t.data.takes)
                grown = True
    return [t for t in every if str(t.address) in out]


def served(opened: Opened, part: ProjectPart) -> list[ProjectPart]:
    """Each study the translator ``part`` serves (`serving`), in the chain's order: the studies what
    its script reads under `defs` is held to (translation.md § 9)."""
    return [s for s in _loaded(opened, study.KEY) if any(t.address == part.address for t in serving(opened, s))]


def unreached(c: Checking, part: ProjectPart) -> Iterator[Issue]:
    """Every form ``part`` takes at one key that no chain reaches from `form/nodes`, one `no-such-form`
    at that key naming them all (module docstring; core.md § 10). A form a translator of the project's
    gives is spelled right, its chain cut above it: nothing is offered for it; nor for any while a
    translator of the project's does not load, which may give it. Any other is misspelt: the right value
    is the key's list with each misspelt form put right, where each has one reached form near it,
    compared by its name after `form/` (`_own`), and no form at the key is cut; else, where a misspelt
    form has none near it, the reached forms are the choices."""
    held = sorted(reached(c.opened, c.declared_forms))
    given = givers(c.opened, c.declared_forms)
    kind = c.opened.layout.kind_of(KEY)
    unloaded = any(p.address.kind == kind and p.data is None for p in c.opened.parts.values())
    for keys, forms in part.data.taken():
        missing = [f for f in dict.fromkeys(forms) if f not in held]
        if not missing:
            continue
        cut = [f for f in missing if unloaded or f in given]
        near = {f: nearest(*_own(f), held, forms=_own) for f in missing if f not in given}
        lost = [f for f, n in near.items() if n is None]
        right = [near.get(f, f) for f in forms] if not cut and not lost else None
        said = []
        if cut:
            said.append(say("no chain of translators from {start} reaches {forms}", start=sorted(c.declared_forms),
                            forms=cut))
        if near:
            misspelt = list(near)
            said.append(say("no read and no translator gives {forms}{meant}", forms=misspelt,
                            meant=meant(*_own(misspelt[0]), held, forms=_own) if len(misspelt) == 1 else say("")))
        yield c.issue(part, *keys, code="no-such-form", right=right, choices=closest(lost[0], held) if lost else (),
                      sentence=lines(said, "; "))


def _own(form: str) -> tuple[str]:
    """A standard form's own name, after `form/`, the one form a "did you mean" compares it by
    (`nearest`), never the category every standard form shares."""
    return (form.split("/", 1)[-1],)


def check(c: Checking, part: ProjectPart) -> Iterator[Issue]:
    """The translator's own rules (module docstring): each form it takes reached, and the form it gives
    neither femkit's nor given by a translator before it in the chain's order."""
    yield from unreached(c, part)
    first = givers(c.opened, c.declared_forms)
    for form in part.data.gives:
        if form in c.declared_forms:
            yield c.issue(part, "gives", form, code="reserved-name", label=form,
                          sentence=say("femkit declares {form}, which a read gives: give your form another type",
                                       form=form))
        elif first[form].address != part.address:
            yield c.issue(part, "gives", form, code="chain-twice", label=form,
                          sentence=say("{form} is given by {other} too: one translator gives each form",
                                       form=form, other=str(first[form].address)))


REGISTERS = Registration(schemas={KEY: TranslatorPart}, checks={KEY: check})
