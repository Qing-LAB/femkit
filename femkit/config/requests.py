"""The config domain's request models: every input its operations take, apart from the code
that runs them, so a next step can name one without importing that code (web.md § 7.2)."""

from __future__ import annotations

from femkit.core.view import Verb

from femkit.core.commandline import ARGUMENT, WORDS, contradicting
from femkit.config import settings
from femkit.core.schema import Model
from typing import Literal

from pydantic import Field, create_model, model_validator


class PathRequest(Model):
    """No inputs."""


class ShowRequest(Model):
    """No inputs."""


class ThemeRequest(Model):
    """No inputs."""


#: Each key by its name, the field `config init` takes it by — its option spelled as the key's
#: `cli` annotation says, where it says one (`--activation`).
OPTION_KEYS = {k.name: k for k in settings.keys()}
if len(OPTION_KEYS) != len(settings.keys()):  # a defect of femkit's own: two keys would be one `config init` option
    raise TypeError("config key names must be unique across sections: each is one `config init` option")

#: Each key a flag of `config init`'s and `config set`'s states empty, by that flag's field, as the
#: key's field declares it (`empty`, config.md § 3.2).
EMPTIES = {k.empty[0]: k for k in settings.keys() if k.empty is not None}


def _empty_flags() -> dict:
    """The field of each flag stating a key's list empty (`EMPTIES`), as both requests take it: what
    the flag says its help (config.md § 3.2)."""
    return {flag: (bool, Field(default=False, description=settings.empty_said(k),
                               json_schema_extra={"manual": settings.SETTINGS_SECTION}))
            for flag, k in EMPTIES.items()}


SetRequest = create_model(
    "SetRequest",
    __base__=Model,
    __doc__="One key and its new value.",
    key=(Literal[tuple(k.dotted for k in settings.keys())],    # the keys config.toml has, and no other
         Field(description="a dotted key, e.g. build.jobs",
               json_schema_extra={**ARGUMENT, "manual": settings.SETTINGS_SECTION})),
    value=(list[str], Field(default_factory=list, description="its value: one word, or one for each item of a list",
                            json_schema_extra={**WORDS, "manual": settings.SETTINGS_SECTION})),
    **_empty_flags(),
)


def _one_form(req):
    """A key's values and the flag stating it empty — `--preamble` and `--no-preamble` — contradict
    each other: a request naming both is refused by its schema, never one of them dropped
    (config.md § 3.2)."""
    both = [(k.name, flag) for flag, k in EMPTIES.items() if getattr(req, flag) and getattr(req, k.name) is not None]
    if both:
        raise ValueError(contradicting(type(req), *both[0]))
    return req


InitRequest = create_model(
    "InitRequest",
    __base__=Model,
    __validators__={"_one_form": model_validator(mode="after")(_one_form)},
    __doc__="Values for the keys config.toml lacks; a key not given may be proposed from what is measured here.",
    **{name: (k.annotation, Field(default=None, description=f"{k.dotted}: {k.description}",
                                  json_schema_extra={a: k.extras[a] for a in ("cli", "manual") if a in k.extras}
                                  or None))
       for name, k in OPTION_KEYS.items()},
    **_empty_flags(),
)


# ------------------------------------------------------------------ the operations these requests are for

CONFIG_INIT = Verb("config.init", InitRequest, on_machine=True, effect="changes", manual="1-install.md")
CONFIG_PATH = Verb("config.path", PathRequest, on_machine=True, effect="reads", manual="1-install.md")
CONFIG_SET = Verb("config.set", SetRequest, on_machine=True, effect="changes", manual="1-install.md")
CONFIG_SHOW = Verb("config.show", ShowRequest, on_machine=True, effect="reads", manual="1-install.md")
CONFIG_THEME = Verb("config.theme", ThemeRequest, on_machine=True, effect="reads", manual="1-install.md")
