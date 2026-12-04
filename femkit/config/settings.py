"""User configuration — `<config>/config.toml` (config.md § 3).

Choices for this machine, set by the person. The model below is the one home
of every key, its type, its help, what its absence means and the question
`config init` asks for it; `config show`, `config init`, the command-line
options, the reference page and the template's comments all read it.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, Literal

from pydantic import AfterValidator, ConfigDict, Field, PositiveInt, TypeAdapter, ValidationError
from pydantic.fields import FieldInfo
from typing import Annotated

from femkit.core import dirs, text, view
from femkit.core.commandline import as_words, unwrap
from femkit.core.errors import Unstated, UsageError
from femkit.core.operations import Context
from femkit.core.persist import TOMLDocument, document_set, plain_value, read_document, write_document
from femkit.core.schema import DefinitionError, Model, classes, closed, described, field_extras, load_toml, validate
from femkit.core.words import quoted
from femkit.definitions.catalogue import shipped, templates_dir
from femkit.definitions.models import Launcher

FILE_NAME = "config.toml"

#: The chapter of the user manual that explains the settings file, by its file's name in
#: `docs/manual/`: its template's first comment names it, once (core.md § 2; projects.md § 7).
MANUAL = "1-install.md"
#: The section of that chapter that explains each setting: where the page's help of a setting, and
#: of `config set`'s words, links the manual (core.md § 2).
SETTINGS_SECTION = f"{MANUAL}#your-settings--config"
#: The section of that chapter on the install. It explains three settings the install asks for or
#: proposes: the GPU architectures, the MPI launcher, and how a shell enters an environment. The
#: page's help of each links it, and the settings section sends the reader there (core.md § 2).
INSTALL_SECTION = f"{MANUAL}#install"
#: The section that explains the projects root, in the chapter on starting a project: where the
#: page's help of `paths.projects` links the manual (core.md § 2).
PROJECTS_ROOT_SECTION = "2-start-a-project.md#your-projects-root"


def _unset(text: str, **more: Any) -> dict:
    """A key's annotations (config.md § 3.1): ``text``, what its absence means — its default, or
    what it blocks; ``ask``, the question `config init` asks while it is unset; ``beside``, what is
    measured here and shown beside that question; ``propose``, what `config init` proposes it from;
    ``cli``, the option `config init` takes it by where its name is not that; ``empty``, for a list
    stated empty by a flag of `config init`'s and `config set`'s, that flag's field and what an empty
    list says (config.md § 3.2); ``manual``, its place in the manual (core.md § 2); ``doc``."""
    return {"unset": text, **more}


#: A key's `empty` annotation (`_unset`): the field of `config init`'s and `config set`'s requests
#: that states its list empty, and what an empty list says.
EMPTY = "empty"


def _absolute(path: Path) -> Path:
    """`~` is expanded; anything else relative is refused: no place is taken from
    the working directory (config.md § 2)."""
    path = path.expanduser()
    if not path.is_absolute():
        raise ValueError(f"{path} is relative; give an absolute path")
    return path


AbsolutePath = Annotated[Path, AfterValidator(_absolute)]


class Section(Model):
    """A config.toml section: TOML gives native types, so none is converted."""

    model_config = ConfigDict(strict=True)


class Paths(Section):
    projects: AbsolutePath | None = Field(
        default=None,
        strict=False,  # TOML has no path type: the text becomes a path
        description="the folder that holds your projects and your global library",
        examples=["/path/to/projects"],
        json_schema_extra=_unset("no project can be listed, made or opened",
                                 ask="Which folder holds your projects and your global library?",
                                 doc="projects.md § 1", manual=PROJECTS_ROOT_SECTION),
    )


class BuildChoices(Section):
    cuda_architectures: list[str] | None = Field(
        default=None,
        description="the GPU architectures the -cuda environments are built for",
        examples=[["80", "90"]],
        json_schema_extra=_unset("a -cuda environment cannot be installed",
                                 propose="gpu-architectures", manual=INSTALL_SECTION),
    )
    jobs: PositiveInt | None = Field(
        default=None,
        description="how many compile jobs an install runs at once",
        examples=[8],
        json_schema_extra=_unset("as many as the CPUs femkit may use here; on a cluster, your allocation's",
                                 manual=SETTINGS_SECTION),
    )


class Launch(Section):
    mpi: Launcher | None = Field(
        default=None,
        description="how a program starts on several processes; must hold {ranks}",
        examples=[["mpirun", "-np", "{ranks}"]],
        json_schema_extra=_unset("checks and jobs on several processes, and installs with MPI, are refused",
                                 propose="scheduler-launcher", manual=INSTALL_SECTION),
    )


class Activation(Section):
    preamble: list[str] | None = Field(
        default=None,
        description="the shell lines a job runs here first, if any, such as a `module load`",
        examples=[["module load mamba"]],
        json_schema_extra=_unset("`job probe --write` is refused",
                                 ask="Which shell lines must a job here run before it enters an environment? "
                                     "If none, give --no-preamble instead",
                                 beside="loaded-modules", empty={"field": "no_preamble",
                                                                 "says": "this machine needs none"},
                                 doc="config.md § 3.1", manual=SETTINGS_SECTION),
    )
    command: Literal["source activate", "conda activate", "mamba activate"] | None = Field(
        default=None,
        description="how a shell here enters an environment, after the preamble's lines",
        examples=["source activate"],
        json_schema_extra=_unset("`job probe --write` is refused",
                                 ask="How does a shell here enter an environment, after those lines?",
                                 cli="--activation", doc="config.md § 3.1", manual=INSTALL_SECTION),
    )


class Web(Section):
    upload_max_mb: PositiveInt | None = Field(
        default=None,
        description="the largest file, in MB, you may upload from the page",
        examples=[200],
        json_schema_extra=_unset("uploads from the page are refused", doc="config.md § 3.1",
                                 manual=SETTINGS_SECTION),
    )


class UserConfig(Model):
    """`<config>/config.toml` — choices for this machine (config.md § 3)."""

    paths: Paths = Field(default_factory=Paths, description="folders")
    build: BuildChoices = Field(default_factory=BuildChoices, description="how environments are built")
    launch: Launch = Field(default_factory=Launch, description="how programs start on several processes")
    activation: Activation = Field(default_factory=Activation, description="how a job enters an environment")
    web: Web = Field(default_factory=Web, description="the web page")


# ------------------------------------------------------------------ the keys

@dataclass(frozen=True)
class Key:
    """One key of config.toml and its field: the one home of its help, of what its absence
    means and of the question `config init` asks for it (config.md § 3.1)."""

    section: str
    name: str
    field: FieldInfo

    @property
    def dotted(self) -> str:
        return f"{self.section}.{self.name}"

    @property
    def annotation(self) -> Any:
        return self.field.annotation

    @property
    def many(self) -> bool:
        """Whether it holds a list: `config set` takes a word for each item, `config init` its
        option once for each (config.md § 3.2)."""
        return unwrap(self.annotation)[1]

    @property
    def fragment(self) -> dict[str, Any]:
        """The JSON schema fragment of the words `config set` takes for the key (web.md § 7.2): texts —
        exactly one for a key of one value, one or more for a list — each one of the key's closed
        list where it has one."""
        values = closed(unwrap(self.annotation)[0])
        word = Literal[tuple(values)] if values else str
        return TypeAdapter(Annotated[list[word], Field(min_length=1, max_length=None if self.many else 1)]).json_schema()

    def typed(self, words: list[str]) -> Any:
        """The value ``words`` give the key — a word for each item of a list, one for any other value
        — typed by its field as `config init` types its options (config.md § 3.2): a number's text a
        number, a path a path, `~` read; as plain Python. Words its field does not take are given as
        typed, for the check of the whole file to refuse at the key (`with_values`)."""
        given = list(words) if self.many else words[0]
        try:
            return plain(TypeAdapter(self.annotation).validate_python(given))
        except ValidationError:
            return given

    @property
    def description(self) -> str:
        return self.field.description or ""

    @property
    def help(self) -> str:
        """Its help, as the template's comment above it reads (core.md § 2)."""
        return described(self.field)

    @property
    def unset(self) -> str:
        """What its absence means: its default, or what it blocks."""
        return field_extras(self.field)["unset"]

    @property
    def ask(self) -> str | None:
        """The question `config init` asks while it is unset; None for a key it does not ask for."""
        return field_extras(self.field).get("ask")

    @property
    def extras(self) -> dict:
        """Its annotations: what is measured beside its question (`beside`), what `config init`
        proposes it from (`propose`), its option's spelling (`cli`), its place in the manual
        (`manual`) — each read where it is used."""
        return field_extras(self.field)

    @property
    def empty(self) -> tuple[str, str] | None:
        """For a list a flag of `config init`'s and `config set`'s states empty, that flag's request
        field and what an empty list says, as the key's field declares them (config.md § 3.2); None
        for any other."""
        held = field_extras(self.field).get(EMPTY)
        return (held["field"], held["says"]) if held else None

    @property
    def example(self) -> Any:
        """A value that would do, as its field declares one: what a step that states it shows."""
        return self.field.examples[0] if self.field.examples else None

    def shown(self, value: Any) -> str:
        """A value the key holds, as a person reads it (api.md § 4.4): read by the key's type, so a
        path is written from `~` where it lies under the home folder; unset in words."""
        return text.show(TypeAdapter(self.annotation).validate_python(value))


