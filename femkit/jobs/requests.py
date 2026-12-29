"""The jobs domain's request models: every input its operations take, apart from the code
that runs them, so a next step can name one without importing that code."""

from __future__ import annotations


from femkit.core.actions import Verb
from femkit.config.requests import InitRequest
from femkit.config.settings import AbsolutePath
from femkit.core.commandline import ARGUMENT, spelling
from femkit.core.locks import SUBJECT
from femkit.core.schema import Model, as_path, whole
from femkit.models.study import WALL
from femkit.envs.control import LINK_FOLDER
from femkit.envs.requests import DEV_TOOLS_SECTION, ENVIRONMENTS_SECTION
from femkit.models.requests import StudyRequest, engine
from femkit.projects.requests import ProjectRequest
from typing import Annotated, Any

from pydantic import Field, field_validator

#: A machine record's name: `local`, this machine's own, or a file name in machines/, nothing more,
#: and a lock subject's name (`machine-<name>`) — the subjects' own grammar.
MACHINE_NAME = f"^{SUBJECT.pattern}$"
#: What `--set` may declare: where a scheduler command is, never a measured fact.
DECLARATION = r"^scheduler\.(commands|probe)\.[a-z_]+=.+$"
#: The record of the machine a command runs on, always: the probe's own, never named.
LOCAL = "local"


# Where the manual explains this module's fields: a chapter's file and section (`manual`).
PROBING_SECTION = "1-install.md#this-machines-record--job"
MACHINE_SECTION = "7-run-a-study.md#a-record-of-this-machine"
FROM_SECTION = "7-run-a-study.md#a-stage-from-another-run----from"
FOLLOWING_SECTION = "7-run-a-study.md#following-a-job"
EVERY_DAY_SECTION = "1-install.md#every-day"


class ProbeRequest(Model):
    """What to measure, and where to write it."""

    write: bool = Field(default=False, description="save the record",
                        json_schema_extra={"manual": PROBING_SECTION})
    name: str | None = Field(default=None, pattern=MACHINE_NAME,
                             description="save it as machines/NAME.toml, to copy to another machine; default: "
                                         "machine.toml, this machine's own",
                             json_schema_extra={"manual": PROBING_SECTION})
    set: list[Annotated[str, Field(pattern=DECLARATION)]] = Field(
        default_factory=list, description="where a scheduler command is, if femkit cannot find it: "
                                          "scheduler.commands.ROLE=PATH or scheduler.probe.ROLE=PATH",
        json_schema_extra={"manual": PROBING_SECTION})
    scheduler: str | None = Field(default=None, description="the scheduler, if femkit cannot tell it",
                                  json_schema_extra={"manual": PROBING_SECTION})

    @field_validator("name")
    @classmethod
    def _not_local(cls, name: str | None) -> str | None:
        """`local` is this machine's own record, the probe's without a name."""
        if name == LOCAL:
            flag = spelling("name", cls.model_fields["name"]).flag
            raise ValueError(f"this machine's own record, which the probe writes without {flag}")
        return name


class MachinesRequest(Model):
    """One record by name, or every record."""

    name: str | None = Field(default=None, pattern=MACHINE_NAME, description="the record to show; default: every "
                                                                            "record", json_schema_extra=ARGUMENT)


# A stage's or a job's folder, as a command names it: each request its own field.
def folder() -> Any:
    return as_path("the stage's or job's folder, by its path from where you are", "folder",
                   extra=ARGUMENT)


#: Which record a command takes where it names none: the rule every request field naming a
#: machine states in its help, written once here.
MACHINE_RULE = ("default: the run folder this machine's record names, else `local` while you keep no other "
                "record")


def machine(what: str, more: str = "", **extra: Any) -> Any:
    """The one request field naming the machine ``what`` is for, `jobs.requests.machine`, by its
    record's name: its help that and the one rule a machine is chosen by where it names none
    (`MACHINE_RULE`), then ``more``; its place in the manual the section on a machine's record."""
    return Field(default=None, pattern=MACHINE_NAME, description=f"{what}; {MACHINE_RULE}{more}",
                 json_schema_extra={"manual": MACHINE_SECTION, **extra})


def job() -> Any:
    """A job's folder, as a job command names it."""
    return as_path("the job's folder, by its path from where you are: `runs/<study>/<machine>/jobs/<job>`",
                   "folder", extra=ARGUMENT)


