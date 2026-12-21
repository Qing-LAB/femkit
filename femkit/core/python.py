"""Python source read without running it, by Python's own `ast` (framework.md § 5).

What it finds in a file: each function at its top level, by its name — its line, how many positional
arguments it takes (`arguments`, none for one taking others: `*args`, a keyword-only argument,
`**kwargs`) and each name it calls; where its caller gives the file a module under one name
(`Given`), each read of that module as a chain of names written out, `m.a.b`, anywhere in the file,
its top level included, with its first line (`chains`), and those each function reads, through each
of the file's functions it calls (`reads`); each local module it imports — one whose text its caller
holds (`own`) — read the same way (`within`); and each fault, at its line: `not-python`, a text
Python does not read; `top-level`, where its caller allows only imports and functions there, a
statement at its top level that is neither, which would run something as the file is read; the
given module's code (`Given.code`), any other use of the given module — `getattr(m, name)`,
`vars(m)`, the module handed to a function, set or named again, another name for it, a name imported
from it; `bad-import`, an import of anything but what its caller allows — the modules it names and
the ones always allowed beside them, each by its full name with every module below it (`a.b` allows
`a.b.c`, never `a`), any module of Python's standard library where it allows them, and the local
modules; an import from a package, `from a import b`, where each module it names, `a.b`, is one of
these — each said with what would let the file import it, where its caller says what would. Which
of the modules its caller names the file imports, it records (`imports`). The signature each
function must have, and which chains the file may read, are its caller's to hold it to
(`arguments`, `chains`).

Standard library only, and the message renderer, by which each fault says its sentence (core.md
§ 12).
"""

from __future__ import annotations

import ast
import sys
from dataclasses import dataclass, field
from typing import Callable, Iterable, Mapping

from femkit.core.sentence import Sentence, say


@dataclass(frozen=True)
class Given:
    """A module a caller gives the files it reads: its name, the one name a file imports it as,
    `import module as alias`, and the code of the fault a use of it that is no chain of names written
    out raises."""

    module: str
    alias: str
    code: str


@dataclass(frozen=True)
class Function:
    """One function of a file, as read without running it."""

    line: int
    arguments: int | None          # how many positional arguments it takes; None for one taking others
    reads: dict[str, int]          # each chain of the given module it reads, `a.b`, with its first line
    calls: frozenset[str]          # each name it calls as a function: the file's own among them

    @property
    def takes(self) -> bool:
        """Whether it takes any argument."""
        return self.arguments != 0


@dataclass(frozen=True)
class Fault:
    """What is wrong in a file, at its line: its sentence, its values kept apart (core.md § 12)."""

    line: int | None
    code: str
    sentence: Sentence
    right: str | None = None    # the one value that would be right, as the file would write it


@dataclass(frozen=True)
class Written:
    """A file read without running it: each function by its name, every chain of the given module it
    reads with its first line, each local module it imports, read the same way, by its name, each name
    it binds to such a module or to a name of one, each of the modules its caller names that it
    imports, and every fault."""

    functions: dict[str, Function]
    faults: tuple[Fault, ...]
    chains: dict[str, int] = field(default_factory=dict)
    within: dict[str, "Written"] = field(default_factory=dict)
    bound: dict[str, str] = field(default_factory=dict)     # each name it binds to a local module, or a
                                                            # name of one: `helpers` → `helpers`, `halved` →
                                                            # `helpers.halved`
    imports: frozenset[str] = frozenset()                   # each module its caller names (`modules`,
                                                            # `always`) that it imports, by that name

    def reads(self, name: str) -> dict[str, int]:
        """Every chain of the given module the function ``name`` reads, through each function it calls —
        of the file, or of a local module it imports — with the first line reading it."""
        out: dict = {}
        walking, seen = [(self, name)], set()
        while walking:
            held, now = walking.pop()
            if (id(held), now) in seen or now not in held.functions:
                continue
            seen.add((id(held), now))
            for read_, line in held.functions[now].reads.items():
                out.setdefault(read_, line)
            for call in sorted(held.functions[now].calls):
                if call in held.functions:
                    walking.append((held, call))
                first, *rest = call.split(".")
                if first in held.bound:
                    module, _, function = ".".join([held.bound[first], *rest]).rpartition(".")
                    if module in self.within:
                        walking.append((self.within[module], function))
        return out

    def every(self) -> dict[str, int]:
        """Every chain of the given module the file reads, and each local module it imports in turn."""
        out = dict(self.chains)
        for module in self.within.values():
            for chain, line in module.chains.items():
                out.setdefault(chain, line)
        return out

    def every_import(self) -> frozenset[str]:
        """Each module its caller names that the file imports, or a local module it imports in turn."""
        return self.imports.union(*(module.imports for module in self.within.values()))


