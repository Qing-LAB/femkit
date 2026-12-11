#!/usr/bin/env bash
# scripts/install-env.sh: femkit's one shell program that runs on its own (docs/contracts/envs.md § 8);
# the `femkit` command's template, femkit/data/launcher.sh, is the other shell written by hand. The
# script exists because the control environment, femkit's own Python, must exist before Python can
# run. So it
#   1. finds the package manager -- every one in reach of a kind femkit has -- and proposes the
#      first; you choose, or --yes takes the proposal (§ 8.1);
#   2. finds the control environment where the manager lists it and judges the first three rules of
#      its state: `bootstrap` creates or rebuilds it, every other verb needs it built (§§ 2.4, 8.2);
#   3. hands every argument, unchanged, to `femkit env` on the control environment's Python.
# It reads nothing of femkit's but its data, scripts/install-env-data.sh, which `femkit schema docs`
# writes from femkit's declarations, and the control environment's two lists. Every flag but its own
# four is Python's, `--bin` among them: `bash scripts/install-env.sh <verb> --help`.

set -euo pipefail
# A replacement in ${text//pattern/value} is taken as it stands: bash 5.2 would otherwise put the
# pattern in place of each `&` of a path (bash before 5.2 has no such option, and does not).
shopt -u patsub_replacement 2>/dev/null || true

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
# shellcheck source=install-env-data.sh
source "$SCRIPT_DIR/install-env-data.sh"
CHANNELS_TXT="$REPO_ROOT/${CONTROL_FILES[0]}"   # the channel order, one name a line
CONTROL_TXT="$REPO_ROOT/${CONTROL_FILES[1]}"    # the control environment's packages
printf -v START '%s\n' "${CLEAN_START[@]}"     # the clean start every manager command begins from
# This script, by its absolute path in the checkout, as every line it prints names it, so the line
# pastes from any folder (envs.md § 8.2).
SELF="bash $(printf '%q' "$SCRIPT_DIR/install-env.sh")"
# The usual folders a manager is installed in, under $HOME, /opt and /usr/local (envs.md § 8.1).
ROOTS=("$HOME/miniforge3" "$HOME/miniforge" "$HOME/mambaforge" "$HOME/miniconda3" "$HOME/anaconda3" "$HOME/conda"
       /opt/miniforge3 /opt/miniforge /opt/mambaforge /opt/miniconda3 /opt/anaconda3 /opt/conda
       /usr/local/miniforge3 /usr/local/miniconda3)
# Each variable an active environment of a kind sets to its prefix (`activate.active`), once.
ACTIVE=()
for each in "${KIND_ACTIVE[@]}"; do [[ " ${ACTIVE[*]-} " == *" $each "* ]] || ACTIVE+=("$each"); done

AUTO_YES=0
DRY_RUN=0
CLEAN=0
WANT_HELP=0

usage() {
    printf "femkit's install script: sets up femkit and its environments.\n\n"
    printf 'Needs a package manager femkit knows: %s. It lists every one it\n' "${KINDS[*]}"
    printf 'finds and proposes the first: choose one, or give --yes to take it.\n'
    printf '%s=conda (a name on PATH, or a path) puts that manager first.\n' "$MANAGER_VARIABLE"
    # Each example names the script by its absolute path, as every line it prints does (envs.md § 8.2).
    printf '\nFor example:\n'
    printf '    %s\n' \
        "$SELF bootstrap           # set up this machine: everything femkit needs" \
        "$SELF bootstrap --clean   # the same, every environment rebuilt" \
        "$SELF install ngsolve --yes" \
        "$SELF validate elmer" \
        "$SELF list"
    printf '\nEvery verb and option is passed on to `femkit env`; for its own help:\n'
    printf '    %s <verb> --help\n' "$SELF"
    cat <<'EOF'

THIS SCRIPT'S OWN OPTIONS, each passed on too:
    --yes, -y    take the proposed manager, and confirm a rebuild, without asking
    --dry-run    show what would happen; create and remove nothing
    --clean      rebuild the control environment, and every default one
    --help       this text; after a verb, femkit's help for it
EOF
}

