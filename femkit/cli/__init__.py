"""The generic command-line adapter (api.md § 4).

Every command is built from the registry: its options from the request model,
its help from the docstring and field descriptions, ending once with the chapter
its verb names; its groups from the one table of command groups; its own options
and words from its declaration, `commandline.toml`. Nothing here knows an
operation, and no sentence is written here. A request the model refuses is refused by the
operation's own `request_from`, as the page's routes refuse it: each field by its
argument or option (`STUDY`, `--as NAME`), with what it takes, a closed list's
choices named, and the command again as its next step.
"""

from __future__ import annotations

import os
import re
import shlex
import shutil
import sys
import threading
import time
import traceback
from pathlib import Path
from typing import Any

import click
from pydantic.fields import FieldInfo

from femkit.core import actions, commandline, persist, process, text, view
from femkit.core.errors import ConsentDeclined, PlanStale, Refusal, Refused, UsageError
from femkit.core.operations import Ask, Context, FileOutcome, Operation, Plan, PlanAnswer, Result, Step
from femkit.core.schema import described, pointer
from femkit.core.sentence import Sentence, count, say
from femkit.definitions import catalogue
from femkit.definitions.groups import CommandGroup, group_name
from femkit.registry import offered, operations


# ------------------------------------------------------------ fields to params

def _manual(op: Operation) -> str | None:
    """The chapter of the manual that explains the command of ``op``, as its verb names it (api.md
    § 2); None for a test's own."""
    return op.verb.manual


def _context(handed: Context | None) -> Context:
    """One invocation's context (api.md § 2.4): the one the command line was handed, made fresh — a
    test's, with definitions of its own (testing.md § 2.1) — else the process's, the shipped
    definitions."""
    return handed.fresh() if handed is not None else Context.from_process()


class _Option(click.Option):
    """A request field's option, its help the field's (api.md § 4.1), made when it is shown: the
    names a declaration holds are read then, in that invocation's context, never when the command
    is built (core.md § 2, `choices`)."""

    def __init__(self, decls: list[str], field: FieldInfo, handed: Context | None, **attrs: Any) -> None:
        super().__init__(decls, **attrs)
        self.field, self.handed = field, handed

    def get_help_record(self, ctx: click.Context) -> tuple[str, str] | None:
        self.help = described(self.field, _context(self.handed))
        return super().get_help_record(ctx)


def _param(name: str, field: FieldInfo, handed: Context | None) -> click.Parameter:
    """A field's parameter (api.md § 4.1). It takes the words as typed — no type, nothing
    required — so every problem with them is the request model's, said as it is typed
    (`Operation.request_from`)."""
    s = commandline.spelling(name, field)
    if s.kind == "argument":   # its usage says what the request requires, which click is not asked to check
        shown = name.upper() if field.is_required() else f"[{name.upper()}]"
        return click.Argument([name], nargs=-1 if s.many else 1, required=False,
                              metavar=shown + ("..." if s.many else ""))
    if s.kind == "flag":
        return _Option([s.flag, name], field, handed, is_flag=True, default=False)
    return _Option([s.flag, name], field, handed, multiple=s.many, default=None,
                   metavar=commandline.metavar(name, field))


def _help(op: Operation, ctx: Context) -> str:
    """The command's help: the operation's docstring, then each argument with its field's help —
    a positional argument has no help of its own (api.md § 4.1) — under ``ctx``'s definitions."""
    arguments = [(name.upper(), described(field, ctx)) for name, field in op.request.model_fields.items()
                 if commandline.spelling(name, field).kind == "argument"]
    if not arguments:
        return op.doc
    width = max(len(name) for name, _ in arguments)
    return (op.doc + f"\n\n\b\n{commandline.declared().words.arguments}\n"
            + "\n".join(f"  {name:<{width}}  {says}" for name, says in arguments))


