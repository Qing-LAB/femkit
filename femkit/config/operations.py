"""Configuration operations: `config path|show|set|init|theme` (config.md §§ 2–3).

`config init` writes, besides config.toml, three files for the person to copy and never reads
(config.md §§ 3.2–3.3); `config theme` answers what the person's `theme.toml` changes of femkit's
theme, read through the one theme model (web.md § 10.3)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Literal

from pydantic import Field

from femkit.config import probe, settings
from femkit.core import commandline, dirs, reports, text, view
from femkit.core.errors import UsageError
from femkit.core.issues import Issue
from femkit.core.operations import CLI_ALONE, Ask, Context, Empty, Outcome, Plan, Result, Step, operation, run_steps
from femkit.core import persist
from femkit.core.schema import DefinitionError, Model, key_path
from femkit.core.sentence import Sentence, command_words, numeral, say, toml_line
from femkit.config.requests import EMPTIES, OPTION_KEYS, PathRequest, SetRequest, ShowRequest, ThemeRequest
from femkit.config.requests import CONFIG_INIT, CONFIG_PATH, CONFIG_SET, CONFIG_SHOW, CONFIG_THEME
from femkit.definitions import theme as themes



# ------------------------------------------------------------------ config path

class FolderRow(Model):
    name: str = Field(description="which folder of femkit's home", title="folder")
    path: str = Field(description="where it is")
    entries: list[str] = Field(description="what it holds: every file in it, or what its top level holds")


class PathResult(Result):
    home: str = Field(description="femkit's home: the folder all of femkit's folders are in")
    chosen: str = Field(description="what chose the home: `FEMKIT_HOME`, or `default`", title="from")
    folders: list[FolderRow] = Field(description="each folder of femkit's home")
    projects: str | None = Field(default=None, description="your projects root, from config.toml; none while unset")
    unloaded: str | None = Field(default=None, description="why config.toml does not load; the projects root is then "
                                                           "unknown")

    @property
    def report(self) -> view.Report:
        chosen = reports.said(CONFIG_PATH, "default") if self.chosen == "default" else self.chosen
        blocks: list = [view.Text(text=reports.line(CONFIG_PATH, "home", home=Path(self.home), chosen=chosen)),
                        view.Table.of(FolderRow, [{"name": f.name, "path": text.path(f.path)} for f in self.folders],
                                      "name", "path")]
        for f in self.folders:
            if not f.entries:
                blocks.append(view.Text(text=reports.line(CONFIG_PATH, "empty", name=f.name)))
                continue
            blocks += [view.Text(text=reports.line(CONFIG_PATH, "in", name=f.name)),
                       view.Table.of(FolderRow, [{"entries": e} for e in f.entries], "entries")]
        said = (reports.line(CONFIG_PATH, "unloaded", file=settings.FILE_NAME, why=Sentence.plain(self.unloaded))
                if self.unloaded else reports.line(CONFIG_PATH, "projects", root=Path(self.projects)) if self.projects
                else reports.line(CONFIG_PATH, "unset"))
        unset = not (self.unloaded or self.projects)
        return view.Report(blocks=[*blocks, view.Text(text=said),
                                   *([view.Next(label=reports.line(CONFIG_PATH, "set"),
                                                actions=settings.steps([settings.PROJECTS]))] if unset else [])])


@operation(CONFIG_PATH, result=PathResult)
def config_path(req: PathRequest, ctx: Context) -> PathResult:
    """Show where femkit keeps its files on this machine. Prints femkit's home and what chose it, what each of its
    folders holds, and your projects root."""
    home, chosen = dirs.home_source()
    rows, whole = [], dirs.rule().every_file     # the folders it lists every file of, as the home's rule says
    for name, path in dirs.folders().items():
        if not path.exists():
            entries: list[str] = []
        elif name in whole:
            entries = sorted(str(p.relative_to(path)) for p in path.rglob("*") if p.is_file())
        else:
            entries = sorted(p.name + ("/" if p.is_dir() else "") for p in path.iterdir())
        rows.append(FolderRow(name=name, path=str(path), entries=entries))
    try:
        projects, unloaded = settings.load(ctx).config.paths.projects, None
    except DefinitionError as exc:
        projects, unloaded = None, str(exc.summary())
    return PathResult(home=str(home), chosen=chosen, folders=rows, projects=str(projects) if projects else None,
                      unloaded=unloaded)


# ------------------------------------------------------------------ config show

class ShowRow(Model):
    key: str = Field(description="the dotted key")
    value: Any = Field(default=None, description="its value; none when unset")
    source: Literal[settings.FILE_NAME, "unset"] = Field(description="where its value came from")
    unset: str = Field(description="what happens while it is unset", title="when unset")


class ShowResult(Result):
    file: str | None = Field(description="the settings file read; none when there is none")
    rows: list[ShowRow] = Field(description="every key, section by section")

    @property
    def report(self) -> view.Report:
        return view.Report(blocks=[
            view.Text(text=reports.line(CONFIG_SHOW, "read", file=Path(self.file)) if self.file
                      else reports.line(CONFIG_SHOW, "none", file=settings.FILE_NAME)),
            view.Table.of(ShowRow, [{"key": r.key, "value": settings.key(r.key).shown(r.value),
                                     "unset": r.unset if r.value is None else ""} for r in self.rows],
                          "key", "value", "unset")])


@operation(CONFIG_SHOW, result=ShowResult)
def config_show(req: ShowRequest, ctx: Context) -> ShowResult:
    """Show every setting and its value. For an unset one, what happens while it is unset."""
    loaded = settings.load(ctx)
    rows = []
    for k in settings.keys():
        value = settings.value_of(loaded.config, k)
        rows.append(ShowRow(key=k.dotted, value=settings.plain(value),
                            source=settings.FILE_NAME if value is not None else "unset", unset=k.unset))
    return ShowResult(file=str(loaded.file) if loaded.file else None, rows=rows)


# ------------------------------------------------------------------ config set

class SetOutcome(Outcome):
    file: str = Field(default="", description="the file written")

    @property
    def report(self) -> view.Report:
        if not self.plan.steps:
            return view.Report(blocks=[view.Text(text=reports.line(CONFIG_SET, "nothing", file=Path(self.file)))])
        return view.Report(blocks=[view.Text(text=reports.line(CONFIG_SET, "set", file=Path(self.file),
                                                               described=Sentence.plain(self.plan.steps[0].describe)))])


def _wrong(req, k: settings.Key) -> Sentence | None:
    """What is wrong with the form of `config set`'s value for the key ``k``, or None (config.md
    § 3.2): no words, more than one for a key of one value, or a flag stating a list empty for
    another key. Words beside that flag the request's door refuses: its `value` field declares it
    contradicts the flag (`contradicts`, core.md § 2; `operations.paired`)."""
    given = [f for f in EMPTIES if getattr(req, f)]
    other = next((f for f in given if EMPTIES[f].dotted != k.dotted), None)
    if other is not None:
        return say("{flag} is for {key}, not {other}", flag=commandline.spelling(other, type(req).model_fields[other]).flag,
                   key=EMPTIES[other].dotted, other=k.dotted)
    if given:
        return None
    if not req.value:
        return say("no value given for {key}", key=k.dotted)
    if len(req.value) > 1 and not k.many:
        return say("{key} takes one value, and {n} were given: {given}; a value with spaces goes in quotes",
                   key=k.dotted, n=numeral(len(req.value)), given=command_words(req.value))
    return None


def _value(req) -> Any:
    """The value `config set` writes, as the key's field takes its words — the way `config init`
    takes its options (config.md § 3.2): one word for a key of one value, one or more for a list,
    typed by the field (`Key.typed`); or, alone, the flag the key's field declares stating its list
    empty — no words never do. Any other form refused about the key (`_wrong`), each form of the
    command for it its next steps."""
    k = settings.key(req.key)
    wrong = _wrong(req, k)
    if wrong is not None:
        raise UsageError(wrong, settings.setting([k.dotted]), code="invalid-value", subject=k.dotted)
    return [] if not req.value else k.typed(req.value)


@operation(CONFIG_SET, result=SetOutcome, subject=lambda req: ["config"])
class ConfigSet:
    """Set one key of config.toml. Its value is one word, or one for each item of a list, checked first; the file's
    comments and layout are kept."""

    def plan(self, req: SetRequest, ctx: Context) -> Plan:
        k = settings.key(req.key)
        old = settings.load(ctx).present().get(req.key)  # a broken file is refused here, naming it
        new = _value(req)
        settings.with_values({req.key: new}, ctx)  # an invalid new value is refused before anything is asked
        steps = () if old == new else (
            Step(id=f"set:{req.key}", describe=f"set {req.key}: {k.shown(old)} -> {k.shown(new)}"),)
        return Plan(steps=steps)

    def observe(self, req: SetRequest, ctx: Context) -> dict:
        """The key's value in config.toml now: what the plan changes from."""
        return {"old": settings.load(ctx, fresh=True).present().get(req.key)}

    def apply(self, plan: Plan, ctx: Context, observer) -> SetOutcome:
        req = SetRequest.model_validate(plan.request)

        def do(step: Step, where):
            settings.write(settings.with_values({req.key: _value(req)}, ctx))
            return "done", None

        status, log = run_steps(plan, ctx, observer, do)
        return SetOutcome(plan=plan, status=status, log=str(log), file=str(settings.config_file()))


