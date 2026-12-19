# Materials contract — the property list, the material format, libraries and importers

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** this contract decides the property list and each property's
name in each source. It decides the variables a dataset may vary with, and
the dispersion models. It decides the material format, the global library
and a project's own, and how a material is found. It decides how a component
assigns materials, how a property's data is worked out for a case, and the
importers. Other documents own the rest:

- An engine's keyword for a property is a row of that engine's translation
  table ([`models.md`](models.md) §§ 6.1, 9.1).
- Where a material's folder sits in a project is
  [`projects.md`](projects.md) § 2.
- The physics a property enters is the formulation's
  ([`models.md`](models.md) § 4).
- What the data means is
  [`../science/material-data.md`](../science/material-data.md): the
  conventions, the conversions, and each model's formula.
- The reasons are in [ADR 0014](../decisions/0014-materials.md).

## The short version

| rule | § |
|---|---|
| One **property list** names every property once, with its unit, its form, and its name in each source | 1 |
| The **variables** a dataset may vary with, and the **dispersion models**, are closed lists, declared as data | 2 |
| A **material** is a folder holding `material.toml` and its tables. Each property holds datasets, each named by its source. A dataset is a value, a table or a model | 3 |
| A material is found in the **project first, then the global library**. `GLOBAL/` names the global one explicitly. Where each material came from is shown | 4 |
| A component **assigns** a material, and a dataset for each property, to groups its contract promises | 5 |
| A case holds the **data it used**, never where it was found. A changed material makes new cases, and the old ones keep their runs | 6 |
| **Importers** are declared as data, one per source. Each writes a **new** material. A value without a source is refused | 7 |
| A property reaches an engine's input under **the keyword its engine's translation table gives it**. A property with no row is one the engine cannot take, and prep says so by name | 8 |

## 1. The property list — `femkit/data/properties.toml`

The list names every material property femkit knows, once:

```toml
[relative_permittivity]
description = "the material's relative permittivity"
unit = "1"
values = "complex"                 # real | complex
shape = "scalar"                   # scalar | tensor (3 x 3, in the component's frame)
depends_on = ["wavelength", "frequency", "photon_energy", "temperature"]   # the variables (§ 2) a dataset may vary with
equivalents = ["refractive_index"] # forms convertible to it, by material-data.md § 3

[refractive_index]
description = "the complex refractive index"
unit = "1"
values = "complex"
shape = "scalar"
depends_on = ["wavelength", "frequency", "photon_energy", "temperature"]
names = { refractiveindex_info = "nk" }  # its name in each source that has one
```

- **A name** is the property's plain name, written with underscores. A
  symbol is never a name.
- **`names`** gives each source's name for the property. An importer reads
  it to find the property (§ 7). A new source is a key here, not code. Each
  key is a declared source: an importer's, named by the stem of its file in
  `importers/` (§ 7). A key that names no source is refused when the list
  loads, and the refusal names the sources there are. An engine's keyword
  for a property is not a name in the list. It is a row of that engine's
  translation table, beside its conditions (§ 8).
- **A formulation** lists the names of the properties it reads. For each, it
  says whether it needs the property real or allows it complex
  ([`models.md`](models.md) § 4). A formulation never defines a property of
  its own.
- **An equivalent form** is a property that no formulation reads but a
  source gives. `refractive_index` is one: it is listed under
  `relative_permittivity`'s `equivalents`.
  - A material may hold a dataset under either property.
  - A formulation that reads `relative_permittivity` takes a dataset held
    under an equivalent. femkit converts it when prep makes a case (§ 6), by
    [`material-data.md`](../science/material-data.md) § 3. An input writer
    never converts it.
  - An assignment names the dataset under the property the formulation
    reads (§ 5).
  - One dataset name held both under the property and under an equivalent
    is a finding on the material, naming both.
- Every key of the list is listed in
  [`../formats/definitions.md`](../formats/definitions.md).
- **The entries** are two today. `relative_permittivity` is the one property
  `electrostatics` reads. `refractive_index` is its equivalent, which the
  first importer writes (§ 7). Other properties join with the formulations
  that read them. A formulation names the properties it reads from the list,
  and never states their unit or description. A formulation that names a
  property the list lacks is refused when it loads.

## 2. Variables and dispersion models — `femkit/data/dispersion.toml`

