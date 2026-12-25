# Core — what every package builds on

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** the public API of `femkit/core/`: what each module
offers, its exact signature, and the rules a caller follows. The operation
types in `core/operations.py`, and what a read rests on in
`core/reading.py`, are governed by [`api.md`](api.md).

## The short version

| rule | § |
|---|---|
| Every concern below has **one** implementation, here. No other package writes files, starts processes, takes locks or loads declared files its own way | all |
| Every declared file is a **`Model`**. One loader turns any failure into a `DefinitionError` that names the file, the key path and the reason | 2 |
| Every write is **atomic**: a reader sees the old file or the new one | 4 |
| An operation that changes something holds a **non-blocking lock** on its subject. A second one is refused, never queued | 5 |
| An operation of several steps keeps an **append-only event log**, folded to show its progress and to resume it. One atomic write, made last, commits it | 6 |
| A **state machine** is one closed table: ordered observation rules ending in `otherwise`, the actions each state allows, and what code does in each state. § 7 holds the one list of them | 7 |
| Every external command starts through **`process`**: `run` for a command femkit waits for, and the one `Child` block for one femkit reads, stops or leaves running | 8 |
| A refusal is one of seven **`Refusal`** types (exit 2). Any other exception is a defect or an unavailable system (exit 1) | 9 |
| A value with a dimension is an **exact rational** in its dimension's canonical unit. One grammar reads it, from a unit table that is data | 11 |
| A sentence a person reads is a **template with named values**, kept apart from it. One renderer forms each value by its type, in femkit and in every program a run carries | 12 |

The core imports only the standard library and declared third-party
libraries. It never imports a domain, a surface, a solver or a scheduler.
Importing any core module reads no file, probes nothing and starts nothing.

## 1. Modules

The core's modules lie in one order, each importing only those before it
([`framework.md`](framework.md) § 1.1). The table follows it:

`sentence`, `clock`, `process`, `python` → `errors` → `paths` →
`markdown` → `persist` → `schema` → `units` → `commandline` → `reports` →
`help` → `actions` → `issues` → `homerule` → `dirs` → `reading` → `locks` →
`eventlog` → `view` → `text` → `states` → `operations`

The first three travel beside every program a run carries
([`framework.md`](framework.md) § 1). A module below `actions` that names a
next step, such as a refusal's, names its type only to annotate it, and
never checks it (§ 9). The web server's supervisor loads only the standard
library and the core's file and process building blocks
([`web.md`](web.md) § 4): `sentence`, `clock`, `process`, `errors`,
`paths`, `persist`, `dirs`, `reading` and `locks`. So each of them imports
only those at its top, and what it needs of another module of the core
inside the function that needs it, its reason beside it
([`framework.md`](framework.md) § 1.1, rule 1).