# ------------------------------------------------------------------ config init

#: The person's theme, in `<config>` beside config.toml (config.md § 3.3): read by `config theme`
#: alone, written by the person alone.
THEME = "theme.toml"

#: The files `config init` writes in `<config>` for the person to copy and never reads (config.md
#: §§ 3.2–3.3; ADR 0029), each by its name with what gives its text: the settings file's template as
#: femkit ships it, every key under its help and none set; femkit's whole theme, every entry
#: commented out under its help; the colour-blind preset, each colour it sets under its help.
DEFAULTS: dict[str, Callable[[Path], str]] = {
    settings.FILE_NAME + ".default": settings.template_text,
    THEME + ".default": themes.template,
    "theme-colorblind.toml.default": themes.preset_template,
}


#: The steps of config init's plan that write a file to copy, by this prefix and the file's name.
DEFAULT = "default:"


def _defaults(root: Path) -> dict[str, tuple[str, str | None]]:
    """Each file `config init` writes to copy, by its name: the text it should hold, and its SHA-256 now
    — none where there is no file."""
    return {name: (text(root), persist.sha256(dirs.config_dir() / name)) for name, text in DEFAULTS.items()}


class DefaultRow(Model):
    file: str = Field(description="a file femkit writes for you to copy; femkit never reads it")
    status: Literal["created", "kept", "rewritten"] = Field(description="what config init did with it: created if "
                                                            "absent, kept if current, rewritten if it differed")