**The variables** a dataset may vary with are each named once, with their
dimension:

- `wavelength`: the vacuum wavelength, a length;
- `frequency`: 1/time;
- `photon_energy`: an energy;
- `temperature`.

The first three are one spectral position stated three ways. They convert
exactly into each other by
[`material-data.md`](../science/material-data.md) § 4.

The conditions a dataset states, today `temperature`, are declared once,
beside the conventions. Each must be a variable of the list. A condition
that is not is refused when the list loads. A property's `depends_on` names
the variables its datasets may vary with. A step kind names the variable it
supplies ([`models.md`](models.md) § 4.2).

**The dispersion models** are a closed list. The list is the data file, and
its keys are on [`../formats/definitions.md`](../formats/definitions.md).
Each model states:

- its name and its sentence;
- the property it gives;
- the variable its formula is written in;
- its parameters with their dimensions, as a list of terms where the model
  sums them;
- the convention its formula is written in;
- the section of [`material-data.md`](../science/material-data.md) that
  states it.

The list holds `sellmeier` and `drude_lorentz`. A model not on the list is
refused, naming the list. A model joins the list together with its formula's
code, its science section and its checks there. A test holds the list and
the code to each other: a model declared without a formula fails it, and so
does a formula of no declared model.

## 3. A material — `<name>/material.toml` and its tables

A material's single values are written in the one quantity form
([`core.md`](core.md) § 11):

- a plain number where the value has no unit: `value = 4`;
- `{value, unit}` where it has one;
- a range as `{value = [from, to], unit}`.

A value never names a definition, because a material cites nothing
([ADR 0021](../decisions/0021-definitions.md)). Its tables and formulas keep
their own shape.

```toml
schema = 1
display = "Gold"
formula = "Au"
aliases = ["Au"]                                   # other names it goes by, for you to read

[properties.refractive_index.johnson]
table = "johnson.csv"                              # beside this file
sha256 = "…"
interpolation = "linear"
convention = "exp(-iwt)"
source = "P. B. Johnson and R. W. Christy. Optical constants of the noble metals. Phys. Rev. B 6, 4370-4379 (1972), doi:10.1103/PhysRevB.6.4370"
range = {value = [0.1879, 1.9370], unit = "um"}

[properties.refractive_index.johnson.variable]
name = "wavelength"
unit = "um"

[notes]                                            # anything the person keeps beside it; read by no step
johnson = "Room temperature"
```

- **The file states its shape**, `schema = 1`, as every part's file does
  ([`models.md`](models.md) § 2).
- **`display`, `formula` and `aliases` are for a person to read.** `display`
  is required; the other two are optional. Nothing refers to a material by
  them, since its name is its folder's path.
- **The material's name is its folder's path in its library**, such as
  `gold`, `silicon_dioxide`, or, in a group, `metals/gold`. It follows the
  one name rule of [`projects.md`](projects.md) § 3.
- **A property holds one or more datasets**, each named by its source
  (`johnson`, `olmon_2012`). A dataset is exactly one of three kinds:
  - **`value`**: a real constant, with its unit where it has one. A complex
    constant is not built yet (plan § 4, M9).
  - **`table`**: a file beside `material.toml`. The dataset states the
    file's `sha256`, its `variable` and its `interpolation`. The `variable`
    gives a name from the variables list, and the unit its column is written
    in, which is of that variable's dimension. The `interpolation` is
    `linear` ([`material-data.md`](../science/material-data.md) § 5). The
    file is comma-separated text:
    - Its first row names its columns. A first row of numbers is a finding,
      since that row's point would be lost.
    - Then comes one row for each point, the variable strictly increasing.
      Blank lines at the file's end are ignored.
    - Each row holds the variable, then the value. For data that is not
      `real`, it holds the value's real and imaginary parts, in the
      dataset's convention: for `refractive_index` under `exp(-iwt)`, $n$
      and $\kappa$.
    - Each entry is a decimal number, read exactly. The values are in the
      property's unit.
  - **`model`**: a dispersion model's name from the list (§ 2), and its
    `parameters`, each a quantity in its declared dimension.
- **A table's digest is required.** A table without `sha256`, or whose file
  has another SHA-256, is a finding of `project check` at `sha256`. Its right
  value is the file's digest. So a person who writes a table by hand pastes
  the digest in, and a table changed under its material is seen. A table
  whose file is missing, unreadable, or not of the shape above is a finding
  at `table`, naming the line.
