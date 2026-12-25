"""`project.definitions`, what a script of yours reads (translation.md § 9), imported one way in
every script:

    import project.definitions as defs

Each name it holds is a name under `defs`: your definitions, `defs.<name>`; and femkit's tables,
`defs.frame`, `defs.materials`, `defs.engine` and the others, each a table of names read as a chain,
`defs.frame.side`. It holds the values of the set it is bound to, and nothing else.

femkit's program that runs a script of yours binds it to the values its stage was handed before the
script runs, by the one binding function, `femkit/programs/runners/binding.py`, which is no name of
this module. Run by hand, with this module on Python's path, it reads the values document,
`values.json`, in the folder you run in, and holds its first set.

A name it does not hold raises Python's `AttributeError`, its `name` the chain read up to the first
name not held, `frame.side`, its message naming it. A table of names is an object whose names are its
keys; a complex number is written `{"complex": [real, imaginary]}` in the document, and read as one.

Every name of its own starts and ends with two underscores, and a name so written is never read as
a definition, so none of its own hides one of yours.

Standard library only: it runs in every environment a script of yours runs in.
"""

import json as __json__
import os as __os__

#: The values document a script run by hand reads, in the folder it runs in (translation.md § 9).
__values__ = "values.json"
#: The set this module is bound to: each name under `defs` with its value; None until it is bound.
__held__ = None


class __Table__:
    """A table of names under `defs`, read as a chain: `defs.engine.groups.left.regions`."""

    __slots__ = ("__chain__", "__names__")

    def __init__(self, chain, names):
        object.__setattr__(self, "__chain__", chain)
        object.__setattr__(self, "__names__", names)

    def __getattr__(self, name):
        return __read__(self.__chain__, self.__names__, name)

    def __getitem__(self, name):
        return __read__(self.__chain__, self.__names__, name)

    def __iter__(self):
        return iter(self.__names__)

    def __len__(self):
        return len(self.__names__)

    def __dir__(self):
        return sorted(self.__names__)

    def __repr__(self):
        return f"defs.{self.__chain__}" if self.__chain__ else "defs"

    def __setattr__(self, name, value):
        raise AttributeError(f"defs.{self.__chain__}.{name} is a value femkit hands your script; it is read, "
                             f"never set", name=f"{self.__chain__}.{name}")


def __value__(chain, held):
    """A value as a script reads it: a table of names a `__Table__`, a complex number Python's, a list
    each of its values; any other as it is."""
    if isinstance(held, dict):
        if set(held) == {"complex"} and isinstance(held["complex"], list) and len(held["complex"]) == 2:
            return complex(*held["complex"])
        return __Table__(chain, held)
    if isinstance(held, list):
        return [__value__(chain, v) for v in held]
    return held


def __read__(chain, names, name):
    """The value of ``name`` in the table ``names``, reached by ``chain``; `AttributeError`, its `name`
    the chain read, where the table holds no such name, or it starts with two underscores. A key that
    is not text, such as `None`, is held as text, as the document's names are: `materials.None`."""
    name = name if isinstance(name, str) else str(name)
    read = f"{chain}.{name}" if chain else name
    if name.startswith("__") or name not in names:
        raise AttributeError(f"defs.{read} is not among the values your script was handed: it was handed only "
                             f"the names femkit found it reads", name=read)
    return __value__(read, names[name])


def __getattr__(name):
    """A name under `defs`: of the set bound, or, run by hand, of the first set of the values document
    in the folder it runs in (translation.md § 9)."""
    global __held__
    if name.startswith("__"):
        raise AttributeError(name)
    if __held__ is None:
        path = __os__.path.join(__os__.getcwd(), __values__)
        try:
            with open(path, encoding="utf-8") as f:
                sets = __json__.load(f)["sets"]
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise AttributeError(f"defs.{name} is read from {path}, which does not read: {exc}", name=name) from None
        __held__ = sets[0]["defs"] if sets else {}
    return __read__("", __held__, name)


def __dir__():
    return sorted(__held__ or ())