class InitRow(Model):
    key: str = Field(description="the dotted key")
    status: Literal["added", "kept", "unset"] = Field(description="what config init did with it")
    value: Any = Field(default=None, description="the value added or kept")
    note: str = Field(default="", description="for an unset key, what happens while it is unset", title="when unset")


class InitOutcome(Outcome):
    file: str = Field(default="", description="the file written")
    rows: list[InitRow] = Field(default_factory=list, description="every key, in the model's order")
    defaults: list[DefaultRow] = Field(default_factory=list, description="each file written for you to copy; femkit "
                                       "never reads them", json_schema_extra={"doc": "config.md § 3.2"})

    @property
    def report(self) -> view.Report:
        added = sum(r.status == "added" for r in self.rows)
        return view.Report(blocks=[
            view.Text(text=reports.line(CONFIG_INIT, "added", file=Path(self.file), keys=say(text.count(added, "key")))),
            view.Table.of(InitRow, [{"status": r.status, "key": r.key, "value": settings.key(r.key).shown(r.value),
                                     "note": r.note} for r in self.rows], "status", "key", "value", "note"),
            *([view.Text(text=reports.line(CONFIG_INIT, "defaults")),
               view.Table.of(DefaultRow, [{"status": d.status, "file": text.path(d.file)} for d in self.defaults],
                             "status", "file")] if self.defaults else [])])


def _given(req) -> dict[str, Any]:
    """Each key the request gives a value: by its option, or a list by the flag stating it empty,
    which its request refuses beside the key's own option (config.md § 3.2)."""
    given = {k.dotted: settings.plain(getattr(req, name)) for name, k in OPTION_KEYS.items()
             if getattr(req, name) is not None}
    return {**given, **{k.dotted: [] for flag, k in EMPTIES.items() if getattr(req, flag)}}


