"""`web build`: the web page, built from its source with the Node.js of the `web` environment (web.md § 3).

Where `schema docs`' plan has steps, its first step holds that plan and applies it, so the page's
generated inputs are what femkit's definitions give now: the registry hands this domain that
operation, by the one slot beside its verb, since `reference.py` lies above it (api.md §§ 2, 3, 6).
npm, as `programs.toml` declares it — the variables it is set beyond the clean start — runs inside
the environment the run layer's table gives it (jobs.md § 1.3) through the one door into it (envs.md
§ 5), where its state allows its use (§ 2.2), in a work folder under femkit's cache, with its cache
and configuration there too: nothing reaches the person's home or the checkout but the generated
inputs and the page it builds. Git keeps neither: `serve start`, `foreground` and `restart`, and `web
test`, bring the page up to date first, in a step of their own that holds `web build`'s plan where
the page is missing or older than its sources, or `schema docs`' where only a generated file differs
(`ahead`, `bring`).
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Literal

from pydantic import Field

from femkit.core import dirs, paths, reports, schema, text, view
from femkit.core.commandline import declared
from femkit.core.operations import Context, Outcome, Plan, Step, operation, run_steps
from femkit.core import persist
from femkit.core.persist import atomic_write_text, write_json
from femkit.core.schema import Model
from femkit.core.sentence import count, say
from femkit.definitions import catalogue
from femkit.envs import inside, layout
from femkit.envs.install import VERSION
from femkit.envs.state import observe, usable
from femkit.definitions.requests import DOCS_SUBJECT, schema_docs
from femkit.server import state
from femkit.server.state import BUILD, GENERATE
from femkit.server.requests import BuildRequest
from femkit.server.requests import WEB_BUILD

NPM = "npm"     # the program that builds the page, by its name in programs.toml (envs.md § 5)
BUILT = "build.json"   # what the page was built from, written last beside it (web.md § 3)
#: The step of `web build`'s plan that holds `schema docs`' plan, and the key of its plan's holds that
#: plan lies under (api.md § 3).
GENERATED = "generated"


def source_dir() -> Path:
    """The page's source, `frontend/` in the checkout (PROJECT_CONTRACT.md § 2): the one place it is
    named, which `web build` builds from and `schema docs` writes the page's generated inputs into."""
    return paths.checkout() / "frontend"


def static_dir() -> Path:
    return paths.checkout() / "femkit" / "web" / "static"


def work_root() -> Path:
    return dirs.folder("frontend")


def _patterns(root: Path) -> list[str]:
    """What `package.json` under ``root`` declares the page is built from, under `femkit.sources`:
    each a file or a folder, by its path from ``root``."""
    return persist.read_json(root / "package.json")["femkit"]["sources"]


def declared_sources(root: Path) -> list[Path]:
    """Every file `package.json` declares the bundle is built from, relative to ``root``."""
    found: set[Path] = set()
    for pattern in _patterns(root):
        path = root / pattern
        if path.is_dir():
            found |= {p.relative_to(root) for p in path.rglob("*") if p.is_file()}
        elif path.is_file():
            found.add(path.relative_to(root))
    return sorted(found)


def sources_digest(root: Path, written: dict[str, str | None] | None = None) -> str:
    """The digest of the declared sources under ``root``: the core's one digest of a value
    (`persist.canonical_sha256`) of each file's SHA-256 by its path from ``root`` (core.md § 4). With
    ``written``, what `schema docs`' plan leaves of each file it changes, by its path from the
    checkout — the SHA-256 of what it writes, or none where it removes the file: each such file among
    the declared sources is taken as the plan leaves it, written whether it is there or not yet, and
    left out where it is removed (web.md § 3: "the generated inputs taken as `schema docs` gives them
    now")."""
    files = {str(p): persist.sha256(root / p) for p in declared_sources(root)}
    patterns = [Path(p) for p in _patterns(root)]
    for name, sha in (written or {}).items():
        path = paths.checkout() / name
        if not path.is_relative_to(root):
            continue
        rel = path.relative_to(root)
        if not any(p == rel or p in rel.parents for p in patterns):
            continue
        if sha is None:
            files.pop(str(rel), None)
        else:
            files[str(rel)] = sha
    return persist.canonical_sha256(files)


class Built(Model):
    """`femkit/web/static/build.json`, written last by `web build`: the digest of the declared sources
    the page was built from, and the Node.js and npm that built it (web.md § 3)."""

    schema_: Literal[1] = Field(1, alias="schema", description="this file's shape; raised when it changes")
    sources: str = Field(description="the digest of the declared sources the page was built from, each file's "
                                     "SHA-256 by its path")
    node: str = Field(description="the Node.js version that built it")
    npm: str = Field(description="the npm version that built it")


def built() -> str | None:
    """The digest of the sources the page was built from, as its `build.json` holds it, read by the
    one reader of a file femkit writes (core.md § 4); none where the page is missing — no
    `build.json` — or its `build.json` does not read, so what it was built from is not known."""
    held = schema.read_record(static_dir() / BUILT, Built).value
    return held.sources if held is not None else None