def keys() -> list[Key]:
    """Every key, read from the model."""
    out = []
    for section, field in UserConfig.model_fields.items():
        for name, sub in classes(field.annotation)[0].model_fields.items():
            out.append(Key(section, name, sub))
    return out


def key(dotted: str) -> Key:
    for k in keys():
        if k.dotted == dotted:
            return k
    raise UsageError(f"no key {quoted(dotted)}; keys: {', '.join(k.dotted for k in keys())}", code="no-such-key",
                     subject=dotted)


#: How a job's shell gets ready on a machine and enters an environment, by their keys (config.md § 3.1).
PREAMBLE = "activation.preamble"
COMMAND = "activation.command"
PROJECTS = "paths.projects"
UPLOAD_LIMIT = "web.upload_max_mb"

#: Bytes in a megabyte, as `web.upload_max_mb` counts them (config.md § 3.1).
MB = 1_000_000


def person_states(among: Iterable[str] | None = None) -> list[str]:
    """The keys only the person states, of ``among`` or of every key: their field declares the
    question `config init` asks (`ask`), and nothing is in effect while they are unset (`IN_EFFECT`)
    — read from the declarations, never a list of names (config.md §§ 3.1, 3.2)."""
    among = None if among is None else set(among)
    return [k.dotted for k in keys() if k.ask and k.dotted not in IN_EFFECT and (among is None or k.dotted in among)]