| module | offers | § |
|---|---|---|
| `sentence` | the message renderer: a sentence a person reads, held as its template and its values, each value formed by its type. It also holds the placeholder grammar's one reader, `parsed`; the one exact complex number, `Complex`; the one reading of a number the store holds, `stored`; the one writer of a number a person reads, `number_text`, with its form in words, `numeral`; the one writer of a number with its unit that a file's text names, `file_number`; and the one plural of a count a person reads, `count`: `1 step`, `2 studies`. It uses the standard library alone, lies below every other module of the core, and travels beside each program a run carries | 12 |
| `clock` | how femkit writes a moment, `stamp`: in UTC, as ISO 8601, to the second. Every record, event log and server log line writes moments so, and so do a study's kept values, in their `date_created` ([`models.md`](models.md) § 3). Its one reader, `from_stamp`, reads such a moment back from a record, as a job's start is read against its wall ([`jobs.md`](jobs.md) § 5.1, rule 4). It also offers the one moment for a name, `moment_name`: UTC to the microsecond, `%Y%m%dT%H%M%S.%fZ`, safe in any file system, and its one reader, `from_name`. An operation's folder, a trash entry and a demo's `replaced/<moment>/` are named by it. Each such moment is taken when its step runs, and a plan never holds one ([`api.md`](api.md) § 3). The module uses the standard library only, by design, because the supervisor and a program inside an environment write moments too. It travels beside each program a run carries, as `process` does ([`framework.md`](framework.md) § 1), so that program writes moments by it too | 6 |
| `process` | `run`, `ProcessResult`, `tail` (a log's last lines), the `Child` block, `start_detached`, `reap`, `end`, `signal`, a process's `Identity`, `identify` and the boot it runs in, `boot_id`, and the one grace a stop waits | 8 |
| `python` | a Python file read without running it, by Python's own parser: each function at its top level, with the arguments it takes and the names it calls; each module it imports; each chain of names it reads from the module its caller gives the file, with its first line; and each fault at its line. Its caller hands it what a file may import and the module it gives, `Given`: its name, the name a file imports it as, and the code of a use of it that is no chain of names | [`models.md`](models.md) §§ 3, 5.2 |
| `errors` | `Refusal` and its seven kinds | 9 |
| `paths` | `inside(path, root)`: the one test that a path resolves within a prefix or a tree. `nearest_existing(path)`: where a place not made yet would be made. `checkout()`, the checkout femkit runs from, never installed, and `definitions()`, its shipped definitions, `femkit/data/` | 3 |
| `markdown` | `headings(text)` gives a Markdown document's headings, each a `Heading` with its link anchor, and `anchor(title)` gives one title's anchor, by GitHub's rule. A formulation's section check, the document viewer and a field's own section of the manual (`schema.section`) read it, so a section named in data or on a field always agrees with its anchor. `plain(text, link)` turns a Markdown text into one line of plain text, writing each link as `link` writes it: an importer's citation is made so ([`materials.md`](materials.md) § 7) | [`web.md`](web.md) § 2.3 |
| `persist` | every write. It writes atomic files and streams, appends, copies and removes. It writes a new folder whole, empties or replaces a folder whole, and unpacks an archive. It reads and writes TOML and JSON, and reads a TOML text's keys with the comments above them | 4 |
| `schema` | `Model`, the loader and `DefinitionError`. Each `Problem`, said in plain words with what would be right. The placeholder grammar. A field's help, and the check that holds a template to it. The one reading of what a name most likely meant, `nearest` and `meant`: "did you mean `x`?", and `closest`, the names that would do, the closest first. The one reader of a file femkit wrote, `read_record`, the file's bytes read through `persist` | 2, 4 |
| `units` | the unit table's schema, `Quantity` and `Units`. One grammar reads a unit and converts between units; `measure` reads the one quantity form. Beside it lies the grammar of a formula of a value varying in space, `Units.formula`, not built yet (§ 11.1) | 11, 11.1 |
| `commandline` | the one mapping between a request's fields and a command's arguments, both ways. The command line parses by it, and an `Action` is written as a command by it. `contradicting` is the one sentence for two options that clash, each named as the person gave it, and `neither` the one for none given of two a request takes one of, each named as the person types it, with its value (§ 9). The module also reads the command line's own declaration, `commandline.toml`, which holds its own options and words, by its model, `CommandLine`, once (`declared()`), and names the command a person types, `COMMAND`, `femkit`, which every printed command starts with | [`api.md`](api.md) §§ 4.1, 4.2, 4.4 |
| `reports` | each result's own report lines, the headings its next steps stand under and the help of each column its report names by data ([`web.md`](web.md) § 7.5), `femkit/data/reports.toml`, keyed by operation, by its model, `Reports`, read once (`declared()`): a report is built from its fields alone, with no context ([`api.md`](api.md) § 2.4). `said` and `line` fill a line's values by the message renderer (§ 12) | [`web.md`](web.md) § 7.7 |
| `help` | a help, `Help`: what a person reads beside something they may not understand, a next step's, a field's, a column's, a setting's, and the chapter of the user manual that explains it, a `Chapter`, which `explained` alone reads from a field's own `manual` (§ 2) | [`web.md`](web.md) § 7.1 |
| `actions` | a next step, `Action`: an operation with its request, or a shell line that is no operation, with each value still to fill (`Fill`), what it does (a `Help`), and the machine it is typed on; its command line and its effect, computed from it by `commandline`'s mapping; the makers of a step, `command`, `shell` and `at`; and the verbs femkit's start hands down, `provide` and `verb`, each `Verb` an operation's name with its request model, its effect and its manual chapter. A refusal holds its next steps by their type alone (§ 9) | [`web.md`](web.md) § 7.2 |
| `issues` | `Issue` | 10 |
| `homerule` | the schema of the home's rule, `home.toml` (`FILE`), which is `HomeRule` with its folders, `HomeFolders`, and its one load, `load(root)`. `VARIABLE` is the pattern of the variable's name it holds. `dirs` reads the rule by it, and so does the catalogue, for `schema check` | 3 |
| `dirs` | femkit's home, `FEMKIT_HOME`, and each folder derived from it. It also offers the install script, in the checkout `paths` names, and how femkit starts its own Python programs | 3 |
| `reading` | what a read rests on, observed as it runs: `recorded()`, each file one request opens and each folder it lists, by the interpreter's audit events, with their times and sizes; `looked` and `until`, what no event shows, each added by the one place that does it; and `RestsOn.still()`, whether all of it still stands, by times and sizes alone, opening no file | [`api.md`](api.md) § 2.4 |
| `locks` | `subject_lock`, the grammar of a subject's name, and a lock file's name and place | 5 |
| `eventlog` | `EventLog`, its file's name, the record kinds, the step outcomes, and its fold | 6 |
| `view` | the one vocabulary of what a person reads: `Field` and `Table`, and every answer the page renders, built of them and of the next steps `actions` makes. `column` is the one maker of a table's column: a field's, or one for each name a field holds ([`web.md`](web.md) § 7.5) | [`web.md`](web.md) § 7 |
| `text` | how each of these is shown: a value as a person types it (`show`), a path (from `~`), a length of time (`3 min 05 s`), a table, a finding and a "next" block. A sentence, and each value in it, is the message renderer's (§ 12) | [`api.md`](api.md) § 4.4 |
| `states` | `StateTable`, a machine's table as data, with the model of each of its rows. `Binding`, what code gives the table. `load`. `Machine`, `Rule`, `Allowed` and `Refusing`. The grammar of a condition. The bindings femkit's start hands down, through `provide` and `bindings` | 7 |
| `operations` | `Context`, `Plan`, `Step`, `Result`, `Outcome`, `Observer`, `operation` and `run_steps`. The one refusal of a bad request, at its one door, `Operation.request_from`: `refused`, and `paired` for what its fields declare of each other (§ 2). Also an operation's address and its folder | [`api.md`](api.md), § 6 |

## 2. Schema — `core/schema.py`

```python
class Model(pydantic.BaseModel):          # extra="forbid", frozen=True
    ...

def load_text(text: str, model: type[M], file: Path | str, context: dict | None = None) -> M
                                                        # the one reader: a TOML text, as a file named `file`
                                                        # holds it, every number read exactly (§ 11)
def load_toml(path: Path, model: type[M], context: dict | None = None) -> M
                                                        # persist.read_text, then load_text; a missing file is
                                                        # a problem too
def parse_text(text: str, file: Path | str) -> dict[str, Any]
                                                        # the same TOML read, before any model validates it:
                                                        # each table then validated alone (`validate`)
def validate(model: type[M], data: Any, file: Path | str, context: dict | None = None) -> M
def read_record(file, model) -> Read                   # a file femkit wrote: absent, read by its model, or why
                                                       # not (no UTF-8 text, no JSON, another shape). JSON, or
                                                       # bytes the model's `READER` reads (the store's); its
                                                       # bytes read through persist (§ 4)
class Read: there, value, problem; reads               # its answer: there or not, what it holds, why it does not
                                                       # read; `reads` when there with no problem
def problems(model, data, errors) -> list[Problem]       # pydantic's errors as a person reads them, at their keys
WANTED, INSTANCES                                       # what a value of each pydantic kind should be, in words:
                                                        # `a whole number`, `a table`
def not_toml(text, exc) -> Problem                      # why a text is not TOML, in plain words, at its line
def nearest(name, among, forms=…) -> str | None         # the one of `among` closest to `name`, as alike as NEAR
                                                        # (difflib's own default, 0.6) at least; None where none is
def meant(name, among, forms=…, shown=…) -> Sentence    # `; did you mean `x`?` for `nearest`'s answer, a sentence's
                                                        # part (§ 12); empty where there is none: the one "did you mean"
def none_of(name, model, key, ctx) -> Sentence          # the one sentence for a name that is none of a field's
                                                        # declared choices (§ 12)
def closest(name, candidates) -> list                   # candidates, the most like `name` first: the choices of
                                                        # an unknown name or a value outside a closed list
class Problem(tuple):                                   # (path, reason), which every reader unpacks, the reason
    path: str; reason: Sentence                         # a sentence with its values (§ 12); and what would be
    right: str | None; choices: tuple[str, ...]         # right there, as the file writes it; and the line,
    line: int | None                                    # where the reader knows it: a text that is not TOML
def refuse(model: str, problems: list[tuple[location, reason]]) -> None
                                                        # in a model validator: every cross-reference problem at once
def field_extras(field: FieldInfo) -> dict              # a field's annotations, its Annotated type's included
def alternatives(annotation) -> list                    # what it may hold, through Annotated, Optional and unions
def classes(annotation), keys_of(annotation), values_of(annotation), items_of(annotation), allowed(annotation),
    closed(annotation)                                  # its models; a table's keys; its values; a list's items;
                                                        # every value a Literal allows; a Literal's texts
def optional(annotation) -> bool                        # whether it allows None, through Annotated and unions
def described(field, ctx=None) -> str                  # its help: its description, then `: one of` and its closed
                                                        # values, and a declaration's names under `ctx` (`choices`).
                                                        # Never a chapter of the manual, and never its `doc`
def titled(name, field) -> str                          # a field's short name where it declares no `title`: its
                                                        # key, spaces for underscores; every `Model` field's title
                                                        # is made by it, the label of a form's field, a table's
                                                        # column and a record's key alike (web.md §§ 7.2, 7.5)
def help_text(sentence, values=(), *, unit=None) -> str
                                                        # the one builder of a help: `described`'s, and a declared
                                                        # key's, which is its sentence, then `, in` and its unit
def pointer(manual) -> str                              # `(manual: 6 · Materials)`: the chapter by its title. It
                                                        # ends a command's help and heads a file's comments
MANUAL_DIR                                              # docs/manual, where a chapter lies
def chapter_name(file) -> bool                          # whether `file` is written as a chapter's name: a file's
                                                        # name alone, ending in `.md`. A declaration naming a
                                                        # chapter is held to it where it loads
def chapter(file) -> str                                # the chapter's title, read from the first heading of
                                                        # docs/manual/<file>; the file's name where the manual
                                                        # lacks it. A test holds every declared chapter to one
                                                        # the manual has
def section(file, anchor) -> str | None                 # that chapter's heading whose anchor is `anchor`, as
                                                        # written: a field's own place in the manual. None where
                                                        # the chapter has no such section
def provide(declaration, names) -> None                 # what gives a declaration's names now, for a field's
                                                        # `choices`: `names(ctx)`, asked under the context
def choices(field, ctx) -> tuple[str, list[str]] | None # those names under `ctx`'s definitions, which the field's
                                                        # help and refusal name (definitions.md § 2.2). Asking
                                                        # without a context is a defect
def help_findings(text, model, declared=lambda path: None, manual=None) -> list[HelpFinding]
                                                        # where a template of a file `model` reads breaks the rule:
                                                        # the comment above each key is its help, and the
                                                        # template's head names `manual`, its chapter of the manual
class HelpFinding: line: int | None, key: str, problem: str   # its line from 1 (None: the whole text), its key path, why
Declared = Callable[[tuple[str, ...]], str | None]      # `declared`: a key's help by its path, None for every other
class DeclaredKey                                       # a key a declaration beside the schema states, at its path:
                                                        # its sentence, unit, values, whether it must be stated, and
                                                        # its own place in the manual
def declared_by(keys) -> Declared                       # the help of each key of `keys`, for `help_findings` and
                                                        # for a file femkit writes for the person
def written_keys(text) -> dict[tuple[str, ...], Any]    # every key path a text writes or shows commented out, with
                                                        # its value as TOML reads it
class SchemaKey: path, model, field                     # a key a file of a schema may hold
def may_hold(model, written) -> list[SchemaKey]         # every key a file of `model` may hold, in the schema's
                                                        # order; in a table whose keys the person chooses, those
                                                        # of each entry the text writes (web.md § 8.3)
def fragment(model, path) -> dict                       # the one builder of a JSON schema fragment: what a file
                                                        # of `model` holds at `path`, whole (web.md §§ 7.2, 7.3)
def narrowed(fragment, names) -> dict                   # the fragment holding `names` alone: what a field may
                                                        # take for one subject (web.md § 7.2)
def field_named(cls, key) -> tuple[str, FieldInfo] | None   # the field a file writes as `key`, by alias or by name
def key_path(loc) -> str                                # a problem's place, in a file or a request: `builds[1].options`.
                                                        # A key TOML quotes is quoted: `axes."mesh:fine:size"`
def problem_path(model, loc) -> str                     # a validation error's place as the file writes it: the keys
                                                        # alone, without pydantic's own marks
def matching(pattern, **field), whole(pattern) -> str   # a text field its pattern holds whole; the pattern tied
                                                        # to both ends
SHA256                                                  # a SHA-256 digest's pattern, as its hex text
def references(instance) -> Iterator[tuple[location, type, name, held]]   # every name its `ref` fields hold.
                                                        # held: `key`, `value` or `item`, how the location holds it
PAIRS = ("contradicts", "either")                       # the two annotations by which fields name each other
def naming(field, key) -> list[str]                     # the fields its `contradicts` or `either` names
def either(model), contradictions(model)                # each set of fields a request takes exactly one of; each
                                                        # pair of fields that clash, `either`'s included
def given(m, name) -> bool                              # whether a request's field holds other than its default
Number = int | Decimal                                  # a number of a person's file: strict, exact as written
Measure[V]                                              # `{value, unit}`: V is a Number or a list of them
Measured = Measure[Number] | Number | str               # a quantity field: the table, a plain number, or a
                                                        # definition's name
def names_in(written) -> list[str]                      # the definition's name a quantity holds as its whole value
QUANTITIES: dict[kind, QuantityKind]                    # each `quantity` kind: QuantityKind(reads, cites, dimension, sentence)
DIMENSIONS: dict[kind, dimension]                       # the kinds with a fixed dimension; LENGTH, a length's
def as_quantity(description, kind="any", *, extra=None, **field) -> Field   # a field written as a quantity of `kind`
def as_reference(description, target, *, extra=None, **field) -> Field   # a field naming `target`'s objects (`ref`)
def as_path(description, names, *, extra=None, **field) -> Field   # a field naming a folder or a file (`path`)
def path_fields(model) -> list[str]                     # the fields of `model` its `path` annotation marks

class DefinitionError(Refusal):           # .file: str, .problems: list[Problem]
```

- **One home per field.** A field's type, default, allowed values and
  description are written once, on its model, with `pydantic.Field(...,
  description=...)`. Help text, the format pages and the web form read that
  description, and nothing restates it.
  - A field's **help** is one text, which `described` makes of it. It is the
    field's description, and nothing more but this: when its value is a
    closed list, the help adds `: one of` and each allowed value, as choices
    are said (§ 12). For a table, the closed list is its values, or else its
    keys.
  - An example: an element's `family` is described as "the element family".
    Its help is "the element family: one of \`lagrange\` or \`nedelec\`".
  - So a description never lists the allowed values itself, and never a
    table's allowed keys. A `Literal` key lists them.
  - A value is a closed list when every alternative it allows is a
    `Literal`'s. A number, or `unlimited`, is not.
  - `help_text` is the one builder of a help. `described` makes a field's
    help with it. Each `declared` (below) makes a declared key's help with
    it: its sentence, then `, in` and its unit.
- **The manual's chapter, once for the command or the file.** Where the
  person reads more is said once, as `pointer` writes it: `(manual:
  <chapter>)`. It is never said after each key or option. It stands in two
  places:
  - at the end of a command's help: the chapter its verb names
    ([`api.md`](api.md) §§ 2, 4);
  - at the head of a file that femkit ships or writes with each key under its
    help: the chapter its kind declares. A part kind declares it in the
    layout ([`projects.md`](projects.md) §§ 4, 7), and the settings file
    declares its own.

  A test holds every such chapter to one the manual has
  ([`../README.md`](../README.md) § 3.1).
- **A field's own place in the manual, chosen for the person.** The page
  shows one help at a time. Its help of a field or a key, `Help`, links the
  manual only where the manual explains that field beyond its sentence. The
  field states that place in `manual`: a chapter, and the section in it by
  its anchor, such as `6-materials.md#several-datasets-in-one-property`. The
  link opens the chapter at that section ([`web.md`](web.md) § 7.1).
  - Every field the manual explains beyond its sentence states its section.
    Every option of a command that the manual explains is such a field. So `--port` and `--socket` of `serve start`, `stop`
    and `restart` state theirs, as `serve status`'s do.
  - The sections are chosen field by field, with the person. A
    field's `manual` is never derived from anything else.
  - A field with no `manual` says its sentence alone.
  - A test holds every field's `manual` to a section the manual has, so a
    link never goes stale.
  - A settings key's request field, in `config init`, `config set` and
    `env bootstrap`, carries its key's `manual`.
- **`doc` is the developer's.** A field's `doc` annotation names the
  contract's section where the field is defined, for whoever reads the code.
  No text a person reads cites it: not a help, a template's comment, a
  message, or the format pages ([`definitions.md`](definitions.md)
  § 2.3). None of those cites the plan either. `doc` decides nothing a
  person sees. A test reads it, and holds each `doc` to a section the
  repository has.
- **A template's comment above a key is that key's help**
  ([`projects.md`](projects.md) § 7). `persist.key_comments` reads a
  template's keys with the comments above them (§ 4), and `help_findings`
  holds them to the schema. It is given three things: a template's text; the
  model of the file it is (the settings file's `UserConfig`, or a part
  kind's schema); and the chapter of the manual its kind declares. It makes
  one finding for each of these:
  - a key the schema names whose comment is not its help;
  - a key the schema does not allow;
  - a table the schema names that has no header of its own, or that holds
    keys it names inline;
  - a key of a table the text writes, which the text neither sets nor shows
    commented out;
  - the text itself, when its head, `persist.head` (§ 4), does not name that
    chapter.

  A key whose name the person chooses is not compared. `declared(path)`
  gives the help of a key that a declaration outside the schema states, such
  as a formulation's parameter or the property list's property
  ([`web.md`](web.md) § 8.3). It gives None for every other key. One test
  holds every template file to this rule: each part of every project
  template, and the settings file's template
  (`tests/basic/test_templates.py`).
- **Extra facts on a field** go in `json_schema_extra`, under these names
  only:

  | name | what it states |
  |---|---|
  | `unset` | what an unset optional key means ([`config.md`](config.md) § 3) |
  | `ask` | the question `config init` asks for a setting while it is unset ([`config.md`](config.md) § 3.2) |
  | `beside` | what is measured here and shown beside that question. Its value is the name of one measurement ([`config.md`](config.md) § 3.1) |
  | `propose` | what `config init` proposes a setting from. Its value is the name of one measurement ([`config.md`](config.md) § 3.1) |
  | `cli` | how the command line spells the field ([`api.md`](api.md) § 4.1). `argument` makes it an argument. `words` makes it an argument whose words may begin with `-`, such as `config set`'s value. An option's own spelling, such as `--from`, serves where the field's name cannot be the word. A setting's own spelling is the one its `config init` option takes, such as `--activation` |
  | `roles` | what a job's resource is to the jobs domain: shared with a job's stages, read only with a scheduler, or the queue ([`jobs.md`](jobs.md) § 2) |
  | `empty` | a list setting's flag that states the list empty, and what the flag says, such as `no_preamble`. `config init`'s and `config set`'s requests and their steps read it ([`config.md`](config.md) § 3.2) |
  | `path` | a field that names a folder or a file. A next step for another machine gives it by its path from the project's folder ([`workflow.md`](workflow.md) § 7) |
  | `placeholders` | the names a templated field accepts (§ 2.1) |
  | `ref` | the type of object the field refers to by name. The cross-reference check and the project graph both read it ([`models.md`](models.md) § 11.2). `as_reference` makes such a field |
  | `quantity` | a value written as a quantity (§ 11). `as_quantity` makes such a field. `QUANTITIES` is the one table of the kinds: what each reads, its fixed dimension and its sentence. The loaders, the cases, the forms' units and the format pages read that table |
  | `doc` | where the field is defined: a document and its section, so that the description holds its sentence and nothing else. It is the developer's (above) |
  | `manual` | where the manual explains the field beyond its sentence: a chapter and its section's anchor. It is the person's (above) |
  | `context` | the page's context that a request field takes: `project`, `study`, `engine` or `machine` ([`web.md`](web.md) § 8.1) |
  | `contradicts` | the field, or the list of fields, that this field clashes with. Both given, each a value other than its default, the request is refused at its one door, `Operation.request_from`, once every field reads, by the one check `operations.paired`, in the sentence of `commandline.contradicting`, with no next step ([`api.md`](api.md) § 4.1). No request writes that check of its own. A verb whose request names a field it has none of is refused where it is declared (`Verb`) |
  | `either` | the field, or the list of fields, of which, with this one, a request takes exactly one, as `env install` takes `NAMES...` or `--all`. Two of them given clash, as `contradicts` says. None given, the request is refused by the same check, in the sentence of `commandline.neither`, and offered again with each of them ([`api.md`](api.md) § 4.1). No request writes that check of its own. A verb whose request names a field it has none of is refused where it is declared (`Verb`) |
  | `for` | the one type of its object a field belongs to, when the other types never hold it |
  | `stated` | a field a file may leave out while it is being written. `project check` asks for it, and `study prep` requires it. What a material's dataset rests on is one ([`materials.md`](materials.md) § 3) |
  | `choices` | the declaration whose names a field takes: `importers`, `environments`, `templates`, `meshers` or `engines`. It is read when a help or a refusal is built (`provide` and `choices` above; [`api.md`](api.md) § 6) |
  | `upload` | a request field whose value arrives as a streamed body. At plan it holds the file's description. At apply it holds the same, with the stream beside it ([`api.md`](api.md) § 2.3) |

  A file named by `ref = "file"` is a file of a folder part. `upload` is the
  one name for what a request receives, never a third meaning of "file".
- **A pattern holds the whole value.** A text field with a pattern, such as
  a name, a digest or an ID, is made with `matching`. A form's pattern is
  made with `whole`. The reason: pydantic and JSON Schema search for a
  pattern inside a value, so a name's pattern left open would take
  `../outside`, a path out of its folder.
- **One reading of an annotation.** Every walk of a schema reads a field's
  annotation through `alternatives` and the functions beside it. The command
  line's spelling, the object types, the graph and the fragments are such
  walks. Each finds a field by the key a file writes, with `field_named`.
- **`ref`**, on a text or a list of texts, names the type its values refer
  to. On a table it is `{"key": type, "value": type}`, and either part is
  optional. The type `group` names a group the component promises
  ([`geometry.md`](geometry.md) § 3). The type `file` names a file in a
  folder part's own folder, by its path from that folder, and the door reads
  it ([`projects.md`](projects.md) § 6). `references` walks a loaded file's
  fields. It yields every name with its location, its type, and how the
  location holds it: as a table's key, a text value or a list's item. The
  domain that owns the file says which names exist.
- **One TOML reader.** `load_text` reads every declared file's text: a
  definition, a setting, a record, a project's part. `load_toml` is
  `persist.read_text`, then `load_text`. `parse_text` is the same read
  before any model, for a file whose tables are each validated alone, as a
  project file's tables of packages are ([`models.md`](models.md) § 2). A text that is not TOML, a file
  that is not UTF-8, and a file that is not there are each a
  `DefinitionError` at the file, like a field's problem. Why a text is not
  TOML is said in plain words at its line (`not_toml`). That line is the
  problem's own, `Problem.line`, and it is said once.
  - Each of tomllib's errors reads as a sentence: "a quoted text is not
    closed before the line ends".
  - A key or a table set twice is said at that key, with both its lines:
    "`side` is set twice (lines 23 and 27)".
  - tomllib's own words are kept, after the line, only where no sentence
    fits.
- **Every load is exact.** Each TOML float is read from its decimal text as
  a `Decimal` (`persist.exact_number`), never as a binary float. So a
  model's numbers enter a case ID exactly (§ 11). In a part's file, the
  one exception is a value in a table of a tool's own options
  (`schemas.ToolOptions`), which femkit hands its tool and computes nothing
  from: a number there is held as the binary float nearest the exact
  reading, as the tool takes it. femkit's own declarations hold some
  numbers as binary floats too: an engine map's fixed and default values
  and its placeholders, and an environment check's bounds and tolerance.
- **Loading fails whole.** Every field problem in a file is reported at
  once, each as `(key path, reason)`. The key path is the one the file
  writes (`problem_path`). It uses dots and `[index]`, as in
  `builds[1].options.NETGEN_DIR`, and it quotes a key that TOML quotes. It
  carries none of pydantic's own marks: no validator's kind, no member of a
  union it tried, no `[key]`. So the problems of a union's members at one
  key are one problem there, with their reasons joined. Cross-reference
  problems (below) are checked once every field is valid, and are then
  reported together.
- **Each problem in plain words, with what would be right** (`problems`;
  [`models.md`](models.md) § 13). A problem's reason is a sentence for a
  person, never pydantic's words. A `Problem` carries what would be right at
  its key, as a finding does (§ 10):
  - An unknown key is one problem at it: "`szie` is no key here; did you
    mean `size`?". Its choices are the keys its table may still take, the
    closest first. A required key that it most nearly spells is not also
    said to be missing. A table may take keys beyond its fields, its model
    declaring what each holds, pydantic's own way (`__pydantic_extra__`).
    There a key of no field is unknown so too where it is written as no
    table and those keys are tables, and where it most nearly spells a
    missing key beside it: `szie = 0.1`, or `szie = {value = 0.1, unit =
    "m"}` beside a missing `size`, is no key here. Any other key beyond the
    fields is read by what the model declares there, so a wrong value inside
    it is one problem at the key its file writes: `[szies]` holding `left =
    {value = 0.01, unit = "m"}` is one problem at `szies.left`. Whether such
    a key names a tool is its part's check, once the file loads
    ([`projects.md`](projects.md) § 6).
  - A value outside a closed list says so. Its choices are those values, the
    closest first. Where there is one value, it is the problem's `right`
    instead.
  - A value of the wrong kind says what it should be: a whole number, a text
    in quotes, a table. For a union, each member says what it takes.
  - A missing key is said at its table: "`solver` is missing".

  This is built once, here, and every declared file gets it: each part kind,
  each definition, and the settings file.
- **Cross-references**, such as a build's source or a registered engine, are
  checked by a model validator. It raises them together, with `refuse`.
  Outside facts that a validator needs, such as the registered engine IDs or
  the unit table, arrive in `context`, never from a global.

### 2.1 Placeholders

```python
@dataclass(frozen=True)                               # these two lie in core/sentence.py (§ 12)
class Placeholder: name: str; optional: bool; argument: str | None; span: tuple[int, int]; key: str
def parsed(text: str) -> list[Placeholder]           # the grammar's one reader
def placeholders(text: str) -> list[tuple[str, str | None]]
def check_placeholders(text: str, allowed: frozenset[str]) -> str            # none optional
def templated(*names: str) -> type                    # a sentence's type: each placeholder one of names, alone
def check_arguments(arguments: list[str], allowed: frozenset[str]) -> list[str]  # `{name?}` alone in one
def render(text: str, values: dict[str, str]) -> str  # keys: "name" or "name:argument"
def render_arguments(arguments: list[str], values: dict[str, str | None]) -> list[str]
```

One grammar serves everywhere: `{name}`, `{name:argument}`, and, in an
argument list, `{name?}`. Its rules live here alone. Its one reader,
`parsed`, lies in the message renderer's module (§ 12), so a program a run
carries reads a sentence's template by it too.

- Each templated field declares which names it accepts. It validates with
  `check_placeholders`, or with `check_arguments` for an argument list.
  The format pages list the names for each field.
- A sentence femkit says of its own, in a table of its words, is typed
  `templated(*names)`. The command line's words, a stage's and a held
  folder's are such tables. The type both declares the names and checks
  them, each placeholder a name alone. The message renderer fills the
  sentence (§ 12).
- A name the field does not accept fails at load. So does `{name?}` anywhere
  but alone in an argument of an argument list.
- When it is rendered, an argument holding `{name?}` is left out when its
  value is absent. An example is a geometry script's `MESH`, given only when its
  contract declares a mesh ([`workflow.md`](workflow.md) § 2.1). Any other
  placeholder without a value is a defect where the values were made.

## 3. Directories — `core/dirs.py`

```python
def rule() -> HomeRule      # the home's rule, `homerule.FILE` in femkit/data/: the variable, its default, and
                            # each folder's place, which the install script reads through its data (config.md
                            # § 2; envs.md § 8). Loaded by its model through the one TOML reader
                            # (`homerule.load`, `schema.load_toml`), from the checkout when first asked, never
                            # at import
def home() -> Path          # FEMKIT_HOME (an empty value counts as unset), else the default under the home
                            # folder, ~/.local/share/femkit: the one root
def folders() -> dict[str, Path]   # each folder of the home by its name, as home.toml declares it
                            # (config.md § 2). Every function below, and `config path`, read it
def folder(name) -> Path    # a folder of femkit's in the home by its name: one of the home's own, or one
                            # inside them, as home.toml places it; the one way code reaches it (config.md § 2)
def config_dir() -> Path    # home()/config
def locks_dir() -> Path     # home()/locks: subject locks and package locks (§ 5; envs.md § 4.3)
def cache_dir() -> Path     # home()/cache
def state_dir() -> Path     # home()/state
def runtime_dir() -> Path   # home()/run/<host>; made private by persist.private_dir
def folder_from(variable, value, what) -> Path   # a folder a variable names: `~` expanded, a relative one
                                                 # refused, naming the variable (config.md § 2). The
                                                 # install script follows it, for the lock's place alone
def host() -> str           # this machine's name. It keys the runtime folder, and it is the identity of a
                            # machine without a scheduler (jobs.md § 9.1): the one host name femkit reads
CONTROL = "control"                     # the control environment's name, and its lock's subject (§ 5)
INSTALL_SCRIPT                          # scripts/install-env.sh, the install script's place in the checkout
def install_script() -> Path            # the install script by its absolute path in the checkout. Every step
                                        # that names it prints this path, so it pastes from any folder (envs.md § 8)
def install_command(at=None) -> str     # `bash` and the install script, by `at` or by install_script(), one
                                        # shell word: the one way a step writes the line that runs it (envs.md § 8)
def femkit_argv(python, module, *arguments) -> list[str]   # femkit's own Python program: the module run with -P
def femkit_env(start) -> dict[str, str]  # its environment: the clean start `start` (envs.md § 5), with the
                                         # checkout alone as PYTHONPATH, the door's one addition (§ 8)
def home_source() -> tuple[Path, str]   # the home, and what chose it: FEMKIT_HOME, or `default`
def home_step(label) -> Action          # `export FEMKIT_HOME=PATH`, with the folder to fill in. It is the one
                                        # step that names the home's variable. A socket path that is too long
                                        # offers it (web.md § 4)
```

**One root, and every folder derived from it** ([`config.md`](config.md)
§ 2; [ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md)). Each
folder is `home()` joined with its place in `home.toml`, which declares
every folder femkit uses there. So no folder of femkit's is chosen apart from
the others, and no two folders can disagree about which home they are in.

- The `femkit` link is `env bootstrap`'s, and lies outside the home. `dirs`
  names no folder for it ([`envs.md`](envs.md) § 8.3).
- Where an environment lies is the package manager's to say, asked by the
  environment's name ([`envs.md`](envs.md) § 3.1). No folder of `dirs` holds
  an environment.
- The web server's supervisor imports this module ([`web.md`](web.md) § 4).
  So the module imports only the standard library and the core's
  `sentence`, `errors` and `paths` at its top. It imports what it needs of `actions`, to offer a
  refusal's next step, where that refusal is made. It imports the home's
  model, with the one TOML reader, where the rule is first read.
- `schema check` loads the same file by the same model, under its context's
  definitions. So a home rule that does not load is refused there, at its
  key, and no command meets it first.

`core/paths.py` holds the one test that a path lies within another, such as
a compiler within a prefix, or a test's directory within a build tree. It
also holds the one walk to the nearest existing parent of a place not made
yet:

```python
def inside(path, root) -> bool          # resolves to root or below it; nothing, or an empty path, is not inside
def nearest_existing(path) -> Path | None   # path or its nearest existing parent: whose disk, whose permissions
def checkout() -> Path                  # the checkout femkit runs from; it is never installed (envs.md § 8)
def definitions() -> Path               # its shipped definitions, checkout()/femkit/data, which
                                        # Context.from_process fills a context with (api.md § 2.4)
```

It lies below every module that reads a file of the checkout: the
schema's manual, the command line's and the reports' declarations, the
home's rule.

`FEMKIT_HOME` is read from the environment on every call. No other module
reads it, or builds a path of the home.

## 4. Persistence — `core/persist.py`

**Every file femkit writes is read back by one reader**, `read_record(file,
model)`, never by a second. It lies in `schema`, beside the loading of a
declared file (§ 2), and reads the file's bytes through this module. Its answer is one of three: the file is absent;
it is read; or it does not read, and why. Every such file states its shape
(`schema`). A file that states none, or states a shape its model does not
read, is there and does not read. The reader then says the shape it reads
(§ 2). It never converts the file into that shape. Not built yet
(plan § 4, J): the environments' records (`manifest.json`, `checks.json`,
`summary.json`, `spec.json`) and the jobs domain's records other than the
machine record and the stage programs' documents, a job's `end-NNN.json`
and `gone-NNN.json` among them, state no shape.

**A netCDF file of the one store** is read back by the same `read_record`.
Such a file is a study's kept definitions, a case's observables, a read's
standard form, or what an output translator gives
([`models.md`](models.md) § 3). `read_record` is the one door for every
file femkit writes in the control process, netCDF among them, and knows no
file's form but JSON text.

- A model whose file is no JSON text states how the file's bytes read,
  `READER`: a file of the one store's model states the store's one reader
  (`StoredFile`, [`models.md`](models.md) § 3). `read_record` reads the
  file's bytes and hands them to it, and holds the plain data it gives to
  the model. So the core imports nothing above it to read a file of the
  store ([`framework.md`](framework.md) § 1.1). The store's reader, its
  writer, its lock and the files it reads are
  [`models.md`](models.md) § 3's.
- A file's `schema` is held to its model, a stored file's as a record's. A
  file that is no netCDF, or that states another shape, is there and does
  not read.

```python
def atomic_write_text(path: Path, text: str, *, private=False, executable=False) -> Path
                                                       # temp file in the same directory, fsync, rename;
                                                       # private: this account's alone; executable: a program
PRIVATE_FILE, PRIVATE_DIR                              # 0600 and 0700: a file, a folder this account's alone
def write_json(path: Path, data: Any, *, private=False) -> Path   # atomic; sorted keys, two-space indent,
                                                       # final newline
def json_text(data, *, ordered=False) -> str           # the one JSON writer: the text write_json writes, for a
                                                       # file among others; ordered: keys as the data holds them
def canonical_sha256(data) -> str                      # the one digest of a value: its canonical JSON (keys sorted,
                                                       # no whitespace, UTF-8). A case's ID, a fingerprint and a
                                                       # plan's digest are made so
def digest(data: bytes | str) -> str                    # the one SHA-256 of bytes or text in memory (text as UTF-8);
                                                       # canonical_sha256 and sha256 rest on it
def toml_text(data: dict) -> str                       # the text write_toml writes, for a file of a folder written whole
def write_toml(path: Path, data: dict) -> Path         # atomic
def write_stream(path, source, accept=None, *, replace=True) -> bool
                                                        # a stream (a file object, or blocks of bytes) written
                                                        # whole, or not at all. It takes its place only when
                                                        # accept takes the written file (an upload's digest).
                                                        # replace=False never writes over anything there: a
                                                        # FileExistsError
def copy_file(source, path) -> Path                    # atomic, as write_stream
def append_text(path, text) -> None                    # a log's lines added at its end, flushed and fsynced:
                                                        # the one appender, of an event log's records too
def touch(path) -> Path                                # made empty if absent; its time set to now
def remove(path) -> None                               # a file, or a folder with all it holds; absent is no error
def remove_emptied(top, files) -> None                 # each folder under top that held one of files (paths from
                                                        # top) and holds nothing now, deepest first; never top
def make_folder(path) -> Path                          # a folder, with the folders above it; there already is no error
def read_text(path) -> str | None                      # a file's text as its bytes hold it; None when no file is there
def read_bytes(path) -> bytes | None                   # a file's bytes; None when no file is there
def sha256(path) -> str | None                         # the one digest of a file, read in blocks of BLOCK bytes,
                                                        # since a download may be large; None when no file is there
def empty_folder(path) -> Path                         # an empty folder, whatever was there
def copy_tree(source, path, only=None, *, beside=None, into=False) -> Path
                                                        # a folder copied to a place not there yet: copied beside
                                                        # it and renamed in, whole, so an interrupted copy leaves
                                                        # nothing. `only`: just these files, by their POSIX paths
                                                        # from source. `beside`: files written with them, {POSIX
                                                        # path: bytes}, such as a demo's record. `into`: into a
                                                        # folder there already, each file over what is there, as
                                                        # copy_file writes it. It is the one copy of a template's
                                                        # files: `project new`'s, and a demo placed and replaced
                                                        # (projects.md § 7)
def write_folder(path, files) -> Path                  # a new folder holding files, {POSIX path: bytes}, at a place
                                                        # not there yet: written beside it and renamed in, whole
def move(source, path, *, replace=True) -> Path        # a file or a folder renamed to path: one rename on one
                                                        # file system, never a copy. replace=False never writes
                                                        # over anything there. A project renamed, moved to the
                                                        # trash or restored is moved so (projects.md § 7). A move
                                                        # between file systems is refused, `Refused` ·
                                                        # `cross-device`
def one_rename(source, path) -> None                   # the same refusal, found before the move: what its plan checks
def read_stream(path) -> Iterator[bytes]               # a file's bytes in blocks, never whole, opened without
                                                        # following a link
class ZipEntry: name, source, size, link               # one entry of a zip: its path in the zip, and its file with
                                                        # its size as measured, or a link's target
def zip_size(entries) -> int                           # the exact length zip_stream makes, from names and sizes
def zip_stream(entries, cut=None) -> Iterator[bytes]   # a zip's bytes, made as its files are read and written
                                                        # nowhere. Each entry is stored, not compressed, and every
                                                        # one is ZIP64. So its exact length, `zip_size(entries)`,
                                                        # is known from names and sizes alone: what a plan shows,
                                                        # and a download's Content-Length. entries: the POSIX path
                                                        # in the zip, and the source path with its size as
                                                        # measured, or a link's target, stored as a link. A source
                                                        # shorter when read than measured ends it there,
                                                        # `PlanStale` · `changed-since`. A longer one is sent cut
                                                        # at its measured size, so the length stays exact, and is
                                                        # handed to cut(source, measured)
def zip_bytes(files) -> bytes                          # the zip of files, {POSIX path: bytes}, in their order: each
                                                        # stored and dated alike, so the same files make the same
                                                        # bytes wherever they are made: femkit's zip of programs
                                                        # (jobs.md § 1.1)
def zip_members(data) -> dict | None                   # each file a zip holds, {POSIX path: bytes}, in its order:
                                                        # the one reader of a zip; None for bytes that are no zip —
                                                        # a project's own zip modules (models.md § 2)
def replace_folder(fresh, path) -> None                # fresh takes path's place whole: the old moved aside, fresh
                                                        # renamed in, the old removed; never a half of either
def unpack_single(archive, path) -> bool               # a gzipped tar's one top folder becomes path, whole
def link(path, target) -> Path                         # a symbolic link at path to target, a path from the link's
                                                        # folder or an absolute one, made beside it and renamed in
                                                        # whole. `env bootstrap`'s `femkit` link is made so
                                                        # (envs.md § 8.3)
def plain_value(text) -> Any                           # a TOML inline value, as a person types it, as plain Python
def json_value(text) -> Any                            # a JSON text, as plain Python: a file read through the door,
                                                       # a server's answer, a program's arguments, a request an
                                                       # address carries
def read_json(path: Path) -> Any                       # a file's JSON, its text read by json_value, the one reader
def read_document(path, empty="") -> TOMLDocument     # a TOML file to edit, its comments and order kept
def exact_number(text) -> Decimal | float              # a TOML float's text, as the exact decimal it states;
                                                       # it reads back a number in its file's form (below)
def toml_document(text) -> TOMLDocument                # a TOML text, as read_document reads a file: the door's
                                                       # text a person typed, never parsed elsewhere
def write_document(path, doc) -> Path                  # atomic
def document_set(doc, key, value)
                                                       # a key not there yet goes directly under the line showing it
def key_comments(text) -> list[KeyComment]             # every key and table header a TOML text writes or shows
                                                       # commented out, with the comment lines directly above it
class KeyComment: path, line, header, shown, value, comment
def head(text) -> str                                  # the comment lines a TOML text opens with, read as a key's
                                                       # are: a template's prose, which names its chapter
def key_line(text, key) -> int | None                 # the line, from 1, where a TOML text writes a key path, or
                                                       # the nearest key or table along it that it writes (§ 10)
def commented_text(data, comment, prose="") -> str    # the inverse of key_comments: the text of a file a person
                                                       # reads as their own, each key under its help, a `CommentedKey`
                                                       # value commented out, an `Inline` table on its key's line
                                                       # (a quantity). The one writer of such a file
class CommentedKey: value; class Inline: value        # a key left unset, shown with what it would take; a table
                                                       # written on one line
def private_dir(path: Path, *, make=True) -> Path   # 0700; refused when another account could enter it or
                                                   # replace it. make=False only refuses: what a plan checks
def open_private(path: Path, mode: str) -> IO   # 0600 from its first byte, never through a link.
                                                # "a" appends, "w" truncates, "x" creates exclusively
```

`config.toml` keeps its comments, its order and its layout through every
edit `config set` makes. It is read as a document, changed key by key, and
written whole and atomically. A key not there yet goes directly under the
line that shows it commented out, so it stands under its help
([`config.md`](config.md) § 3.2). No command edits a project's files
([`projects.md`](projects.md) § 7). tomlkit inserts a key at a given place
only through its own `Container._insert_at`. tomlkit's version range in
`control.txt`, and a test, hold femkit to it.

`key_comments` is the one reader of a template's help
([`projects.md`](projects.md) § 7). For each key it gives:

- its path from the text's root, and its line;
- whether it is a table header, and whether it is shown commented out;
- its value;
- the comment lines directly above it, with no blank line between, that are
  no key. They are read without their `#`, and joined by single spaces.

A comment line that reads as a TOML key or table header is a key shown, on
one line. A shown header heads the shown keys after it, until a key is set.
A statement's value may span lines. `head` reads the prose a text opens with
in the same way: the comment lines before its first blank line, each
without its `#`, joined by single spaces. It reads none where those lines
stand directly above a key, since they are that key's help.

`atomic_write_text` and `write_json` take `private=True` for a file only
this account may read, such as a pidfile. `private_dir` makes each folder it
creates `0700`. It refuses a folder above it through which another account
could replace what is inside:

- a folder owned by another account (root aside);
- a folder writable by others and not sticky (`/tmp` is sticky). A group's
  write counts, unless the group is this account's own private group, as a
  `002` umask makes every folder.

These rules hold for every file:

- Every file femkit writes goes through these functions. They create the
  parent directories.
- A file whose appearance means "done", such as a manifest or
  `prepared.json`, is written **last**, by one of these calls. That write is
  the commit point. The install script's control stamp follows the same
  rule in bash ([`envs.md`](envs.md) § 2.4).
- Appending is the one write that is not atomic: a log's lines, and an event
  log's records (§ 6). Each append is flushed and fsynced before it
  returns.
- Every read of a file femkit declares or writes goes through these
  functions too: `read_text`, `read_bytes`, `read_json`, `sha256`.
- **A file keeps each value in its own type.** A file femkit writes, TOML,
  JSON or the one store, is data, never text for a person. Each value is
  written in its file's form, by these functions alone:
  - a whole number as a whole number, in its digits, `12000`;
  - a double as the decimal Python writes for it, which reads back as the
    same double, `0.1`;
  - an exact number as its exact decimal, which `exact_number` reads back
    as the same number. TOML has no `p/q`, so a number with no decimal is
    refused;
  - in the one store, each value in its stored type
    ([`models.md`](models.md) § 3).

  A value on one line, as its file writes it, is written by the same form
  (`sentence.toml_line`). A number with its unit that a file's text names,
  such as a case's point in a stored file's provenance or a case's label,
  is written by the same form too, its unit after it
  (`sentence.file_number`). The rule by which a number is written for a
  person (`sentence.number_text`, § 12) never reaches a file.

## 5. Locks — `core/locks.py`

```python
SUBJECT                                 # a subject's name: letters, digits, `.`, `_` and `-`, from a letter or digit
LOCK = ".lock"                          # a lock file's ending, after its subject's name
def lock_name(subject: str) -> str      # its lock file's name; the install script holds the control
                                        # environment's lock by it, from its data (envs.md § 8.2)
def lock_path(subject: str) -> Path     # that file in the home's locks folder
@contextmanager
def subject_lock(subject: str, *, shared: bool = False) -> Iterator[None]    # raises Busy
def is_held(subject: str) -> bool       # held alone by another process: something else is changing it
def require_free(subject: str) -> None  # raises Busy while anyone holds it, shared or alone; takes nothing
def held_fd(subject: str) -> int        # the descriptor this process holds it on, to hand to a process it starts
def adopt(fd: int, by: str | None = None, next: Iterable[dict] = ()) -> None   # each next step as its Action's JSON.
                                        # A lock handed over: its file now names the receiver, and what ends its hold
def holders() -> dict[str, int]         # subject -> pid, from the kernel's lock table (/proc/locks): the
                                        # process that took the lock, which after a handover is not the holder
```

- **A lock can be handed over.** A process started with the lock's
  descriptor (`process.start_detached(keep_fds=...)`) holds it too. So the
  lock stays held for as long as either process runs. This is how `serve
  start` leaves its lock with the supervisor it detaches
  ([`web.md`](web.md) § 4).
- **Every lock stays in its home, and its promise holds within that home.**
  Subject locks lie in the home's `<locks>` ([`config.md`](config.md) § 2).
  A lock holds off only its own home's commands. No lock lies in a place
  every home shares: femkit has one user, and invents no concurrency between
  homes. What a home shares with the person's home is kept safe by what a
  second home never does. **A second home, such as a test, the manual's tool
  or a trial by hand, never installs into, delivers into, cleans or rebuilds
  the person's environments. It never writes the person's projects root.**
  It reads the person's environments and runs in them. On the person's word,
  the engine tier's `env validate` records its check results in each prefix
  exactly as it does for the person ([`testing.md`](testing.md) § 2.1).
  Every other contract's promise that a lock keeps something safe is this
  one, within one home: the control environment under a running femkit, the
  `web` environment under a running server, a project or the library under a
  writer.
- A *subject lock* is a non-blocking `flock` on `<locks>/<subject>.lock`,
  held for the `with` block. The solved package lists beside it are *package
  locks* ([`envs.md`](envs.md) § 4.3). The kernel releases a subject lock
  however the process ends, so there is no stale lock to detect.
- **Alone or shared.** What changes a subject holds its lock alone. What
  only uses it holds it shared: any number of users at once, and none while
  something holds it alone. A running web server holds the `web`
  environment's lock shared, so the environment is never removed under it
  ([`web.md`](web.md) § 4). `is_held` answers whether something holds the
  lock alone, that is, whether something is changing the subject.
  `require_free` refuses while anyone holds it.
- `Busy` means **another** process holds the lock. The process that holds it
  reads its own subject as not busy: `is_held` and `require_free` leave its
  own hold out. So what it observes under its own lock reads as it would
  under none.
- A subject is a stable name. Its lock file and its operations' folder are
  called by it. For example:
  - `env-ngsolve`, `machine-Sol`, `server-<host>-8000`;
  - `project-<name>`, with each `/` of the project's name written as a `.`.
    `names.flat`, the projects domain's one such function, makes it, and a
    trash entry's name uses it too;
  - `job-<the first 16 hexadecimal digits of the SHA-256 of a folder's
    resolved path>`, for a stage folder, wherever it lies
    ([`jobs.md`](jobs.md) § 5);
  - `control`, the control environment. A long-lived femkit process that
    runs from it, a web server's supervisor, holds it shared. The install
    script holds it alone, in bash with `flock`, only while it removes the
    environment and creates it again ([`envs.md`](envs.md) § 8.2).

  A name is made of letters, digits, `.`, `_` and `-`, and starts with a
  letter or a digit (`locks.SUBJECT`). A name outside this grammar is a
  defect where it is made.
- The operation declares its subject ([`api.md`](api.md) § 2). The operation
  runner takes the lock, not the operation. The runner releases it when the
  operation's apply asks ([`api.md`](api.md) § 3). One exception: the run
  door writes a job's word into a run once, whichever operation reads the
  run. It takes the run's stage folder's lock for that write alone,
  and says that a lock is held rather than waiting ([`jobs.md`](jobs.md)
  § 5.1).
- The lock file holds one line per holder: the holder's process, by its
  identity (§ 8), what it is, and the commands that end its hold. It holds
  them only so that `Busy` can name the live holders, and offer those
  commands as its next steps. Nothing is decided from its content. A holder
  alone rewrites the file; a shared holder adds its line. The install
  script's hold is the one exception: it writes no line, since it runs
  before Python and holds the lock only while no femkit can run from the
  control environment.

## 6. Event logs — `core/eventlog.py`

Every record of an event log holds its moment, as `core/clock.py` writes it
(§ 1):

```python
NAME_FORMAT = "%Y%m%dT%H%M%S.%fZ"                      # core/clock.py: the moment for a name; NAME, its pattern
def now() -> datetime                                  # this moment, in UTC
def stamp(moment=None) -> str                          # a moment as femkit writes it: `2026-11-24T09:30:00+00:00`
def moment_name(moment=None) -> str                    # as a name holds it: `20261124T093000.123456Z`
def from_name(text) -> datetime | None                 # the moment a name holds; None for a text that holds none
def from_stamp(text) -> datetime | None                # the moment a record's stamp holds; None for a text that holds none
```

```python
FILE = "events.jsonl"                                  # in its operation directory; nothing else names it
KINDS                                                  # the record kinds, in the table below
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
    steps: tuple[StepState, ...]   # each step: its ID, its outcome or `running`, its log (`StepState`). A surface
                                   # shows these
    running: str | None            # the step running while the run goes on; none once it ended or its writer is
                                   # gone. The page's progress says it, streamed as it changes
    finished_steps: tuple[str, ...]   # step IDs with step-end outcome done, in order
    failed_step: str | None
    interrupted: bool              # started, not ended, and the process that started it no longer runs,
                                   # by its identity (§ 8), never by its ID alone

class OperationAddress:            # in core/operations.py: `<subject>/<time>`, how a surface names a run
    @classmethod
    def at(cls, subject, moment) -> OperationAddress   # its time: `clock.moment_name`, `%Y%m%dT%H%M%S.%fZ`
    @classmethod
    def parse(cls, subject, time) -> OperationAddress | None   # None where either breaks its grammar
    def folder(self) -> Path
```

An **operation directory** is `<state>/operations/<subject>/<time>/` for an
operation on one subject. For an operation on no subject, or on several, it
is `<state>/operations/<operation>/<time>/`. `project demos` placing two
demos, and `study prep` writing a project's stages, are such operations. So
the folder's name never names one of its subjects as if it were the only
one. Its start record names every subject. The directory holds the event log
and each step's log, and nothing else names this path. An operation whose
apply runs each subject apart runs each as an operation on that subject,
with its own directory, and its result names each on its row. `env install
ngsolve elmer` is one: one install for each environment.

Each record has `time` (`core/clock.py`, from the operation's context). The
record kinds are:

| kind | its fields |
|---|---|
| `operation-start` | operation; request; subjects; basis, the facts its plan was made from; and process, its identity |
| `step-start` | step |
| `step-log` | step; and log, the running step's log, as the step reports it to the observer. The runner wraps every apply's observer to record it |
| `step-end` | step, outcome, log |
| `operation-end` | outcome |
| `cut` | file, measured: a file that grew after the plan measured it, and was sent cut at that size, in the file an outcome is. `Operation.stream` writes it while the file is made, after the operation's end ([`api.md`](api.md) § 2.3) |

A step outcome outside `StepOutcome` is a defect of the step. Progress, the
failed step, interruption, and what a resume may skip are folds over the
log. Nothing else records them. An operation's result becomes visible only
through its commit write (§ 4), never through the log.

## 7. State machines — `core/states.py`

A state machine says what state a subject is in, what may be done in each
state, and what code does there. The person decided that the machine itself
is data, one table per machine, and that code gives it only its facts. Every
machine observed from facts is built so. Its table lies in
`femkit/data/states/`, and its facts and predicates in its domain.

The one list of femkit's state machines, one row for each table in
`femkit/data/states/` with the module that gathers its facts, is rendered
from those tables by `schema docs` into
[`../formats/states.md`](../formats/states.md), each machine whole beside
it: its states with the rules that give them, what each allows and does,
its tasks and its refusals. Each table's contract names it where it states
its subject's rules; no document lists them again.

A stage is past its newest run. A job is past its first open stage, a
stage it can still run ([`jobs.md`](jobs.md) § 5.5): its facts are its
stages' states, and its own newest start and that start's end record. Only
`study prep` acts on a stage, so a stage's `[does]` names the states of
both tables.

Three machines lie outside this folder, each for its reason:

- an install's steps, a fold over its event log (§ 6;
  [`envs.md`](envs.md) § 2.3);
- the page's own machines: its one action machine, and its page state,
  which the address mirrors ([`web.md`](web.md) § 9). They hold nothing
  durable, and live in the page;
- the test runner's tier-run states, a machine outside femkit
  ([`testing.md`](testing.md) § 4.4).

One machine is declared in `femkit/data/states/<machine>.toml`, which holds
these keys:

| key | what it holds |
|---|---|
| `label` | optional. What a person calls its subject where a report lists it beside subjects of other kinds: doctor's row ([`envs.md`](envs.md) § 7.2), or a finding's `label` (§ 10) |
| `heading` | optional. The heading that the next steps its subjects' states allow stand under, where a report lists them together: a study's stages', or the parts' ([`workflow.md`](workflow.md) § 7) |
| `[states]` | its states, in order, each with the sentence that says when it is observed. A state's name is `[a-z][a-z0-9_]*`, as is every name a condition uses (`states.NAME`) |
| `[[rules]]` | in order: `state`, and `when`, the condition on the machine's named facts that gives that state. A condition joins names with `and`, `or`, `not` and parentheses. The last rule's `when` is `otherwise`, and only the last rule's is. A table may have `past` in place of that last rule |
| `past` | another machine, by its file's stem. Where none of the rules holds, the subject is in that machine's state, observed over the facts the binding hands it, with that machine's actions and words. Nothing of that machine is declared here again. A stage, past its own states, is in its newest run's |
| `[tasks]` | the machine's own tasks, each with its sentence. A task is what its code does to the subject, said in a plan and in an outcome. It is no state's action, and never a next step. Each `{name}` in its sentence is the value the subject gives (`Binding.values`), as in a refusal's sentence (`Machine.said(task, facts)`). A plan's step that is one of these tasks reads its sentence here, never in code. A task may carry `when`, its guard over the binding's facts: the task is done only where the guard holds (a stage's tasks, [`jobs.md`](jobs.md); a server's steps, [`web.md`](web.md) § 4). A task may carry `anew`: it makes the subject anew, so nothing the subject held before is there after (`Machine.makes_anew(state, facts)`; an environment's `build`, `restart` and `rebuild`, [`envs.md`](envs.md) § 2.2) |
| `[does]` | for a machine with `[tasks]`: each of its states, with the tasks its code does there, or an empty list where it does none. For a machine `past` another, each state of the tables down the `past` chain is listed too, but those of a table below that declares tasks of its own: their tasks are that table's, never listed again. Every other state is named, and a name that two tables of the chain share is refused. `Machine.does(state, facts)` gives a state's tasks, with each task's guard applied. Where the table lists no task, code does nothing and refuses, naming the state; `Machine.idle(state)` tells such a state. Each key and each task is checked at load |
| `[shows]` | for a machine whose subject the page draws as a card (a part, a stage and its run, a job): each state's word, one of the vocabulary's closed list ([`web.md`](web.md) § 7.6) |
| `[actions.<state>]` | each action the state allows, by its name. An empty table means none. An action's fields follow this table |
| `[next_from.<state>]` | `subject = "<name>"`: a state whose next steps are another subject's. The binding hands that subject by that name (`Binding.subjects`). A blocked stage's next steps are those of the held-back stage it is blocked by, and a waiting stage's those of the stage it waits on, each `source`; a stage prepared and not run takes its job's first open stage before it, `ahead` ([`jobs.md`](jobs.md) § 5.5). They stand in place of the state's actions, never beside them. Where the binding hands no such subject, the state's own actions stand |
| `[refuses.<state>]` | a state's own words for what it does not allow. Its fields follow this table |