say()     { echo "[femkit] $*" >&2; }
heading() {  # heading SENTENCE: the heading of next steps, in the command line's own words
    echo "${NEXT//\{sentence\}/$1}" >&2
}
refuse()  {  # refuse REASON NEXT...: exit 2 with the commands to run instead, in the command line's own words
    local reason="$1"; shift
    say "${REFUSED//\{reason\}/$reason}"
    if (($#)); then heading "$INSTEAD"; printf '    %s\n' "$@" >&2; fi
    exit 2
}

# ------------------------------------------------------------------ the manager (§ 8.1)

ENV_MGR=""    # the manager chosen, by its full path
FOUND_BY=""   # how it was found
KIND=""       # its kind's index in KINDS
FOUND=()      # every manager found, once each: "path|how"

kind_index() {  # kind_index PATH: the index in KINDS of the kind PATH's file name is; fails for none
    local i
    for i in "${!KINDS[@]}"; do
        if [[ "${KINDS[$i]}" == "${1##*/}" ]]; then printf '%s\n' "$i"; return 0; fi
    done
    return 1
}

same_file() {  # the file a path reaches, so a manager reached two ways is listed once
    readlink -f -- "$1" 2>/dev/null || printf '%s\n' "$1"
}

add_found() {  # add_found PATH HOW
    local real entry
    real="$(same_file "$1")"
    for entry in "${FOUND[@]+"${FOUND[@]}"}"; do
        [[ "$(same_file "${entry%%|*}")" == "$real" ]] && return 0
    done
    FOUND+=("$1|$2")
}

found_at() {  # found_at PATH HOW: PATH listed where it is an executable file
    if [[ -f "$1" && -x "$1" ]]; then add_found "$1" "$2"; fi
}

find_managers() {
    # Every manager of a kind femkit has, in reach, in the order of envs.md § 8.1, the kinds in their
    # order within each: its name on PATH -- the manager loaded in this shell, by a cluster's module
    # for instance, is the one meant -- its kind's variable, which an old `conda init` may have left,
    # the root above an active environment's prefix, the usual install folders. `type -P` finds
    # files, never shell functions.
    local kind variable path root
    for kind in "${KINDS[@]}"; do
        path="$(type -P "$kind" 2>/dev/null || true)"
        if [[ -n "$path" ]]; then add_found "$path" PATH; fi
    done
    for variable in "${KIND_VARIABLE[@]}"; do
        path="${!variable:-}"
        if [[ -n "$path" ]] && kind_index "$path" >/dev/null; then found_at "$path" "$variable"; fi
    done
    for variable in "${ACTIVE[@]}"; do
        path="${!variable:-}"
        [[ -n "$path" ]] || continue
        root="${path%%/envs/*}"
        for kind in "${KINDS[@]}"; do found_at "$root/bin/$kind" "the root above $variable"; done
    done
    for root in "${ROOTS[@]}"; do
        for kind in "${KINDS[@]}"; do found_at "$root/bin/$kind" "$root"; done
    done
}

looked() {  # where the search looks, as a refusal names it
    local out="$MANAGER_VARIABLE, PATH" each
    for each in "${KIND_VARIABLE[@]}"; do out+=", $each"; done
    for each in "${ACTIVE[@]}"; do out+=", the root above $each"; done
    for each in "${ROOTS[@]}"; do out+=", $each"; done
    printf '%s' "$out"
}

show_found() {  # each manager found: numbered where femkit has its kind, else why not
    local i=0 entry path
    say "package managers found:"
    for entry in "${FOUND[@]}"; do
        path="${entry%%|*}"
        if kind_index "$path" >/dev/null; then
            i=$((i + 1))
            printf '    %s  %-10s %s   # %s\n' "$i" "${path##*/}" "$path" "${entry#*|}" >&2
        else
            printf '    -  %-10s %s   # %s; femkit has no kind for %s (it has: %s)\n' \
                "${path##*/}" "$path" "${entry#*|}" "${path##*/}" "${KINDS[*]}" >&2
        fi
    done
}

named_manager() {  # the manager variable's value: a path, or a name looked up on PATH
    local named="${!MANAGER_VARIABLE}" path
    if [[ "$named" == */* ]]; then path="$named"; else path="$(type -P "$named" 2>/dev/null || true)"; fi
    [[ -n "$path" && -f "$path" && -x "$path" ]] \
        || refuse "$MANAGER_VARIABLE=$named is not an executable file${path:+: $path}, nor a name on PATH"
    [[ "$path" == /* ]] || path="$(cd "$(dirname "$path")" && pwd -P)/$(basename "$path")"
    printf '%s\n' "$path"
}

changes_environments() {  # changes_environments VERB: VERB changes environments
    local verb
    for verb in "${CHANGING_VERBS[@]}"; do [[ "$verb" == "${1:-}" ]] && return 0; done
    return 1
}

require_manager() {
    # One manager for everything after (envs.md § 8.1). Every manager found is listed, the one
    # the manager variable names first, and the first of a kind femkit has is proposed: a verb that
    # changes environments asks on a terminal, --yes takes the proposal. One named that
    # femkit has no kind for is listed, with that reason, and never replaced silently.
    local named="" blocked="" drivable=() entry answer="" ask=0
    if [[ -n "${!MANAGER_VARIABLE:-}" ]]; then
        named="$(named_manager)"
        add_found "$named" "$MANAGER_VARIABLE"
        kind_index "$named" >/dev/null || blocked="$named"
    fi
    find_managers
    for entry in "${FOUND[@]+"${FOUND[@]}"}"; do
        if kind_index "${entry%%|*}" >/dev/null; then drivable+=("$entry"); fi
    done
    if ((${#drivable[@]} == 0)); then
        if [[ -n "$blocked" ]]; then show_found; fi
        refuse "no package manager femkit knows (${KINDS[*]}) found; looked at $(looked); on a cluster, load the manager's module in this shell first" \
            "$MANAGER_VARIABLE=/path/to/manager $SELF $TYPED"
    fi
    entry="${drivable[0]}"   # the proposal
    if [[ -n "$blocked" ]] || { ! ((AUTO_YES)) && changes_environments "${1:-}"; }; then ask=1; fi
    # The list is shown with every question, and whenever a verb that changes
    # environments had more than one to choose from; a verb that only looks says its one line.
    if ((ask)) || { changes_environments "${1:-}" && ((${#FOUND[@]} > 1)); }; then show_found; fi
    if [[ -n "$blocked" ]] && { ((AUTO_YES)) || [[ ! -t 0 ]]; }; then
        refuse "$MANAGER_VARIABLE names ${blocked##*/}, which femkit has no kind for; nothing is chosen in its place without asking" \
            "$MANAGER_VARIABLE=$(printf '%q' "${entry%%|*}") $SELF $TYPED" \
            "unset $MANAGER_VARIABLE   # then run it again, and choose"
    fi
    if ((ask)); then
        [[ -t 0 ]] || refuse "$NO_TERMINAL" "$SELF $TYPED --yes"
        read -r -p "[femkit] use which package manager? [1] " answer || refuse "$NO_ANSWER"
        answer="${answer:-1}"
        [[ "$answer" =~ ^[0-9]+$ ]] && ((answer >= 1 && answer <= ${#drivable[@]})) \
            || refuse "no manager numbered $answer; nothing was changed"
        entry="${drivable[$((answer - 1))]}"
    fi
    ENV_MGR="${entry%%|*}"; FOUND_BY="${entry#*|}"
    KIND="$(kind_index "$ENV_MGR")"
    say "package manager: $ENV_MGR   # found by $FOUND_BY"
}

# ------------------------------------------------------------------ the kind's commands (§ 3.8)

ARGV=()
command_of() {  # command_of NAME: the kind's command NAME, its {exe} and {name} filled, into ARGV
    local -n template="KIND_${KIND}_$1"
    local arg
    ARGV=()
    for arg in "${template[@]+"${template[@]}"}"; do
        arg="${arg//\{exe\}/$ENV_MGR}"
        ARGV+=("${arg//\{name\}/$CONTROL_NAME}")
    done
}

add_arguments() {  # add_arguments NAME PLACEHOLDER VALUE: the kind's arguments NAME, {PLACEHOLDER} filled, onto ARGV
    local -n added="KIND_${KIND}_$1"
    local arg
    for arg in "${added[@]+"${added[@]}"}"; do ARGV+=("${arg//\{$2\}/$3}"); done
}

add_channels() {  # each line of channels.txt, by the kind's `channel`, onto ARGV
    local channels=() channel
    mapfile -t channels < "$CHANNELS_TXT"
    for channel in "${channels[@]}"; do add_arguments CHANNEL channel "$channel"; done
}

names_channels() {  # names_channels COMMAND: the kind's COMMAND names the declared channels too
    local -n named="KIND_${KIND}_CHANNELS_NAMED"
    local each
    for each in "${named[@]+"${named[@]}"}"; do [[ "$each" == "$1" ]] && return 0; done
    return 1
}

clean() {  # clean COMMAND...: COMMAND run from the clean start, in a shell of its own (envs.md § 5.1)
    ( eval "$START"; exec "$@" )
}

# ------------------------------------------------------------------ the control environment (§§ 2.4, 8.2)

CONTROL=""   # its prefix, as the manager lists it; none while it lists none

locate_control() {
    # Where the manager keeps the control environment, by its name (envs.md § 3.1): the last word of
    # the one row of the kind's plain listing whose first word is the name. Two are refused, naming both.
    local listed row words=() found=()
    command_of LISTING
    listed="$(clean "${ARGV[@]}")" || refuse "the manager does not list its environments: \`${ARGV[*]}\` failed"
    while IFS= read -r row; do
        read -r -a words <<< "$row"
        if ((${#words[@]})) && [[ "${words[0]}" == "$CONTROL_NAME" ]]; then found+=("${words[-1]}"); fi
    done <<< "$listed"
    if ((${#found[@]} > 1)); then
        refuse "the manager lists two environments named $CONTROL_NAME: ${found[*]}; remove one with the manager"
    fi
    CONTROL="${found[0]-}"
}

control_digest() {  # the SHA-256 of channels.txt then control.txt, as femkit's catalogue.control_digest
    cat "$CHANNELS_TXT" "$CONTROL_TXT" | sha256sum | cut -d' ' -f1
}

control_state() {
    # The first three rules of femkit/data/states/control.toml, in its order, judged here by file
    # tests before femkit's Python can be trusted to import; nothing once they pass, where the last
    # two, about the `femkit` command, are Python's (envs.md § 2.4).
    if [[ -z "$CONTROL" || ! -e "$CONTROL" ]]; then echo absent
    elif [[ ! -d "$CONTROL/${KIND_ENVIRONMENT[$KIND]}" || ! -x "$CONTROL/$CONTROL_PYTHON"
            || ! -f "$CONTROL/$CONTROL_STAMP" ]]; then echo broken
    elif [[ "$(cat "$CONTROL/$CONTROL_STAMP")" != "$(control_digest)" ]]; then echo outdated
    fi
}

LOCK_FILE=""
hold_alone() {
    # The core's lock on the subject `control`, <home>/<locks>/control.lock, held alone on fd 9 from
    # before a removal until the create after it has written its stamp; refused at once while
    # another holds it -- a femkit that runs from the control environment holds it shared
    # (envs.md § 8.2; core.md § 5). The home is femkit's home rule's: its variable -- an empty one
    # unset, `~` expanded, a relative one refused -- else its default under the home folder.
    local home="${!HOME_VARIABLE:-}"
    if [[ -z "$home" ]]; then home="$HOME/$HOME_DEFAULT"; fi
    if [[ "$home" == "~" || "$home" == "~/"* ]]; then home="$HOME${home#\~}"; fi
    [[ "$home" == /* ]] || refuse "femkit's home must be an absolute path, not $home" "export $HOME_VARIABLE=/absolute/path"
    LOCK_FILE="$home/$HOME_LOCKS/$CONTROL_LOCK"
    mkdir -p "$(dirname "$LOCK_FILE")"
    exec 9>>"$LOCK_FILE"
    flock -x -n 9 || refuse "a running femkit uses the control environment, such as the page's server; it holds $LOCK_FILE, and nothing was changed" \
        "$SERVERS" "$SELF $TYPED   # once it has ended"
}

release() {  # the lock let go, its file closed
    flock -u 9
    exec 9>&-
}

ASIDE=""   # where the `femkit` command and its link's record wait, copied whole, while the prefix is rebuilt
CARRIED=("$CONTROL_COMMAND" "$CONTROL_LINK_RECORD")   # each by its path in the prefix

carry_aside() {  # the `femkit` command and its link's record copied whole out of the prefix, before a removal
    local path
    ASIDE="$(mktemp -d)"
    for path in "${CARRIED[@]}"; do
        if [[ -f "$CONTROL/$path" ]]; then mkdir -p "$ASIDE/$(dirname "$path")"; cp -p "$CONTROL/$path" "$ASIDE/$path"; fi
    done
}

carry_back() {  # each file carried aside put back whole into the new prefix, under its name there by one rename
    local path
    [[ -n "$ASIDE" ]] || return 0
    for path in "${CARRIED[@]}"; do
        if [[ -f "$ASIDE/$path" ]]; then
            mkdir -p "$CONTROL/$(dirname "$path")"
            cp -p "$ASIDE/$path" "$CONTROL/$path.tmp"
            mv "$CONTROL/$path.tmp" "$CONTROL/$path"
        fi
    done
    rm -rf "${ASIDE:?}"
    ASIDE=""
}

create_control() {
    # The kind's `create` by the name, a channel for each line of channels.txt, its `from_file` for
    # control.txt; then, in the prefix the manager then lists, the `femkit` command and its link's
    # record carried across a removal, and the stamp, written last. Neither file is written here:
    # envs/control.py is their one writer (envs.md § 8.3); the script copies them aside and back.
    say "creating the control environment $CONTROL_NAME, where ${ENV_MGR##*/} keeps environments, from ${CONTROL_FILES[1]}"
    command_of CREATE
    add_channels
    add_arguments FROM_FILE file "$CONTROL_TXT"
    clean "${ARGV[@]}" || { say "creating the control environment failed"; exit 1; }
    locate_control
    [[ -n "$CONTROL" ]] || { say "the manager made $CONTROL_NAME and does not list it"; exit 1; }
    local stamp="$CONTROL/$CONTROL_STAMP" digest
    carry_back
    digest="$(control_digest)" || { say "could not hash channels.txt and control.txt; no stamp written"; exit 1; }
    mkdir -p "$(dirname "$stamp")"
    printf '%s\n' "$digest" > "$stamp.tmp"
    mv "$stamp.tmp" "$stamp"
}

CONTROL_REMOVED=0
AGAIN=""  # what recreates the control environment: the person's own command, as typed
rebuild_failed() {  # on exit after the files were carried aside and before the create finished
    [[ -z "$ASIDE" ]] || rm -rf "${ASIDE:?}"   # the files carried aside: bootstrap writes them again
    ((CONTROL_REMOVED)) || return 0
    say "THE CONTROL ENVIRONMENT WAS REMOVED AND THE REBUILD FAILED; there is no $CONTROL_NAME now."
    heading "recreate it"
    echo "    $AGAIN" >&2
}

recreate_control() {
    local answer=""
    AGAIN="$SELF $TYPED"
    say "rebuilding the control environment at $CONTROL; if the create after the removal fails, run:"
    echo "    $AGAIN" >&2
    if ((! AUTO_YES)); then
        [[ -t 0 ]] || refuse "$NO_TERMINAL" "$AGAIN --yes"
        read -r -p "[femkit] remove and rebuild the control environment at $CONTROL? [y/N] " answer || refuse "$NO_ANSWER"
        case "$answer" in y|Y|yes) ;; *) refuse "$DECLINED" ;; esac
    fi
    hold_alone
    trap rebuild_failed EXIT
    carry_aside
    command_of REMOVE
    if names_channels remove; then add_channels; fi
    clean "${ARGV[@]}" || { say "removing the control environment failed"; exit 1; }
    CONTROL_REMOVED=1
    create_control
    CONTROL_REMOVED=0
    trap - EXIT
    release
}

# ------------------------------------------------------------------ the forward (§§ 5.5, 8.2)

forward() {
    # femkit started as the `femkit` command starts it, never through `<manager> run`, which would
    # stand between Python and the terminal it asks on: on the control environment's own Python, by
    # the flags and the entry the command starts it by (START_FLAGS, ENTRY), the shell kept but what
    # femkit's own process sheds, the manager found handed to it.
    local line
    for line in "${FEMKIT_SHEDS[@]+"${FEMKIT_SHEDS[@]}"}"; do eval "$line"; done
    export "$MANAGER_VARIABLE=$ENV_MGR"
    exec "$CONTROL/$CONTROL_PYTHON" "${START_FLAGS[@]}" "$REPO_ROOT/$ENTRY" "$GROUP" "$@"
}

# ------------------------------------------------------------------ main (§ 8.2)

for arg in "$@"; do
    case "$arg" in
        --yes|-y)  AUTO_YES=1 ;;
        --dry-run) DRY_RUN=1 ;;
        --clean)   CLEAN=1 ;;
        --help)    WANT_HELP=1 ;;
    esac
done

if [[ $# -eq 0 ]]; then
    printf 'No verb given. First-time install on a fresh machine?\n    %s bootstrap\n\n' "$SELF" >&2
    usage >&2
    exit 2
fi
if [[ "$1" == --help ]]; then usage; exit 0; fi
# Only looking needs no consent, and never performs --clean's removal.
if ((DRY_RUN || WANT_HELP)); then AUTO_YES=1; CLEAN=0; fi
# The command as typed, each argument quoted, so every line that repeats it pastes (envs.md § 8.2).
printf -v TYPED '%q ' "$@"
TYPED="${TYPED% }"

require_manager "$@"
locate_control
state="$(control_state)"
if [[ "$1" == bootstrap ]]; then
    if [[ -n "$state" ]]; then say "control environment $CONTROL_NAME: $state   # ${CONTROL:-the manager lists none}"
    else say "control environment $CONTROL_NAME: $CONTROL"; fi
    if [[ -n "$state" ]] && ((WANT_HELP)); then
        usage; exit 0   # femkit's own help needs the control environment; this one does not
    fi
    if [[ -n "$state" ]] && ((DRY_RUN)); then
        refuse "--dry-run needs the control environment, which is $state; run bootstrap without --dry-run to make it" \
            "$SELF bootstrap"
    fi
    # A broken control environment is rebuilt like an outdated one, never by --clean, which also
    # rebuilds every default environment.
    case "$state" in
        absent)          create_control ;;
        broken|outdated) recreate_control ;;
        *)               if ((CLEAN)); then recreate_control; fi ;;
    esac
elif [[ -n "$state" ]]; then
    refuse "the control environment $CONTROL_NAME is $state${CONTROL:+: $CONTROL}" "$SELF bootstrap"
fi
forward "$@"