def licenses(work: Path) -> str:
    """Each package the lock file installs for the page (not for building it), with its license text."""
    lock = persist.read_json(work / "package-lock.json")
    parts = ["Third-party software in this bundle, from frontend/package-lock.json.", ""]
    for key, meta in sorted(lock.get("packages", {}).items()):
        if not key.startswith("node_modules/") or meta.get("dev"):
            continue
        folder = work / key
        texts = [p for p in sorted(folder.glob("*")) if p.is_file() and p.name.upper().startswith(("LICENSE", "LICENCE"))]
        parts += [f"== {key[len('node_modules/'):]} {meta.get('version', '')} ({meta.get('license', 'license not stated')})",
                  *(persist.read_bytes(t).decode("utf-8", errors="replace").strip() for t in texts), ""]
    return "\n".join(parts) + "\n"


class BuildOutcome(Outcome):
    written: list[str] = Field(default_factory=list, description="what was written into the checkout")
    static: str = Field(default="", description="the folder the bundle is written into")

    @property
    def report(self) -> view.Report:
        if self.status != "done":
            return view.Report(blocks=[view.Text(text=line) for line in self.plan.text(brief=True).splitlines()]
                               + [view.Text(text=str(say(declared().words.log, path=Path(self.log))))])
        return view.Report(blocks=[view.Text(text=reports.line(WEB_BUILD, "built",
                                                               files=say(count(len(self.written), "file")),
                                                               static=Path(self.static)))])


@operation(WEB_BUILD, result=BuildOutcome, subject=lambda req: ["web-build", DOCS_SUBJECT])
class WebBuild:
    """Build the web page from frontend/ into femkit/web/static/, after writing the files femkit
    generates for it from its definitions. Uses the web environment's Node.js; writes build.json and
    the third-party licenses beside it."""

    def plan(self, req: BuildRequest, ctx: Context) -> Plan:
        npm, environment = inside.program(ctx, NPM), catalogue.program_environment(ctx, NPM)
        usable(ctx, environment, "web build")
        docs = schema_docs()
        generated = docs.plan(docs.request(), ctx)          # the generated inputs as the definitions give them now
        builds, work = inside.entered(ctx, environment), work_root() / "work"
        holds = {"sources": sources_digest(source_dir(), generated.holds["sha256"])}   # built from, as it will be
        steps = []
        if generated.steps:
            steps.append(Step(id=GENERATED, describe=f"the generated files: bring "
                                                     f"{count(len(generated.steps), 'file')} up to date with "
                                                     f"femkit's definitions"))
            holds[GENERATED] = generated.model_dump(mode="json")
        steps.append(Step(id="copy", describe=f"copy the sources of frontend/ to {text.path(work)}"))
        if req.relock:
            steps.append(Step(id="relock", describe="solve package-lock.json again from package.json",
                              argv=tuple(builds.program(npm, "install", "--package-lock-only", "--ignore-scripts"))))
        steps += [Step(id="install", describe="install the locked packages (npm ci --ignore-scripts)",
                       argv=tuple(builds.program(npm, "ci", "--ignore-scripts"))),
                  Step(id="build", describe="build the page (npm run build)",
                       argv=tuple(builds.program(npm, "run", "build"))),
                  Step(id="ship", describe=f"write the page, build.json and its licenses into "
                                           f"{text.path(static_dir())}")]
        return Plan(shared=(layout.subject(environment),),       # the environment it builds with, in use
                    holds=holds, steps=tuple(steps))

    def observe(self, req: BuildRequest, ctx: Context) -> dict:
        """The declared sources of frontend/ as they are now — what the bundle is built from, but the
        generated inputs `schema docs` writes first, which its own plan rests on — and the state of
        the environment it is built with."""
        environment = catalogue.program_environment(ctx, NPM)
        return {"sources": sources_digest(source_dir()), environment: observe(ctx, environment)[1].value}

    def apply(self, plan: Plan, ctx: Context, observer) -> BuildOutcome:
        npm, work = inside.program(ctx, NPM), work_root() / "work"
        builds = inside.entered(ctx, catalogue.program_environment(ctx, NPM))
        written: list[str] = []
        built_from: dict = {}

        def do(step: Step, where: Path):
            log = where / f"{step.id}.log"
            if step.id == GENERATED:   # `schema docs`' plan, applied by its own apply, its lock this build's own
                wrote = within(step, plan, ctx, observer)
                written.extend(wrote.written)
                return ("done" if wrote.ok() else "failed"), Path(wrote.log) if wrote.log else None
            if step.id == "copy":
                persist.remove(work)
                for rel in declared_sources(source_dir()):
                    persist.copy_file(source_dir() / rel, work / rel)
                built_from["sources"] = sources_digest(work)   # what the bundle is built from, before npm touches it
                return "done", None
            if step.id == "ship":
                return _ship(work, builds, ctx, written, built_from["sources"]), None
            observer.step_log(log)
            result = builds.run(step.argv, declared=npm, work=work_root(), cwd=work, log=log)
            if step.id == "relock" and result.ok:
                persist.copy_file(work / "package-lock.json", source_dir() / "package-lock.json")
                written.append(str(source_dir() / "package-lock.json"))
                built_from["sources"] = sources_digest(work)   # the lock solved again is a source too
            return ("done" if result.ok else "failed"), log

        status, where = run_steps(plan, ctx, observer, do)
        return BuildOutcome(plan=plan, status=status, log=str(where), written=written, static=str(static_dir()))


