# Core — the building blocks every package uses

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** the public API of `femkit/core/`: what each building block
offers, its exact signature, and the rules a caller follows. The operation
types in `core/operations.py` are governed by [`api.md`](api.md).

## The short version

| rule | § |
|---|---|
| Every concern below has **one** implementation, here; no other package writes files, starts processes, takes locks or loads declared files its own way | all |
| Every declared file is a **`Model`**; one loader turns any failure into a `DefinitionError` with file, key path and reason | 2 |
| Every write is **atomic**: a reader sees the old file or the new one | 4 |
| A mutating operation holds a **non-blocking lock** on its subject; a second is refused, never queued | 5 |
| A multi-step operation is an **append-only event log** folded for progress and resume; one atomic write, made last, commits it | 6 |
| A **state machine** is one closed table: ordered observation rules ending in `otherwise`, and the actions each state allows | 7 |
| Every external command starts through **`process`**: `run` for a command waited for, the one `Child` block for one femkit reads, stops or leaves running | 8 |
| A refusal is one of seven **`Refusal`** types (exit 2); any other exception is a defect or an unavailable system (exit 1) | 9 |
| A dimensional value is an **exact rational** in its dimension's canonical unit, read by one grammar from a unit table that is data | 11 |

The core imports the standard library and declared third-party libraries
only — never a domain, a surface, a solver or a scheduler. Importing any core
module reads no file, probes nothing and starts nothing.

## 1. Modules

