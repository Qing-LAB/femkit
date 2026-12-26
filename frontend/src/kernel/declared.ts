// What the server declares about the page (web.md § 8.1), and the operations it serves (§ 1): read
// once by the shell and given to every view and element. The page keeps no list of its own — its
// workspaces, groups, icons, words and controls, and every operation's group, command and values to
// fill, are all read from here.

import { createContext, useContext } from "react";
import bundle from "../generated/bundle.json";
import type { Carried, GraphNode, OperationInfo, Page } from "../generated/schemas";
import { PLACEHOLDER } from "./sentence";

export interface Declared {
  page: Page;
  operations: Map<string, OperationInfo>;
}

export const Declaration = createContext<Declared | null>(null);

/** The declaration and the operations, as the shell read them. */
export function useDeclared(): Declared {
  const held = useContext(Declaration);
  if (!held) throw new Error("an element is drawn outside the shell, which reads the declaration");
  return held;
}

export type ControlKey = keyof Page["controls"];
export type SayingKey = keyof Page["says"];

/** The words of one of the page's own controls (web.md § 11). */
export function useControl(key: ControlKey) {
  return useDeclared().page.controls[key];
}

/** One of the page's own sentences (web.md § 11). */
export function useSaying(key: SayingKey): string {
  return useDeclared().page.says[key];
}


/** One of the page's own sentences that is a template, its placeholders — the core's grammar,
 *  `{name}` (core.md § 2.1) — filled with ``values``. */
export function said(template: string, values: Record<string, string | number>): string {
  return template.replace(PLACEHOLDER, (whole, name: string) => (name in values ? String(values[name]) : whole));
}

/** The first of ``templates`` — a list the declaration gives, its `sentences` — whose every placeholder
 *  ``values`` holds a text for, filled; none when none is. A value the server sends as none, `null`,
 *  holds no text. */
export function sentence(templates: string[],
                         values: { [name: string]: string | null | undefined }): string | undefined {
  const fills = (template: string) => [...template.matchAll(PLACEHOLDER)].every(([, name]) => !!values[name]);
  const chosen = templates.find(fills);
  return chosen === undefined ? undefined : said(chosen, values as Record<string, string>);
}

/** What a wire of ``type`` carries, as the declaration colours it (web.md § 8.1): the declared key the
 *  type is — a part kind or an object type (`wires`), or a file type the declaration is served with
 *  (`file_types`) — or a form a translator of the project's gives, whose words the graph carries
 *  (``forms``, `Graph.forms`, web.md § 7.6); never a key it only begins with (`mesher` is no `mesh`);
 *  or none, drawn in the plain wire's. */
export function carried(page: Page, type: string, forms: { [type: string]: string } = {}): string | undefined {
  return type in page.wires || type in page.file_types || type in forms ? type : undefined;
}

/** The colour and the words of what a wire carries, by the key `carried` gives: a part kind's or an
 *  object type's, declared together; a file type's colour its category's, the name before its `/`, and
 *  its words those it is served with, or, for a project's form, those its graph carries (``forms``). */
export function carrying(page: Page, key: string, forms: { [type: string]: string } = {}): Carried {
  return page.wires[key] ?? { colour: page.files[key.split("/")[0]], says: page.file_types[key] ?? forms[key] };
}

/** A node's icon: its kind's, under its family — the one home of a node's icon (web.md § 8.1). */
export function iconOf(page: Page, node: GraphNode): string | undefined {
  return page.kinds[node.family]?.[node.kind];
}

/** How a node's card is told apart (web.md §§ 2.2, 8.1): the section whose colour and shape it wears, as
 *  its node gives it — a part's own, a stage's the one its kind is made from — and its kind's icon. */
export interface Look { section?: string; shape?: string; icon?: string }

export function lookOf(page: Page, node: GraphNode): Look {
  const section = node.section ?? undefined;
  return { section, shape: section ? page.sections[section]?.shape : undefined, icon: iconOf(page, node) };
}

/** A section's own look, as the legend and the banner's counts show it: its colour, its shape, its icon. */
export function sectionLook(page: Page, section: string): Look {
  return { section, shape: page.sections[section]?.shape, icon: page.sections[section]?.icon };
}

/** A node's kind as its card and its inspector say it: its kind, and its type within it where it has one. */
export function kindOf(page: Page, node: GraphNode): string {
  return [node.kind, node.type].filter(Boolean).join(page.says.between);
}

/** The family of the node ``address`` names (web.md § 8.1, `families`): the one the declaration is served
 *  with for its form's first word, the address grammar's (`addressed`); none for a form no family draws. */
export function familyOf(page: Page, address: string): string | undefined {
  const [word] = address.split(bundle.grammar.form, 1);
  return page.addressed[word];
}
