# ADR 0029: the page's theme is the person's to choose; femkit's defaults written to copy

**Role:** ADR

**Status:** accepted (2026-11-29), the person's; built. The
measure the colour-blind preset is held to, and its minimum, are technical
details settled when it is built; decision 3's sets amended 2026-12-01 (a
stage wears its section's colour)

**Authority:** the reasons and the alternatives only;
[`web.md`](../contracts/web.md) §§ 10.1, 10.3, 12,
[`config.md`](../contracts/config.md) §§ 1–2, 3.2, 3.3,
[`envs.md`](../contracts/envs.md) § 6.2,
[`definitions.md`](../contracts/definitions.md) § 2.2 and
[`testing.md`](../contracts/testing.md) § 3 own the rules

## Context

Every colour, size and other design value of the page is a token of
`femkit/data/web/theme.toml`, generated into the page's `tokens.css` when
femkit's reference files are written ([`web.md`](../contracts/web.md)
§ 10.1): one declaration, which only a change to femkit changes. A section of
the canvas, a wire and a stage kind are each told apart by colour beside
their icon and shape, and several of femkit's colours are reds and greens a
person with protanopia or deuteranopia sees alike.

The person, 2026-11-29:

> "can we also expose the color theme of each UI/cards to user so they can
> tune? different people may like different color, or may be color blind to
> certain settings"

and, offered a colour-blind preset:

> "yes, with that preset, and have a default set of templates (with .default
> as suffix so they are not used but will be updated/overwrite during
> installation) so user can always copy over to restore the default."

A first draft gave the person a file of colours alone, with a model of its
own. The person asked "why is colors.toml not part of theme.toml?", and,
offered the whole theme, answered "yes, allow all of it".

## Decision

1. **The person's theme, in femkit's own format.** The person's file is
   `<config>/theme.toml`, written in exactly the format of femkit's shipped
   `femkit/data/web/theme.toml` — its palette, its colour bindings, its
   sizes, type and everything else it holds — and read by the one theme
   model; there is no second schema and no rule of colours alone. It
   overrides only what it sets, laid over the shipped theme key by key; a
   key the shipped theme does not hold is an unknown name. Absent, the page
   draws femkit's theme. It is the one declared overlay of a shipped file by
   a person's: no other shipped definition is overridden by a person's copy,
   and no other two files of one kind are merged. The model and its writer
   of the tokens as custom properties lie in `definitions/`; the person's
   file is user configuration, which `config theme` reads; the page asks the
   operation page.toml names for it.
2. **Checked, and taken when the page loads.** The theme model checks each
   entry — an unknown name, a value it refuses — as a finding at its line,
   leaves that entry out, femkit's value kept, and takes the rest; one
   read-only operation, `config theme`, answers what the person's file
   changes — written by the one writer of the tokens — to the page, which
   applies it as the custom properties it already uses when it loads, and to
   the command line: no rebuild, no restart. A size the person changes can
   crowd the page; the template below restores it.
3. **Two templates, written at every install, never read.** `config init` —
   which every bootstrap runs first — writes, where one is absent or
   differs, reporting each `created`, `kept` or `rewritten`,
   `<config>/theme.toml.default`, femkit's whole theme with every entry
   commented out under its help, and `<config>/theme-colorblind.toml.default`,
   a preset setting only the colours it changes, so that every colour that
   carries meaning by its colour alone — the sets the page declaration
   declares: sections, wires, stage kinds and block words — stays apart under
   protanopia and deuteranopia. The person copies one to `theme.toml` to
   start from it or to go back to femkit's. *Amended 2026-12-01:* a stage
   kind wears the colour of the section it is made from, declared once
   ([`web.md`](../contracts/web.md) § 8.1), so its colours are the sections'
   set, and a theme's colour of a section reaches its stages.
4. **The preset measured.** A test holds each of those sets of colours apart,
   each colour from the others of its set, under a standard simulation of
   each deficiency, by a colour difference of at least a stated minimum, and
   every key of each `.default` file to a key of the theme under its help.
5. **The settings file's defaults too** (the person's answer, the same day):
   `config init` writes `<config>/config.toml.default` beside the theme's
   two, as they are written, never read — the settings file's template as
   femkit ships it, every key under its help and none set — so copying it
   over `config.toml` restores every setting's default.

## Alternatives not chosen

- **A file of colours alone, with a model of its own** — the first draft: a
  second schema beside the theme's, and the person asked why it was not the
  theme.
- **The theme chosen in the browser and kept there**, as the light or dark
  choice is: a second home of a value, lost with the browser, and no file the
  person can copy between machines.
- **A theme setting in `config.toml`**: the theme's values would become keys
  of the settings file, a second home of the theme's names.
- **The person's theme compiled into the page**: every change would need the
  page rebuilt, which needs the `web` environment.
- **A preset read by femkit**, chosen by a setting: a second file femkit
  reads; the person chose templates to copy.

## Consequences

- Each colour of `theme.toml` gains its help, one sentence saying what it
  colours.
- The one theme model lies in `definitions/`, below every domain that reads
  it; it reads femkit's theme, the person's laid over it, and the preset.
- `config theme` joins the `config` group; the page applies its answer
  through `kernel/styles.ts`'s `adopt`, which the page's policy allows.
- The shipped preset, `femkit/data/web/colorblind.toml`, is a file of the
  theme's own format, read by the same model.