def unstated(values: Any, among: Iterable[str] | None = None) -> list[str]:
    """The keys only the person states (`person_states`), of ``among`` or of every key, that
    ``values`` — a config.toml, or what a machine record copied of one — leaves unset."""
    return [d for d in person_states(among) if value_of(values, key(d)) is None]


def steps(dotted: list[str], note: str | None = None, machine: view.Machine | None = None) -> tuple[view.Action, ...]:
    """The step that states each of these keys — for the machine ``machine``, where it is another's —
    chosen from its field's declaration (config.md § 3.2): a key `config init` asks for (`ask`) is
    `config init`, which asks for it in words (`asking`), once for all of them; any other — one
    `config init` proposes (`propose`) but cannot here — `config set`, its value to fill
    (`setting`). The one builder of a setting's step, wherever another command needs a key."""
    asked = [d for d in dotted if key(d).ask]
    return (*asking(asked, machine), *setting([d for d in dotted if d not in asked], note, machine))


def asking(unset: list[str], machine: view.Machine | None = None) -> tuple[view.Action, ...]:
    """The step for the keys `config init` asks for, ``unset`` — bare `config init`, which asks for
    each in words — for the machine ``machine``, where it is another's; none where none is unset —
    never an example written as if it were the person's (config.md § 3.2; workflow.md § 7)."""
    from femkit.config.requests import CONFIG_INIT  # the requests are built from this module's keys
    return (view.command(CONFIG_INIT, note=f"asks for {' and '.join(unset)}", machine=machine),) if unset else ()