- **Every dataset states:**
  - its `source`: a citation a reader can check, with its DOI where there
    is one;
  - its `convention` for complex data: `real`, `exp(-iwt)` or `exp(+iwt)`;
  - its `range`: `all`, or `{value = [from, to], unit}` in any of its
    variable's forms;
  - its conditions where they matter, `temperature` for one;
  - `uncertainty`, where the source gives one.

  These are `stated` fields ([`core.md`](core.md) § 2). A dataset being
  written may lack them; each one missing is a finding of `project check`.
  `study prep` refuses a case that rests on a dataset lacking one. A model's
  dataset states the convention its model is written in. Any other
  convention is a finding that names the model's. A table's range is
  `{value = [from, to], unit}`, with from below to, both within the table's
  first and last rows. `all`, or a range beyond the rows, is a finding at
  `range` that names the rows' extent.
- **The values are the source's.** femkit checks their form: each key,
  unit, dimension, table row and digest. It never checks what they say of
  the material. A loss of either sign, or a parameter of any sign, is taken
  as written ([ADR 0033](../decisions/0033-a-finding-is-a-fact.md)).
- **Findings come in the order a person fixes them.** A table's shape comes
  before its digest, so the digest offered is that of a table that reads.
- A material file starts from one in femkit's project templates or in the
  library ([`projects.md`](projects.md) § 7), or an importer writes it
  (§ 7). Here is a fixed value, the layered capacitor template's
  `dielectric_2`:

  ```toml
  schema = 1
  display = "Dielectric 2"

  [properties.relative_permittivity.demo_value]
  value = 4
  convention = "real"
  source = "the layered capacitor benchmark's choice (docs/science/electrostatics.md § 9.1)"
  range = "all"
  ```

## 4. Where materials live, and how one is found

- **The global library** is `<projects root>/materials/`. It is the
  person's, and their projects share it. It is the folder of the one part
  kind that the layout declares with a library
  ([`projects.md`](projects.md) § 4).
- **femkit's shipped materials** are in `femkit/data/materials/`, starting
  with `vacuum`. Each is written as a template is, with the comment above
  each key as its help ([`projects.md`](projects.md) § 7). When
  `project new` or `project demos` finds the root without `materials/`, it
  makes the folder and copies the shipped materials into it. It records, in the
  library's own side file `materials/.femkit/shipped.json`:
  - each copied material's name;
  - the digest of femkit's files it was copied from;
  - each copied file's SHA-256.

  This is the one record shape, with one reader, of a copy femkit placed
  from its shipped data. A demo's record shares it
  ([`projects.md`](projects.md) § 7). The copied materials are the person's
  from then on.
- **A changed shipped material is offered, never applied.** When femkit's
  shipped material no longer has the digest its copy recorded, and the
  person's copy differs from femkit's file as it is now, `project check`
  says so. It says it for each library material the project uses, as an
  `info` finding `shipped-changed` on that material. The finding names the
  keys at which the person's copy and femkit's file differ; some may be the
  person's own edits. It also says where femkit's file is. Once the copy
  matches femkit's file, nothing is said. femkit never overwrites the
  person's copy; the person copies what they want. A record that does not
  read ([`projects.md`](projects.md) § 7) is a warning on it, `unloadable`,
  and no change is offered.
- **A project's own materials** are in `<project>/materials/`.
- **Finding a material by name:**
  - `GLOBAL/metals/gold` names the global library's material explicitly.
    The prefix is in capitals, and a name never is
    ([`projects.md`](projects.md) § 3).
  - Any other name, such as `metals/gold`, is looked up in the project's own
    materials first, then in the global library. A project's material takes
    priority, as the person's customization.
  - A name found in neither place is a finding of `project check` on the
    assignment's `material` key, `no-such-material`. It names the name and
    both places femkit looked in. Its right value is "did you mean" the
    closest name, by its whole name or its last step, in either place,
    written as the choice would be. With none close, its choices are the
    materials each place holds ([`core.md`](core.md) § 10). Where the root
    has no library yet, the finding says so, and its next step is
    `project new`, whose new project makes it, as `project demos` does too.
  - A name the name rule refuses, such as `Global/gold`, is `bad-name` at
    the same key. It says what in the name breaks the rule. Its right value
    is the name the person most likely meant.