def _version(result) -> str:
    """The last line a tool's `--version` printed; what was not printed is said, never guessed."""
    lines = result.stdout.strip().splitlines()
    if result.ok and lines:
        return lines[-1]
    return f"not measured: {result.argv[-2]} --version " + ("printed nothing" if result.ok else f"exited {result.returncode}")


def _ship(work: Path, builds: inside.Inside, ctx: Context, written: list[str], sources: str) -> str:
    """The bundle replaces femkit/web/static/ whole; build.json is written last: the digest of the
    sources it was built from, Node.js's version as the web environment's own version command
    states it, and npm's."""
    npm = inside.program(ctx, NPM)
    command = catalogue.environments(ctx)[catalogue.program_environment(ctx, NPM)].version_command
    versions = {"node": _version(builds.run(builds.argv(command), declared=inside.program(ctx, VERSION))),
                "npm": _version(builds.run(builds.program(npm, "--version"), declared=npm, work=work_root()))}
    static, fresh = static_dir(), static_dir().with_name("static.new")
    persist.remove(fresh)
    persist.copy_tree(work / "dist", fresh)
    atomic_write_text(fresh / "THIRD-PARTY-LICENSES.txt", licenses(work))
    persist.replace_folder(fresh, static)
    write_json(static / BUILT, Built(sources=sources, **versions).model_dump(mode="json", by_alias=True))
    written += [str(p) for p in sorted(static.rglob("*")) if p.is_file()]
    return "done"


# ------------------------------------------------------------------ the page brought up to date first

def ahead(ctx: Context, tasks: Iterable[str] = (BUILD, GENERATE)) -> tuple[dict, tuple[Step, ...]]:
    """The one step that brings the page up to date, and what it holds, for a plan that does so first
    — `serve start`'s, `foreground`'s and `restart`'s, of ``tasks``, the tasks the server's state
    lists, and `web test`'s (web.md § 3): where the page is missing or older than its sources — no
    `build.json` that reads, or the digest it holds other than the declared sources' now, the generated
    inputs taken as `schema docs` gives them now — a step of the server's task `build` holding `web
    build`'s plan; otherwise, where `schema docs`' plan has steps, a step of its task `generate` holding
    that plan; otherwise none. Each step's sentence is the server table's, naming no server's value
    (web.md § 4); the plan it holds lies in the plan's holds under the step's ID (api.md § 3). Computed
    without Node.js."""
    tasks = set(tasks)
    if not tasks & {BUILD, GENERATE}:
        return {}, ()
    planned = WebBuild.plan(WebBuild.request(), ctx)
    if BUILD in tasks and built() != planned.holds["sources"]:
        task, held = BUILD, planned.model_dump(mode="json")
    elif GENERATE in tasks and GENERATED in planned.holds:
        task, held = GENERATE, planned.holds[GENERATED]
    else:
        return {}, ()
    return {task: held}, (Step(id=task, describe=state.said(ctx, task)),)


def brings(step: Step) -> bool:
    """Whether ``step`` is the one `ahead` gives: the step that brings the page up to date first."""
    return step.id in (BUILD, GENERATE)


def bring(step: Step, plan: Plan, ctx: Context, observer, brought: list[Outcome]) -> tuple[str, Path | None]:
    """The step that brings the page up to date (`ahead`), run as a step of ``plan`` by `run_steps`
    (`within`), its outcome kept in ``brought``: the step done where that outcome is, or else failed,
    which stops the plan as any step does (web.md § 3); its log that run's (api.md § 3)."""
    out = within(step, plan, ctx, observer)
    brought.append(out)
    return ("done" if out.ok() else "failed"), Path(out.log) if out.log else None


def within(step: Step, plan: Plan, ctx: Context, observer) -> Outcome:
    """The plan ``step`` holds in ``plan``, under its ID — `web build`'s or `schema docs`', the plan
    naming its operation — applied by that operation's own apply, sharing ``observer``, the outer's
    recording, so its steps are shown under ``step`` (api.md §§ 3, 4.4). It holds what that operation
    holds, for this step's run alone (web.md § 4: "the supervisor is never handed `schema-docs`")."""
    held = Plan.model_validate(plan.holds[step.id])
    return {op.name: op for op in (WebBuild, schema_docs())}[held.operation].apply(held, ctx, observer)