def setting(dotted: list[str], note: str | None = None, machine: view.Machine | None = None
            ) -> tuple[view.Action, ...]:
    """Each form of `config set` for each of these keys, one step for each — for the machine
    ``machine``, where it is another's (config.md § 3.2): its value to fill, the words the key takes,
    carrying the key's help, its place in the manual and its example as help (config.md § 3.1),
    never written as if it were the person's (workflow.md § 7); and, for a list its field declares
    a flag stating empty (`empty`), that flag."""
    from femkit.config.requests import CONFIG_SET  # the requests are built from this module's keys
    out: list[view.Action] = []
    for k in map(key, dotted):
        example = None if k.example is None else as_words(k.example)
        out.append(view.command(CONFIG_SET, key=k.dotted, note=note, machine=machine, fills=[
            view.Fill(field="value", label=k.dotted, example=example,
                      help=view.Help.of(k.description, view.explained(k.field)), json_schema=k.fragment)]))
        if k.empty is not None:
            out.append(view.command(CONFIG_SET, note=empty_said(k), machine=machine, **_stating(k, [])))
    return tuple(out)


#: The code of every refusal of a step that needs a key the person states while it is unset.
UNSET = "setting-unset"


def unset_refusal(dotted: list[str], said: str, machine: view.Machine | None = None,
                  more: Iterable[view.Action] = ()) -> Unstated:
    """The refusal of a step that needs these keys while they are unset — `Unstated` · `setting-unset`,
    about the first of them, one key, never several joined — its next steps each key's (`steps`), for
    the machine ``machine`` where it is another's, then ``more`` (config.md § 3.2): the one refusal
    of an unset setting, which every step needing one raises."""
    return Unstated(said, (*steps(dotted, machine=machine), *more), code=UNSET, subject=dotted[0])


def setting_to(dotted: str, values: list[Any], machine: view.Machine | None = None) -> tuple[view.Action, ...]:
    """`config set` of the key ``dotted`` to each of ``values`` — for the machine ``machine``, where it
    is another's (`_stating`): values that would do here, where the one set does not, or one given
    that is not the one set (config.md § 3.2), never an example written as if it were the person's."""
    from femkit.config.requests import CONFIG_SET  # the requests are built from this module's keys
    return tuple(view.command(CONFIG_SET, machine=machine, **_stating(key(dotted), v)) for v in values)


def _stating(k: Key, value: Any) -> dict[str, Any]:
    """The request of `config set` that states ``value``, plain, for the key ``k`` (config.md § 3.2):
    its words; for an empty list, the flag its field declares stating it empty — no words never
    state one, and a key that declares no such flag is never stated empty, a defect where asked."""
    if value != []:
        return {"key": k.dotted, "value": as_words(value)}
    if k.empty is None:
        raise ValueError(f"{k.dotted} is never set empty: its field declares no flag for it")
    return {"key": k.dotted, k.empty[0]: True}


def options(dotted: list[str], note: str | None = None) -> tuple[view.Action, ...]:
    """Each form of `config init`'s option for each of these keys, one step for each form, each read
    from the key's field (config.md § 3.2): its value to fill, carrying its help and its place in the
    manual; the alternatives of a closed list one step, their choices said beside it; and, for a list
    its field declares a flag stating empty (`empty`), that flag. A value to fill is written as what
    it asks for, its example only as help (workflow.md § 7)."""
    from femkit.config.requests import CONFIG_INIT  # the requests are built from this module's keys
    out: list[view.Action] = []
    for k in map(key, dotted):
        values, many = closed(k.annotation), k.many
        example = None if values or k.example is None else str(k.example[0] if many else k.example)
        said = note or (f"one of: {', '.join(values)}" if values else "once per value" if many else None)
        out.append(view.command(CONFIG_INIT, note=said, fills=[
            view.Fill(field=k.name, label=k.dotted, example=example,
                      help=view.Help.of(k.description, view.explained(k.field)))]))
        if k.empty is not None:
            out.append(view.command(CONFIG_INIT, note=empty_said(k), **{k.empty[0]: True}))
    return tuple(out)


def empty_said(k: Key) -> str:
    """What the flag stating ``k``'s list empty says, as its field declares it (config.md § 3.2)."""
    return f"{k.dotted} = []: {k.empty[1]}"


def config_file() -> Path:
    return dirs.config_dir() / FILE_NAME


#: What is in effect while a key is unset, where something is (config.md § 3.1): the one home of
#: each such rule, beside the model that states it — `build.jobs`, the CPUs this process may use, its
#: CPU affinity: on a cluster, the allocation's share, never the whole login node. A key not here has
#: nothing in effect while unset.
IN_EFFECT: dict[str, Callable[[], Any]] = {
    "build.jobs": lambda: len(os.sched_getaffinity(0)),
}