class _Ending:
    """A command's or a group's help, ending with the chapter of the manual that explains it — a
    command's its verb's, a group's the table's (api.md § 4) — read when the help is shown."""

    manual: str | None = None

    def format_epilog(self, ctx: click.Context, formatter: click.HelpFormatter) -> None:
        self.epilog = pointer(self.manual) if self.manual else None
        super().format_epilog(ctx, formatter)   # type: ignore[misc]


class _Command(_Ending, click.Command):
    """An operation's command: its help — the operation's docstring and each argument's help — made
    when it is shown, so the names a declaration holds are read then (`_Option`)."""

    def __init__(self, verb: str, op: Operation, handed: Context | None, **attrs: Any) -> None:
        super().__init__(verb, **attrs)
        self.op, self.manual, self.handed = op, _manual(op), handed

    def format_help_text(self, ctx: click.Context, formatter: click.HelpFormatter) -> None:
        self.help = _help(self.op, _context(self.handed))
        super().format_help_text(ctx, formatter)


class _Group(_Ending, click.Group):
    """A command group: its one sentence and its chapter, as the table of command groups gives them
    (api.md § 6); none for a group of a test's own."""

    def __init__(self, name: str, row: CommandGroup | None) -> None:
        super().__init__(name, help=row.sentence if row is not None else None)
        self.manual = row.manual if row is not None else None


def _again(op: Operation, req: Any, to: Path | None = None) -> str:
    """The command that asked for ``req``, as a person types it (api.md § 4.4) — with ``to``, its
    own `--to`."""
    words = commandline.words(op.name, op.request, req.model_dump(mode="json", exclude_defaults=True))
    flag = commandline.declared().options.to_file.flags[0]
    return commandline.typed(words) + (f" {flag} {shlex.quote(str(to))}" if to is not None else "")


def _request(op: Operation, values: dict, ctx: Context) -> Any:
    """The request from the words given, validated by the request model alone (api.md § 4.1); a
    field given none is left to the model: its default, or its refusal as missing — the one
    refusal of a bad request, which the page's routes give too (`Operation.request_from`)."""
    data = {}
    for name in op.request.model_fields:
        value = values.get(name)
        if value is None or value == ():
            continue
        if isinstance(value, tuple):
            value = list(value)
        data[name] = value
    return op.request_from(data, ctx)


# ------------------------------------------------------------------- output

def _tag(operation: str) -> str:
    """An operation's tag as the command line writes it, `group verb` (api.md § 4.4)."""
    return " ".join(commandline.verb_words(operation))


def _tagged(tag: str, message: str) -> str:
    """The text with its first line tagged `[group verb]` (api.md § 4.4)."""
    first, _, rest = message.partition("\n")
    return f"[{tag}] {first}" + (f"\n{rest}" if rest else "")


def _emit(as_json: bool, model: Result | Plan, tag: str) -> None:
    """A result, or a plan — under `--json`, the one plan answer the page's `/plan` gives too
    (api.md § 4.4)."""
    if as_json:
        click.echo((PlanAnswer.of(model) if isinstance(model, Plan) else model).model_dump_json(indent=2))
    elif isinstance(model, Result) and model.report.blocks[:1] and isinstance(model.report.blocks[0], view.Code):
        click.echo(model.text())   # text to copy as it is, untagged (web.md § 7.7)
    else:
        click.echo(_tagged(tag, model.text()))


def _tail(log: Path) -> list[str]:
    try:
        return [line.rstrip() for line in process.tail(log, process.TAIL_LINES)]   # as the page shows it
    except OSError:
        return []


CONTROL = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|[\x00-\x1f\x7f]")  # a terminal's escapes and control characters
EVERY = 1.0  # seconds between two refreshes of the live line


def last_line(log: Path) -> str:
    """The log's last line as a person reads it: a progress bar's last frame, without the
    terminal's codes."""
    try:
        lines = [CONTROL.sub("", part).strip() for line in process.tail(log, 3) for part in line.split("\r")]
    except OSError:
        return ""
    return next((line for line in reversed(lines) if line), "")