def read(text: str, *, name: str, modules: Iterable[str], gives: Given | None = None,
         always: Iterable[str] = (), stdlib: bool = False, functions_only: bool = True,
         own: Mapping[str, str] | None = None, packages: Iterable[str] = (),
         beyond: Callable[[str], Sentence | None] | None = None) -> Written:
    """``text``, the file ``name``, read without running it: each function at its top level; every
    chain of the module ``gives`` it reads, anywhere, where it imports it as ``gives`` says; and each
    fault — a text Python does not read; with ``functions_only``, a statement at its top level that is
    neither an import nor a function; a use of the given module that is no chain of names; an import of
    anything but the given module, ``modules`` and ``always``, each by its full name with every module
    below it, any module of Python's standard library with ``stdlib``, and each local module ``own``
    holds, by its name, with its text — those of ``packages`` each a package, against which a relative
    import inside it resolves: said with what would be right, ``beyond`` of the top-level module it
    names, where its caller can say what would let the file import it. Each module of ``own`` the file
    imports is read the same way, into `within`; each of ``modules`` and ``always`` it imports, into
    `imports`."""
    own, packages = dict(own or {}), frozenset(packages)
    within: dict[str, Written] = {}
    settings = dict(modules=modules, gives=gives, always=always, stdlib=stdlib, own=own, beyond=beyond)
    found = _read_one(text, name=name, package=None, functions_only=functions_only, **settings)
    walking = list(found[1])
    while walking:
        module = walking.pop(0)
        if module in within or module not in own:
            continue
        package = module if module in packages else module.rpartition(".")[0]
        held, more = _read_one(own[module], name=module, package=package, functions_only=False, **settings)
        within[module] = held
        walking += [m for m in more if m not in within]
    return Written(found[0].functions, found[0].faults, found[0].chains, within, found[0].bound, found[0].imports)