class LaunchRequest(Model):
    """A job's folder, and how to run it."""

    job: str = job()
    run: str | None = as_path("a run of a stage the job takes from, taken in place of that stage's newest finished "
                              "run, by its path", "folder",
                              extra={"cli": "--from", "manual": FROM_SECTION}, default=None)
    wall: str | None = Field(default=None, pattern=whole(WALL.pattern),
                             description="the job's wall for this launch alone, `[D-]HH:MM:SS`, in place of the one "
                                         "prep wrote")
    foreground: bool = Field(default=False, description="wait here until the job ends, Ctrl-C to stop it; exits 0 "
                                                        "if every stage finished, else 1",
                             json_schema_extra={"manual": FOLLOWING_SECTION})
    cold: bool = Field(default=False, description="run every stage and every set of the job anew, finished ones "
                                                  "included, with the programs prep wrote")


# ------------------------------------------------------------------ a study's stages and jobs

class StagesRequest(StudyRequest):
    """One study's stages, for one engine and one machine: the engine whose plan composes them, and
    the machine whose run folder holds their folders, which no stage is made from — femkit's own
    options, never a value of the calculation. The engine is required: every stage instance is an
    engine's translation's, so a command naming none is refused, `engine-unchosen`."""

    machine: str | None = machine("the machine the stages are prepared for", context="machine")
    engine: str | None = engine(context="engine")


class PrepRequest(StagesRequest):
    """One study's prep, for one machine and the engine that solves it: which party solves — the
    person's decision, never a value of the calculation."""


class CaseShowRequest(ProjectRequest):
    """One case in full: by its ID or a unique prefix of it; its study where that prefix names
    cases of several; and the machine whose run folder its stages are read from."""

    case: str = Field(description="the case, by its ID or a unique start of it", json_schema_extra=ARGUMENT)
    study: str | None = Field(default=None, description="the case's study, where that start matches cases of several "
                                                        "studies", json_schema_extra={"context": "study"})
    machine: str | None = machine("the machine whose run folder its stages are read from", context="machine")


class JobStatusRequest(Model):
    """A stage's or a job's folder."""

    dir: str = folder()


class JobListRequest(Model):
    """No inputs."""


class CancelRequest(Model):
    """A job's folder: the job its newest start record names."""

    job: str = job()


class DoctorRequest(Model):
    """No inputs."""


class BootstrapRequest(InitRequest):
    """config init's values, where to link the `femkit` command, whether to rebuild every environment, and whether
    to take the developer tools."""

    bin: AbsolutePath | None = Field(default=None, description="the folder of the `femkit` link, kept for later "
                                     f"runs; without it, the folder it was linked in last, else ~/{LINK_FOLDER}",
                                     json_schema_extra={"manual": EVERY_DAY_SECTION})

    clean: bool = Field(default=False, description="remove and rebuild every environment it installs; through the "
                        "install script, the control environment too",
                        json_schema_extra={"manual": ENVIRONMENTS_SECTION})
    with_dev_tools: bool = Field(default=False, description="also install every environment that has developer tools "
                                 "(`web` among them), with its tools",
                                 json_schema_extra={"manual": DEV_TOOLS_SECTION})


# ------------------------------------------------------------------ the operations these requests are for

DOCTOR = Verb("doctor", DoctorRequest, on_machine=True, effect="reads", manual="1-install.md")
ENV_BOOTSTRAP = Verb("env.bootstrap", BootstrapRequest, on_machine=True, effect="changes", manual="1-install.md")
STUDY_FLOW = Verb("study.flow", StagesRequest, on_machine=False, effect="reads", manual="7-run-a-study.md")
STUDY_PREP = Verb("study.prep", PrepRequest, on_machine=False, effect="changes", manual="5-studies-and-cases.md")
CASE_SHOW = Verb("case.show", CaseShowRequest, on_machine=False, effect="reads", manual="7-run-a-study.md")
JOB_MACHINES = Verb("job.machines", MachinesRequest, on_machine=True, effect="reads", manual="1-install.md")
JOB_PROBE = Verb("job.probe", ProbeRequest, on_machine=True, effect="changes", manual="1-install.md")
JOB_LAUNCH = Verb("job.launch", LaunchRequest, on_machine=True, effect="changes", manual="7-run-a-study.md")
JOB_STATUS = Verb("job.status", JobStatusRequest, on_machine=False, effect="reads", manual="7-run-a-study.md")
JOB_LIST = Verb("job.list", JobListRequest, on_machine=True, effect="reads", manual="7-run-a-study.md")
JOB_CANCEL = Verb("job.cancel", CancelRequest, on_machine=True, effect="changes", manual="7-run-a-study.md")