An action in `[actions.<state>]` has `describe`, and one of four forms:

- `operation`: a registered operation, by its name. Its verb is looked up by
  that name only when its next step is built (`actions.verb`). It comes with:
  - `request`: its values. A text that is one placeholder alone, `{name}`,
    is the value the subject gives it. A key the subject leaves unset is
    left out.
  - `fills`: the fields of its request that it asks of the person before it
    runs. Each is its field's whole fill. A field the request does not
    require may be left unset at will. Its choices are the field's
    declaration's. Where the binding narrows them for the subject
    (`Binding.choices`), they are the names its facts give: `study prep`'s
    `engine` offers the engines that can solve the study, and a held-back
    solve's prep the other engines that can solve its case
    ([`jobs.md`](jobs.md) § 5.5). Where the names its facts give are none,
    there is nothing to choose, and the action offers no step.
- `shell`: a line that is no operation, such as the control environment's
  install script. Each `{name}` in it is the value the subject gives under
  that name (`Binding.values`), such as an orphan environment's folder.
- `subject = true`: its steps are its subject's own, which that subject's
  code gives. A job that finished offers the line it ends with, which prep
  wrote into its request ([`jobs.md`](jobs.md) § 1.2).
- none of these: the action is allowed, and asks nothing of a person. It is
  never offered as a next step; what is done there is the machine's
  `[does]`.