def _read_one(text: str, *, name: str, package: str | None, modules: Iterable[str],
              gives: Given | None, always: Iterable[str], stdlib: bool, functions_only: bool,
              own: Mapping[str, str], beyond: Callable[[str], Sentence | None] | None) -> tuple[Written, list[str]]:
    """One file read (`read`), and each local module it imports, by its name. ``package`` is the
    package of a local module, against which a relative import in it resolves; none for the file read
    first, in which a relative import is no import it may make."""
    modules, always = sorted(modules), list(always)
    allowed = {*modules, *always}
    module, alias = (gives.module, gives.alias) if gives is not None else (None, None)
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return Written({}, (Fault(exc.lineno, "not-python", say("{file} does not read as Python: {why}", file=name,
                                                                 why=Sentence.plain(exc.msg or ""))),)), []
    gives_it = module is not None and any(isinstance(n, ast.Import) and any(a.name == module and a.asname == alias
                                                                            for a in n.names) for n in ast.walk(tree))
    held_alias = alias if gives_it else None          # the alias is the given module only where the file imports it so
    functions: dict[str, Function] = {}
    faults: list[Fault] = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and not node.decorator_list:
            functions[node.name] = _function(node, held_alias)
        elif functions_only and not isinstance(node, (ast.Import, ast.ImportFrom)):
            line = node.decorator_list[0].lineno if getattr(node, "decorator_list", None) else node.lineno
            faults.append(Fault(line, "top-level", say("{file} may hold only imports and functions, and this runs "
                                                       "something when the file is read", file=name)))
    said = _said(module, alias, modules, always, stdlib)
    imported: list[str] = []
    bound: dict[str, str] = {}
    imports: set[str] = set()

    def named_by(imported_: str) -> set[str]:
        return {m for m in allowed if imported_ == m or imported_.startswith(m + ".")}

    def lets(imported_: str) -> bool:
        top = imported_.split(".")[0]
        return bool(named_by(imported_)) or (stdlib and top in sys.stdlib_module_names) \
            or _owned(imported_, own) is not None

    def named_from(node: ast.ImportFrom, source: str | None) -> list[str]:
        """Each module an import from ``source`` names, where ``source`` is no module it may import, a
        package: `from a import b, c` names `a.b` and `a.c`; none for a relative import, an import from
        a module it may import, or `*`."""
        if source is None or node.level or lets(source) or any(a.name == "*" for a in node.names):
            return []
        return [f"{source}.{a.name}" for a in node.names]

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if module is not None and (a.name == module or a.name == module.split(".")[0]
                                           or a.name.startswith(module + ".")):
                    if a.name != module or a.asname != alias:
                        faults.append(_not_a_chain(node.lineno, name, gives))
                elif lets(a.name):
                    imports.update(named_by(a.name))
                    imported += _owned_all(a.name, own)
                    if _owned_all(a.name, own):
                        bound[a.asname or a.name.split(".")[0]] = a.name if a.asname else a.name.split(".")[0]
                else:
                    faults.append(Fault(node.lineno, "bad-import", say("{file} imports {imported}, and may import only "
                                                                       "{allowed}{right}", file=name, imported=a.name,
                                                                       allowed=said, right=_right(a.name, beyond))))
        elif isinstance(node, ast.ImportFrom):
            source = _resolved(node, package)
            named = named_from(node, source)
            if module is not None and not node.level and (source == module or source == module.split(".")[0]
                                                          or source.startswith(module + ".")):
                faults.append(_not_a_chain(node.lineno, name, gives))
            elif source is None or (node.level and not _owned_all(source, own)
                                    and not any(f"{source}.{a.name}" in own for a in node.names)) \
                    or not (node.level or lets(source) or (named and all(map(lets, named)))):
                shown = f"{'.' * node.level}{node.module or ''}"
                right = _right(node.module or "", beyond) if not node.level else say("")
                faults.append(Fault(node.lineno, "bad-import", say("{file} imports from {imported}, and may import "
                                                                   "only {allowed}{right}", file=name,
                                                                   imported=shown, allowed=said, right=right)))
            else:
                if not node.level:
                    imports.update(set().union(*map(named_by, named)) if named else named_by(source))
                imported += _owned_all(source, own)
                for a in node.names:
                    if (m := _owned(f"{source}.{a.name}", own)) is not None:
                        imported.append(m)
                    if _owned_all(source, own) or m is not None:
                        bound[a.asname or a.name] = f"{source}.{a.name}"
    chains, others = _chains(tree, held_alias)
    faults += [_not_a_chain(line, name, gives) for line in others]
    return Written(functions, tuple(faults), chains, {}, bound, frozenset(imports)), list(dict.fromkeys(imported))


def _resolved(node: ast.ImportFrom, package: str | None) -> str | None:
    """The module an import from names: as written, or, for a relative import inside a local module,
    against its ``package``; none for a relative import anywhere else, or one reaching above its top
    package."""
    if not node.level:
        return node.module or ""
    if not package:
        return None
    parts = package.split(".")
    if node.level - 1 >= len(parts):
        return None
    base = parts[:len(parts) - (node.level - 1)]
    return ".".join([*base, *([node.module] if node.module else [])])


def _owned(imported: str, own: Mapping[str, str]) -> str | None:
    """The local module ``imported`` names, by its name in ``own``; None for none."""
    return imported if imported in own else None


def _owned_all(imported: str, own: Mapping[str, str]) -> list[str]:
    """Each local module an import of ``imported`` runs: it, and each package above it."""
    parts = imported.split(".")
    return [m for i in range(1, len(parts) + 1) if (m := ".".join(parts[:i])) in own]


def _not_a_chain(line: int | None, file: str, given: Given) -> Fault:
    """A use of the given module that is no chain of names written out, at its line."""
    module, alias = given.module, given.alias
    return Fault(line, given.code, say("{file} reads {module} other than as a chain of names written out; "
                                               "import it as {line} and read each value as {read}", file=file,
                                               module=module, line=f"import {module} as {alias}",
                                               read=f"{alias}.<name>.<name>"),
                 right=f"import {module} as {alias}")


