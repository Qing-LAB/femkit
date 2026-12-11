// The server's sentences (web.md § 9.1): a refusal's and a finding's sentence comes as its template
// and its values (core.md § 12) — each value drawn from its pieces, a piece set apart drawn as code,
// never found by splitting the sentence on backticks — and a text of femkit's own, a word of femkit's
// between backticks drawn as code: one renderer for every place that draws a sentence.
import bundle from "../generated/bundle.json";
import type { Sentence as Said } from "../generated/schemas";

export interface Piece { code: boolean; text: string }

/** A placeholder of the core's grammar, `{name}` (core.md § 2.1), as the bundle carries the server's
 *  grammar (web.md § 8.1): its name is the first group. */
export const PLACEHOLDER = new RegExp(bundle.grammar.placeholder, "g");

/** Words of femkit's own — a template's, a help's, a word of the declaration — each part between
 *  backticks code. */
export function pieces(text: string): Piece[] {
  return text.split("`").map((part, i) => ({ code: i % 2 === 1, text: part }));
}

/** A sentence the server wrote as data: its template's words as femkit's own, each placeholder its
 *  value's pieces — a piece set apart as code, any other femkit's own words. */
export function drawn(said: Said): Piece[] {
  const out: Piece[] = [];
  let at = 0;
  for (const found of said.template.matchAll(PLACEHOLDER)) {
    out.push(...pieces(said.template.slice(at, found.index)));
    for (const p of said.values[found[1]] ?? []) out.push(...(p.apart ? [{ code: true, text: p.text }] : pieces(p.text)));
    at = (found.index ?? 0) + found[0].length;
  }
  return [...out, ...pieces(said.template.slice(at))];
}

/** A sentence of the server's, or a text of femkit's own, as its pieces: the one reading of both. */
export function piecesOf(text: string | Said): Piece[] {
  return typeof text === "string" ? pieces(text) : drawn(text);
}