What code does in a state is never an action: it is a task.

`[refuses.<state>]` holds:

- `code`: the refusal's code, in kebab-case;
- `describe`: its sentence. Each `{name}` in it is the value the subject
  gives under that name (`Binding.values`), as in a shell line;
- optionally `kind`: `busy` where the state is another process holding the
  subject's lock (§ 9), else `refused`;
- optionally `subject`: what the refusal is about, where it is not the
  subject's own name. It is one placeholder alone, a value the subject
  gives, such as a changed file or a run;
- optionally `answers`: the actions it answers, by their names in a state's
  actions, of its table or of one down its `past` chain, such as a job's
  `launch`. A row without it answers every action, and what its code does
  not do in the state (`Machine.idle`).

Every action the state does not allow is refused with these words
(`Machine.require`), where the row answers it, and the refusal's next steps
are the state's. A state with no `[refuses]` row, or whose row does not
answer the action, refuses with `not-allowed`, naming the state: a job's
cancel, where its state's row answers its launch alone. No code writes a
state's refusal by hand. A state down the `past` chain is refused in the
words of the table it belongs to.

One kind of refusal is the check's, not the table's: a state that stands
on findings, such as a part's `errors` and `uses_errors`
([`projects.md`](projects.md) § 8). The action it does not allow is refused
`has-findings` by the check that finds them, carrying every finding it rests
on (§ 9). The table offers that action in no such state, and declares no
`[refuses]` row for it. The state and the refusal read the same findings,
through one function.