- **Every load is checked.** The check covers:
  - each value's type and range rules;
  - every value's unit, read by the one unit grammar
    ([`core.md`](core.md) § 11), so that it converts to what each engine
    reads (§ 8);
  - a dataset's missing source, convention or range, as § 3 says.

  A library material is loaded and checked when a project names it. Its
  findings name its file by its full path, since it lies outside the
  project. The basic tests also check each shipped material.
- **Where each material came from is always shown.** For each case's
  assignment, `case list` shows the material's name, where that name finds
  it now (the project, the library, or nowhere), the dataset and its source:
  `gold_left ← gold (GLOBAL/metals/gold), dataset johnson — P. B. Johnson and R. W. Christy, …`.
  The same is shown on the page beside each assignment (plan § 4, G), and in
  every run's log and every result (plan § 4, T).
- **A moved project**, zipped and unpacked under another root, finds its
  `GLOBAL/` materials in that root's library. One missing there is a finding
  naming it.
- **Writes** go through the door ([`projects.md`](projects.md) § 6). A write
  to the global library, such as the seeding above or an import (§ 7), holds
  the library's lock. It is shown as its plan before it is applied. This
  section is that rule's one home.

## 5. The assignment — a component's `[assign]`

```toml
[assign.gold_left]                                 # a group the component's contract promises (geometry.md § 3)
material = "GLOBAL/metals/gold"
datasets = { relative_permittivity = "johnson" }
```

- **The table and its check belong to this package.** The check is declared
  beside the table, for the component's schema key, as
  `REGISTERS = Registration(checks={"geometry.component": check})` in
  `femkit/materials/assign.py`. It is registered at femkit's start, after
  the component's own check ([`projects.md`](projects.md) § 6;
  [`api.md`](api.md) § 6). It reads the component's groups through the
  layout's object types.
- **A material fills any group the component promises.** femkit never judges
  whether the group is a body ([`geometry.md`](geometry.md) § 7). A group the
  component does not promise is a finding at `assign.<group>`,
  `not-promised`, with the groups it promises as its choices.
- **A property with several datasets names one.** It names it under the
  property the formulation reads, among the datasets held under that
  property and its equivalents (§ 1). There is no default dataset.
- A study may vary a dataset as an axis: a sweep across its sources
  ([`models.md`](models.md) § 5).

## 6. A property's data for a case

When `study prep` makes a study's cases ([`models.md`](models.md) § 5.3), it
does the following for every property the physics reads, in every assigned
group:

- A body piece where the study's formulation reads a property, that no
  group gives a material and none holds, is stopped by the solve's groups
  check before the engine, `unassigned` (the person, 2026-12-15; moved
  there from `project check` by the person, 2026-12-18). The answer
  depends on that value, so femkit never fills it in, as it does for a
  held body below. It is a piece's, since only the built geometry says
  which groups fill a piece: a body group whose every piece another group
  fills needs no material of its own ([`geometry.md`](geometry.md) § 7.1).
- Two materials on one body piece two groups share, whose property the
  formulation reads at different values, are stopped by the same check,
  `two-values` ([`geometry.md`](geometry.md) § 7.1; the person,
  2026-12-18: "yes, stop it the same way").
- A material that holds the property neither under its own name nor
  under an equivalent form of it (§ 1) is an error of `project check` at
  the material's `properties.<property>`, `property-missing`, naming the
  study, the group it fills and the component. `study prep` refuses a case
  resting on it.
- The dataset is read and checked against its SHA-256.
- A dataset that varies with a variable the step does not supply is
  refused. An example is a table or a model under a `stationary` step, which
  supplies no variable ([`models.md`](models.md) § 4.2).
  - `project check` gives it as an error at the assignment's
    `datasets.<property>`, `dataset-varies`. The error names the variable
    and the step. It says what would be right: a dataset that holds there.
    For a static step, that is a `value` of the property at zero frequency,
    with its range `all`. It also says that no step femkit has yet supplies
    a wavelength (plan § 4, M9).
  - `study prep` refuses a case resting on such a dataset.
  - A `value` whose range is not `all` holds only where its range says,
    never at zero frequency. So it is refused under a static step the same
    way ([`material-data.md`](../science/material-data.md) § 7).