class TerminalObserver:
    """Progress to stderr, so stdout holds only the result (api.md § 4.4): each operation says how many steps it has and where its logs are; each
    step is numbered, says what it does, and ends with its outcome and how long it took, the
    heading it stands under said once, above the first of the steps after it that share it; a
    step that did not finish shows where its log is and how the log ends. An operation run
    inside another's step is indented under it. On a terminal, a running step whose log it
    was told of shows one live line — its time so far and its log's last line — rewritten in
    place and erased before anything else is printed."""

    def __init__(self, live: bool | None = None) -> None:
        self.runs: list[dict] = []  # one per operation in progress, innermost last
        self.live = sys.stderr.isatty() if live is None else live
        self.lock = threading.Lock()
        self.shown = False  # a live line is on the screen
        self.watching: tuple[Path, float, str] | None = None  # (log, started, indent)
        self.stop = threading.Event()
        self.ticker: threading.Thread | None = None

    def _erase(self) -> None:
        if self.shown:
            click.echo("\r\x1b[K", nl=False, err=True, color=True)  # its codes kept: shown only on a terminal
            self.shown = False

    def _say(self, message: str) -> None:
        with self.lock:
            self._erase()
            click.echo("    " * (len(self.runs) - 1) + message, err=True)

    def refresh(self) -> None:
        """Rewrite the live line: the running step's time so far and its log's last line."""
        with self.lock:
            if not self.watching:
                return
            log, started, indent = self.watching
            line = f"{indent}{text.duration(time.monotonic() - started)} | {last_line(log)}"
            width = shutil.get_terminal_size().columns - 1
            click.echo("\r\x1b[K" + (line if len(line) <= width else line[:width - 1] + "…"), nl=False, err=True, color=True)
            self.shown = True

    def _tick(self) -> None:
        while not self.stop.wait(EVERY):
            self.refresh()

    def step_log(self, log: Path) -> None:
        if not self.live:
            return
        self.watching = (log, self.runs[-1].get("started", time.monotonic()), "    " * (len(self.runs) - 1) + "      ")
        if self.ticker is None:
            self.ticker = threading.Thread(target=self._tick, daemon=True)
            self.ticker.start()

    def _unwatch(self) -> None:
        with self.lock:
            self.watching = None
            self._erase()

    def operation_start(self, plan: Plan, where: Path) -> None:
        self._unwatch()  # the live line belongs to the innermost running step
        self.runs.append({"total": len(plan.steps)})
        if plan.steps:  # `[group verb]`, as a refusal reads; the log folder names what it acts on
            self._say(f"[{_tag(plan.operation)}] "
                      + str(say(commandline.declared().words.logs, steps=say(count(len(plan.steps), "step")), folder=where)))

    def step_start(self, step: Step, index: int, total: int) -> None:
        run = self.runs[-1]
        if step.opens(run.get("under")):
            self._say(step.under)
        run.update(head=f"[{index:>{len(str(total))}}/{total}]", started=time.monotonic(), under=step.under)
        self._say(f"{run['head']} {step.describe}")

    def step_end(self, step: Step, outcome: str, log: Path | None) -> None:
        self._unwatch()
        run = self.runs[-1]
        seconds, words = time.monotonic() - run.get("started", time.monotonic()), commandline.declared().words
        took = text.duration(seconds)
        if outcome == "done":
            if seconds >= 1:  # a step done at once needs no second line
                self._say(f"{run['head']} {say(words.done, took=say(took))}")
            return
        ended = [str(say(words.ended, outcome=say(outcome.upper()), took=say(took))),
                 *([str(say(words.log, path=Path(log)))] if log else [])]
        self._say(f"{run['head']} {'; '.join(ended)}")
        for line in _tail(log) if log else []:
            self._say(f"      | {line}")

    def note(self, message: str) -> None:
        self._say(f"      {message}")

    def operation_end(self, plan: Plan, status: str) -> None:
        self._unwatch()
        self.runs.pop()
        if not self.runs and self.ticker is not None:
            self.stop.set()
            self.ticker = None
            self.stop = threading.Event()