```python
class StateTable(Model)                    # the schema of a machine's file; each of its rows by its own
                                           # model: RuleRow, ActionRow, TaskRow, NextFrom, RefusalRow
OTHERWISE = "otherwise"                    # the last rule's condition, and only its
NAME                                       # a state's or a fact's name, `[a-z][a-z0-9_]*`
GRAMMAR                                    # a condition's grammar, in words, as a refusal says it
def condition_names(text) -> list[str]     # the fact names a condition uses, in order; a ValueError for a
                                           # text outside the grammar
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
    tasks: frozenset[str]                           # each of the machine's own `[tasks]` that code does by name;
                                                    # checked at load
    subjects: Mapping[str, Callable[[F], Any]]      # each other subject `[next_from]` names, from the facts
    drawn: bool                                     # its subject is drawn as a block: `[shows]` required
    past: Binding | None                            # for a machine `past` another: that machine's binding,
    hands: Callable[[F], Any] | None                #   and the facts it hands it; both or neither
def provide(bindings: Iterable[Binding]) -> None   # every binding of femkit's, each module of the registry's
                                           # MACHINES' bindings, handed at femkit's start (api.md § 6)
def bindings() -> list[Binding]            # those handed: what `schema check` loads every table bound to, one
                                           # to one. Asked before the start, it is a defect
def load(path: Path, binding: Binding[F]) -> Machine[F, Enum]   # the one loader: the table, bound.
                                           # Its states are an enumeration of texts, named after the machine
class Rule; class Allowed; class Refusing # a rule as loaded; what a state allows, as a next step is built
                                           # from it; a state's own words for what it does not allow
class Machine:                             # observe(facts) -> state: its own, or past it the other
                                           # machine's. own(state) -> whether it is its own. allowed(state).
                                           # named(facts) -> the facts its own rules read, by name: what a
                                           # record of another subject keeps of it. observe_named(named) ->
                                           # its state from those, none where one is lacking.
                                           # next(state, facts, *only) -> each next step; given `only`,
                                           # the steps of the actions it names alone. word(state) -> its block
                                           # word. refusal(state, facts, name, action, label) -> the
                                           # refusal it says to what it does not allow, `[refuses]`'s or
                                           # `not-allowed`. require(state, action, facts, name, label) ->
                                           # the action, or that refusal raised. said(task, facts) -> its
                                           # task's sentence. does(state, facts) -> the tasks its code
                                           # does there, each guard applied.
                                           # makes_anew(state, facts) -> whether one of them is `anew`.
                                           # idle(state) -> whether it does none there. label, heading ->
                                           # its table's words. seen(address, facts, offered) -> the
                                           # subject as a view shows it, a `Seen`
@dataclass(frozen=True)
class Seen(Generic[F]):                    # one subject as a view shows it, by its address:
    address: str                           #   its address (projects.md § 5)
    state: Enum                            #   its state, the member observed
    word: view.Shows | None                #   the state's block word, for a subject drawn as a block
    next: tuple[actions.Action, ...]       #   its next steps, as its table gives them (Machine.next)
    facts: F                               #   the facts it was observed from, which code alone reads
```

- **Facts** are gathered by one function per machine, in its domain module.
  It reads durable things into named values: directories, records, event
  logs, a scheduler's answer, file hashes. It reads them once for each
  observation. Every question code asks of the subject then is asked of those
  facts, never by reading the files again. Nothing else is code. A condition
  is written over those names in one small grammar, which `core/states.py`
  reads.
- **Closed and total.** These are checked when the machine loads, and each
  failure is a `DefinitionError` at its key path:
  - the last rule is the `otherwise`, and only the last rule is;
  - every state is produced by some rule;
  - every state has an action row, possibly empty;
  - a condition stays inside its grammar, and names only the facts the
    binding names;
  - a request names only values the subject gives;
  - every state and every action the binding's code reads is declared;
  - a machine `past` another names the machine its binding hands its facts
    to (`Binding.past`). That machine loads bound to that binding, and does
    not itself name the first one as its `past`. The binding names the
    other's binding, so no machine is found by its name in whatever happens
    to be imported;
  - a refusal is a state's. Its code is kebab-case, its sentence names only
    values the subject gives, its `subject` is one of them alone, and each
    action it `answers` is one its table or a table down its `past` chain
    declares;
  - a task's sentence names only values the subject gives;
  - a binding whose subject is drawn as a block says so (`Binding.drawn`),
    and its table's `[shows]` gives every state one word of the
    vocabulary's list. A table of a subject not drawn has no `[shows]`.

  The catalogue loads each table by its own rules ([`definitions.md`](definitions.md) § 2).
  `schema check` checks that every action names a registered operation whose
  request has each field the row fills and asks. It also loads every table
  femkit ships, bound to its binding: every binding femkit's start handed
  (`bindings()`, [`api.md`](api.md) § 6). Tables and bindings match one to
  one. A table that is no binding's, or a binding of no table, is refused.
  So a table that lacks a fact or a state the code reads is refused there,
  and never first met while the code runs. A domain's `load` checks the
  rest it gives, once per invocation (`catalogue.machine(ctx, binding)`),
  and names no verb until a next step is built.
- **A state is the loaded enumeration's member.** Code that acts on a state
  compares it with the member of the machine it observed by: `state is
  m.states.ready`, with `m` from the same invocation. It never compares a
  state's name as text. Its binding lists each state it reads so (`reads`).
  A result holds the state's name as a text, as its JSON does.
- **One shape for a subject seen.** A view answers, for a subject's address
  ([`projects.md`](projects.md) § 5), in one shape, `Seen`: its state, the
  state's word and its next steps, with the facts it was observed from,
  which code alone reads. Two views answer in it: the opened project, for
  each part ([`projects.md`](projects.md) § 8), and the opened run folder,
  for each stage and job ([`jobs.md`](jobs.md) §§ 1, 5.5). A view observes
  each subject once in an invocation, and holds what it saw for it, so every
  caller reads the same state ([`api.md`](api.md) § 2.4).