| module | offers | § |
|---|---|---|
| `dirs` | femkit's home, `FEMKIT_HOME`, and each folder derived from it; the checkout femkit runs from and its install script; and how femkit starts its own Python programs | 3 |
| `homerule` | the schema of the home's rule, `home.toml` — `HomeRule` — and its one load, `load(root)`: what `dirs` reads it by, and the catalogue for `schema check` | 3 |
| `clock` | how femkit writes a moment: UTC, ISO 8601, to the second — in every record, event log and server log line, and a study's kept values, their `date_created` ([`models.md`](models.md) § 3); and the one moment for a name, `moment_name`: UTC to the microsecond, `%Y%m%dT%H%M%S.%fZ`, safe in any file system — an operation's folder, a trash entry, a demo's `replaced/<moment>/` — each taken when its step runs, never held by a plan ([`api.md`](api.md) § 3); standard library only by design, as the supervisor and a program inside an environment write moments too | 6 |
| `paths` | `inside(path, root)`: the one test that a path resolves within a prefix or tree; `nearest_existing(path)`: where a place not made yet would be made | 3 |
| `schema` | `Model`, the loader, `DefinitionError` and each `Problem` in plain words with what would be right, the placeholder grammar; a field's help, and a template held to it; the one reading of what a name most likely meant, `nearest` and `meant` — "did you mean `x`?" | 2 |
| `persist` | every write: atomic files and streams, appends, copies, removal, a new folder written whole, a folder emptied or replaced whole, an archive unpacked; TOML and JSON reads and writes; a TOML text's keys with the comments above them | 4 |
| `locks` | `subject_lock`, and the grammar of a subject's name | 5 |
| `eventlog` | `EventLog`, its file's name, the record kinds, the step outcomes, and its fold | 6 |
| `states` | `StateTable`, a machine's table as data; `Binding`, what code gives it; `load`; `Machine`, `Rule`, `Allowed`; the bindings femkit's start hands down, `provide` and `bindings` | 7 |
| `process` | `run`, `ProcessResult`, `tail` (a log's last lines), the `Child` block, `start_detached`, `end`, `signal`, a process's `Identity` and `identify`, the one stop grace | 8 |
| `errors` | `Refusal` and its seven kinds | 9 |
| `issues` | `Issue` | 10 |
| `units` | the unit table's schema, `Quantity`, `Units`: one grammar for a quantity, a unit and an expression of named quantities; conversion; and, beside it, the grammar of a formula of a value varying in space, `Units.formula` (with T) | 11, 11.1 |
| `text` | how a value, a path (from `~`), a count (`1 step`, `16 steps`), a length of time (`3 min 05 s`), a table, a finding and a "next" block are shown; a sentence of femkit's own filled with its values, `said` (§ 2.1) | [`api.md`](api.md) § 4.4 |
| `markdown` | `headings(text)`: a Markdown document's headings and their link anchors, by GitHub's rule — read by a formulation's section check, the document viewer and a field's own section of the manual (`schema.section`), so a section named in data or on a field and its anchor agree; `plain(text, link)`: a Markdown text as one line of plain text, each link as `link` writes it — an importer's citation ([`materials.md`](materials.md) § 7) | [`web.md`](web.md) § 2.3 |
| `view` | the one vocabulary of what a person may read and do: `Help`, `Action`, `Field`, `Table` — every next step an `Action`; a help's place in the manual, `Chapter`, read from a field's own `manual` by `explained` alone; and `Verb`, an operation's name with its request model and its manual chapter, one per name, and the verbs femkit's start hands down, `provide` and `verb` ([`api.md`](api.md) §§ 2, 6) | [`web.md`](web.md) § 7 |
| `commandline` | the one mapping between a request's fields and a command's arguments, both ways: the command line parses by it, and an `Action` is written as a command by it; two fields given together that contradict each other, said as the person types them (`contradicting`); and the command line's own declaration, `commandline.toml` — its own options and words — by its model, `CommandLine`, read once (`declared()`) | [`api.md`](api.md) §§ 4.1, 4.2, 4.4 |
| `operations` | `Context`, `Plan`, `Step`, `Result`, `Outcome`, `Observer`, `operation`, `run_steps`; an operation's address and its folder | [`api.md`](api.md), § 6 |

## 2. Schema — `core/schema.py`

```python
class Model(pydantic.BaseModel):          # extra="forbid", frozen=True
    ...

def load_text(text: str, model: type[M], file: Path | str, context: dict | None = None) -> M
                                                        # TOML text, as a file named `file` holds it: the one reader,
                                                        # every number read exactly (§ 11)
def load_toml(path: Path, model: type[M], context: dict | None = None) -> M
                                                        # persist.read_text, then load_text; no file is a problem too
def validate(model: type[M], data: Any, file: Path | str, context: dict | None = None) -> M
def problems(model, data, errors) -> list[Problem]       # pydantic's errors as a person reads them, at their keys
def not_toml(text, exc) -> Problem                      # why a text is not TOML, plainly, at its line
class Problem(tuple):                                   # (path, reason), what every reader unpacks; and what would
    path: str; reason: str; right: str | None; choices: tuple[str, ...]   # be right there, as the file writes it;
    line: int | None                                    # the line, where the reader knows it: a text not TOML
def refuse(model: str, problems: list[tuple[location, reason]]) -> None
                                                        # in a model validator: every cross-reference problem at once
def field_extras(field: FieldInfo) -> dict              # a field's annotations, its Annotated type's included
def alternatives(annotation) -> list                    # what it may hold, through Annotated, Optional, unions
def classes(annotation), keys_of(annotation), values_of(annotation), items_of(annotation), closed(annotation)
                                                        # its models; a table's keys, values; a list's items; a Literal's texts
def optional(annotation) -> bool                        # whether it allows None, through Annotated and unions
def described(field, ctx=None) -> str                  # its help: its description, `: one of` its closed values,
                                                        # and a declaration's names under `ctx` (`choices`) —
                                                        # never a chapter of the manual, never its `doc`
def help_text(sentence, values=(), *, unit=None) -> str
                                                        # the one builder of a help: `described`'s, and a
                                                        # declared key's — its sentence, `, in` and its unit
def pointer(manual) -> str                              # `(manual: 6 · Materials)`: the chapter by its title —
                                                        # what ends a command's help and heads a file's comments
def chapter(file) -> str                                # its title, read from docs/manual/<file>'s first
                                                        # heading; the file's name where the manual lacks it,
                                                        # a test holding every declared chapter to one it has
def section(file, anchor) -> str | None                 # that chapter's heading whose anchor is `anchor`, as
                                                        # written: a field's own place in the manual; none
                                                        # where the chapter has no such section
def provide(declaration, names) -> None                 # what gives a declaration's names now, for a field's
                                                        # `choices`: `names(ctx)`, asked under the context
def choices(field, ctx) -> tuple[str, list[str]] | None # those names under `ctx`'s definitions, named in its
                                                        # help and refusal (definitions.md § 2.2); asked
                                                        # without a context, a defect
def help_findings(text, model, declared=lambda path: None, manual=None) -> list[HelpFinding]
                                                        # where a template of a file `model` reads breaks the rule
                                                        # that the comment above each key is its help, and that
                                                        # its head names `manual`, its chapter of the manual
class HelpFinding: line: int | None, key: str, problem: str   # its line from 1 (None: the text), its key path, why
def field_named(cls, key) -> tuple[str, FieldInfo] | None   # the field a file writes as `key`, alias or name
def key_path(loc) -> str                                # a problem's place: `builds[1].options`, in a file or a request,
                                                        # a key TOML quotes quoted: `axes."mesh:fine:size"`
def problem_path(model, loc) -> str                     # a validation error's place as the file writes it: the
                                                        # keys alone, pydantic's own marks left out
def matching(pattern, **field), whole(pattern) -> str   # a text field its pattern holds whole; the pattern tied to both ends
def references(instance) -> Iterator[tuple[location, type, name, held]]   # every name its `ref` fields hold;
                                                        # held: `key`, `value` or `item` — how the location holds it
Number = int | Decimal                                  # a number of a person's file, strict, exact as written
Measure[V]                                              # `{value, unit}`: V a Number or a list of them
Measured = Measure[Number] | Number | str               # a quantity field: the table, a plain number, a definition's name
QUANTITIES: dict[kind, QuantityKind]                    # each `quantity` kind: QuantityKind(reads, cites, dimension, sentence)
DIMENSIONS: dict[kind, dimension]                         # the kinds with a fixed one; LENGTH, a length's
def as_quantity(description, kind="any", *, extra=None, **field) -> Field   # a field written as a quantity of `kind`
def as_reference(description, target, *, extra=None, **field) -> Field   # a field naming `target`'s objects (`ref`)

class DefinitionError(Refusal):           # .file: str, .problems: list[Problem]
```

- **One home per field.** A field's type, default, allowed values and
  description are written once, on its model, with `pydantic.Field(...,
  description=...)`. Help text, `docs/reference/` and the web form read that
  description; nothing restates it. A field's **help** is what `described`
  makes of it, one text: its description; then, when its value — or a table's
  values, or else its keys — is a closed list, `: one of` and each allowed
  value in backticks, joined by `, `; and nothing more. An element's
  `family`, described as "the element family", has the help "the element
  family: one of \`lagrange\`, \`nedelec\`". A description therefore never
  lists the allowed values itself, a table's allowed keys among them — a
  `Literal` key does. A value is a closed list when every
  alternative it allows is a `Literal`'s: a number or `unlimited` is not.
  `help_text` is the one builder of a help: `described` makes a field's with
  it, and each `declared` (below) a declared key's — its sentence, then `, in`
  and its unit.
- **The manual's chapter, once for the command or the file.** Where the person
  reads more is said once, as `pointer` writes it, `(manual: <chapter>)`,
  never after each key or option: at the end of a command's help, the chapter
  its verb names ([`api.md`](api.md) §§ 2, 4); and at the head of a file
  femkit ships or writes with each key under its help, the chapter its kind
  declares — a part kind's in the layout ([`projects.md`](projects.md) §§ 4,
  7), the settings file's. A test holds every such chapter to one the manual
  has ([`../README.md`](../README.md) § 3.1).
- **A field's own place in the manual, chosen for the person.** The page
  shows one help at a time, and its help of a field or a key, `Help`, links
  the manual only where the manual explains that field beyond its sentence:
  the field states it, `manual`, a chapter and the section in it by its
  anchor, `6-materials.md#several-datasets-in-one-property` — chosen field by
  field, with the person (2026-12-02), never derived from anything else — and
  the link opens the chapter at that section ([`web.md`](web.md) § 7.1). A
  field with none says its sentence alone. A test holds every field's
  `manual` to a section the manual has, so a link never goes stale; a
  settings key's request field, in `config init`, `config set` and
  `bootstrap`, carries its key's.
- **`doc` is the developer's.** A field's `doc` annotation names the
  contract's section where the field is defined, for whoever reads the code;
  no text a person reads cites it — a help, a template's comment, a message,
  the reference pages ([`definitions.md`](definitions.md) § 2.3) — none
  cites the plan, and it decides nothing a person sees. A test reads it,
  holding each `doc` to a section the repository has.
- **A template's comment above a key is that text**
  ([`projects.md`](projects.md) § 7). `persist.key_comments` reads a
  template's keys with the comments above them (§ 4), and `help_findings`
  holds them to the schema — given a template's text, the model of the file it
  is (the settings file's `UserConfig`, a part kind's schema) and the chapter
  of the manual its kind declares, one finding for each key the schema names
  whose comment is not its help, each key the schema does not allow, each
  table the schema names that has no header of its own or holds keys it names
  inline, and each key of a table the text writes that it neither sets nor
  shows commented out; and one for the text when its head, `persist.head`
  (§ 4), does not name that chapter. A key whose name the person chooses is
  not compared. `declared(path)` gives the help of a key a declaration outside the
  schema states — a formulation's parameter, the property list's property
  ([`web.md`](web.md) § 8.3) — and None for every other key; one test holds
  every template file to it, each part of every project template and the
  settings file's (`tests/basic/test_templates.py`).
- **Extra facts on a field** go in `json_schema_extra` under these names only:
  `unset` (what an unset optional key means, [`config.md`](config.md) § 3),
  `ask` (the question `config init` asks for a setting while it is unset,
  [`config.md`](config.md) § 3.2), `beside` (what is measured here and shown
  beside that question) and `propose` (what `config init` proposes a setting
  from) — each the name of one measurement, [`config.md`](config.md) § 3.1,
  `cli` (how the command line spells it, [`api.md`](api.md) § 4.1: `argument`;
  `words`, an argument whose words may begin with `-` — `config set`'s value;
  or an option's own spelling where the field's name cannot be it, `--from` —
  and a setting's, which its `config init` option takes, `--activation`),
  `hidden` (a request field femkit itself fills and the person never types —
  `job launch`'s `--in-sequence` and `--in-job`, which the walk of a job's
  sequence writes — left out of every help and every form, the command line
  still taking it, [`api.md`](api.md) § 4.1),
  `roles` (what a job's resource is to the jobs domain — shared with a job's
  members, read only with a scheduler, the queue — [`jobs.md`](jobs.md)
  § 2), `empty` (a list setting's flag that states it empty, and what it says
  — `no_preamble` — read by `config init`'s and `config set`'s requests and
  their steps, [`config.md`](config.md) § 3.2), `path` (a field that names a folder or a file, which a step for another
  machine gives by its path from the project's folder, [`workflow.md`](workflow.md) § 7),
  `placeholders` (the names a templated field accepts, § 2.1), `ref` (the type of
  object a field refers to by name, read by both the cross-reference check and
  the project graph, [`models.md`](models.md) § 11.2; made with
  `as_reference`), `quantity` (a value written as a quantity, § 11, made with
  `as_quantity`, `QUANTITIES` the one table of the kinds — what each reads,
  its fixed dimension and its sentence — that the loaders, the cases, the
  forms' units and the reference pages read), `doc` (where the field is defined: a document and its
  section, so a description holds its sentence and nothing else — the
  developer's, above), `manual` (where the manual explains the field beyond
  its sentence: a chapter and its section's anchor — the person's, above), `context`
  (the page's context a request field takes — `project`, `study`,
  `engine` or `target`, [`web.md`](web.md) § 8.1), `for` (the one type of its object
  a field belongs to, when the others never hold it), `stated` (a field a
  file may leave out while it is being written, which `project check` asks for
  and `study prep` requires — what a material's dataset rests on,
  [`materials.md`](materials.md) § 3), `choices` (the declaration whose names
  a field takes, read when a help or a refusal is built — `importers`,
  `environments`, `templates`, `meshers`, `engines`; `provide` and `choices`
  above, [`api.md`](api.md) § 6), `upload` (a request field whose value
  arrives as a streamed body — at plan the file's description, at apply the
  same with the stream beside it, [`api.md`](api.md) § 2.3) and `line` (a
  key of a shipped file the install script reads without a TOML parser,
  [`envs.md`](envs.md) § 7: `load_text` holds the file's text to it — the
  key at the start of a line of its table, `key = value`, that line alone
  holding its whole value, each inline table on it writing its keys `k = v`
  in the order its model declares them; on a table the file writes under a
  header of its own, each of its keys so — and refuses the file at the key
  otherwise, so no file the script would read wrong or skip loads). A file named by `ref = "file"` is a file of a folder part;
  `upload` is the one name for what a request receives — never a third
  meaning of "file".
- **A pattern holds the whole value.** A text field with a pattern — a name,
  a digest, an ID — is made with `matching`, and a form's pattern with
  `whole`: pydantic and JSON Schema search inside a value, so a name's pattern
  left open would take `../outside`, a path out of its folder.
- **One reading of an annotation.** Every walk of a schema — the command
  line's spelling, the object types, the graph, the fragments — reads a
  field's annotation through `alternatives` and the functions beside it, and
  finds a field by the key a file writes with `field_named`.
- **`ref`** on a text or a list of texts names the type its values refer to; on
  a table it is `{"key": type, "value": type}`, either part optional. A type may
  offer alternatives, `group:outer_boundary|group:interface`; a group's place
  is one of the names `femkit/data/geometry/kinds.toml` declares
  ([`geometry.md`](geometry.md) § 7). The type `file` names a file in a folder part's own
  folder, by its path from it, which the door reads ([`projects.md`](projects.md) § 6). `references` walks a
  loaded file's fields and yields every name with its location, its type and
  how the location holds it — a table's key, a text value, a list's item; the
  domain that owns the file says which names exist.
- **One TOML reader.** `load_text` reads every declared file's text — a
  definition, a setting, a record, a project's part — and `load_toml` is
  `persist.read_text` then `load_text`: a text that is not TOML, a file that is
  not UTF-8 and a file that is not there are each a `DefinitionError` at the
  file, like a field's problem. Why a text is not TOML is said in plain words
  at its line (`not_toml`, the line the problem's own, `Problem.line`, said
  once): tomllib's errors each read as a sentence — "a quoted text is not
  closed before the line ends" — a key or table set
  twice at that key, with both its lines — "`side` is set twice (lines 23 and
  27)" — and tomllib's own words kept, after the line, only where no sentence
  fits.
- **Every load is exact**: each TOML float is read from its decimal text as a
  `Decimal` (`persist.exact_number`), never a binary float, so a model's
  numbers enter a case ID exactly (§ 11).
- **Loading fails whole.** Every field problem in a file is reported at once,
  each as `(key path, reason)`; the key path is the one the file writes
  (`problem_path`): dots and `[index]`, e.g. `builds[1].options.NETGEN_DIR`,
  a key TOML quotes quoted, and none of pydantic's own marks — a validator's
  kind, the member of a union it tried, `[key]` — so the problems of a
  union's members at one key are one problem there, their reasons joined. Cross-reference problems (next point) are
  checked once every field is valid, and are then reported together.
- **Each problem in plain words, with what would be right** (`problems`;
  [`models.md`](models.md) § 13). A problem's reason is a sentence for a
  person, never pydantic's words, and a `Problem` carries what would be right
  at its key as a finding does (§ 10): an unknown key is one problem at it —
  "`szie` is no key here; did you mean `size`?" — its choices the keys its
  table may still take, the closest first, and a required key it most nearly
  spells is not said missing besides; a value outside a closed list says so,
  its choices those values, the closest first, or its `right` the one value
  when there is one; a value of the wrong kind says what it should be — a
  whole number, a text in quotes, a table — each member of a union what it
  takes; a missing key is said at its table — "`solver` is missing". Built
  once, here, every declared file gets it: each part kind, each definition,
  the settings file.
- **Cross-references** (a build's source, a registered engine) are checked by
  a model validator, which raises them together with `refuse`; outside facts a
  validator needs, such as the registered engine IDs or the unit table, arrive
  in `context`, never from a global.

### 2.1 Placeholders

```python
@dataclass(frozen=True)
class Placeholder: name: str; optional: bool; argument: str | None; span: tuple[int, int]; key: str
def parsed(text: str) -> list[Placeholder]           # the grammar's one reader
def placeholders(text: str) -> list[tuple[str, str | None]]
def check_placeholders(text: str, allowed: frozenset[str]) -> str            # none optional
def templated(*names: str) -> type                    # a sentence's type: each placeholder one of names, alone
def check_arguments(arguments: list[str], allowed: frozenset[str]) -> list[str]  # `{name?}` alone in one
def render(text: str, values: dict[str, str]) -> str  # keys: "name" or "name:argument"
def render_arguments(arguments: list[str], values: dict[str, str | None]) -> list[str]
```

One grammar everywhere, here alone: `{name}`, `{name:argument}`, and, in an
argument list, `{name?}`. Each templated field declares which names it accepts
and validates with `check_placeholders`, or `check_arguments` for an argument
list; `docs/reference/` lists them per field. A sentence femkit says of its
own, in a table of its words — the command line's, a stage's, a held
folder's — is typed `templated(*names)`, which declares and checks both, each
placeholder a name alone, filled by `text.said`. A name the field does not
accept fails at load, and so does `{name?}` anywhere but alone in an
argument of an argument list. Rendered, such an argument is left out when
its value is absent — a geometry script's `MESH`, given only when its
contract declares a mesh ([`workflow.md`](workflow.md) § 2.1); any other
placeholder without a value is a defect where the values were made.

## 3. Directories — `core/dirs.py`

```python
HOME_RULE = "home.toml"     # in femkit/data/: the variable, its default, each folder's place — the one
                            # file this module and the install script read (config.md § 2)
def rule() -> HomeRule      # that file, loaded by its model through the one TOML reader (core/homerule.py's
                            # `load`, `schema.load_toml`), from the checkout when first asked, never at import
def home() -> Path          # FEMKIT_HOME — an empty value unset — else the default under the home
                            # folder, ~/.local/share/femkit: the one root
def folders() -> dict[str, Path]   # each folder of the home by its name, from home.toml: config, locks,
                            # cache, state, run — read by every function below and by `config path`
def config_dir() -> Path    # home()/config
def locks_dir() -> Path     # home()/locks: subject locks and package locks (§ 5; envs.md § 4.3)
def cache_dir() -> Path     # home()/cache
def state_dir() -> Path     # home()/state
def runtime_dir() -> Path   # home()/run/<host>; made private by persist.private_dir
def folder_from(variable, value, what) -> Path   # a folder a variable names: `~` expanded, a relative one
                                                 # refused, naming the variable (config.md § 2) — the
                                                 # install script's rule too
def host() -> str           # this machine's name: it keys the runtime folder, and is the identity of a
                            # machine without a scheduler (jobs.md § 9.1) — the one host name femkit reads
CONTROL = "control"                     # the control environment's name, and its lock's subject (§ 5)
COMMAND = "femkit"                      # the command a person types, as the install script writes and links it
def checkout() -> Path                  # the checkout femkit runs from; it is never installed (envs.md § 7)
def definitions() -> Path               # its shipped definitions, checkout()/femkit/data: what
                                        # Context.from_process fills a context with (api.md § 2.4)
def install_script() -> Path            # the install script by its absolute path in the checkout: what every
                                        # step naming it prints, so it pastes from any folder (envs.md § 7)
def femkit_argv(python, module, *arguments) -> list[str]   # femkit's own Python program: the module run with -P
def femkit_env(start) -> dict[str, str]  # its environment: the clean start `start` (envs.md § 4.4) with the
                                         # checkout alone as PYTHONPATH — the door's one addition (§ 8)
def home_source() -> tuple[Path, str]   # the home, and what chose it: FEMKIT_HOME, or `default`
def home_step(label) -> Action          # `export FEMKIT_HOME=PATH`, the folder to fill: the one step that
                                        # names the home's variable — a socket path too long (web.md § 4)
```

**One root, every folder derived from it** ([`config.md`](config.md) § 2;
[ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md)): each
folder is `home()` and its place in `home.toml`, so no folder of femkit's is
chosen apart from the others and no two can disagree about which home they
are in. The `femkit` link is the install script's, outside the home, and
`dirs` names no folder of it ([`envs.md`](envs.md) § 7); where an environment
lies is the package manager's, asked by its name ([`envs.md`](envs.md) § 1):
no folder of `dirs` holds one. The web server's supervisor imports this module
([`web.md`](web.md) § 4), so it imports only the standard library and the
core's errors at its top — what it needs of `view` to offer a refusal's next
step it imports where that refusal is made, and the home's model, with the
one TOML reader, where the rule is first read. `schema check` loads the same
file by the same model, under its context's definitions, so a home rule that
does not load is refused there at its key, never first met by a command.

`core/paths.py` holds the one test that a path lies within another — a compiler
within a prefix, a test's directory within a build tree — and the one walk to the
nearest existing parent of a place not made yet:

```python
def inside(path, root) -> bool          # resolves to root or below it; nothing, or an empty path, is not inside
def nearest_existing(path) -> Path | None   # path or its nearest existing parent: whose disk, whose permissions
```

`FEMKIT_HOME` is read from the environment on every call. No other module
reads it or builds a path of the home.

## 4. Persistence — `core/persist.py`

**Every file femkit writes is read back by one reader**, `read_record(file,
model)` — absent, read, or why it does not read — never a second, and states
its shape (`schema`): one stating none, or a shape its model does not read,
is there and does not read, saying the shape it reads (§ 2) — never
converted into it. The environments'
records (`manifest.json`, `checks.json`, `summary.json`, `spec.json`) and the
jobs domain's gain theirs with the environments' unification and the parked
jobs fixes (plan § 4, J).

**A netCDF file of the one store** — a study's kept definitions, a case's
observables, what an output translator gives ([`models.md`](models.md) § 3)
— is read back by the same `read_record`, the one door for netCDF in the
control process: a file named `.nc` (`persist.NETCDF`) is read through
netCDF4, without xarray, as one model describes it — its global attributes,
and each variable's dimensions, attributes and values, each value a plain
number of its stored type, a complex one by netCDF4's complex convention —
its `schema` attribute held to its model as a record's `schema` is; one that
is no netCDF, or states another shape, is there and does not read. A netCDF
file the person brings as a field's data ([`models.md`](models.md) § 3) is
read by the same door, by a model whose shape is the CF conventions' alone —
a variable with its `units`, each of its dimensions a coordinate variable
with its own — since it states no `schema` of femkit's; it is the one file
`read_record` reads that femkit did not write (not built, plan § 4, T). Every
call into the netCDF-C library in the control process holds one
process-wide lock, `persist.NETCDF_LOCK`, so two threads of one process —
the web server's, which read there — are never inside it at once. That two
threads inside it at once crash the process is not measured in femkit: the
lock rests on a note of the person's earlier tool. Its
one writer is the store's, `engines/person/values.py`, inside the
environment that computed the values, through xarray, in a process of its
own with one thread, so it holds no lock ([`framework.md`](framework.md)
§ 5).

```python
def atomic_write_text(path: Path, text: str) -> Path   # temp file in the same directory, fsync, rename
def write_json(path: Path, data: Any) -> Path          # atomic; sorted keys, two-space indent, final newline
def json_text(data) -> str                             # the text write_json writes, for a file among others
def canonical_sha256(data) -> str                      # the one digest of a value: its canonical JSON — keys sorted,
                                                       # no whitespace, UTF-8 — a case's ID, a fingerprint, a plan's
def digest(data: bytes | str) -> str                    # the one SHA-256 of bytes or text in memory (text as UTF-8);
                                                       # canonical_sha256 and sha256 rest on it
def toml_text(data: dict) -> str                       # the text write_toml writes, for a file of a folder written whole
def write_toml(path: Path, data: dict) -> Path         # atomic
def write_stream(path, source, accept=None, *, replace=True) -> bool
                                                        # a stream — a file object, or blocks of bytes — written
                                                        # whole, or not at all: in place only when accept takes
                                                        # the written file (an upload's digest); replace=False
                                                        # never over anything there, a FileExistsError
def copy_file(source, path) -> Path                    # atomic, as write_stream
def append_text(path, text) -> None                    # a log's lines added at its end, flushed and fsynced:
                                                        # the one appender, an event log's records too
def touch(path) -> Path                                # made empty if absent; its time now
def remove(path) -> None                               # a file, or a folder with all it holds; absent is no error
def make_folder(path) -> Path                          # a folder, with the folders above it; there already is no error
def read_text(path) -> str | None                      # a file's text as its bytes hold it; None when no file is there
def read_bytes(path) -> bytes | None                   # a file's bytes; None when no file is there
def sha256(path) -> str | None                         # the one digest of a file, read in blocks — a download
                                                        # may be large; None when no file is there
def empty_folder(path) -> Path                         # an empty folder, whatever was there
def copy_tree(source, path, only=None, *, beside=None, into=False) -> Path
                                                        # a folder copied to a place not there yet: copied beside
                                                        # it and renamed in, whole — an interrupted copy leaves nothing;
                                                        # `only`: just these files, by their POSIX paths from source;
                                                        # `beside`: files written with them, {POSIX path: bytes} (a
                                                        # demo's record); `into`: into a folder there already, each
                                                        # file over what is there, as copy_file writes it — the one
                                                        # copy of a template's files: `project new`'s, a demo placed
                                                        # and replaced (projects.md § 7)
def write_folder(path, files) -> Path                  # a new folder holding files, {POSIX path: bytes}, at a place
                                                        # not there yet: written beside it and renamed in, whole
def move(source, path, *, replace=True) -> Path        # a file or a folder renamed to path: one rename on one
                                                        # file system, never a copy; replace=False never over
                                                        # anything there — a project renamed, moved to the
                                                        # trash or restored (projects.md § 7); a move between
                                                        # file systems refused, `Refused` · `cross-device`,
                                                        # found by its plan, `one_rename(source, path)`
def read_stream(path) -> Iterator[bytes]               # a file's bytes in blocks, never whole, opened without
                                                        # following a link
def zip_stream(entries, cut=None) -> Iterator[bytes]   # a zip's bytes made as its files are read, written nowhere:
                                                        # each entry stored, not compressed, every one ZIP64, so its
                                                        # exact length, `zip_size(entries)`, is known from names and
                                                        # sizes alone — what a plan shows and a download's
                                                        # Content-Length; entries (POSIX path in the zip, source
                                                        # path and its size as measured, or a link's target, stored
                                                        # as a link); a source shorter when read than measured
                                                        # ends it there, `PlanStale` · `changed-since`; one longer
                                                        # sent cut at its measured size, so the length stays
                                                        # exact, and handed to cut(source, measured)
def replace_folder(fresh, path) -> None                # fresh takes path's place whole: old moved aside, fresh
                                                        # renamed in, old removed — never a half of either
def unpack_single(archive, path) -> bool               # a gzipped tar's one top folder becomes path, whole
def link(path, target) -> Path                         # a symbolic link at path to target, a path from the link's
                                                        # folder, made beside it and renamed in whole — a share
                                                        # placed by its fixed name (jobs.md § 2)
BARE                                                   # a key TOML writes bare; any other it quotes — what a key path
                                                       # (§ 2), an address and a template's keys read
def plain_value(text) -> Any                           # a TOML inline value as a person types it, as plain Python
def json_value(text) -> Any                            # a JSON text, as plain Python: a file read through the door,
                                                       # a server's answer, a program's arguments, a request an
                                                       # address carries
def read_json(path: Path) -> Any
def read_record(file, model) -> Read                   # a file femkit wrote: absent, read by its model, or why
                                                       # not — no UTF-8 text, no JSON, another shape — JSON,
                                                       # or a file of the one store, `.nc` (NETCDF)
NETCDF_LOCK                                            # held around every call into the netCDF-C library
def read_document(path, empty="") -> TOMLDocument     # a TOML file to edit, its comments and order kept
def exact_number(text) -> Decimal | float              # a TOML float's text as the exact decimal it states
def number_text(value: Fraction) -> str | None         # an exact number's decimal text, which exact_number reads back
def toml_document(text) -> TOMLDocument                # a TOML text as read_document reads a file — the door's
                                                       # text a person typed, never parsed elsewhere
def write_document(path, doc) -> Path                  # atomic
def document_has(doc, key) -> bool; document_set(doc, key, value)
                                                       # a key not there yet: directly under the line showing it
def key_comments(text) -> list[KeyComment]             # every key and table header a TOML text writes or shows
                                                       # commented out, with the comment lines directly above it
class KeyComment: path, line, header, shown, value, comment
def head(text) -> str                                  # the comment lines a TOML text opens with, read as a key's
                                                       # are: a template's prose, which names its chapter
def key_line(text, key) -> int | None                 # the line, from 1, a TOML text writes a key path at, or the
                                                       # nearest key or table along it that it writes (§ 10)
def commented_text(data, comment, prose="") -> str    # the inverse of key_comments: the text of a file a person
                                                       # reads as their own, each key under its help; a `Shown`
                                                       # value commented out — the one writer of such a file
def document_text(doc, key) -> str                     # an entry's text as its file holds it: a table as its own document
def inline_text(value) -> str                          # a plain value as TOML text on one line
def private_dir(path: Path, *, make=True) -> Path   # 0700; refused when another account could enter it or
                                                   # replace it; make=False only refuses — what a plan checks
def open_private(path: Path, mode: str) -> IO   # 0600 from its first byte, never through a link;
                                                # "a" appends, "w" truncates, "x" creates exclusively
```

`config.toml` keeps its comments, its order and its layout through every edit
`config set` makes — read as a document, changed key by key, and written whole
and atomically; a key not there yet goes directly under the line that shows it
commented out, so it stands under its help ([`config.md`](config.md) § 3.2); no
command edits a project's files ([`projects.md`](projects.md) § 7). tomlkit
inserts a key at a place only through its own `Container._insert_at`, held to
it by tomlkit's version range in `control.txt` and a test.

`key_comments` is the one reader of a template's help
([`projects.md`](projects.md) § 7): for each key, its path from the text's
root, its line, whether it is a table header, whether it is shown commented
out, its value, and the comment lines directly above it with no blank line
between that are no key, read without their `#` and joined by single spaces. A
comment line that reads as a TOML key or table header is a key shown, on one
line; a shown header heads the shown keys after it until a key is set; a
statement's value may span lines. `head` reads the prose a text opens with
the same way: the comment lines before its first blank line, each without its
`#`, joined by single spaces — none where they stand directly above a key,
whose help they are.

`atomic_write_text` and `write_json` take `private=True` for a file only this
account may read (a pidfile). `private_dir` makes each folder it creates
`0700`, and refuses a folder above it through which another account could
replace what is inside: one owned by another account (root aside), or one
writable by others and not sticky (`/tmp` is sticky) — a group's write counts
unless the group is this account's own private group, as a `002` umask makes
every folder.

- Every file femkit writes goes through these. Parent directories are created.
- A file whose appearance means "done" (a manifest, `prepared.json`) is
  written **last**, by one of these calls: that write is the commit point. The
  install script's control stamp follows the same rule in bash
  ([`envs.md`](envs.md) § 7.2).
- Appending — a log's lines, an event log's records (§ 6) — is the one
  non-atomic write; each append is flushed and fsynced before it returns.
- Every read of a file femkit declares or writes goes through these too:
  `read_text`, `read_bytes`, `read_json`, `sha256`.

## 5. Locks — `core/locks.py`

```python
@contextmanager
def subject_lock(subject: str, *, shared: bool = False) -> Iterator[None]    # raises Busy
def is_held(subject: str) -> bool       # held alone by another process: something else is changing it
def require_free(subject: str) -> None  # raises Busy while anyone holds it, shared or alone; takes nothing
def held_fd(subject: str) -> int        # the descriptor this process holds it on, to hand to a process it starts
def adopt(fd: int, by: str | None = None, next: Iterable[dict] = ()) -> None   # each next step as its Action's JSON
                                        # a handed lock: its file now names the receiver, and what ends its hold
def holders() -> dict[str, int]         # subject -> pid, from the kernel's lock table (/proc/locks): the
                                        # process that took the lock, which after a handover is not the holder
```

- **A lock can be handed over**: a process started with the descriptor
  (`process.start_detached(keep_fds=...)`) holds it too, so it stays held for
  as long as either runs — how `serve start` leaves its lock with the
  supervisor it detaches ([`web.md`](web.md) § 4).

- **Every lock stays in its home, and its promise holds within that home.**
  Subject locks lie in the home's `<locks>` ([`config.md`](config.md) § 2):
  a lock holds off its own home's commands alone, and no lock lies in a place
  every home shares — femkit has one user, and invents no concurrency between
  homes. What a home shares with the person's is kept safe by what a second
  home never does: **a second home — a test, the manual's tool, a trial by
  hand — never installs into, delivers into, cleans or rebuilds the person's
  environments, and never writes the person's projects root.** It reads the
  person's environments and runs in them, and the engine tier's `env
  validate`, on the person's word, records its check results in each prefix
  exactly as it does for the person ([`testing.md`](testing.md) § 2.1). Every
  other contract's promise that a lock keeps something safe — the control
  environment under a running femkit, the `web` environment under a running
  server, a project or the library under a writer — is this one, within one
  home.
- A non-blocking `flock` on `<locks>/<subject>.lock` (a *subject lock*;
  the solved package lists beside it are *package locks*,
  [`envs.md`](envs.md) § 4.3), held for the `with` block. The kernel releases
  it however the process ends, so there is no stale lock to detect.
- **Alone or shared.** What changes a subject holds its lock alone; what only
  uses it holds it shared — any number of users at once, and none while
  something holds it alone. A running web server holds the `web`
  environment's lock shared, so the environment is never removed under it
  ([`web.md`](web.md) § 4). `is_held` answers whether something holds it
  alone — is changing it; `require_free` refuses while anyone holds it.
- `Busy` means **another** process holds it. The process that holds it reads
  its own subject as not busy: `is_held` and `require_free` leave its own hold
  out, so what it observes under its own lock reads as it would under none.
- A subject is a stable name — `env-ngsolve`, `machine-Sol`, `server-<host>-8000`,
  `project-<name>` with each `/` of the project's name a `.` (the projects domain's one such function, `names.flat`, which a trash entry's name uses too),
  `job-<the first 16 hexadecimal digits of the SHA-256 of a folder's resolved
  path>` for a calculation folder, wherever it lies ([`jobs.md`](jobs.md) § 5), and
  `control` (the control environment, which the install script takes alone to
  create or remove it and shared while femkit runs from it, in bash with
  `flock`, [`envs.md`](envs.md) § 7.3) —
  of letters, digits, `.`, `_` and `-`, starting with a letter or a digit
  (`locks.SUBJECT`): its lock file and its operations' folder are called by it,
  and a name outside the grammar is a defect where it is made. The operation
  declares it ([`api.md`](api.md) § 2); the operation runner, not the
  operation, takes the lock — and releases it when the operation's apply asks
  ([`api.md`](api.md) § 3). One exception: the run door writes a job's word
  into a run once, whichever operation reads the run, and takes its
  calculation folder's lock for that write alone, saying a lock held rather
  than waiting ([`jobs.md`](jobs.md) § 5.1).
- The file holds one line per holder — the holder's process, by its identity
  (§ 8), what it is, and the commands that end its hold — only so `Busy` can
  name the live ones and offer those commands as its next steps; nothing is
  decided from its content. A holder alone rewrites the file; a shared holder
  adds its line.

## 6. Event logs — `core/eventlog.py`

```python
FILE = "events.jsonl"                                  # in its operation directory; nothing else names it
StepOutcome = Literal["done", "failed", "killed"]      # how a step ends; OUTCOMES lists them

class EventLog:
    @classmethod
    def of(cls, folder: Path, now=clock.now) -> EventLog  # the log of the operation in folder; its moments from now
    def append(self, kind: str, **fields) -> None     # one JSON line, by persist.append_text: flushed and fsynced
    def events(self) -> list[dict]                     # every complete line, read by persist; a torn last line is ignored

def fold(events: list[dict]) -> LogState
class LogState(Model):
    operation: str | None          # the operation that wrote it, as its start record names it
    basis: dict                    # the facts its plan rested on, as its start record holds them
    started: bool
    ended: bool                    # an operation-end record exists
    outcome: str | None            # its outcome: done | failed
    steps: tuple[StepState, ...]   # each step: its ID, its outcome or `running`, its log — what a surface shows
    running: str | None            # the step running while the run goes on; none once it ended or its
                                   # writer is gone — what the page's progress says, streamed as it changes
    finished_steps: tuple[str, ...]   # step IDs with step-end outcome done, in order
    failed_step: str | None
    interrupted: bool              # started, not ended, and the process that started it no longer runs —
                                   # by its identity (§ 8), never its ID alone

class OperationAddress:            # in core/operations.py: `<subject>/<time>`, how a surface names a run
    @classmethod
    def at(cls, subject, moment) -> OperationAddress   # its time: `clock.moment_name`, `%Y%m%dT%H%M%S.%fZ`
    @classmethod
    def parse(cls, subject, time) -> OperationAddress | None   # None where either breaks its grammar
    def folder(self) -> Path
```

An **operation directory** is `<state>/operations/<subject>/<time>/` for an
operation on one subject, or `<state>/operations/<operation>/<time>/` for one
on none or on several — `project demos` placing two demos, `study prep`
writing a project's stages — so its name never names one of its subjects as
if it were the only one; its start record names every subject. It holds the
event log and each step's log; nothing else names this path. An operation
whose apply runs each subject apart (`env install ngsolve elmer`, one
install for each environment) runs each as an operation on that subject,
with its own directory, and its result names each on its row.

Record kinds, each with `time` (`core/clock.py`, from the operation's
context): `operation-start` (operation, request, subjects, basis — the facts
its plan was made from — and process, its identity),
`step-start` (step), `step-log` (step, log: the running step's log, as it reports it to the observer — the runner wraps every apply's observer to record it), `step-end` (step, outcome, log), `operation-end`
(outcome), and `cut` (file, measured): a file that grew after the plan
measured it, sent cut at that size in the file an outcome is — written by
`Operation.stream` while the file is made, after the operation's end
([`api.md`](api.md) § 2.3). A step outcome outside `StepOutcome` is a defect of the step. Progress, the failed step, interruption and what a resume may skip
are folds over the log; nothing else records them. An operation's result
becomes visible only through its commit write (§ 4), never through the log.

## 7. State machines — `core/states.py`

A state machine says what state a subject is in and what may be done in each
state. Decided by the person: the machine itself is data, one table per machine,
and code gives it only its facts. Every machine observed from facts is built so,
its table in `femkit/data/states/` and its facts and predicates in its domain
(an install's steps are a fold over its event log instead, § 6):

| table | subject | facts and predicates | contract |
|---|---|---|---|
| `part.toml` | a part of a project | `projects/state.py` | [`projects.md`](projects.md) § 8 |
| `environment.toml` | an engine or tool environment | `envs/state.py` | [`envs.md`](envs.md) § 3 |
| `control.toml` | the control environment | `envs/control.py`; the install script holds the same rules in bash, held equal by a test | [`envs.md`](envs.md) § 7.2 |
| `server.toml` | a web server | `server/state.py` | [`web.md`](web.md) § 4 |
| `record.toml` | a record of this machine | `jobs/record.py` | [`jobs.md`](jobs.md) § 9.3 |
| `run.toml` | a run of a calculation folder, a stage's among them | `jobs/runs.py` | [`jobs.md`](jobs.md) § 5.2 |
| `calculation.toml` | a calculation folder, past its own states its newest run's — today declaring a run's states again, `past` with the parked fixes (plan § 4, J) | `jobs/folders.py` | [`jobs.md`](jobs.md) § 5.5 |
| `stage.toml` | a stage of a case's pipeline, past its own states its calculation folder's | `workflow/state.py` | [`workflow.md`](workflow.md) § 6 |
| `project_folder.toml` | a project folder: `held` while a job runs in it, past that a demo's states for a folder under `demos/`, else `free` — its actions every project's row carries, its refusals every move's and upload's, its tasks `project demos`' | `projects/state.py` | [`projects.md`](projects.md) § 7 |
| `demo.toml` | a demo in the projects root | `projects/demos.py` | [`projects.md`](projects.md) § 7 |

```text
femkit/data/states/<machine>.toml      one machine, declared:
  label             what a person calls its subject where a report lists it beside subjects of other
                    kinds — doctor's row (envs.md § 6.1), a finding's `label` (§ 10); optional
  heading           the heading the next steps its subjects' states allow stand under, where a
                    report lists them together — a study's stages', the parts' (workflow.md § 7);
                    optional
  [states]          its states, in order, each with the sentence saying when it is observed; a
                    state's name is `[a-z][a-z0-9_]*`, as every name a condition uses (`states.NAME`)
  [[rules]]         in order: `state`, and `when`, the condition on the machine's named facts that
                    gives it — names joined by `and`, `or`, `not` and parentheses; the last rule's
                    `when` is `otherwise`, and only its — or, in its place:
  past              another machine, by its file's stem: where none of the rules holds, the
                    subject is in that machine's state, observed over the facts the binding hands
                    it, with that machine's actions and words; nothing of it declared here again
                    (a stage, past its own states, is its calculation folder's)
  [tasks]           a machine's own tasks, each with its sentence — what its code does to the
                    subject, said in a plan and an outcome, no state's action, never a next
                    step, each `{name}` in it the value the subject gives (`Binding.values`), as
                    a refusal's (`Machine.said(task, facts)`): a plan's step that is one of them
                    reads its sentence there, never in code — and, optionally, `when`, its guard
                    over the binding's facts: the task is done only where it holds (a stage's,
                    workflow.md § 6; a server's steps, web.md § 4)
  [does]            for a machine with `[tasks]`: each of its states and, for a machine `past`
                    another, each state of the tables down the `past` chain — every one named,
                    a name two tables of the chain share refused — with the tasks its code does
                    there, an empty list where it does none, and code refuses, naming the state
                    (`Machine.does(state, facts)`, each task's guard applied; `Machine.idle(state)`
                    where the table lists none, and code refuses); each key and task checked at
                    load
  [shows]           for a machine whose subject the page draws as a block — a part, a stage, a
                    calculation folder and its run — each state's block word, one of the
                    vocabulary's closed list (web.md § 7.6)
  [actions.<state>] each action the state allows, by its name; an empty table: none. An action has
                    `describe`, and `operation`, a registered operation by its name — its verb looked
                    up by that name only as its next step is built (`view.verb`) — with `request`,
                    its values — a text that is one placeholder alone, `{name}`, is the value the
                    subject gives it, and a key the subject leaves unset is left out — and `fills`,
                    the fields of its request it asks of the person before it runs, each its
                    field's whole fill, one the request does not require left unset at will —
                    its choices the field's declaration's, or, where the binding narrows them
                    for the subject (`Binding.choices`), the names its facts give (`study
                    prep`'s `engine`: the engines that can solve the study); or `shell`, a
                    line that is no operation (the control environment's install script), each
                    `{name}` in it the value the subject gives under that name (`Binding.values`:
                    an orphan environment's folder); or
                    neither: the request is allowed and asks nothing of a person, never offered
                    as a next step — what is done there is the machine's `[does]` — save where the
                    row says its operation is its subject's (`subject = true`: a launch folder's
                    maker's, read from `maker.json`). What code does in a state is never an action:
                    it is a task
  [next_from.<state>] `subject = "<name>"`: a state whose next steps are another subject's, which
                    the binding hands by that name (`Binding.subjects`; a waiting stage's: the
                    stage it waits on, `source`), in place of its actions — never beside them
  [refuses.<state>] a state's own words for what it does not allow: `code`, the refusal's code,
                    kebab-case, and `describe`, its sentence, each `{name}` in it the value the
                    subject gives under that name (`Binding.values`), as a shell line's;
                    optionally `kind`, `busy` where the state is another process holding the
                    subject's lock (§ 9), else `refused`, and `subject`, what the refusal is
                    about where not the subject's own name — one placeholder alone, a value the
                    subject gives (a changed file, a run); every action the state does not allow
                    is refused with them (`Machine.require`), its next steps the state's; a
                    state with none refuses with `not-allowed`, naming the state. No code writes
                    a state's refusal by hand. A state down the `past` chain is refused in
                    the words of the table it is of
```

```python
class StateTable(Model)                    # the schema of a machine's file
@dataclass(frozen=True)
class Binding(Generic[F]):                 # what code gives a machine:
    machine: str                           #   its name, its file's stem
    predicates: Mapping[str, Callable[[F], bool]]   # each fact a condition may name, over the facts
    values: Mapping[str, Callable[[F], Any]]        # each value a request takes from the subject, read
                                                    # from its facts
    choices: Mapping[str, Callable[[F], Sequence[str] | None]]   # for a field a row fills, the names
                                                    # it may take for the subject, read from its facts,
                                                    # narrower than its declaration's; None: not narrowed
    reads: frozenset[str]                           # each state code reads by name, `m.states.ready`, anywhere
    acts: frozenset[str]                            # each action code reads by name; checked at load
    tasks: frozenset[str]                           # each of the machine's own `[tasks]` code does by name;
                                                    # checked at load
    subjects: Mapping[str, Callable[[F], Any]]      # each other subject `[next_from]` names, from the facts
    drawn: bool                                     # its subject is drawn as a block: `[shows]` required
    past: Binding | None                            # for a machine `past` another: that machine's binding,
    hands: Callable[[F], Any] | None                #   and the facts it hands it — both or neither
def provide(bindings: Iterable[Binding]) -> None   # every binding of femkit's — each module of the registry's
                                           # MACHINES' — handed at femkit's start (api.md § 6)
def bindings() -> list[Binding]            # those handed: what `schema check` loads every table bound to, one to
                                           # one; asked before the start, a defect
def load(path: Path, binding: Binding[F]) -> Machine[F, Enum]   # the one loader: the table bound;
                                           # its states an enumeration of texts, named after the machine
class Machine:                             # observe(facts) -> state — its own, or past it the other
                                           # machine's; own(state) -> whether it is its own; allowed(state);
                                           # next(state, facts) -> each next step; word(state) -> its block
                                           # word; refusal(state, facts, name, action, label) -> the
                                           # refusal it says to what it does not allow, `[refuses]`'s or
                                           # `not-allowed`; require(state, action, facts, name, label) ->
                                           # the action, or that refusal raised; said(task, facts) -> its
                                           # task's sentence; label, heading -> its table's words
```

- **Facts** are gathered by one function per machine, in its domain module,
  which reads durable things — directories, records, event logs, a scheduler's
  answer, file hashes — into named values. Nothing else is code: a condition
  is written over those names in one small grammar, read by `core/states.py`.
- **Closed and total**, checked when the machine loads, each refusal a
  `DefinitionError` at its key path: the last rule is the otherwise and only it;
  every state is produced by some rule; every state has an action row (possibly
  empty); a condition stays inside its grammar and names only the facts the
  binding names; a request names only values the subject gives; every state
  and every action the binding's code reads is declared; a
  machine `past` another names the machine its binding hands its facts to
  (`Binding.past`), one that loads bound to that binding, and is not itself
  named `past` by it — the binding naming the other's, so no machine is found
  by its name in what happens to be imported; a refusal is a state's, its code kebab-case,
  its sentence naming only values the subject gives, its `subject` one of them alone; a task's
  sentence names only values the subject gives; a binding whose subject is
  drawn as a block says so (`Binding.drawn`), and its table's `[shows]` gives
  every state one word of the vocabulary's list — a table of a subject not
  drawn has none. The catalogue loads each
  table by its own rules (`definitions.md` § 2); `schema check` checks that
  every action names a registered operation whose request has each field the
  row fills and asks, and loads every table femkit ships bound to its binding
  — every binding femkit's start handed (`bindings()`, [`api.md`](api.md)
  § 6), tables and bindings one to one: a table no binding is of, or a
  binding of no table, refused — so a table lacking a fact or a state the code
  reads is refused there, never first met while the code runs; a domain's
  `load` checks the rest it gives, once per invocation
  (`catalogue.machine(ctx, binding)`), naming no verb until a next step is
  built.
- **A state is the loaded enumeration's member.** Code that acts on a state
  compares it with the member of the machine it observed by, `state is
  m.states.ready`, `m` from the same invocation — never with a state's name
  as text — and its binding lists each state it so reads (`reads`); a result
  holds the state's name, a text, as its JSON does.
- **Never stored.** No module writes a state label to disk; every state is
  observed from the facts, each time.
- **One source of "next".** Refusals, findings, `doctor` and every next step
  read the machine's allowed actions; no message writes a remedy by hand.
- **One machine per subject**: the subject is the thing whose state it is — an
  environment, the server, a part of a project, a calculation folder, a run,
  a stage — a solve's and an observe's among them, T.
  A count over subjects — a project's parts, a study's cases — is a summary,
  never a machine.
- `schema docs` renders each machine into `docs/reference/`, so its contract and
  its declaration cannot drift. Not built yet: today it renders the table's
  schema, not each machine (plan § 7).

## 8. Processes — `core/process.py`

```python
def run(argv: Sequence[str], *, env: Mapping[str, str] | None = None,
        cwd: Path | None = None, timeout: float | None = None,
        log: Path | None = None) -> ProcessResult

@dataclass(frozen=True)
class ProcessResult:
    argv: tuple[str, ...]
    returncode: int | None       # None: did not finish (timeout)
    stdout: str                  # whole stdout when captured; the log's last 40 lines otherwise
    stderr: str                  # empty when logged (stderr goes into the log)
    log: Path | None
    timed_out: bool
    ok: bool                     # returncode == 0

def tail(path: Path, lines: int) -> list[str]   # a log's last lines, read from its end: a build log may be large
```

- An argument vector, never a shell string; `stdin` is closed.
- `env=None` passes the current environment; otherwise exactly the mapping
  given. Callers build environments from declared data; nobody edits
  `PATH` or library paths by hand — the one fixed `PATH` is the confinement's
  system part, under the manager's activation ([`envs.md`](envs.md) § 4.4).
- With `log`, stdout and stderr go together to that file (for builds and
  checks); without it, both are captured whole (for short answers a reader
  parses). `run` opens its log itself, with the standard library alone: a
  check program running inside an environment imports `process`, and nothing
  else of femkit's ([`framework.md`](framework.md) § 1), so `process` cannot
  import `persist`, whose TOML library the environment does not hold.
- Each command runs in its own process group. A timeout or an interrupt stops
  the whole group (`SIGTERM`, then `SIGKILL` after `GRACE`, 5 s — the one grace for
  every process femkit stops).
- A non-zero exit is a result, not an exception; the caller decides.
- **One block owns a child.** Every process femkit starts and then waits for,
  reads or stops — a command `run` waits for, the web server's child under its
  supervisor ([`web.md`](web.md) § 4), a run started on this machine
  ([`jobs.md`](jobs.md) § 5) — is a `Child`, started in a session of its own
  — but a run waited on, which stays in its launch's process group so Ctrl-C
  and a sequence's stop reach it (`own_group=False`), and is stopped alone, by
  the same escalation — with `stdin` closed, its output to a file, to the caller as it comes, or
  discarded — a file opened by the block itself, with the standard library,
  readable by its owner alone, never through a link, and begun empty, since a
  reader parses it. `run` is a `Child` waited for with its timeout, capturing
  standard output and error apart when it has no log; `start_detached`
  is a `Child` not waited for, reaped later. Stopping a process femkit stops
  itself is one escalation with one grace everywhere: `SIGTERM` to the whole
  process group, then `SIGKILL` after `GRACE`. A run launched earlier is never
  escalated: it gets one signal, which its run script's handler answers
  ([`jobs.md`](jobs.md) § 5.4) — `signal`. How femkit starts one of its own
  Python programs is `dirs.femkit_argv` and `dirs.femkit_env`: the clean start
  every process for an environment begins from, which the envs domain's one
  door gives (`envs/start.py`, [`envs.md`](envs.md) § 4.4), with femkit's
  checkout alone as its `PYTHONPATH` — the door's one addition for femkit's
  own code, never a filter of its own ([`envs.md`](envs.md) § 7).

  ```python
  @dataclass(frozen=True)
  class Identity:
      pid: int
      start: int                   # the process's start time, in clock ticks since boot
      boot: str                    # the kernel's boot ID
      def alive(self) -> bool      # a process with this pid and start time runs now, on this boot, as this account

  class Child:
      identity: Identity
      @classmethod
      def start(cls, argv, *, env=None, cwd=None, keep_fds=(), output: Path | Literal["pipe"] | None = None,
                own_group: bool = True) -> Child
      def chunks(self) -> Iterator[bytes]          # its output as it comes, when started with output="pipe"
      def poll(self) -> int | None
      def wait(self, timeout: float | None = None) -> int | None   # its exit status; None: still running
      def stop(self, grace: float = GRACE) -> int  # SIGTERM to its group, SIGKILL after grace; its exit status
                                                   # (a status is the signal's number negated when a signal
                                                   # ended it, -9 for SIGKILL, as ProcessResult's)

  def identify(pid: int) -> Identity | None        # None: no such process of this account
  def start_detached(argv, *, env=None, cwd=None, keep_fds=(), log=None) -> Identity
  def end(identity: Identity, *, grace: float = GRACE, group: bool = False) -> bool
                                                   # a process this command did not start that femkit stops
                                                   # itself — a web server started earlier: the same
                                                   # escalation, to its group with group=True; only if alive();
                                                   # False when it was not running
  def signal(identity: Identity, sig: int, *, group: bool = False) -> bool
                                                   # one signal, never escalated — a run launched earlier,
                                                   # ended by its own handler; only if alive(); False when it
                                                   # was not running
  ```

  A process is identified by its ID and start time on this boot, never by its
  ID alone: a signal goes only to an `Identity` that is `alive()`, and a group
  is signalled only through its leader's `Identity`, which a run's session
  leader is. A child that must not outlive its parent sets `PR_SET_PDEATHSIG`
  and checks `getppid` after, which `Child` does not do — the child that needs
  it sets it itself (`web.md` § 4).

## 9. Errors — `core/errors.py`

```python
class Refusal(Exception):        # refused before acting: exit 2
    code: str                    # which refusal of its kind; without one of its own, its kind's: `plan-stale`
    subject: str | None          # what it is about: a setting, an environment, a file, an address
    next: tuple[Action, ...]     # what a person may do instead (core/view.py)
    issues: tuple[Issue, ...]    # the findings it rests on, each surface showing them before its sentence,
                                 # as the earlier tool's refusal carries what it found

class DefinitionError(Refusal)   # a declared file does not load (§ 2); defined in core/schema.py
class Refused(Refusal)           # a state does not allow the action (§ 7)
class Unstated(Refusal)          # something the work needs is not stated, and femkit never guesses it
class Busy(Refusal)              # the subject's lock is held (§ 5)
class ConsentDeclined(Refusal)   # the person said no, or no terminal and no --yes
class PlanStale(Refusal)         # the state changed between plan and apply (api.md § 3)
class UsageError(Refusal)        # a request that does not validate (api.md § 4.1)
```

Every refusal is one of these kinds, never a bare `Refusal` — a narrower class a
domain keeps for itself is answered as the kind it is of; the kind tells a
surface or a script what sort of problem it is, its code and subject which one
and about what — as a finding's do (§ 10) — and its next steps say what to do,
wherever there is something to do instead: a request its schema refuses as a
whole — two of its options contradicting each other, said by
`commandline.contradicting`, or a value the request as a whole refuses —
names no field to give again, so it says why and offers none
([`api.md`](api.md) § 4.1).
A script, a surface or a test tells two refusals apart by kind, code and
subject, never by their wording. Every refusal names its code and subject. `Unstated` is the missing statement [`framework.md`](framework.md) § 4
refuses: a setting, the package manager, a scheduler's kind or command. A
request naming what does not exist is a `UsageError`; one making what exists
already is `Refused`, as the state of the thing it names does not allow it.

A finding a person should act on but that does not stop the operation is an
`Issue` in the result (§ 10), not an exception. Which findings refuse and which
are issues is [`framework.md`](framework.md) § 4: a missing statement, or one
that contradicts the record, refuses; what a machine record says of a request is a warning. Any exception that is not a
`Refusal` is a defect or an unavailable system: the surface reports it with
the operation's log path and exits 1.

## 10. Issues — `core/issues.py`

```python
class Issue(Model):
    severity: Literal["error", "warning", "info"]
    code: str                    # stable, kebab-case, e.g. "preamble-unset"; another is refused when made
    subject: str                 # what it is about: an environment, a key, a file, an address
    label: str | None = None     # what a person calls the subject, where its address is not that
    message: str                 # one whole sentence for a person
    file: str | None = None      # the file it is about, as the person opens it: a project's, from the project's folder
    line: int | None = None      # the line of that file where its key stands — every finding at a key, a
                                 # TOML file's as a Python file's, the door reading it from the file's text
    key: str | None = None       # the key in that file, its dotted path: `conditions.left.kind`
    right: str | None = None     # the one value that would be right, as the file would write it (TOML text)
    choices: tuple[str, ...] = ()  # the values that would be right, when more than one would do
    next: tuple[Action, ...] = ()  # what would resolve it (core/view.py): operations that exist
    @classmethod
    def of(cls, refusal, severity, message=None) -> Issue  # a refusal as an issue — its code, subject and
                                                           # next kept; the one way, never by hand; placed
                                                           # at its part's file, key and line by the door's
                                                           # `finding_of` (projects.md § 6), built on it
```

`code` is what tests and programs match on; `message` is free to change.

- **A finding says where and what would be right.** A finding about a
  project's part carries the file and the key the person opens in their
  editor, read through the door from its subject's address
  ([`projects.md`](projects.md) § 6), never formed by the domain that found
  it. Where one value would be right — the digest a declared file has now, a
  group's dimension in its promise — it is `right`; where several would do —
  the condition kinds a formulation allows, the groups a component promises —
  they are `choices`, and the fix chooses none ([`web.md`](web.md) § 7.4).
  One problem is one finding: a check says it once per key and code, however
  many values at that key show it. A part named in a sentence is named by its
  address (`observables:layer_energies`), the project file as the project file.
  Its message is a plain sentence that leaves the file and the key to the
  finding, which shows them once.
- **`next` holds only operations that exist** — `study prep`, `project new`,
  `config set` — never an edit of a file the person wrote, which femkit does
  not make ([`projects.md`](projects.md) § 7).
- **One value, or the choices — never both**: a finding holding both is refused
  where it is made.
- In a project, a finding is made through the door: `door.finding(opened,
  address, …)` reads the file from the address and writes the key from its
  path; a part's check makes one with `Checking.issue`
  ([`models.md`](models.md) § 11.1).

## 11. Units — `core/units.py`

```python
class UnitTable(Model)                         # the schema of femkit/data/units.toml (definitions.md § 1)

@dataclass(frozen=True)
class Quantity:
    value: Fraction                                # exact, in the canonical unit of its dimension
    dimension: tuple[tuple[str, int], ...] = ()    # each base dimension with its power, by name;
                                                   # no power is zero; empty for a plain number

class Units:
    def __init__(self, table: UnitTable)
    def symbols(self) -> list[str]                                 # every symbol read, prefixed ones included
    def unit(self, text: str) -> Quantity                         # a unit, or a product of them; `1` a plain number
    def si(self, dimension) -> str                                 # a dimension's SI unit, as a definition reads it
    def measure(self, written, names=None) -> Quantity | list      # the one reader of the quantity form: `{value,
                                                   # unit}`, a plain number, a definition's name from `names`;
                                                   # a text is an error whose right is the table to write
    def convert(self, quantity: Quantity, unit: str) -> Fraction   # its value in that unit
    def in_base(self, quantity: Quantity, base) -> Fraction        # its value in a set of base units — each base
                                                   # dimension's unit, as an engine's definition declares them: into an
                                                   # engine's units where no row of its table names one (§ 11.1)
    def canonical(self, dimension) -> str | None                   # a base dimension's canonical unit: `m`
    def of(self, dimension) -> list[str]                           # every symbol of it, prefixed ones included
    def shown(self, quantity, display=()) -> str                   # a value for a person, in the first unit of
                                                   # `display` its dimension has, else its canonical unit

def number(text: str) -> Fraction              # one decimal number, as the grammar reads it, exactly: a table's cell
def decimal(value: Fraction) -> str            # a value for a person, exactly: its decimal where it has one, else p/q
class UnitError(ValueError)                    # names the text and what in it is wrong
```

- **Definitions** ([`models.md`](models.md) § 3): a
  definition's `unit` is read by this table and grammar, any product of its
  units, `1` for a dimensionless value, which the grammar reads as a plain
  number already; femkit
  converts each definition into SI for the functions that read it — an angle
  in degrees, the canonical unit below — and each function's result back into
  its declared unit. A number given as a definition's `value` is a TOML
  number of its `type`, never a text, read exactly; a computed one is
  recorded as returned.
- **One quantity form**, everywhere a quantity is written — the person's
  parts, materials and studies, and femkit's own data ([ADR 0021](../decisions/0021-definitions.md)
  decision 2): a field with
  a dimension holds a table `{value = <number>, unit = "<unit>"}` — the
  number of the field's own type; a list of numbers for a range, under one
  unit — or, where the field may cite one, a definition's name, its
  dimension checked against the field's, named as the field's whole value
  (`"gap"`), never inside a table; a dimensionless field holds a plain number, or
  `{value, unit = "1"}`; a field that names a unit (`display`, a column's
  unit) holds its text. No quantity is written as a text, and no expression
  but a function in `definitions.py` and, for a field that varies in space
  and accepts it, a field's formula (§ 11.1); a text where a quantity belongs is a
  finding saying the table to write. A study's axis states its
  values as plain numbers and its `unit` once. The kinds: `length` (a
  length's dimension — a coordinate is one, since only a geometry script
  writes a bare number, [`geometry.md`](geometry.md) § 3), `any` (any
  dimension, a definition allowed), `constant` (no definition — a
  material's, since a material cites nothing, [`projects.md`](projects.md)
  § 3) and `unit`.
- **Exact.** A number is read from its decimal text — `500`, `0.5`, `-3`,
  `1.602176634e-19` — as an exact rational, never through a binary float —
  a TOML number by the text the person wrote (`persist.exact_number`), held
  as that exact decimal in a model so it writes back as written, and
  computed as a fraction — and every operation keeps it exact. A value is held in its dimension's canonical
  unit: coherent SI, with plane angle a base dimension of its own, held in
  degrees, so that a written angle stays exact; a radian would need π, and the
  table has none.
- **One grammar** reads a unit — `"F/m"`, `"W/m^2"`, `"C^2/(N m^2)"` — and
  nothing else: unit symbols; `*`, `/` and juxtaposition (`kg m/s^2`), left
  to right; parentheses; `^` with an integer. No quantity is read from text,
  and no expression but a field's formula, by its own grammar beside this
  one (§ 11.1).
- **The table is data**: each base dimension with its canonical unit as
  written; each unit in order, either a base dimension times an exact `factor`
  or `equals`, an expression of units above it, and whether SI prefixes apply
  to it; each prefix with its power of ten. Loading refuses a text that reads
  two ways — a unit that is also a prefixed unit, or two prefixed readings of
  one text — a unit that is not positive, and a canonical unit that is not
  exactly one of its dimension. Memory is a dimension of the table,
  `information`, its canonical unit `byte` and `KiB`–`PiB` its binary
  multiples, through which a job's memory is compared with a queue's limit
  (`jobs.md` § 3); a scheduler's `K`/`M`/`G`/`T`/`P` letters map to them in
  one table, `units.MEMORY_LETTERS` — read as binary multiples, not
  measured.
- **Refused**, as a `UnitError` naming the text: a symbol that is neither a
  unit nor a name given; terms of different dimensions added or subtracted,
  quoting both; a conversion to a unit of another dimension, naming both; a
  power on anything but a unit symbol, or one that is not an integer; a
  division by zero; anything outside the grammar. Raised inside a schema
  validator, it is that field's problem (§ 2).
- A value is shown to a person only by a surface: in a study's display units,
  else in its canonical unit ([`models.md`](models.md) § 5).

### 11.1 A field's formula — a value varying in space

```python
class Formula                                   # a parsed field's formula: its tree, its dimension, the names it reads
    tree: tuple                                 # nested (operator, operands…); a leaf a number's exact text,
                                                #   a coordinate, `pi` or a definition's name
    dimension: tuple[tuple[str, int], ...]      # as a Quantity's, worked out from its terms
    reads: frozenset[str]                       # the definitions it names
def Units.formula(self, text, names, coordinates) -> Formula   # the one reader of a field's formula: `names`
                                                #   each definition's dimension, `coordinates` the frame's
def Units.converted(self, formula, base) -> Formula   # a case's formula in an engine's base units: each
                                                #   definition's value by `in_base`, each angle a function reads
                                                #   by the one radian conversion; the operators kept
class FormulaError(UnitError)                   # names the text, the term and what is wrong with it
```

A field that varies in space, where its formulation declares it accepts one
([`models.md`](models.md) §§ 3, 4.3), may hold a **field's formula** —
"a field's formula" everywhere, never a material's dispersion model or a
chemical formula — `{formula = "rho0 * sin(pi*x/side) * sin(pi*y/side)"}`,
read by one grammar, here alone, beside the unit grammar — femkit's own,
small, and never evaluated, by femkit or as Python: it is parsed, its
dimension checked, and handed on to each engine's input writer, which
writes it in its engine's own form
([ADR 0027](../decisions/0027-the-translation.md) decision 3). This section
is the one home of its rules; [`models.md`](models.md) § 3 points here:

- **Its terms**: numbers, plain and read exactly (`2`, `0.5`, `1e-3`); the
  coordinates `x`, `y` and, in a 3-D frame, `z`, each a length; `pi`; a
  definition of the project by its name, with its dimension; `+`, `-`, `*`,
  `/`, `^`, a leading `-`, and parentheses; and a function of the closed
  list `femkit/data/units.toml` declares under `[functions]` — each by its
  name, how many arguments it takes and how a dimension passes through it:
  `sin`, `cos` and `tan` take a plain number, read as radians, or an angle;
  `asin`, `acos`, `atan`, `sinh`, `cosh`, `tanh`, `exp` and `log` take a
  plain number and give one; `sqrt` halves each power of its argument's
  dimension, and `abs` keeps it. Each takes one argument. Precedence: `^` binds tightest and to the right, then a
  leading `-`, then `*` and `/`, then `+` and `-`, each left to right.
- **Its dimension is its terms'**: a product's the sum of its factors'
  powers; a sum's terms of one dimension; `^`'s exponent a plain number, an
  integer — or a fraction whose powers it divides — where its base has a
  dimension; a function's argument as its row says. The formula's dimension
  must be the field's: no quantity in it is written as text, so a constant
  with a dimension enters by a definition's name, and a sine of a length is
  refused — `sin(pi*x/side)`, never `sin(pi*x)`. The canonical units hold
  (§ 11): each coordinate a length in metres, each definition in SI, an
  angle in degrees — an angle handed to `sin`, `cos` or `tan` turned into
  radians by the one radian conversion (below), never by the person or an
  engine.
- **Refused**, as a `FormulaError` at the field's key naming the term: text
  outside the grammar; a name that is neither a coordinate of the frame,
  `pi`, a listed function nor a definition — "did you mean `side`?"
  (`nearest`, § 2); terms added of different dimensions; a function's
  argument that is not what its row takes; a dimension other than the
  field's.
- **In a case** a field's formula is its tree, each definition it names put
  in with its exact value at the case's point and its dimension — a
  `Quantity`, never a bare number ([`models.md`](models.md) § 5.3) — so a
  formula reading a swept definition is one per case, and a function's
  argument keeps in the case the dimension it was checked with: `sin`,
  `cos` and `tan` read a plain number as radians and an angle as an angle,
  in degrees as every angle is held, in every case alike.
- **Handed to an engine converted, in one direction.** Before an engine's
  input writer is handed a case, femkit converts it here, by the one rule
  [`models.md`](models.md) § 9.1 states — each value into the unit its row
  of the engine's translation table says its keyword takes, `convert`, and
  any other into the base units the engine's definition declares,
  `in_base` — each definition a formula names among them, so the writer
  spells what it is handed and converts nothing
  ([`framework.md`](framework.md) § 1, rule 3). **The one radian
  conversion**, stated here alone and exact: an angle, held as its exact
  value in degrees d, enters a formula an engine is handed as the term
  `d * pi / 180` — `pi` a term each engine spells, so no rounded number
  stands for it — whether a function reads it or a parameter does.
  **A formula is handed as its tree**, `Units.converted` putting each
  definition's value in the engine's units and each angle by that
  conversion, with its operators and functions kept as the grammar names
  them; each engine spells them by its **syntax table**, declared in its
  definition ([`models.md`](models.md) § 6.1) — its spelling of each
  operator, each function of `[functions]`, `pi`, each coordinate, and the
  line naming the coordinates a formula reads — through the one speller of
  a formula, `femkit/engines/form.py`, never code of its own. Measured
  2026-11-28: Elmer's `Variable Coordinate 1, Coordinate 2` then `Real
  MATC "…"`, its coordinates `tx(0)` and `tx(1)` and its power `^`;
  NGSolve's coordinates `x` and `y`. The coordinates are scaled
  once, in one direction: the engine's mesh is in the component's frame
  unit, and the one factor from that unit to the engine's length unit is
  handed as a converted value, which the input writer spells as its engine
  reads a mesh's scale, so the engine reads its mesh, and every coordinate
  a formula names, in its own length unit; nothing is scaled back
  ([`models.md`](models.md) § 9.1). Not built (plan § 4, T).

**Data** — an array over the coordinates — is no text and no grammar's: a
definition returning a DataArray, kept by the one store, or a netCDF file
the person brings, read by the one door for netCDF (§ 4) — its variable's
`units` read by this table and grammar, each coordinate's too, and the
factor from each into the engine's base units given by `in_base`, handed
to the input writer as converted values ([`models.md`](models.md) § 3).
Not built (plan § 4, T).
