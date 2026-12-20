"""The envs domain's request models: every input its operations take, apart from the code
that runs them, so a next step can name one without importing that code (web.md § 7.2)."""

from __future__ import annotations


from femkit.core.actions import Verb
from femkit.core.commandline import ARGUMENT
from femkit.core.schema import Model
from pydantic import Field

#: An argument naming environments, by their names in the definitions (core.md § 2, `choices`).
ENVIRONMENTS = {**ARGUMENT, "choices": "environments"}


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
ENVIRONMENTS_SECTION = "1-install.md#the-environments--env"
DEV_TOOLS_SECTION = "1-install.md#developer-tools----with-dev-tools"
GPU_SECTION = "1-install.md#the-gpu-checks----gpu"


class EnvListRequest(Model):
    """No inputs."""


class CleanRequest(Model):
    """One environment to remove."""

    name: str = Field(description="the environment to remove", json_schema_extra=ENVIRONMENTS)


class LogRequest(Model):
    """One environment."""

    name: str = Field(description="the environment", title="environment", json_schema_extra=ENVIRONMENTS)


class InstallRequest(Model):
    """Environments to install, named or all of them (`either`); an environment already ready is
    left alone unless `clean`."""

    names: list[str] = Field(default_factory=list, description="the environments to install",
                             json_schema_extra={**ENVIRONMENTS, "either": "all"})
    all: bool = Field(default=False, description="every default environment",
                      json_schema_extra={"manual": ENVIRONMENTS_SECTION})
    clean: bool = Field(default=False, description="remove and rebuild it, discarding its saved package list",
                        json_schema_extra={"manual": ENVIRONMENTS_SECTION})
    with_dev_tools: bool = Field(default=False, description="also install its developer tools, which a plain install "
                                 "leaves out",
                                 json_schema_extra={"doc": "envs.md § 3.7", "manual": DEV_TOOLS_SECTION})


class ValidateRequest(Model):
    """One environment to validate."""

    name: str = Field(description="the environment to check", json_schema_extra=ENVIRONMENTS)
    gpu: bool = Field(default=False, description="run the GPU checks, and the CPU checks they are compared with, "
                      "instead of the CPU checks", json_schema_extra={"manual": GPU_SECTION})


# ------------------------------------------------------------------ the operations these requests are for

ENV_CLEAN = Verb("env.clean", CleanRequest, on_machine=True, effect="removes", manual="1-install.md")
ENV_INSTALL = Verb("env.install", InstallRequest, on_machine=True, effect="changes", manual="1-install.md")
ENV_LIST = Verb("env.list", EnvListRequest, on_machine=True, effect="reads", manual="1-install.md")
ENV_LOG = Verb("env.log", LogRequest, on_machine=True, effect="reads", manual="1-install.md")
ENV_VALIDATE = Verb("env.validate", ValidateRequest, on_machine=True, effect="changes", manual="1-install.md")
