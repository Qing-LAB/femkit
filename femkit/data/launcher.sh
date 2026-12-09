#!/bin/bash
# femkit: the command `env bootstrap` writes here and links from <bin>/femkit — the folder its --bin
# names, else the one it linked in before, else its default — which activating the control
# environment puts on PATH too (docs/contracts/envs.md § 8.3). Its one filler,
# femkit/envs/control.py's launcher_text, names the checkout bootstrap ran from: femkit runs from
# that checkout, in the folder you are in, on this environment's own Python, isolated: never that
# folder on its import path, none of your Python settings, no user site-packages. It keeps your
# shell otherwise — `PATH`, loaded modules, the scheduler's commands — so femkit sees the machine it
# probes as you do, and sheds only what femkit/data/process.toml's `femkit_sheds` names; every
# process femkit starts for an environment begins clean (envs.md §§ 5, 8). It hands femkit the
# package manager bootstrap was handed, unless your shell names one already, so femkit finds the
# manager in a shell where conda's or mamba's own setup is not loaded (envs.md § 8.1). Each name
# in braces below is a placeholder the filler replaces.
checkout={checkout}
if [ ! -f "$checkout"/{entry} ]; then
    printf '%s\n' "[femkit] {gone}" >&2
    exit 2
fi
{sheds}
[ -n "${variable}" ] || export {variable}={manager}
exec {python} {flags} "$checkout"/{entry} "$@"
