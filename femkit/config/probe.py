"""Measurements of this machine: what `config init` proposes from (config.md § 3.2), which
scheduler kind it is, and where this process runs on it (jobs.md § 9.1; envs.md § 7.3).

The machine probe itself is `femkit/jobs/probe.py` (jobs.md § 9); it uses these too.
"""

from __future__ import annotations

import shutil
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from femkit.core import process
from femkit.core.operations import Context
from femkit.core.sentence import Sentence, numeral, say
from femkit.definitions.models import SchedulerKind, Where

GPU_QUERY = ("nvidia-smi", "--query-gpu=name,compute_cap,memory.total", "--format=csv,noheader,nounits")
#: The GPU query's time limit, in seconds. One listing by the driver, nothing run; a driver that
#: hangs must not hold `config init` or the probe. The limit femkit has kept for it, not measured.
GPU_TIMEOUT = 30


def gpus() -> tuple[list[dict] | None, str]:
    """This machine's GPUs as the driver lists them — each one's model, compute capability and
    memory in MiB — or None and why not. The one GPU query: `config init`'s proposal and the
    machine record both read it."""
    if shutil.which(GPU_QUERY[0]) is None:
        return None, f"{GPU_QUERY[0]} not found on PATH"
    result = process.run(GPU_QUERY, timeout=GPU_TIMEOUT)
    if not result.ok:
        said = (result.stderr or result.stdout).strip().splitlines()
        return None, f"{GPU_QUERY[0]} failed" + (f": {said[0]}" if said else "")
    found = []
    for line in filter(str.strip, result.stdout.splitlines()):
        parts = [p.strip() for p in line.rsplit(",", 2)]     # a model's name may hold a comma; the numbers do not
        if len(parts) != 3 or not parts[1].replace(".", "", 1).isdigit() or not parts[2].isdigit():
            return None, f"{GPU_QUERY[0]} printed a line that does not read: {line.strip()[:200]}"
        found.append({"model": parts[0], "compute_capability": parts[1], "memory_mib": int(parts[2])})
    return found, GPU_QUERY[0]


def gpu_architectures() -> tuple[list[str] | None, str]:
    """The CUDA architectures of this machine's GPUs, or None and why not."""
    found, why = gpus()
    if found is None:
        return None, why
    if not found:
        return None, f"{GPU_QUERY[0]} lists no GPU"
    return sorted({g["compute_capability"].replace(".", "") for g in found}), why


def detect_scheduler(kinds: dict[str, SchedulerKind], submit_declared: bool = False) -> tuple[str | None, Sentence]:
    """The kind whose submit command is found, or declared (jobs.md § 9.2) — a declared one
    stands for every kind with commands; a kind without commands when none is — with why, as a
    sentence (core.md § 12). A login node may lack the kind's other commands; they are located apart."""
    found = [name for name, kind in kinds.items()
             if kind.commands and (submit_declared or shutil.which(kind.commands["submit"]))]
    if len(found) > 1:
        return None, say("more than one scheduler found: {found}", found=found)
    if found:
        return found[0], (say("its submit command is declared") if submit_declared
                          else say("{submit} is on PATH", submit=kinds[found[0]].commands["submit"]))
    plain = [name for name, kind in kinds.items() if not kind.commands]
    if len(plain) != 1:   # never one: 0 or 2+
        return None, say("{n} kinds have no commands; cannot tell which applies", n=numeral(len(plain)))
    return plain[0], say("no scheduler's commands are on PATH")


def where(kind: SchedulerKind, env: Mapping[str, str]) -> Where:
    """Where this process runs on a machine of ``kind``: inside one of its jobs (its job-ID
    variable is set in ``env``); on one of its machines outside any job — most likely a login
    node; or, for a kind without commands, a workstation."""
    job_id = kind.job_variables.get("id")
    if job_id and env.get(job_id):
        return "scheduler job"
    return "login node" if kind.commands else "workstation"


@dataclass(frozen=True)
class ProcessPlace:
    """Where this process runs, with the scheduler kind detected here (envs.md § 7.3)."""

    where: Where
    scheduler: str | None = None
    kind: SchedulerKind | None = None


def place(kinds: dict[str, SchedulerKind], env: Mapping[str, str]) -> ProcessPlace:
    """Where this process runs on the detected kind; where no kind can be told apart, a workstation."""
    name, _ = detect_scheduler(kinds)
    return ProcessPlace(where(kinds[name], env), name, kinds[name]) if name else ProcessPlace("workstation")


# ------------------------------------------------------------------ what config init measures

@dataclass(frozen=True)
class Measurement:
    """One measurement a settings key's field names (config.md § 3.1): what was measured — None where
    nothing here says — and, in words, what it is or where it came from."""

    value: Any
    said: str


def _gpu_architectures(ctx: Context) -> Measurement:
    archs, source = gpu_architectures()
    return Measurement(archs, f"measured by {source}")


def _loaded_modules(ctx: Context) -> Measurement:
    loaded = ctx.env.get("LOADEDMODULES", "").replace(":", " ")
    return Measurement(loaded or None, "loaded modules: " + (loaded or "none listed by this shell"))


#: Each measurement a settings key's field names, by that name, each written once (config.md § 3.1):
#: what `config init` shows beside a key's question (`beside`), the words, or proposes a key from
#: (`propose`), the value and where it came from.
MEASURED = {"gpu-architectures": _gpu_architectures, "loaded-modules": _loaded_modules}