- Otherwise, the dataset is taken at the value the step's kind supplies,
  such as the vacuum wavelength or the frequency for a `frequency` step.
  That value is converted exactly to the dataset's variable. A case whose
  value lies outside the dataset's range is refused.
- An equivalent form is converted to the property the formulation reads
  (§ 1).
- Complex data is converted from its source's convention to the physics'
  convention, and the conversion is recorded
  ([`material-data.md`](../science/material-data.md) § 2).
- Every quantity is read by the one unit grammar ([`core.md`](core.md)
  § 11).

Each of these steps is built as an exact function of a dataset and the
variable's value, with the checks of
[`material-data.md`](../science/material-data.md) § 8. A case uses them once
the first step kind that supplies a variable, `frequency`, is built (plan
§ 4, M9). Until then, a case takes a `value` held under the property the
formulation reads. A value held under an equivalent form is a finding of
`project check` at the assignment's `datasets.<property>`,
`form-unconverted`. The finding says what would be right: a dataset of the
property the formulation reads. `study prep` refuses a case resting on it.

**Where the physics reads no property.** A condition whose kind fixes the
formulation's unknown itself may stand on a body, as electrostatics'
`potential` may ([`models.md`](models.md) § 4.3). The unknown is then held
throughout the body and on its surface, and the formulation reads no
property in it ([`../science/electrostatics.md`](../science/electrostatics.md)
§ 3.1). So none of the steps above is done for that body:

- no property is read of the material that fills it;
- no `property-missing`, `dataset-varies` or `form-unconverted` is found
  there;
- the study's cases hold no dataset of it, so a change to that material's
  data makes no new case of that study;
- each property there is **unspecified**: the material may lack it, its
  key missing or present with no dataset under it, or the body may be
  assigned no material at all,
  and asking for it gives nothing, never an error (the person,
  2026-12-15: a placeholder "unknown" or "unspecified" is fine where a
  dielectric constant, a modulus and the like are missing). Where an
  engine's input needs a value there, its map's placeholder is written
  ([`translation.md`](translation.md) § 6.2, `unspecified`).

A metal whose data is optical alone fills such a body in an electrostatic
study, as it fills it in an optical study of the same drawing.

**The case holds the data it used.** It holds:

- each material by its name in its library, never with `GLOBAL/`, so one
  material written either way makes one case;
- each dataset's name and its content, its source, convention and range
  among it.

It never holds where the material was found, or what else its file holds.
So copying a library material into the project, or editing its `[notes]`,
changes no case. Where each material was found is written beside each
value it gives, as that line's origin in the solve's input
([`models.md`](models.md) § 9.1).

A dataset edited after the case was written is new content. Prepping the
study again makes new cases. The old cases' stage folders are listed as
no longer made, and keep their runs ([`workflow.md`](workflow.md) § 4). Until then, `case list` flags
each case whose data differs from what its materials now hold. It names the
body, the material and dataset, and what differs. This is shown, and never
applied silently. Each step of `study prep`'s plan that writes a case
because its materials' data changed names the case it renews.

## 7. Importers — `femkit/data/importers/<source>.toml`

`material import SOURCE FILE --as NAME --library` and
`material import SOURCE FILE --as NAME --project PROJECT` read one source's
file. Each writes a **new** material: `NAME`'s folder, with its
`material.toml` and its table.

- `--library` writes it into the global library.
- `--project PROJECT` writes it into that project's `materials/`. The
  project is named by its path under the projects root. It is never taken
  from the folder the command runs in.
- The command takes exactly one of the two options (`either`), refused
  as every such request is: with neither, naming both, its next steps
  the import into the library and the import into a project still to
  name; with both, as two options that clash ([`api.md`](api.md) § 4.1).

The import never writes over a material that is there, and never into one,
because femkit changes no file the person wrote
([`projects.md`](projects.md) § 7). To add a source to a material they have,
the person copies the dataset's lines and its table from the imported folder
into theirs, and `project check` checks them.

The written file is one the person reads and edits as their own. Each key
stands under its help, as in a template:

- a model's parameters stand under the help the dispersion list gives them,
  and its terms are each a table of their own;
- a key the import cannot fill, such as a range, a temperature or an
  uncertainty the source does not state, is shown commented out under its
  help.