def _proposals(ctx: Context, given: dict[str, Any], present: dict[str, Any]) -> dict[str, tuple[Any, str]]:
    """dotted key -> (value, where it came from), for every key the file lacks: given, or proposed
    from what its field says it is proposed from (`propose`, config.md § 3.1). A default is never
    proposed: it applies while the key is unset (config.md § 3.2)."""
    out = {k: (v, "given") for k, v in given.items() if k not in present}
    for k in settings.keys():
        if "propose" in k.extras and k.dotted not in present and k.dotted not in out:
            found = probe.MEASURED[k.extras["propose"]](ctx)
            if found.value is not None:
                out[k.dotted] = (found.value, found.said)
    return out


def _issues(given: dict[str, Any], present: dict[str, Any], adding: dict[str, Any]) -> list[Issue]:
    """What config init's plan says beside its steps (config.md § 3.2): a value given for a key the
    file holds already, ignored; a key only the person states, left unset. A key it keeps is said
    once, on its row of the outcome, never here too."""
    issues = [Issue(severity="warning", code="value-ignored", subject=k,
                     sentence=say("{key} is already {value}; the value given is ignored", key=k,
                                  value=settings.key(k).shown(present[k])),
                     next=settings.setting_to(k, [given[k]]))
               for k in given if k in present and given[k] != present[k]]
    for dotted in settings.person_states():
        if dotted not in present and dotted not in adding:
            issues.append(Issue(severity="warning", code="stated-unset", subject=dotted,
                                sentence=say("{key} is unset: {means}", key=dotted,
                                             means=Sentence.plain(settings.key(dotted).unset or "")),
                                next=settings.options([dotted])))
    return issues


def _asks(ctx: Context, given: dict[str, Any], present: dict[str, Any]) -> tuple[Ask, ...]:
    """What config init asks on a terminal (config.md § 3.2): each key that declares its question
    and is neither in the file nor given — its question, and beside it its help, what is measured
    for it here and what its absence means; for a list its field declares a flag stating empty, that
    flag, which the answer `none` gives. Nothing is proposed; an empty answer leaves it unset."""
    return tuple(Ask(key=k.name, question=k.ask,
                     context=(k.help, *((probe.MEASURED[k.extras["beside"]](ctx).said,) if "beside" in k.extras
                                        else ()),
                              f"when unset: {k.unset}"),
                     empty=Empty(field=k.empty[0], says=k.empty[1]) if k.empty else None)
                 for k in settings.keys() if k.ask and k.dotted not in present and k.dotted not in given)


@operation(CONFIG_INIT, result=InitOutcome, subject=lambda req: ["config"],
           surfaces=CLI_ALONE)   # it reads the shell it is typed in (api.md § 2, `surfaces`)
