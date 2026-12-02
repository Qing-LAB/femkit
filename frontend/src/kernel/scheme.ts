// The scheme a person chose (web.md § 10.2): light or dark, one of theme.toml's schemes, or the
// system's — none chosen — offered by the declaration's switch, the system's first; remembered in this
// browser alone, never on the server. The choice is one attribute on the document's root, its name
// generated with the tokens; no element knows a scheme.

import bundle from "../generated/bundle.json";
import { store } from "./store";

const KEPT = "femkit-scheme";      // where this browser keeps the choice

const chosen = store<string | null>((() => {
  try { return localStorage.getItem(KEPT); } catch { return null; }
})());

function show(scheme: string | null): void {
  if (scheme) document.documentElement.setAttribute(bundle.attribute, scheme);
  else document.documentElement.removeAttribute(bundle.attribute);
}
show(chosen.get());

/** Choose a scheme by its name, or the system's (``null``). */
export function choose(scheme: string | null): void {
  try {
    if (scheme) localStorage.setItem(KEPT, scheme); else localStorage.removeItem(KEPT);
  } catch { /* remembered for this page alone */ }
  show(scheme);
  chosen.set(scheme);
}

/** The scheme chosen, by its name; ``null`` while the system's is followed. */
export function useScheme(): string | null {
  return chosen.use();
}

/** The colour scheme drawn now — the chosen scheme's, or the system's — as the tokens set it on the root
 *  (CSS `color-scheme`): what a drawing outside the page's styles, a Mermaid diagram, is told. */
export function drawnScheme(): string {
  return getComputedStyle(document.documentElement).colorScheme;
}