A condition the declaration maps must be a field a dataset states. One that
is not is refused when the declaration loads. Every refusal says what to do
instead:

- for an import over a material that is there: import it under another
  name, and copy its lines;
- for a file whose name gives no dataset's name: rename the file;
- for an unknown source: the sources there are.

An import whose name a library material also has says, in its plan, as a
warning `found-first`, that the project's material will be found first.

Each source is declared as data. Its declaration states:

- its file format;
- how its records map onto the dataset forms of § 3;
- the units its data is in;
- its names in the property list's `names`;
- every key a file may hold.

The dataset is named by the file's name, by the name rule: `Johnson.yml`
gives `johnson`. A key the declaration does not map, at the file's top or in
a record, is refused, naming it: `unmapped-key`. Nothing a file says is
dropped. The declaration lists the keys it knows of but does not map, each
with what it can state, so the refusal says it. A record that maps onto no
form, such as a formula the dispersion list lacks, is refused, naming it. A
record without a source is refused. A file holding several records is
refused, naming them, because one import is one dataset. So a refractive
index whose $n$ and $\kappa$ come as two tables, each on its own
wavelengths, is not imported: joining them would resample the source's
data. femkit never fetches a file itself; the person supplies it.

The first importer is for refractiveindex.info's files. There is one YAML
file for each material and source, and its data is in the public domain
(CC0). A file is read with PyYAML's `BaseLoader`, so every number stays text
and is read exactly. Its declaration,
`femkit/data/importers/refractiveindex_info.toml`, maps these records, as
[`material-data.md`](../science/material-data.md) §§ 3 and 6.1 say:

- `tabulated nk` and `tabulated n` to `refractive_index` tables;
- `formula 1` and `formula 2` to the `sellmeier` model.

Any other record is refused, naming it. Its `SPECS` block can state that a
file's wavelengths are in air, or that its index is relative to air. That
block is not mapped, so a file holding one is refused, naming it
([`material-data.md`](../science/material-data.md) § 4).

The file's other parts become these:

- `REFERENCES` becomes the dataset's `source`. Its links are reduced to
  their text, and their DOIs are kept.
- `CONDITIONS`' `temperature` becomes its `temperature`, in K. Any other
  condition is refused, naming it, and never dropped.
- `wavelength_range`, or a table's first and last rows, becomes its `range`,
  each number as the source wrote it. A formula without its range is written
  without one, and `project check` then asks for it.
- `NOTES`, or `COMMENTS` as older files call it, becomes the material's
  `[notes]`, under the dataset's name.

An import into the library of a root that has no library is refused,
`Refused` · `no-library`. Its next step is `project new`, whose new project
makes the library, as `project demos` does too (§ 4).

## 8. A property in an engine's input

Each property of a case reaches an engine's input under the keyword its
engine's **map** gives it: the rows `properties.<name>`, by its name in the
property list, one for each level of group
([`translation.md`](translation.md) §§ 4, 6.1). Each row gives:

- its outcome;
- the section and the keyword;
- the sign femkit's value takes there;
- the unit the keyword takes.

Every field is written out. A measured run holds each row it checks, and a
row no run has checked yet is written with its note
([`translation.md`](translation.md) § 5; [`models.md`](models.md) § 6.1;
[ADR 0027](../decisions/0027-the-translation.md) decision 25). The keyword
never comes from a material file or a library.

The match applies the row, as it applies a condition's row, and the
engine's parser spells the line from its writer input
([`models.md`](models.md) § 9.1; [`translation.md`](translation.md) § 7). The line holds the value in
the unit its row says. Its origin names the dataset, femkit's property and
the engine's keyword:
`relative_permittivity = value (femkit); Relative Permittivity = value (elmer)`.
A property the engine cannot take has its row all the same, `unsupported`
with its reason, and prep does with it what [`models.md`](models.md) § 7
says. A property with no row is femkit's defect, which the map's load check
finds ([`translation.md`](translation.md) § 8).

NGSolve's input is tables, from which femkit's library builds the solve
([`translation.md`](translation.md) § 12). Its rows are of the same kind,
each naming the section of the tables its line goes in, as a body's
`coefficient` ([`translation.md`](translation.md) § 12.1). Which engines
write one value as several keywords is not measured yet. Examples would be
a complex value's real and imaginary parts, or a tensor's components. Such
a row joins its engine's map once it is measured.
