"""Judging the toolchain (envs.md §§ 3.3, 4.1).

`femkit/programs/toolchain.py` runs inside the environment and measures; this module decides
whether the toolchain is proven and says what a person reads. No source is fetched before it is.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from femkit.core import paths, process
from femkit.core.schema import render
from femkit.definitions.models import EnvironmentDefinition, Toolchain
from femkit.definitions.programs import Program
from femkit.programs import toolchain as program
from femkit.programs.toolchain import LANGUAGES
from femkit.envs.inside import Inside, reported

RANKS = 2  # the MPI program's run: two ranks prove the launcher starts more than one


def run(inside: Inside, declared: Program, *args: str,
        more: Mapping[str, str] | None = None) -> tuple[dict | None, process.ProcessResult]:
    """The toolchain program, as `programs.toml` declares it, inside the environment through the
    one door (§ 5), with ``more`` — what every step of an install inside a prefix runs with: (its
    report, of the schema and keys the program declares, or None when it gave none; what ran)."""
    result = inside.run(inside.program(declared, *args), declared=declared, more=more)
    return reported(result.stdout, program.SCHEMA, program.KEYS), result


@dataclass(frozen=True)
class Verdict:
    lines: list[str] = field(default_factory=list)     # what was proven, as a person reads it
    problems: list[str] = field(default_factory=list)  # why it is not proven; empty: proven


def describe(toolchain: Toolchain) -> str:
    """The plan's line for the step."""
    languages = ", ".join(LANGUAGES[lang].name for lang in toolchain.compilers)
    return f"check the toolchain: {languages}" + (f", MPI on {RANKS} ranks" if toolchain.mpi else "") + \
        " — a small program built and run inside the environment"


def launch(env: EnvironmentDefinition, ranks: int) -> list[str] | None:
    """What starts a program of ``env`` on ``ranks`` ranks (envs.md § 3.3): the launch line
    of the MPI its toolchain has, `{ranks}` filled in; None for an environment on no MPI.
    The one reader of it: a check, the toolchain check and a job's run script start a program on
    several ranks with it."""
    if not env.on_mpi:
        return None
    return [render(word, {"ranks": str(ranks)}) for word in env.toolchain.mpi.launch]


def spec(env: EnvironmentDefinition) -> dict:
    """What the program is asked to measure of ``env``'s toolchain, in the shape it defines: with
    an MPI, its wrappers and the launch line, on `RANKS` ranks."""
    toolchain = env.proven_toolchain
    return program.spec(toolchain.compilers, toolchain.mpi.wrappers if toolchain.mpi else {},
                        launch(env, RANKS), toolchain.tools)


def judge(report: dict, prefix: Path) -> Verdict:
    """Every tool and compiler inside the prefix — with an MPI, each wrapper and the launcher, the
    launch line's first word, too; every trivial program compiled, linked and run on this machine —
    the machine the environment is built on and runs on."""
    v = Verdict()
    outside = [f"{tool} ({where or 'not found'})" for tool, where in report["tools"].items()
               if not paths.inside(where, prefix)]
    if outside:
        v.problems.append("build tools not inside the prefix: " + ", ".join(outside))
    for language, e in report["compilers"].items():
        name = LANGUAGES[language].name
        if not e["value"]:
            v.problems.append(f"{name}: ${e['variable']} is unset: the activation set no compiler")
        elif not e["command"]:
            v.problems.append(f"{name}: ${e['variable']} is {e['value']}, which is not found")
        elif not paths.inside(e["command"], prefix):
            v.problems.append(f"{name}: ${e['variable']} is {e['command']}, outside the prefix")
        elif not e["compiled"]:
            v.problems.append(f"{name}: a trivial program does not compile and link: {e['error']}")
        elif not e["ran"]:
            v.problems.append(f"{name}: a trivial program built here does not run: {e['error']}")
        else:
            version = e["version"].split()[-1] if e["version"] else "?"
            v.lines.append(f"{name:<8} {Path(e['command']).name} {version}: compiles, links and runs")
    if report["mpi"]:
        launcher = report["launcher"]       # where the launch line's first word resolved
        bad = [] if paths.inside(launcher, prefix) else \
            [f"the launcher is {launcher or 'not found'}, not inside the prefix"]
        for language, e in report["mpi"].items():
            if not paths.inside(e["command"], prefix):
                bad.append(f"{e['wrapper']} is {e['command'] or 'not found'}, not inside the prefix")
            elif not e["compiled"]:
                bad.append(f"{e['wrapper']}: does not build an MPI program: {e['error']}")
            elif not e["ran"]:
                bad.append(f"{e['wrapper']}: its program does not run on {RANKS} ranks: {e['error']}")
        v.problems.extend(f"MPI: {b}" for b in bad)
        if not bad:
            v.lines.append(f"{'MPI':<8} {', '.join(e['wrapper'] for e in report['mpi'].values())}: "
                           f"build programs that run on {RANKS} ranks with {Path(launcher).name}")
    return v