class ConfigInit:
    """Add the settings config.toml lacks. Asks for each one nothing here can measure, never replaces a value, and
    writes the .default files beside it to copy."""

    def plan(self, req, ctx: Context) -> Plan:
        present = settings.load(ctx, fresh=True).present()   # as its basis reads it: a plan made again after the questions sees a key set meanwhile
        given = _given(req)
        proposals = _proposals(ctx, given, present)
        values = {k: v for k, (v, _) in proposals.items()}
        settings.with_values(values, ctx)  # refuses an invalid value before anything is asked
        steps = tuple(Step(id=f"add:{k}", describe=f"add {k} = {settings.key(k).shown(v)}  # {why}")
                      for k, (v, why) in proposals.items())
        steps += tuple(Step(id=f"{DEFAULT}{name}", describe=f"{'rewrite' if held else 'create'} "
                                                            f"{text.path(dirs.config_dir() / name)}, to copy")
                       for name, (wanted, held) in _defaults(ctx.definitions).items()
                       if held != persist.digest(wanted))
        issues = _issues(given, present, values)
        return Plan(holds={"values": values}, steps=steps, issues=issues, asks=_asks(ctx, given, present))

    def observe(self, req, ctx: Context) -> dict:
        """The keys config.toml holds now, and the SHA-256 of each file it writes to copy: what the plan
        adds to and writes over."""
        return {"present": sorted(settings.load(ctx, fresh=True).present()),
                "defaults": {name: held for name, (_, held) in _defaults(ctx.definitions).items()}}

    def apply(self, plan: Plan, ctx: Context, observer) -> InitOutcome:
        present = settings.load(ctx, fresh=True).present()   # what it keeps, as it is now
        values = plan.holds["values"]

        def do(step: Step, where):
            if step.id.startswith(DEFAULT):
                name = step.id.removeprefix(DEFAULT)
                persist.atomic_write_text(dirs.config_dir() / name, DEFAULTS[name](ctx.definitions))
                return "done", None
            dotted = step.id.removeprefix("add:")
            settings.write(settings.with_values({dotted: values[dotted]}, ctx))
            return "done", None

        held = {name: digest for name, (_, digest) in _defaults(ctx.definitions).items()}   # as each stood before it is written
        status, log = run_steps(plan, ctx, observer, do)
        written = {s.id.removeprefix(DEFAULT) for s in plan.steps if s.id.startswith(DEFAULT)}
        defaults = [DefaultRow(file=str(dirs.config_dir() / name), status="kept" if name not in written
                               else "rewritten" if held[name] else "created") for name in DEFAULTS]
        rows = []
        for k in settings.keys():
            if k.dotted in present:
                rows.append(InitRow(key=k.dotted, status="kept", value=present[k.dotted]))
            elif k.dotted in values:
                rows.append(InitRow(key=k.dotted, status="added", value=values[k.dotted]))
            else:
                rows.append(InitRow(key=k.dotted, status="unset", note=k.unset))
        return InitOutcome(plan=plan, status=status, log=str(log), file=str(settings.config_file()),
                           rows=rows, defaults=defaults)


# ------------------------------------------------------------------ config theme

class ThemeValue(Model):
    key: str = Field(description="a key your theme sets")
    value: str = Field(description="its value, as the file writes it")


class ThemeResult(Result):
    file: str = Field(description="your theme, theme.toml in femkit's config folder")
    present: bool = Field(description="whether the file exists; without it the page uses femkit's theme")
    values: list[ThemeValue] = Field(default_factory=list, description="each value taken from the file; one with a "
                                     "mistake is left out, femkit's kept")
    css: str = Field(default="", description="your changes, as the CSS the page applies over its own",
                     json_schema_extra={"doc": "web.md § 10.3"})

    @property
    def report(self) -> view.Report:
        if not self.present:
            return view.Report(blocks=[view.Text(text=reports.line(CONFIG_THEME, "none", file=Path(self.file)))])
        return view.Report(blocks=[
            view.Text(text=reports.line(CONFIG_THEME, "laid", file=Path(self.file),
                                        values=say(text.count(len(self.values), "value")))),
            view.Table.of(ThemeValue, [v.model_dump() for v in self.values], "key", "value")])


@operation(CONFIG_THEME, result=ThemeResult)
def config_theme(req: ThemeRequest, ctx: Context) -> ThemeResult:
    """Show what your theme.toml changes of femkit's theme. Lists each value taken, and each one left out with why."""
    file = dirs.config_dir() / THEME
    try:
        written = persist.read_text(file)
    except UnicodeDecodeError as exc:            # a file that is no text lays nothing, as one that is not TOML
        return ThemeResult(file=str(file), present=True, issues=[Issue(
            severity="error", code="not-text", subject=str(file), file=str(file),
            sentence=say("not UTF-8 text (byte {at}): none of it is used, the page keeps femkit's theme",
                         at=exc.start + 1))])
    if written is None:
        return ThemeResult(file=str(file), present=False)
    laid = themes.laid(written, file, ctx.definitions)
    shipped = themes.sheet(themes.load(ctx.definitions))
    css = themes.sheet(laid.theme).changed(shipped).css(f"your theme, {file}, laid over femkit's") \
        if laid.taken else ""
    return ThemeResult(file=str(file), present=True, issues=laid.issues, css=css,
                       values=[ThemeValue(key=key_path(at), value=toml_line(v)) for at, v in laid.taken])