def build_jobs(config: UserConfig) -> int:
    """build.jobs, or what is in effect while it is unset."""
    return config.build.jobs or IN_EFFECT["build.jobs"]()


# ------------------------------------------------------------- loading

@dataclass(frozen=True)
class Loaded:
    config: UserConfig
    file: Path | None  # None: no file, every key unset

    def present(self) -> dict[str, Any]:
        """Keys the file sets, with their values."""
        out = {}
        for k in keys():
            section = getattr(self.config, k.section)
            if k.section in self.config.model_fields_set and k.name in section.model_fields_set:
                out[k.dotted] = plain(getattr(section, k.name))
        return out


def _read() -> Loaded:
    path = config_file()
    if not path.exists():
        return Loaded(UserConfig(), None)
    return Loaded(load_toml(path, UserConfig), path)


def load(ctx: Context, *, fresh: bool = False) -> Loaded:
    """The configuration, read once per invocation; ``fresh`` reads the file again
    without touching the cache (apply re-observes with it)."""
    return _read() if fresh else ctx.cached("config", _read)


def launcher(ctx: Context, needed_by: str) -> list[str]:
    """launch.mpi, or a refusal saying what needs it and how to set it (config.md § 3.1)."""
    mpi = load(ctx).config.launch.mpi
    if mpi is None:
        raise unset_refusal(["launch.mpi"], f"{needed_by}, and launch.mpi is unset")
    return mpi


def upload_limit(ctx: Context) -> int | None:
    """The largest file one upload may send, in bytes: `web.upload_max_mb`, counted in `MB` — the
    one reader of it, for the operation's refusal and the web adapter's cap on an upload's body
    alike (config.md § 3.1); none while it is unset, which the operation refuses."""
    limit = load(ctx).config.web.upload_max_mb
    return limit * MB if limit is not None else None


def value_of(config: UserConfig, k: Key) -> Any:
    return getattr(getattr(config, k.section), k.name)


def plain(value: Any) -> Any:
    return str(value) if isinstance(value, Path) else value


def as_planned(ctx: Context, values: dict[str, Any]) -> Context:
    """A context that reads the configuration as it will be once ``values`` are written,
    for planning what a config write is followed by (`env bootstrap`). Writes nothing."""
    if not values:
        return ctx
    planned = Loaded(config=validate(UserConfig, with_values(values, ctx).unwrap(), config_file()), file=config_file())
    c = ctx.fresh()
    c.cached("config", lambda: planned)
    return c


# ------------------------------------------------------------- writing

def template_text(root: Path) -> str:
    """The settings file's template, `templates/config.toml` under ``root``, the folder of
    definitions read, where the catalogue's one list places the templates (definitions.md §§ 2.1,
    2.2)."""
    return shipped(templates_dir(root) / FILE_NAME)


def with_values(values: dict[str, Any], ctx: Context) -> TOMLDocument:
    """The file (or the template, under the context's definitions) as a document that keeps its
    comments, with ``values`` (dotted key -> value) set and the whole validated. A value the
    model rejects is a request that does not validate: `UsageError`, said as the file's problem is
    said, its next steps `config set` of each such key to each value that would do where the
    problem names them — the one that is right, or its choices, closest first — and each form of
    `config set` for every other key given (config.md § 3.2)."""
    path = config_file()
    doc = read_document(path, empty=template_text(ctx.definitions))
    for dotted, value in values.items():
        k = key(dotted)
        document_set(doc, (k.section, k.name), value)
    try:
        validate(UserConfig, doc.unwrap(), path)
    except DefinitionError as exc:
        would = {p.path: [plain_value(v) for v in ([p.right] if p.right is not None else p.choices)]
                 for p in exc.problems if p.path in values and (p.right is not None or p.choices)}
        steps = [*(step for d, held in would.items() for step in setting_to(d, held)),
                 *setting([d for d in values if d not in would])]
        raise UsageError(exc.summary(), steps, code="invalid-value", subject=", ".join(values)) from None
    return doc


def write(doc: TOMLDocument) -> Path:
    return write_document(config_file(), doc)

