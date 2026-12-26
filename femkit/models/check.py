"""The one check of a project above the door, which the models' operations and every domain that
reads a study share (models.md § 11.1): the project opened and checked (`checked`) — its computed
definitions computed by `project check`, `project graph` and `study prep` alone, every other reader
taking them as `study prep` keeps them (`kept`; models.md § 3) — each study and whether `study
prep` can make its cases now (`studies`), each part's state, its word and its next steps (`seen`),
one study by its name (`study_of`, `named_study`), and the very check `project check` and `project
graph` run (`check`). A library module: the operations module serves the surfaces alone (api.md
§ 2)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pydantic import Field

from femkit.core import actions, states
from femkit.core.errors import Refusal, UsageError
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.schema import Model
from femkit.core.sentence import say
from femkit.models import cases, definitions, study
from femkit.models.requests import STUDY_LIST, StudyRequest
from femkit.projects import checking, location, state
from femkit.projects.addresses import Address
from femkit.projects.door import Opened, ProjectPart, open_project
from femkit.projects.requests import ProjectRequest


def opened_of(req: ProjectRequest, ctx: Context) -> Opened:
    """The project the request names, or the one the command runs in, opened once."""
    return open_project(location.locate(ctx, req.project, Path.cwd()), ctx)


def checked(req: ProjectRequest, ctx: Context, *, compute: bool = False
            ) -> tuple[Opened, checking.Checking, list[Issue]]:
    """The project opened, its check frame, and every finding, in the chain's order. With
    ``compute``, its computed definitions computed for the constants as written, in `model_prep` —
    `project check`'s and `study prep`'s alone (models.md § 3)."""
    opened = opened_of(req, ctx)
    c = checking.Checking.of(opened, ctx, definitions.defined(opened, ctx, compute=compute))
    return opened, c, checking.findings(c)


#: The help of a study's engines, said once for each list that shows them.
SOLVERS = "the engines that can solve it: those able to make its mesh at each order its cases need"
#: The help of the next steps the parts' states allow, said once for each result that offers them.
PREPS = "the next steps: prep each study that can be prepped; none while an error stands"


class StudyRow(Model):
    name: str = Field(description="the study, by its name", title="study")
    makes: bool = Field(description="whether `study prep` can make its cases now", title="prep can make its cases")
    cases: int = Field(default=0, description="how many cases it makes")
    why: str | None = Field(default=None, description="why `study prep` cannot make them now", title="why not")
    engines: list[str] | None = Field(default=None, description=SOLVERS, title="engines that can solve it",
                                      json_schema_extra={"doc": "models.md § 5.1"})


def kept(ctx: Context, opened: Opened, name: str) -> definitions.Keeping:
    """A study's computed definitions as `study prep` keeps them: what every reader but `project
    check` and `study prep` takes them from (models.md § 3)."""
    return definitions.Keeping(ctx, opened, definitions.declared(opened, ctx), name)


#: A study as `studies` lists it: its row; the cases `study prep` makes now; what the cases resting on
#: a computed value not kept for them say; and why its cases cannot be made, the refusal, where they
#: cannot.
Listed = tuple[StudyRow, list[cases.MadeCase], Issue | None, Refusal | None]


def studies(ctx: Context, opened: Opened, c: checking.Checking, found: list[Issue]) -> list[Listed]:
    """Each study of the project, whether `study prep` can make its cases now — its cases, or why
    not, the refusal kept — the engines that can solve it (`study.solvers`), and what the cases that
    rest on a computed value not kept for them say (`cases.waiting`): `study prep` computes them."""
    out = []
    kind = opened.layout.kind_of(study.KEY)
    for part in sorted((p for p in opened.parts.values() if p.address.kind == kind), key=lambda p: p.file):
        engines = study.solvers(c, part) if part.data is not None else None
        try:
            made, waits = cases.makes(ctx, c, cases.readable(ctx, c, part), found, kept(ctx, opened, part.address.name))
        except Refusal as exc:
            out.append((StudyRow(name=part.address.name, makes=False, why=str(exc), engines=engines), [], None, exc))
            continue
        out.append((StudyRow(name=part.address.name, makes=True, cases=len(made), engines=engines), made,
                    cases.waiting(c, part, waits), None))
    return out


def seen(ctx: Context, opened: Opened, c: checking.Checking, found: list[Issue],
         listed: list[Listed] | None = None, filtered: bool = True
         ) -> dict[str, states.Seen]:
    """Each part's state, its word and its next steps, as its state's table gives them (projects.md
    § 8): a study whose cases `study prep` can make now offering its prep, the engine it asks for
    one of those that can solve the study (`study.solvers`; workflow.md § 7) — told here, the layer
    that reads a study's cases (``listed``, `studies`, where it is at hand), as is each loaded study
    a part it uses, an observables part reading it or a translator serving it has an error on, or that
    an observables part that does not load stops (`cases.broken`, what refuses its prep too; models.md
    §§ 5.2, 5.3) — and,
    ``filtered``, none while an error stands anywhere in the project (`state.observe`)."""
    listed = studies(ctx, opened, c, found) if listed is None else listed
    kind = opened.layout.kind_of(study.KEY)
    broken = [str(p.address) for p in opened.parts.values()
              if p.address.kind == kind and p.data is not None and cases.broken(c, p, found)]
    return state.observe(ctx, opened, found,
                              {str(Address(kind, row.name)): row.engines for row, *_ in listed if row.makes}, broken,
                              filtered)


def named_study(opened: Opened, name: str) -> ProjectPart:
    """The study ``name`` names in the project, loaded or not; refused, `no-such-part`, for one the
    project lacks, offering the list of its studies."""
    asked = Address(opened.layout.kind_of(study.KEY), name)
    part = opened.parts.get(str(asked))
    if part is None:
        raise UsageError(say("the project {project} has no study {name}", project=opened.project.name, name=name),
                         (actions.command(STUDY_LIST, project=opened.project.name),), code="no-such-part",
                         subject=str(asked))
    return part


def study_of(req: StudyRequest, ctx: Context, *, compute: bool = False
             ) -> tuple[Opened, checking.Checking, ProjectPart, list[Issue]]:
    """The project, its check frame, the study the request names and every finding — what each
    command on one study reads, ``compute`` as `checked` takes it; refused for a study the project
    lacks, or one not read whole (`cases.readable`)."""
    opened, c, found = checked(req, ctx, compute=compute)
    return opened, c, cases.readable(ctx, c, named_study(opened, req.study)), found


# ------------------------------------------------------------------ the check `project check` and `project graph` run

@dataclass
class Checked:
    """The project as `project check` checks it (models.md § 11.1): opened once, its check frame,
    every finding — its computed definitions computed — each study with whether `study prep` can
    make its cases now, and each part's state, its word and its next steps — none while an error
    stands (`seen`)."""

    opened: Opened
    c: checking.Checking
    found: list[Issue]
    listed: list[Listed]
    observed: dict[str, states.Seen]


def check(req: ProjectRequest, ctx: Context) -> Checked:
    """The very check `project check` runs, which `project graph` runs too (models.md § 11.1): the
    project opened, its computed definitions computed in `model_prep` for the constants as written,
    every finding, each study's cases and each part's state — one function, run once per
    invocation."""
    opened, c, found = checked(req, ctx, compute=True)
    listed = studies(ctx, opened, c, found)
    return Checked(opened, c, found, listed, seen(ctx, opened, c, found, listed))