- **Never stored.** No module writes a state label to disk. Every state is
  observed from the facts. A state a view shows is observed once in an
  invocation, and held in memory for that invocation alone
  ([`api.md`](api.md) § 2.4). One named exception: a
  run's `finished.json`, the answer the one reader of "finished" records at
  the run's end for `job.sh`, which runs no Python ([`jobs.md`](jobs.md)
  § 5.2). A record of one subject that holds facts of another, such as this
  machine's record of its environments, holds those facts and never the
  other's state's name ([`jobs.md`](jobs.md) § 9.1): the facts the other's
  rules read, by name (`Machine.named`), from which its reader observes the
  state by the same table (`Machine.observe_named`).
- **One source of "next".** Refusals, findings, `doctor` and every next step
  read the machine's allowed actions. No message writes a remedy by hand.
- **One machine per subject.** The subject is the thing whose state it is,
  each machine's listed in [`../formats/states.md`](../formats/states.md).
  A count over subjects, such as a project's parts or a study's cases, is a
  summary, never a machine.
- `schema docs` renders the list and each machine from
  `femkit/data/states/` into `docs/formats/`, so a contract and a
  declaration cannot drift.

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

def tail(path: Path, lines: int) -> list[str]   # a log's last lines, read from its end, TAIL_BLOCK bytes at a
                                                 # time: a build log may be large
TAIL_LINES = 40                                  # the last lines every surface shows of a step's or a server's log
GRACE = 5.0                                      # seconds between SIGTERM and SIGKILL (below)
LOOK, CHUNK, PIPE                                # the pause between two looks at a process being stopped; the
                                                 # bytes read at a time from a child's output; a child's output
                                                 # handed to its caller as it comes
STATE, GROUP, START, ENDED                       # the fields of /proc/<pid>/stat it reads; the process states
                                                 # that run nothing
```

- A command is an argument vector, never a shell string. `stdin` is closed.
- `env=None` passes the current environment. Otherwise the process gets
  exactly the mapping given. Callers build environments from declared data.
  Nobody edits `PATH` or library paths by hand. The one fixed `PATH` is the
  confinement's system part, under the manager's activation
  ([`envs.md`](envs.md) § 5).
- With `log`, stdout and stderr go together to that file, for builds and
  checks. Without it, both are captured whole, for short answers a reader
  parses. `run` opens its log itself, with the standard library alone. The
  reason: a check program running inside an environment imports `process`
  and nothing else of femkit's ([`framework.md`](framework.md) § 1). So
  `process` cannot import `persist`, whose TOML library the environment
  does not hold.
- Each command runs in its own process group. A timeout or an interrupt
  stops the whole group: `SIGTERM`, then `SIGKILL` after `GRACE`. `GRACE` is
  5 s, the one grace for every process femkit stops.
- A non-zero exit is a result, not an exception. The caller decides.
- **One block owns a child.** Every process that femkit starts and then
  waits for, reads or stops is a `Child`. Such processes are a command `run`
  waits for, the web server's child under its supervisor
  ([`web.md`](web.md) § 4), and a run started on this machine
  ([`jobs.md`](jobs.md) § 5).
  - A `Child` starts in a session of its own. The exception is a run waited
    on: it stays in its launch's process group, so that Ctrl-C and a
    job's stop reach it (`own_group=False`). It is stopped alone, by the
    same escalation.
  - Its `stdin` is closed. Its output goes to a file, to the caller as it
    comes, or nowhere. The block opens that file itself, with the standard
    library: readable by its owner alone, never through a link, and begun
    empty, since a reader parses it.
  - `run` is a `Child` waited for with its timeout. When it has no log, it
    captures standard output and standard error apart. `start_detached` is a
    `Child` not waited for, and reaped later.
  - When femkit stops a process itself, it uses one escalation, with one
    grace, everywhere: `SIGTERM` to the whole process group, then `SIGKILL`
    after `GRACE`. A run launched earlier is never escalated. It gets one
    signal, by `signal`, and its run script's handler answers it
    ([`jobs.md`](jobs.md) § 5.4).
  - femkit starts one of its own Python programs with `dirs.femkit_argv` and
    `dirs.femkit_env`. That is the clean start every process for an
    environment begins from, which the envs domain's one door gives
    (`envs/start.py`, [`envs.md`](envs.md) § 5), with femkit's checkout
    alone as its `PYTHONPATH`. That is the door's one addition for femkit's
    own code, and femkit adds no filter of its own ([`envs.md`](envs.md)
    § 5.5).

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
                                                   # ended it, -9 for SIGKILL, as ProcessResult's is)

  def boot_id() -> str                             # the kernel's ID for this boot, which an Identity holds
  def identify(pid: int) -> Identity | None        # None: no such process of this account
  def start_detached(argv, *, env=None, cwd=None, keep_fds=(), log=None) -> Identity
  def reap() -> None                               # each process started detached that has ended, reaped, so its
                                                   # entry under /proc is gone (api.md § 2.4)
  def end(identity: Identity, *, grace: float = GRACE, group: bool = False) -> bool
                                                   # a process this command did not start, which femkit stops
                                                   # itself, such as a web server started earlier: the same
                                                   # escalation, to its group with group=True; only if alive().
                                                   # False when it was not running
  def signal(identity: Identity, sig: int, *, group: bool = False) -> bool
                                                   # one signal, never escalated: a run launched earlier,
                                                   # ended by its own handler; only if alive(). False when it
                                                   # was not running
  ```

  A process is identified by its ID and its start time on this boot, never
  by its ID alone. A signal goes only to an `Identity` that is `alive()`. A
  group is signalled only through its leader's `Identity`, and a run's
  session leader is one. A child that must not outlive its parent sets
  `PR_SET_PDEATHSIG`, and checks `getppid` after. `Child` does not do this:
  the child that needs it sets it itself ([`web.md`](web.md) § 4).

## 9. Errors — `core/errors.py`

```python
class Refusal(Exception):        # refused before acting: exit 2
    sentence: Sentence           # what it says: its template and its values, kept apart (§ 12); str() is the
                                 # sentence whole
    code: str                    # which refusal of its kind; without one of its own, its kind's: `plan-stale`
    subject: str | None          # what it is about: a setting, an environment, a file, an address
    next: tuple[Action, ...]     # what a person may do instead (core/actions.py), held by its type alone
    issues: tuple[Issue, ...]    # the findings it rests on, which each surface shows before its sentence,
                                 # as the earlier tool's refusal carries what it found

class DefinitionError(Refusal)   # a declared file does not load (§ 2); defined in core/schema.py
class Refused(Refusal)           # a state does not allow the action (§ 7)
class Unstated(Refusal)          # something the work needs is not stated outside the request, and femkit
                                 # never guesses it
class Busy(Refusal)              # the subject's lock is held (§ 5)
class ConsentDeclined(Refusal)   # the person said no, or there is no terminal and no --yes
class PlanStale(Refusal)         # the state changed between plan and apply (api.md § 3)
class UsageError(Refusal)        # the request's own problem: a field it needs and does not give, or one that
                                 # does not validate (api.md § 4.1)
```

Every refusal is one of these kinds, never a bare `Refusal`. A narrower
class that a domain keeps for itself is answered as the kind it belongs to.

- The kind tells a surface or a script what sort of problem it is.
- Its code and its subject say which problem it is, and what it is about,
  as a finding's do (§ 10). Every refusal names its code and subject.
- Its sentence is a template with its values, kept apart (§ 12). A surface
  prints the sentence whole. `--json` and the page receive the template and
  each value by its name ([`api.md`](api.md) § 4.2).
- Its next steps say what to do instead, wherever there is something to do.
  `errors` lies below `actions`: it names a step's type only to annotate
  them, and never checks them. Every surface gives a refusal by its one
  answer, `RefusalAnswer`, which checks each as an `Action`: the command
  line's text and its `--json`, and the page ([`web.md`](web.md) § 7). A
  step that is none is femkit's defect, said as every defect is.
- A request refused as a whole names no field to give
  again. So its refusal says why, and offers no next step
  ([`api.md`](api.md) § 4.1). Two options that clash are such a request:
  the refusal names both, in every command, in the one sentence
  `commandline.contradicting` says. A value that the request as a whole
  refuses is the other.
- A request that gives none of two options it takes one of (`either`,
  § 2) names both, in the one sentence `commandline.neither` says, and
  offers the request again with each.

A script, a surface or a test tells two refusals apart by kind, code and
subject, and reads a value by its name, never from the wording. What is
missing decides the kind:

- **A missing choice of a request is a `UsageError`**: a field the request
  needs and does not give, such as `engine-unchosen`. It is the request's own
  problem, and the request given again fixes it. A request that names what
  does not exist is a `UsageError` too.
- **`Unstated` is a statement missing outside the request**, which
  [`framework.md`](framework.md) § 4 refuses: a setting, the package manager,
  a scheduler's kind or command, a resource the study does not state, a
  machine's record. `machine-unchosen`, and `no-record` where this machine
  has no record, stay `Unstated`: each names what is absent on the machine,
  not a field ([`jobs.md`](jobs.md) § 3).
- A request that makes what exists already is `Refused`, as the state of
  the thing it names does not allow it.

A finding that a person should act on, but that does not stop the
operation, is an `Issue` in the result (§ 10), not an exception.
[`framework.md`](framework.md) § 4 says which findings refuse and which are
issues. A missing statement, or one that contradicts the record, refuses.
What a machine record says of a request is a warning. Any exception that is
not a `Refusal` is a defect or an unavailable system. The surface reports it
with the operation's log path, and exits 1.

## 10. Issues — `core/issues.py`

```python
class Issue(Model):
    severity: Literal["error", "warning", "info"]
    code: str                    # stable, kebab-case (`CODE`), e.g. "setting-unset"; another form is refused
                                 # when made
    subject: str                 # what it is about: an environment, a key, a file, an address
    label: str | None = None     # what a person calls the subject, where its address is not that
    sentence: Sentence           # what it says: its template and its values, kept apart (§ 12)
    message: str                 # one whole sentence for a person: the sentence written whole, never given
                                 # apart from it
    file: str | None = None      # the file it is about, as the person opens it: a project's file, from the
                                 # project's folder
    line: int | None = None      # the line of that file where its key stands. Every finding at a key has it, in
                                 # a TOML file as in a Python file; the door reads it from the file's text
    key: str | None = None       # the key in that file, its dotted path: `conditions.left.kind`
    right: str | None = None     # the one value that would be right, as the file would write it (TOML text)
    choices: tuple[str, ...] = ()  # the values that would be right, when more than one would do
    next: tuple[Action, ...] = ()  # what would resolve it (core/actions.py): operations that exist
    @classmethod
    def of(cls, refusal, severity, sentence=None) -> Issue # a refusal as an issue, its code, subject, next and
                                                           # sentence kept, unless another sentence is given:
                                                           # the one way, never by hand. The door's
                                                           # `finding_of` (projects.md § 6), built on it, places
                                                           # it at its part's file, key and line
```

`code` is what tests and programs match on, with each value by its name
(§ 12). The sentence's words are free to change.

- **A finding says where it is, and what would be right.** A finding about a
  project's part carries the file and the key the person opens in their
  editor. They are read through the door from its subject's address
  ([`projects.md`](projects.md) § 6), never formed by the domain that found
  it.
  - Where one value would be right, it is `right`: the digest a declared
    file has now, or a group's dimension in its promise.
  - Where several would do, they are `choices`, and the fix chooses none
    ([`web.md`](web.md) § 7.4): the condition kinds a formulation allows, or
    the groups a component promises.
  - One problem is one finding. A check says it once per key and code,
    however many values at that key show it.
  - A part named in a sentence is named by its address
    (`observables:layer_energies`). The project file is named as the
    project file.
  - Its message is a plain sentence. It leaves the file and the key to the
    finding, which shows them once.
- **`next` holds only operations that exist**, such as `study prep`,
  `project new` or `config set`. It never holds an edit of a file the person
  wrote, which femkit does not make ([`projects.md`](projects.md) § 7).
- **One value, or the choices, never both.** A finding holding both is
  refused where it is made.
- In a project, a finding is made through the door. `door.finding(opened,
  address, …)` reads the file from the address, and writes the key from its
  path. A part's check makes one with `Checking.issue`
  ([`models.md`](models.md) § 11.1).

## 11. Units — `core/units.py`

