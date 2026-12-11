# What scripts/install-env.sh reads of femkit's declarations (envs.md § 8), written by
# `femkit schema docs` from them; a basic test fails when it is not what they give now.

# The variable that hands femkit the manager found.
MANAGER_VARIABLE=FEMKIT_ENV_MANAGER
# The command group the script forwards to, and its verbs that change environments.
GROUP=env
CHANGING_VERBS=(clean install validate bootstrap)
# The control environment: its name with the manager, the two lists it is made from, from the
# checkout, and the paths in its prefix the script tests, writes or carries across a rebuild.
CONTROL_NAME=femkit
CONTROL_FILES=(femkit/data/channels.txt femkit/data/control.txt)
CONTROL_PYTHON=bin/python
CONTROL_STAMP=.femkit/control.sha256
CONTROL_LINK_RECORD=.femkit/control.link
CONTROL_COMMAND=bin/femkit
# How femkit is started on the control Python, as the `femkit` command starts it: these flags,
# then its entry, by its path in the checkout.
START_FLAGS=(-I)
ENTRY=femkit/__main__.py
# femkit's home, for the control lock's place: <home>/<locks>/<lock>.
HOME_VARIABLE=FEMKIT_HOME
HOME_DEFAULT=.local/share/femkit
HOME_LOCKS=locks
CONTROL_LOCK=control.lock
# The line that lists the web servers running, each of which uses the control environment.
SERVERS='femkit serve status'
# The command line's own words for a refusal and the heading of its next steps: {reason} and
# {sentence} are filled by the script; INSTEAD is the sentence of a refusal's next steps.
REFUSED='refused: {reason}'
NEXT='next -- {sentence}:'
INSTEAD=instead
# Why a question is refused or ends: no terminal to ask on, nothing typed, a no.
NO_TERMINAL='there is no terminal to ask on'
NO_ANSWER='nothing typed: no answer'
DECLINED='declined; nothing was changed'
# The manager kinds, in their order; each kind's values at its index.
KINDS=(mamba conda)
KIND_VARIABLE=(MAMBA_EXE CONDA_EXE)
KIND_ACTIVE=(CONDA_PREFIX CONDA_PREFIX)
KIND_ENVIRONMENT=(conda-meta conda-meta)
KIND_0_LISTING=('{exe}' env list)
KIND_0_CREATE=('{exe}' create -y -n '{name}' --override-channels)
KIND_0_CHANNEL=(-c 'https://conda.anaconda.org/{channel}')
KIND_0_FROM_FILE=(--file '{file}')
KIND_0_REMOVE=('{exe}' env remove -y -n '{name}')
KIND_0_CHANNELS_NAMED=()
KIND_1_LISTING=('{exe}' env list)
KIND_1_CREATE=('{exe}' create -y -n '{name}' --override-channels --no-default-packages --no-pin)
KIND_1_CHANNEL=(-c 'https://conda.anaconda.org/{channel}')
KIND_1_FROM_FILE=(--file '{file}')
KIND_1_REMOVE=('{exe}' remove --all -y -n '{name}' --override-channels)
KIND_1_CHANNELS_NAMED=(create_from_lock remove)
# The clean start every manager command begins from (envs.md § 5.1), a line each.
CLEAN_START=(
    'for exported in $(compgen -e); do'
    '  case "$exported" in'
    '    CONDA_PREFIX | CONDA_PREFIX_* | CONDA_DEFAULT_ENV | CONDA_SHLVL | CONDA_PROMPT_MODIFIER | CONDA_SUBDIR | CONDA_OVERRIDE_* | *_ROOT) unset "$exported" 2>/dev/null || true ;;'
    '    HOME | USER | LOGNAME | HOSTNAME | LANG | LC_* | TERM | TZ | TMPDIR | HTTP_PROXY | HTTPS_PROXY | NO_PROXY | ALL_PROXY | http_proxy | https_proxy | no_proxy | all_proxy | SSL_CERT_FILE | SSL_CERT_DIR | REQUESTS_CA_BUNDLE | CUDA_VISIBLE_DEVICES | OMPI_ALLOW_RUN_AS_ROOT | OMPI_ALLOW_RUN_AS_ROOT_CONFIRM | CONDARC | MAMBARC | CONDA_* | MAMBA_* | XDG_* | FEMKIT_* | MODULE* | LMOD_* | SLURM_*) ;;'
    '    *) unset "$exported" 2>/dev/null || true ;;'
    '  esac'
    'done'
    'while read -r _ _ exported; do'
    '  case "$exported" in'
    '    module) ;;'
    '    *) export -fn "$exported" ;;'
    '  esac'
    'done < <(declare -Fx)'
    'export PATH=/usr/bin:/bin'
    'export PYTHONNOUSERSITE=1'
    'export PYTHONDONTWRITEBYTECODE=1'
)
# What femkit's own process sheds of the shell it is typed in (envs.md § 5.5), a line each.
FEMKIT_SHEDS=(
    'unset LD_PRELOAD 2>/dev/null || true'
)
