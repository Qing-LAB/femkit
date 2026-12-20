// The one notification stack (web.md § 9.2): what applied; what failed. A view says what
// happened; the stack is drawn once, by the shell. How many notices stay at once is the
// declaration's (`notices`); how long a notice stays, the theme's.

import type { Sentence } from "../generated/schemas";
import { store } from "./store";
import { measure } from "./tokens";

/** A notice: its tone, what it says — a text of femkit's own, or the server's sentences, each drawn from
 *  its data — and what it is about. */
export interface Note { id: number; tone: "ok" | "bad"; text: (string | Sentence)[]; title?: string }

let kept = 1;
const notes = store<Note[]>([]);
let next = 1;

/** How many notices the stack shows at once, as the declaration says: set by the shell. */
export function keep(count: number): void {
  kept = count;
}

/** Say ``text`` — a text, a sentence of the server's, or several, what it is about under its ``title`` — in
 *  the stack, in the tone of how it went. */
export function notify(tone: Note["tone"], text: string | Sentence | (string | Sentence)[], title?: string): void {
  const note = { id: next++, tone, text: Array.isArray(text) ? text : [text], title };
  notes.set([...notes.get(), note].slice(-kept));
  if (tone !== "bad") setTimeout(() => dismiss(note.id), measure("motion-linger"));
}

export function dismiss(id: number): void {
  notes.set(notes.get().filter((n) => n.id !== id));
}

export function useNotes(): Note[] {
  return notes.use();
}