def _can_ask() -> bool:
    return sys.stdin.isatty()


def _read(is_list: bool) -> Any:
    """One answer as typed: a line, or for a list a line per item ended by an empty line."""
    if not is_list:
        return click.prompt(" ", default="", show_default=False, err=True).strip() or None
    lines = []
    while given := click.prompt(" ", default="", show_default=False, err=True).strip():
        lines.append(given)
    return lines or None


def _answer(op: Operation, ask: Ask, req: Any, ctx: Context) -> dict[str, Any]:
    """Ask one question on the terminal (api.md § 3.1): the request fields its answer gives — none
    for an empty answer, which is no answer; for a list a flag states empty (`Ask.empty`), the
    answer `none` gives that flag alone, as the question says. An answer is checked as it is given:
    one holding characters that are not text — an arrow or erase key the terminal passed through —
    or one the request refuses is said, visibly, and asked again."""
    is_list = commandline.spelling(ask.key, op.request.model_fields[ask.key]).many
    words, warning = commandline.declared().words, commandline.declared().marks.warning      # its mark, a finding's (api.md § 4.4)
    hints = [*([words.lines] if is_list else []),
             *([str(say(words.empty, none=words.none, says=Sentence.plain(ask.empty.says)))] if ask.empty else []),
             words.no_answer]
    click.echo("", err=True)
    for line in ask.context:
        click.echo(f"  {line}", err=True)
    while True:
        click.echo(f"{ask.question}  ({'; '.join(hints)})", err=True)
        given = _read(is_list)
        if given is None:
            return {}
        if bad := [v for v in (given if is_list else [given]) if not v.isprintable()]:
            said = say(words.not_text, answer=bad[0])                 # the keys as their escapes (core.md § 12)
            click.echo(f"  {warning} {said}; {words.again}", err=True)
            continue
        none = ask.empty is not None and (given if is_list else [given]) == [words.none]
        answer = {ask.empty.field: True} if none else {ask.key: given}
        try:
            _request(op, {**req.model_dump(), **answer}, ctx)
            return answer
        except UsageError as exc:
            click.echo(f"  {warning} {exc}; {words.again}", err=True)


def _asked(op: Operation, req: Any, plan: Plan, ctx: Context) -> tuple[Any, Plan]:
    """The plan's questions answered, and the plan made again from the answers."""
    answers = {field: value for a in plan.asks for field, value in _answer(op, a, req, ctx).items()}
    if not answers:
        return req, plan
    req = _request(op, {**req.model_dump(), **answers}, ctx)
    return req, op.plan(req, ctx)


def _consent(plan: Plan, yes: bool, tag: str, again: str) -> None:
    """An empty plan needs no consent; otherwise --yes, or a yes on a terminal. The plan is
    shown either way: what is about to run is the context of everything printed after it. Without
    a terminal, refused, offering the command again with each of the command line's own options
    that does without one, as its declaration marks them (`unasked`)."""
    if not plan.steps:
        return
    if yes:  # the steps alone: the findings come again with the outcome
        click.echo(_tagged(tag, plan.text(brief=True)), err=True)
        return
    words = commandline.declared().words
    if not _can_ask():
        raise ConsentDeclined(say(words.no_terminal),
                              tuple(actions.shell(f"{again} {o.flags[0]}", note=o.help) for o in _own() if o.unasked),
                              code="no-terminal", subject=plan.operation)
    click.echo(_tagged(tag, plan.text()), err=True)
    if not click.confirm(words.proceed, default=False, err=True):
        raise ConsentDeclined(say(words.declined), code="declined", subject=plan.operation)