```python
class UnitTable(Model)                         # the schema of femkit/data/units.toml (definitions.md § 1)
class UnitEntry(Model)                         # one unit of it: a base dimension times a factor, or `equals`
DIMENSION_NAME, SYMBOL, PREFIX, NUMBER         # what a dimension's name, a unit's symbol, a prefix and a decimal
                                               # number read as
MEMORY_LETTERS                                 # a scheduler's `K`…`P`, each the table's binary multiple (below)
MEGABYTE, BYTE                                 # the one megabyte, the table's `MiB`; the canonical unit of memory

@dataclass(frozen=True)
class Quantity:
    value: Fraction                                # exact, in the canonical unit of its dimension
    dimension: tuple[tuple[str, int], ...] = ()    # each base dimension with its power, by name;
                                                   # no power is zero; empty for a plain number

class Units:
    def __init__(self, table: UnitTable)                           # every symbol of the table read, prefixed ones
                                                                   # included
    def unit(self, text: str) -> Quantity                         # a unit, or a product of them; `1` a plain number
    def si(self, dimension) -> str                                 # a dimension's SI unit, as a definition reads it
    def with_length(self, unit: str, length: str) -> str          # ``unit`` with each metre in it read as ``length``:
                                                   # `F/mm` for `F/m` in `mm`, `V` as it is; what an engine
                                                   # that takes lengths `drawn` is given a value in
                                                   # (translation.md § 6.4)
    def coherent(self, declared, dimension) -> str                 # the unit a value in SI is said in: the one its
                                                   # declaration writes, each SI prefix dropped where its
                                                   # unprefixed symbol is coherent, where that is one coherent
                                                   # SI unit of its dimension, `V` for `mV`, `m` for `nm`, `F/m`
                                                   # for `uF/m`; else `si`'s. The one spelling of a value's SI
                                                   # unit: every `units` the one store writes, a name under
                                                   # `defs`, and a value shown where no display unit measures it
    def measure(self, written, names=None, script=None) -> Quantity | list
                                                   # the one reader of the quantity form: `{value, unit}`, a
                                                   # plain number, or a definition's name from `names`. A text
                                                   # is an error whose right is the table to write; one that is
                                                   # no name is told to use a function of `script`, the file
                                                   # its caller names (framework.md § 1.1, rule 2)
    def convert(self, quantity: Quantity, unit: str) -> Fraction   # its value in that unit
    def between(self, value, held: str, unit: str) -> float | complex
                                                   # a number in the named unit `held`, in the named unit `unit`:
                                                   # one the store holds read by `sentence.stored`, an exact one
                                                   # (Fraction, Complex) as it is; then `nearest`, once; a complex
                                                   # one part by part
    def nearest(self, quantity: Quantity, unit: str) -> float      # its value in that unit, `convert`'s, as the
                                                   # nearest double: what a script and `between` are handed
    def nearest_in_base(self, quantity: Quantity, base) -> float   # `in_base`'s value as the nearest double: what an
                                                   # engine's write is handed in its base units
    def in_si(self, value: Fraction | Complex, unit: str)         # a number written in `unit`, in its canonical units,
                                                   # exactly; a `Complex` part by part: a definition's value
    def megabytes(self, count: int) -> int                         # ``count`` megabytes in bytes: the one megabyte
    def in_base(self, quantity: Quantity, base) -> Fraction        # its value in a set of base units: each base
                                                   # dimension's unit, as an engine's `engine.toml` declares them.
                                                   # It converts into an engine's units where no row of its map
                                                   # names one (§ 11.1)
    def canonical(self, dimension) -> str | None                   # a base dimension's canonical unit: `m`
    def of(self, dimension) -> list[str]                           # every symbol of it, prefixed ones included
    def shown(self, quantity, display=(), declared=None) -> str    # a quantity for a person: in the unit
                                                   # `displayed` gives, written by `sentence.number_text`
    def displayed(self, dimension, display=(), declared=None) -> str
                                                   # the unit a value of that dimension shows in: the first unit
                                                   # of `display` that measures it, else its canonical unit as
                                                   # `coherent(declared, dimension)` spells it

def number(text: str) -> Fraction              # one decimal number, as the grammar reads it, exactly: a table's cell
class UnitError(ValueError)                    # names the text, and what in it is wrong
```

An engine's `engine.toml` declares the base units `in_base` converts into,
its `units` ([`translation.md`](translation.md) § 6.4).

- **Definitions** ([`models.md`](models.md) § 3). A definition's `unit` is
  read by this table and grammar. It may be any product of its units, or `1`
  for a dimensionless value, which the grammar already reads as a plain
  number. femkit converts each definition into SI for the functions that
  read it, with an angle in degrees, its canonical unit (below). It converts
  each function's result back into its declared unit. A number given as a
  definition's `value` is a TOML number of its `type`, never a text, and is
  read exactly. A computed one is recorded as returned.
- **One quantity form**, everywhere a quantity is written: the person's
  parts, materials and studies, and femkit's own data
  ([ADR 0021](../decisions/0021-definitions.md) decision 2).
  - A field with a dimension holds a table `{value = <number>, unit =
    "<unit>"}`. The number is of the field's own type. A range is a list of
    numbers, under one unit.
  - Where the field may cite one, it may instead hold a definition's name,
    as the field's whole value (`"gap"`), never inside a table. The
    definition's dimension is checked against the field's.
  - A dimensionless field holds a plain number, or `{value, unit = "1"}`.
  - A field that names a unit (`display`, a column's unit) holds its text.
  - No quantity is written as a text. No expression is written either,
    except a function in `definitions.py` and, for a field that varies in
    space and accepts one, a field's formula (§ 11.1). A text where a
    quantity belongs is a finding, which says the table to write.
  - A study's axis states its values as plain numbers, and its `unit` once.
  - The kinds are `length`, `any`, `constant` and `unit`. `length` is a
    length's dimension. A coordinate is one, since only a geometry script
    writes a bare number ([`geometry.md`](geometry.md) § 3). `any` is any
    dimension, and allows a definition. `constant` allows no definition: a
    material's fields are of this kind, since a material cites nothing
    ([`projects.md`](projects.md) § 3).
- **Exact.** A number is read from its decimal text, such as `500`, `0.5`,
  `-3` or `1.602176634e-19`, as an exact rational, never through a binary
  float. A TOML number is read by the text the person wrote
  (`persist.exact_number`). It is held as that exact decimal in a model, so
  it writes back as written, and it is computed as a fraction. Every
  operation keeps it exact. A value is held in its dimension's canonical
  unit. That is coherent SI, with plane angle a base dimension of its own,
  held in degrees, so that a written angle stays exact. A radian would need
  π, and the table has none. A complex number is held exactly as a
  `Complex`, and a number the one store holds is read exactly by one rule,
  `stored`: both are the message renderer's, since every program a run
  carries needs them too (§ 12).
- **One grammar** reads a unit, such as `"F/m"`, `"W/m^2"` or `"C^2/(N
  m^2)"`, and nothing else. It reads unit symbols; `*`, `/` and
  juxtaposition (`kg m/s^2`), left to right; parentheses; and `^` with an
  integer. No quantity is read from text. No expression is read from text
  either, except a field's formula, by its own grammar beside this one
  (§ 11.1).
- **The table is data.** It holds:
  - each base dimension, with its canonical unit as written;
  - each unit, in order: either a base dimension times an exact `factor`, or
    `equals`, an expression of units above it; and whether SI prefixes apply
    to it;
  - each prefix, with its power of ten.

  Loading refuses three things:
  - a text that reads two ways: a unit that is also a prefixed unit, or two
    prefixed readings of one text;
  - a unit that is not positive;
  - a canonical unit that is not exactly one of its dimension.

  Memory is a dimension of the table, `information`. Its canonical unit is
  `byte`, and `KiB`–`PiB` are its binary multiples. A job's memory is
  compared with a queue's limit through them ([`jobs.md`](jobs.md) § 3). A scheduler's
  `K`/`M`/`G`/`T`/`P` letters map to them in one table,
  `units.MEMORY_LETTERS`. They are read as binary multiples, which is not
  measured.
- **Every size goes through this table.** A job's memory, a size counted in
  megabytes (the setting `web.upload_max_mb`, `serve`'s `--log-max-mb`), and
  a limit on what the page sends or is sent are each a quantity of
  `information`, converted to bytes here, by `Units.megabytes`. A megabyte
  has one meaning in femkit, `MEGABYTE`: the table's `MiB`, 1,048,576
  bytes, as a scheduler's `M` is. No module multiplies by 1024 or by
  1,000,000 itself.
- **Refused**, as a `UnitError` naming the text:
  - a symbol that is neither a unit nor a name given;
  - terms of different dimensions added or subtracted, quoting both;
  - a conversion to a unit of another dimension, naming both;
  - a power on anything but a unit symbol, or a power that is not an
    integer;
  - a division by zero;
  - anything outside the grammar.

  Raised inside a schema validator, a `UnitError` is that field's problem
  (§ 2).
- **Converted one way.** `convert` is the one conversion of an exact
  quantity into a named unit, and `in_si` of a written number, a complex
  one part by part, into its canonical units. `nearest` is `convert`, then
  the nearest double: the one step that turns an exact value into the
  double a program is handed. A length a script reads in its frame's unit
  is one ([`geometry.md`](geometry.md) § 2). `nearest_in_base` is its twin
  for a value an engine's write is handed in its base units (`in_base`). `between` is the one conversion of a
  number in one named unit into another: a number the store holds, read
  exactly by `sentence.stored` (§ 12), or an exact number a comparison
  computed from two of them, a fraction or a `Complex`, taken as it is;
  then `nearest`, once; a complex one part by part. So a difference of two
  stored numbers is never rounded before it is converted
  ([`models.md`](models.md) § 11.1).
- **Shown in one unit, written one way.** Only a surface shows a value to a
  person. `Units.shown` shows a quantity in the unit `displayed` gives: the
  first unit of the list it is handed that measures the quantity's
  dimension, else its canonical unit, as `coherent` spells it from the unit
  it was declared in: `V` for a value declared in `mV`. It writes it by the one writer of a number,
  `sentence.number_text` (§ 12). Which list each value is shown with, a
  study's display units or the unit it was declared in, is
  [`models.md`](models.md) § 3's.

### 11.1 A field's formula — a value varying in space

```python
class Formula                                   # a parsed field's formula: its tree, its dimension, the names it reads
    tree: tuple                                 # nested (operator, operands…); a leaf is a number's exact text,
                                                #   a coordinate, `pi` or a definition's name
    dimension: tuple[tuple[str, int], ...]      # as a Quantity's, worked out from its terms
    reads: frozenset[str]                       # the definitions it names
def Units.formula(self, text, names, coordinates) -> Formula   # the one reader of a field's formula: `names` gives
                                                #   each definition's dimension, `coordinates` the frame's
def Units.converted(self, formula, base) -> Formula   # a case's formula in an engine's base units: each
                                                #   definition's value by `in_base`, each angle a function reads
                                                #   by the one radian conversion; the operators kept
class FormulaError(UnitError)                   # names the text, the term, and what is wrong with it
```

Not built yet (plan § 4, T, slice 4): this section, its grammar, its
conversion and its speller, and data over the coordinates.

A field that varies in space may hold a **field's formula**, where its
formulation declares that it accepts one ([`models.md`](models.md) §§ 3,
4.3): `{formula = "rho0 * sin(pi*x/side) * sin(pi*y/side)"}`. It is called
"a field's formula" everywhere, never a material's dispersion model or a
chemical formula. One grammar reads it, here alone, beside the unit
grammar. That grammar is femkit's own, and small. A formula is never
evaluated, by femkit or as Python. It is parsed, its dimension is checked,
and it is handed on to each engine's input writer, which writes it in its
engine's own form ([ADR 0027](../decisions/0027-the-translation.md)
decision 3). This section is the one home of its rules, and
[`models.md`](models.md) § 3 points here.

- **Its terms** are these:
  - numbers, plain and read exactly (`2`, `0.5`, `1e-3`);
  - the coordinates `x`, `y` and, in a 3-D frame, `z`, each a length;
  - `pi`;
  - a definition of the project, by its name, with its dimension;
  - `+`, `-`, `*`, `/`, `^`, a leading `-`, and parentheses;
  - a function of the closed list that `femkit/data/units.toml` declares
    under `[functions]`. Each function is declared by its name, how many
    arguments it takes, and how a dimension passes through it. `sin`, `cos`
    and `tan` take a plain number, read as radians, or an angle. `asin`,
    `acos`, `atan`, `sinh`, `cosh`, `tanh`, `exp` and `log` take a plain
    number and give one. `sqrt` halves each power of its argument's
    dimension, and `abs` keeps it. Each takes one argument.

  Precedence: `^` binds tightest, and to the right; then a leading `-`;
  then `*` and `/`; then `+` and `-`. `*` and `/`, and `+` and `-`, are each
  read left to right.
- **Its dimension is its terms'.**
  - A product's dimension is the sum of its factors' powers.
  - A sum's terms are of one dimension.
  - Where `^`'s base has a dimension, its exponent is a plain number: an
    integer, or a fraction that leaves every power of the base's dimension
    a whole number. An area may take `^(1/2)`, which gives a length; a
    length may not.
  - A function's argument is as its row says.

  The formula's dimension must be the field's. No quantity in it is written
  as text, so a constant with a dimension enters by a definition's name. A
  sine of a length is refused: `sin(pi*x/side)`, never `sin(pi*x)`. The
  canonical units hold (§ 11): each coordinate is a length in metres, each
  definition is in SI, and an angle is in degrees. An angle handed to `sin`,
  `cos` or `tan` is turned into radians by the one radian conversion
  (below), never by the person or an engine.
- **Refused**, as a `FormulaError` at the field's key, naming the term:
  - text outside the grammar;
  - a name that is neither a coordinate of the frame, `pi`, a listed
    function nor a definition: "did you mean `side`?" (`nearest`, § 2);
  - terms of different dimensions added;
  - a function's argument that is not what its row takes;
  - a dimension other than the field's.
- **In a case**, a field's formula is its tree. Each definition it names is
  put in with its exact value at the case's point and its dimension: a
  `Quantity`, never a bare number ([`models.md`](models.md) § 5.3). So a
  formula that reads a swept definition is one per case. A function's
  argument keeps, in the case, the dimension it was checked with. `sin`,
  `cos` and `tan` read a plain number as radians, and an angle as an angle,
  in degrees as every angle is held, in every case alike.
- **Handed to an engine converted, in one direction.** Before an engine's
  input writer is handed a case, femkit converts the case here, by the one
  rule [`translation.md`](translation.md) § 6.4 states, as its engine's
  `lengths` says (`convert`, `in_base`, `with_length`). Each definition a
  formula names is converted so too. So the writer spells what it is
  handed, and converts nothing ([`framework.md`](framework.md) § 1,
  rule 3).

  **The one radian conversion** is stated here alone, and it is exact. An
  angle is held as its exact value in degrees, d. It enters a formula an
  engine is handed as the term `d * pi / 180`, whether a function reads it
  or a parameter does. `pi` is a term each engine spells, so no rounded
  number stands for it.

  **A formula is handed as its tree.** `Units.converted` puts each
  definition's value in the engine's units, and each angle by that
  conversion. It keeps the operators and functions as the grammar names
  them. Each engine spells them by its **syntax table**, declared in its
  `engine.toml` ([`translation.md`](translation.md) § 6.4;
  [`models.md`](models.md) § 6.1), through the one speller of a
  formula, `femkit/programs/engines/form.py`, never by code of its own. The syntax
  table holds the engine's spelling of each operator, of each function of
  `[functions]`, of `pi` and of each coordinate, and the line that names
  the coordinates a formula reads. Measured 2026-11-28:
  - Elmer: `Variable Coordinate 1, Coordinate 2`, then `Real MATC "…"`; its
    coordinates `tx(0)` and `tx(1)`; its power `^`.
  - NGSolve: its coordinates `x` and `y`.

  **A formula's coordinates are in the unit its engine reads the mesh
  in**, as the engine's `lengths` says ([`translation.md`](translation.md)
  § 6.4). The engine's mesh is in the component's frame unit. An engine
  told the factor from that unit to metres, as Elmer is, reads the mesh,
  and every coordinate a formula names, in metres; one taking lengths
  `drawn`, as NGSolve does, reads both in your drawn unit. Nothing is
  scaled back ([`models.md`](models.md) § 9.1).

