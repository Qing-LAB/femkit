import type { Page } from "../generated/schemas";
import { choose, useScheme } from "../kernel/scheme";
import { Switch } from "../elements/Switch";

// The scheme switch (web.md § 10.2): the declaration's choices — the system's first, the default, then
// each scheme of theme.toml — as one switch in the top bar; the choice remembered in this browser alone.

const SYSTEM = "";      // the system's choice, which names no scheme

export function SchemeSwitch({ page }: { page: Page }) {
  const chosen = useScheme();
  return (
    <Switch label={page.controls.scheme.label} help={page.controls.scheme.help} chosen={chosen ?? SYSTEM}
            options={page.schemes.map((s) => ({ key: s.scheme ?? SYSTEM, icon: s.icon, label: s.title }))}
            choose={(key) => choose(key || null)} />
  );
}