def _execute(op: Operation, values: dict, handed: Context | None) -> int:
    tag = _tag(op.name)
    as_json = values.pop("json_output", False)
    dry_run = values.pop("dry_run", False)
    yes = values.pop("yes", False)
    given = values.pop("to_file", None)
    ctx = _context(handed)
    try:
        req = _request(op, values, ctx)
        if not op.changes:
            result = op.run(req, ctx)
            _emit(as_json, result, tag)
            return 0 if result.ok() else 1
        to = _destination(op, given, dry_run, _again(op, req))   # before the plan is shown: consent never in vain
        plan = op.plan(req, ctx)
        if dry_run:
            _emit(as_json, plan, tag)
            return 0
        if plan.asks and not yes and _can_ask():
            req, plan = _asked(op, req, plan, ctx)
        if to is not None:
            _outside(op, plan, to, _again(op, req))
        _consent(plan, yes, tag, _again(op, req, to))
        outcome = op.apply(plan, ctx, TerminalObserver())  # an empty plan too: the result is always an outcome
        if to is not None and isinstance(outcome, FileOutcome) and outcome.ok():
            _write(op, outcome, to, _again(op, req))
            click.echo(_tagged(tag, str(say(commandline.declared().words.wrote, name=outcome.name, path=to))), err=True)
        _emit(as_json, outcome, tag)
        return 0 if outcome.ok() else 1
    except Refusal as exc:
        try:   # the one answer every surface gives, each next step checked as an action (core.md § 9)
            answer = view.RefusalAnswer.of(exc)
        except Exception as defect:
            return _defect(defect, as_json)
        if as_json:
            click.echo(answer.model_dump_json(indent=2))
        else:   # the findings it rests on before its sentence (core.md § 9)
            words = commandline.declared().words
            lines = [str(say(words.refused, reason=answer.sentence))] + text.next_block(words.instead, answer.next)
            click.echo("\n".join([*text.findings(answer.issues), _tagged(tag, "\n".join(lines))]), err=True)
        return 2
    except Exception as exc:
        return _defect(exc, as_json)


def _defect(exc: Exception, as_json: bool) -> int:
    """A defect or an unavailable system (core.md § 9): the surface's one report of it, its log named
    where it has one, and under `--json` one document (api.md § 4.2)."""
    click.echo(traceback.format_exc(), err=True)
    if getattr(exc, "femkit_log", None):
        click.echo(str(say(commandline.declared().words.log, path=Path(exc.femkit_log))), err=True)
    if as_json:
        click.echo(view.DefectAnswer.of(exc).model_dump_json(indent=2))
    return 1


def _destination(op: Operation, given: str | None, dry_run: bool, again: str) -> Path | None:
    """Where the command line writes the file an operation's outcome is (api.md §§ 2.3, 4.2): its own
    option `--to`, by its path from the folder the command runs in, `~` expanded — required but with
    `--dry-run`, and never over anything there: the one function that owns the destination, asked
    before the plan is shown. None for an operation whose outcome is no file, or a dry run."""
    if not op.files or dry_run:
        return None
    own = commandline.declared().options.to_file
    if given is None:
        raise UsageError(say(commandline.declared().words.to_missing, option=own.flags[0], help=Sentence.plain(own.help)),
                         (actions.shell(f"{again} {own.flags[0]} {own.takes}", note=own.help),),
                         code="to-missing", subject=op.name)
    to = Path(os.path.abspath(Path(given).expanduser()))   # from the folder the command runs in, `..` read
    if to.exists() or to.is_symlink():
        raise _there(to, again)
    return to


def _outside(op: Operation, plan: Plan, to: Path, again: str) -> None:
    """``to`` refused where it lies inside a folder the file is made from (`Operation.sources`) —
    the zip would land in what it is made from — once the plan is made, before it is shown, the
    command again with a place outside: the same name in the home folder (api.md § 4.2)."""
    real = Path(os.path.realpath(to))
    held = next((s for s in op.sources(plan) if real.is_relative_to(os.path.realpath(s))), None)
    if held is not None:
        outside, words = Path.home() / to.name, commandline.declared().words
        raise Refused(say(words.to_inside, file=to, folder=Path(held), outside=outside),
                      (actions.shell(f"{again} {commandline.declared().options.to_file.flags[0]} {shlex.quote(str(outside))}",
                                     note=words.outside),),
                      code="to-inside", subject=str(to))


