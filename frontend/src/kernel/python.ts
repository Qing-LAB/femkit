import type { Field } from "../generated/schemas";
import type { KeyPlace } from "./toml";

// Where a script of yours reads a name under `defs` (translation.md §§ 9, 10): the chain written after
// the module's name at a place in its text — what the text editor offers and shows of a script's own
// keys, as it does a TOML file's by its key's place (`keyAt`). The module's name is the server's: each
// of a script's keys is labelled as a script writes it, `defs.<chain>`.

/** The name a script reads its names under, as its keys' labels write it: a label less its chain. */
export function aliasOf(keys: Field[]): string | null {
  const one = keys.find((k) => k.key && k.label.endsWith(`.${k.key}`));
  return one ? one.label.slice(0, one.label.length - one.key!.length - 1) : null;
}

/** The chain of names under ``alias`` at ``pos`` in a script's text: the names written before it, then
 *  the one being typed — up to ``pos`` while typing, the whole word with ``whole`` — `defs.frame.si|` is
 *  `["frame", "si"]`, `defs.|` is `[""]`; none where ``pos`` stands in no such chain. */
export function chainAt(text: string, pos: number, whole: boolean, alias: string | null): KeyPlace | null {
  if (!alias) return null;
  const start = text.lastIndexOf("\n", pos - 1) + 1;
  const stop = text.indexOf("\n", pos);
  const line = text.slice(start, stop < 0 ? text.length : stop);
  let end = pos - start;
  while (whole && end < line.length && /\w/.test(line[end])) end++;
  const named = alias.replace(/[\\^$.*+?()[\]{}|]/g, "\\$&");
  const found = new RegExp(`(?:^|[^\\w.])${named}((?:\\.\\w*)+)$`).exec(line.slice(0, end));
  if (!found) return null;
  const path = found[1].slice(1).split(".");
  const to = start + end;
  return { path, side: "key", from: to - path[path.length - 1].length, to };
}