**Data**, an array over the coordinates, is no text, and no grammar reads
it. It is either a definition returning a DataArray, kept by the one store,
or a netCDF file the person brings, read by the one store's reader (§ 4).
Its variable's `units` are read by this table and grammar, and so is each
coordinate's. `in_base` gives the factor from each into the engine's base
units, and these factors are handed to the input writer as converted values
([`models.md`](models.md) § 3).

## 12. The message renderer — `core/sentence.py`

```python
LONG = 60                                        # the one cut length, in characters (below)

@dataclass(frozen=True)
class Piece:                                     # one part of a sentence
    text: str
    apart: bool                                  # set apart: drawn as code on the page, between backticks on
                                                 # the command line and in a log
@dataclass(frozen=True)
class Sentence:                                  # a sentence, its values kept apart from its words
    template: str                                # its words, each value a placeholder of the grammar (§ 2.1)
    values: dict[str, tuple[Piece, ...]]         # each value by its name, formed by its type (below)
    def __str__(self) -> str                     # the sentence whole, each set-apart piece between backticks
    def data(self) -> dict; of(data)             # as JSON holds it, and read back whole: a program's document
    plain(text) -> Sentence                      # words no template shapes, set apart nowhere: a help's
                                                 # text, a library's own message

def say(template: str, **values) -> Sentence     # the one renderer: each value formed by its type
def in_file(value), command_words(words), returned(value), one_of(items)
                                                 # what marks a value whose Python type does not say its form
def spoken(name: str) -> Sentence                # a declared name in words: `photon_energy`, photon energy
def say_from(template, values) -> Sentence       # a table's sentence filled from what its subject gives: only
                                                 # the names its template holds
def lines(sentences, between="\n") -> Sentence  # several sentences, each kept whole: one to a line
def toml_line(value), from_home(path), word(w), typed(words)
                                                 # the writer of each form: a value from a file, a path,
                                                 # a word of a command line, a command line's words
Placeholder, parsed, PLACEHOLDER                 # the grammar's one reader (§ 2.1), and its pattern, which
                                                 # the page reads from the bundle's grammar (web.md § 8.1)
BARE                                             # a key TOML writes bare; it quotes any other. A key path
                                                 # (§ 2), an address and a template's keys read it

@dataclass(frozen=True)
class Complex:                                   # an exact complex number, with exact arithmetic: a material's
    re: Fraction                                 # complex data, a definition's complex value, a complex number
    im: Fraction = Fraction(0)                   # the store holds
def stored(value: int | float | complex) -> Fraction | Complex
                                                 # a number the one store holds, read exactly (below)
def number_text(value, unit: str = "1") -> str  # the one writer of a number a person reads: `0.025`, `1/3`, `5 nm`,
                                                 # `1.5 - 0.25i V` (below)
def numeral(value, unit: str = "1") -> Sentence  # a number as words of a sentence, by number_text, never set
                                                 # apart: a line's number, a count (below)
def file_number(value, unit=None, gap=" ") -> str  # a number with its unit a file's text names, in its file's
                                                 # form (§ 4): a case's point in a file's provenance, a label
def count(n: int, noun: str) -> str              # `n` and `noun`, plural unless it is one: `1 step`, `2 studies`,
                                                 # `2 meshes`: the one plural of a count a person reads
```

A sentence a person reads is made here: a refusal's (§ 9), a finding's
(§ 10) and a file's problem's (§ 2). One module forms every value in it, by
the value's type, in femkit's own process and in every program a run
carries.

- **A sentence is a template with named values.** A check writes its
  sentence once, beside it, and hands each value by its name:

  ```python
  raise UsageError(say("{name} would lie inside the project {project}", name=name, project=inner.name),
                   code="inside-project", subject=name)
  ```

  - The template holds the sentence's words, and sets no value apart
    itself: no backticks around a value, and no join. Both names
    above are set apart alike, because both are names.
  - A backtick the template writes marks a word of femkit's own as code,
    such as a command it names: `` `project check` ``.
  - A sentence of femkit's own, read from a table of its words (§ 2.1), is
    filled the same way.
  - `schema.render` fills a template that is no sentence, such as a
    command's argument list (§ 2.1).
- **Its values are kept apart from it.** A refusal, a finding and a file's
  problem each hold their sentence as a `Sentence`: its template, and each
  value by its name, as the pieces the value was formed into. A piece is a
  text, set apart or not.
  - `--json` and the page receive the template and the values as data
    ([`api.md`](api.md) § 4.2; [`web.md`](web.md) § 9.1). A test reads a
    value by its name.
  - The sentence written whole, each set-apart piece between backticks, is
    the refusal's and the finding's `message`. The command line prints it,
    and a log holds it.
  - A sentence a program makes in its environment, such as a stage
    program's stop or a parser's refused line, reaches femkit's own process
    whole: its template and its values. So the refusal or the finding made
    of it keeps them apart too.
- **Each value is formed by its type**, one form for each:

  | the value | its form | an example |
  |---|---|---|
  | a name or a word, a `str`: a key, a part's, a group's or a project's name, an option, a word the person typed | as it is, set apart | `` `bowtie` `` |
  | a number in its unit, the text `number_text` writes with the unit, `Units.shown`'s among it | as a name is | `` `0.1 m` ``, `` `1.5 - 0.25i V` `` |
  | a number, by its type: an `int`, a `float`, a `Decimal`, a `Fraction`, a `Complex` | by `number_text`, set apart; cut | `` `4` ``, `` `0.1` ``, `` `1.5 - 0.25i` `` |
  | a number in words, by `numeral`: a line's number, a count, a time | by `number_text`, never set apart | line 12; 3 of the shapes |
  | a value from a file, by `in_file`; a table, `true` or `false`, by its type | as its file writes it, TOML on one line, each number in it in its file's form (§ 4), never by `number_text`, set apart; cut | `` `{value = 0.1, unit = "m"}` ``, `` `"bias"` ``, `` `{value = 12000, unit = "m"}` `` |
  | a path, a `Path` | from `~` where it lies under the home folder, set apart | `` `~/projects/bowtie` `` |
  | a command line's words, by `command_words` | as a person types them: each word quoted for the shell only where it needs it, the words joined by spaces, set apart | `` `module load mamba` `` |
  | a value a person's Python returned, by `returned` | as Python writes it, on one line, set apart; cut | `` `array([1., 2.])` `` |
  | none, `None` | the word `unset`, not set apart | unset |
  | a list, a `list` or a `tuple` | each item formed by its own type, joined by `and` | `` `a`, `b` and `c` `` |
  | choices, by `one_of` | each item formed by its own type, joined by `or` | `` `elmer` or `ngsolve` `` |
  | a sentence's part, a `Sentence`: words the code chooses, a count (`count`), a declared name in words (`spoken`), `schema.meant`'s "did you mean" | as it is: its words never set apart, its values as they were formed | the project file; 3 steps |

  - In every form, a character that is not printable is written as its
    escape, such as `\x1b[A`. So no value breaks a line. An answer the
    person typed at a question is such a value ([`api.md`](api.md) § 3.1).
  - A text from a file keeps its quotes, `` `"4"` ``, never `` `4` ``. A
    value of the wrong kind reads right only so, and `right:` and `one of:`
    write it so, as the person types it back. A name stays bare, even where
    a file holds it as a text, such as the material a component names.
  - Each form has one writer, here. `text.show` and `text.path` write a
    value so outside a sentence ([`api.md`](api.md) § 4.4). A finding's
    `right` and `choices` are written by the form of a value from a file
    (§ 10), and `persist` writes a value on one line by that form too.
- **Numbers, read and written one way.** Every program a run carries
  reads and writes numbers as femkit does, so the one reading of a stored
  number, the one exact complex number and the one writer of a number a
  person reads lie here, beside the renderer that forms every value.
  - **A complex number is held exactly** as a `Complex`: its real and
    imaginary parts, each an exact rational, with exact arithmetic. It is
    the one exact complex number in femkit. A material's complex data is
    computed in it ([`materials.md`](materials.md) § 6), and a
    definition's complex value, written `[real, imaginary]`, is held as one
    ([`models.md`](models.md) § 3).
  - **A number the one store holds is read one way**, by `stored`. A whole
    number is itself. A double is read as its shortest decimal, exactly:
    the decimal Python's `repr` writes, the shortest that reads back as the
    same double. So the double nearest 0.1 is read as `1/10`, never as its
    whole binary expansion. A complex number is read part by part, as a
    `Complex`. The basis: that decimal reads back as the same double, so it
    loses nothing the double holds, and a value written as `0.1`, or
    computed as `5e-09`, reads as the decimal it was. It takes what the
    store holds alone, an integer, a double or a complex number, and
    refuses anything else, a fraction among them, which it would round
    through a double. Every reader of the store reads its numbers by it
    ([`models.md`](models.md) § 3).
  - **A number a person reads is written one way**, by `number_text`,
    wherever femkit writes one for a person: in a sentence (above); in a
    report's line or a table's cell ([`api.md`](api.md) § 2.3;
    [`web.md`](web.md) § 7.5); in a card's fact and a step's description.
    It never writes a number into a file: a file keeps each value in its
    own type, by `persist`'s forms (§ 4). It writes:
    - a whole number by its type, an `int`, such as a count, always in its
      plain digits, at any size: `25000` elements, never `2.5e+04` (the
      person, 2026-12-17: "plain digits for counts");
    - every other number, a measured value, exactly, in its shortest form,
      by its size whatever its fractional part: a plain decimal where its
      size is from 0.0001 up to below 10 000, `0.025`, `1500.5`, `200 Hz`,
      `2000 Hz`; with an exponent from 10 000 up and below 0.0001, as
      Python writes one, `2.50005e+04`, `2e+14 Hz`, `2.5e+04 V/m` for a
      value written `2.5e4`, `1e-09`, `1.602176634e-19`. Its digits always
      read back as exactly the number held (the person, 2026-12-17: "use
      the exponent form, scientific notion when it makes sense"; "i think
      beyond a couple of thousands human eye would not be able to make
      sense at first glance"; "by type, but when big numbers come in,
      scientific notion makes more sense"; "it reads better when we say
      200Hz or 2000Hz, so type is not the only thing");
    - an exact number with no decimal as `p/q`, `1/3`;
    - a double as `stored` reads it, so as its shortest decimal, written
      the same way: `0.1`, `1e-09`;
    - a complex number as its real part, then `+` or `-` and the size of
      its imaginary part, followed by `i`: `1.5 - 0.25i`, and `(1/7)i` for
      an imaginary part with no decimal (the person, 2026-12-17);
    - then its unit, after a space: `5 nm`, `1.602176634e-19 C`,
      `1.5 - 0.25i V`. A plain number's unit, `1`, is never written: `2`.

    Which unit a value is written in is not the writer's to choose: a
    quantity's is `Units.shown`'s (§ 11), and a value of the models
    domain's is [`models.md`](models.md) § 3's.
- **One cut length.** `LONG` is 60 characters. A value from a file, or one a
  person's Python returned, that is longer is cut to it inside a sentence,
  its last character `…`.
  - Nothing else is cut. A name, a path and a command line are needed whole
    to act on.
  - A finding's `right` and `choices` are never cut: the person copies them
    into the file.
  - Its basis: half of the 120 characters one sentence may take
    ([`../README.md`](../README.md) § 3.2, T2), so a cut value leaves its
    sentence room.
- **One joiner.** A list reads `a`, `a and b`, `a, b and c`: each item once,
  in its order, `and` for a list and `or` for choices. No other join is
  written.
- **Several problems, several sentences.** A file's problems are each its
  own sentence, at its key (§ 2). A refusal that holds several problems
  keeps each as its own sentence, a field a request lacks among them, with
  its help, and its `message` writes them one to a line (`lines`).
- **femkit's own sentences are filled the same way**, read from its tables
  of words (§ 2.1): each value set apart by its type, a step's own
  description handed as a sentence's part. `right:` sets its value apart,
  as `one of:` does.
- **Choices are set apart item by item**: `` `elmer` or `ngsolve` ``, never
  `` `elmer or ngsolve` ``. A request's closed list ([`api.md`](api.md)
  § 4.1, `commandline.neither`) and a file's are said alike.
- **One "did you mean".** `schema.meant` (§ 2) gives a sentence's part,
  `` ; did you mean `size`? ``, from `nearest`'s answer. Every sentence that
  offers the closest name ends with it.
- **One sentence for a name that is none of a field's choices.** A name
  that is none of a field's declared choices (`choices`, § 2) is said in one
  sentence, made from the field: the name, the field's title (`titled`),
  then the "did you mean", as in `` `elmr` is no engine; did you mean
  `elmer`? ``. The choices are the refusal's next steps or the finding's
  `choices`, never a second list in the sentence. Its code is the one its
  operation states today, such as `no-such-engine`.
- **A long list of choices takes one short line.** On the command line, a
  finding's `one of:` line names its choices in their order, the nearest
  first (`closest`, § 2). It names as many whole choices as fit in `LONG`
  characters, then how many more, in the command line's own words:
  `` one of: `ink`, `info`, `inset` or 87 more ``. One left over is named
  too, since its count takes as much room. `--json` and the page hold every
  choice.
- **A declared name in words** is `spoken`: `photon_energy` reads photon
  energy. It is the one function that makes a label from a name, a field's
  title (`titled`, § 2) among them.
- **Where it lives.** `core/sentence.py` uses the standard library alone and
  imports nothing of femkit's. So it lies below every other module of the
  core, `persist` among them, whose own sentences say their values through
  it. It holds the grammar's one reader, `parsed` (§ 2.1), for the same
  reason. femkit and the programs form a value by this one module, never by
  a second beside it.
  - It is declared in `programs.toml` with `beside`, as `process` and
    `clock` are, so it travels beside every program a run carries
    ([`framework.md`](framework.md) § 1).
  - So a stage program, an engine's parser and femkit itself form a value,
    and read and write a number, one way, and a run's log reads the same when a job runs with no femkit.
- **The format pages are documents, not sentences.** Their generator
  writes a value as Markdown code itself
  ([`definitions.md`](definitions.md) § 2.3).