def _there(to: Path, again: str) -> Refused:
    """``to`` refused, a file or folder being there: the command again with another."""
    own, words = commandline.declared().options.to_file, commandline.declared().words
    return Refused(say(words.to_exists, file=to),
                   (actions.shell(f"{again} {own.flags[0]} {own.takes}", note=words.another),), code="to-exists",
                   subject=str(to))


def _write(op: Operation, outcome: FileOutcome, to: Path, again: str) -> None:
    """The file ``outcome`` is, streamed into ``to`` as it is made, whole or not at all, never over
    a file that came there meanwhile (api.md § 2.3); a source changed since it was planned refuses
    it, nothing written, the command again its next step. ``again``: the command without `--to`."""
    try:
        persist.write_stream(to, op.stream(outcome), replace=False)
    except FileExistsError:
        raise _there(to, again) from None
    except PlanStale as exc:
        words = commandline.declared().words
        anew = actions.shell(f"{again} {commandline.declared().options.to_file.flags[0]} {shlex.quote(str(to))}",
                             note=words.plan_again)
        raise PlanStale(say(words.unwritten, reason=exc.sentence, file=to), (anew,), code=exc.code,
                        subject=exc.subject) from None


def _own() -> list[commandline.OwnOption]:
    """The command line's own options, as its declaration gives them (api.md § 4.2)."""
    options = commandline.declared().options
    return [getattr(options, name) for name in type(options).model_fields]


def _command(verb: str, op: Operation, handed: Context | None) -> click.Command:
    """An operation's command (api.md § 4.1): a parameter for each field of its request, then the
    command line's own options; a command with an argument whose words may begin with `-` takes a
    word it does not know as an option for that argument, as click's own setting does."""
    options = commandline.declared().options
    fields = op.request.model_fields
    params = [_param(name, field, handed) for name, field in fields.items()]
    params += [click.Option([*own.flags, name], help=own.help, **({"metavar": own.takes} if own.takes else
                                                                   {"is_flag": True}))
               for name in type(options).model_fields if (own := getattr(options, name)).on(op.changes, op.files)]
    dashes = any(commandline.spelling(name, field).dashes for name, field in fields.items())

    def callback(**values: Any) -> None:
        sys.exit(_execute(op, values, handed))

    return _Command(verb, op, handed, params=params, callback=callback, short_help=op.doc.split(". ")[0],
                    context_settings={"ignore_unknown_options": True} if dashes else None)


def build(ops: dict[str, Operation] | None = None, *, ctx: Context | None = None) -> click.Group:
    """femkit's command line: one group per name prefix, one command per operation (api.md § 4) —
    femkit's own group, `""`, holding the commands of none — each group's sentence and chapter the
    table of command groups' (api.md § 6), read under ``ctx``'s definitions. Each invocation's context
    is the process's (`Context.from_process`); handed ``ctx`` — a test's, made by the same function
    with definitions of its own (testing.md § 2.1) — each is that one made fresh."""
    offering = offered(ops if ops is not None else operations(), "cli")
    rows = catalogue.groups(_context(ctx))
    root = _Group(commandline.COMMAND, rows.get(""))
    for name, op in offering.items():
        group, verb = group_name(name), commandline.verb_words(name)[-1]     # its group by the one function
        if not group:
            root.add_command(_command(verb, op, ctx))
            continue
        holding = root.commands.get(group)
        if holding is None:
            holding = _Group(group, rows.get(group))
            root.add_command(holding)
        holding.add_command(_command(verb, op, ctx))
    return root


def main() -> None:
    build()(prog_name=commandline.COMMAND)  # the form every printed command uses (api.md § 4.4)