def _chains(tree: ast.AST, alias: str | None) -> tuple[dict[str, int], list[int]]:
    """Every chain of names read of ``alias`` in ``tree``, each by its names joined, `frame.side`, with
    its first line; and the line of each other use of it — none inside a function whose own parameter
    or variable is named ``alias``, which is the function's own there."""
    chains: dict[str, int] = {}
    others: list[int] = []
    if alias is None:
        return chains, others

    def shadows(scope: ast.AST) -> bool:
        a = scope.args
        params = {x.arg for x in (*a.posonlyargs, *a.args, *a.kwonlyargs, *(p for p in (a.vararg, a.kwarg) if p))}
        if alias in params:
            return True
        if isinstance(scope, ast.Lambda):
            return False
        inner = list(ast.walk(scope))
        declared = any(isinstance(n, (ast.Global, ast.Nonlocal)) and alias in n.names for n in inner)
        stored = any(isinstance(n, ast.Name) and n.id == alias and isinstance(n.ctx, ast.Store) for n in inner) or \
            any(isinstance(n, (ast.Import, ast.ImportFrom)) and any((x.asname or x.name.split(".")[0]) == alias
                                                                     for x in n.names) for n in inner)
        return stored and not declared

    def visit(node: ast.AST) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)) and shadows(node):
            return
        if isinstance(node, ast.Attribute):
            names, held = [], node
            while isinstance(held, ast.Attribute):
                names.append(held.attr)
                held = held.value
            if isinstance(held, ast.Name) and held.id == alias:
                if isinstance(node.ctx, ast.Load):
                    chains.setdefault(".".join(reversed(names)), node.lineno)
                else:
                    others.append(node.lineno)
                return
        if isinstance(node, ast.Name) and node.id == alias:
            others.append(node.lineno)
            return
        for child in ast.iter_child_nodes(node):
            visit(child)

    visit(tree)
    return chains, sorted(set(others))


def _right(imported: str, beyond: Callable[[str], Sentence | None] | None) -> Sentence:
    """What would let a file import ``imported``, as the end of its fault's sentence, a sentence's part:
    ``beyond`` of its top-level module; nothing where its caller says nothing, of that module or at all,
    or for a module of Python's own standard library, which no package brings."""
    top = imported.split(".")[0]
    said = beyond(top) if beyond is not None and top not in sys.stdlib_module_names else None
    return say("; {beyond}", beyond=said) if said is not None else say("")


def _said(module: str | None, alias: str | None, modules: list[str], always: list[str], stdlib: bool) -> Sentence:
    """What a file may import, a sentence's part: the line that imports the module its caller gives
    it, the modules its caller names, those always allowed, and Python's standard library."""
    parts = [say("{line}", line=f"import {module} as {alias}")] if module is not None else []
    if modules or always:                    # one list, the renderer's one join (core.md § 12)
        parts.append(say("the modules {modules}", modules=[*modules, *always]))
    if stdlib:
        parts.append(say("Python's standard library"))
    return say("{parts}", parts=parts) if parts else say("nothing")


def _function(node: ast.FunctionDef, alias: str | None) -> Function:
    """A function as read without running it: its line, how many positional arguments it takes,
    each chain of ``alias`` it reads, and each name it calls — a module's function by its dotted name,
    `helpers.halved`."""
    a = node.args
    calls = {name for inner in ast.walk(node) if isinstance(inner, ast.Call)
             and (name := _called(inner.func)) is not None}
    reads, _ = _chains(node, alias)
    others = bool(a.vararg or a.kwonlyargs or a.kwarg)
    return Function(line=node.lineno, arguments=None if others else len(a.posonlyargs) + len(a.args),
                    reads=reads, calls=frozenset(calls))


def _called(func: ast.AST) -> str | None:
    """The name a call names, dotted where it names a function of a module, `helpers.halved`; none for a
    call of anything else."""
    names = []
    while isinstance(func, ast.Attribute):
        names.append(func.attr)
        func = func.value
    return ".".join([func.id, *reversed(names)]) if isinstance(func, ast.Name) else None
