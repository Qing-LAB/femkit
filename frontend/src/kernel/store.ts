// One store (web.md § 9.1): what the page holds while it is open — the page state, the documents read
// again after a change, the dialogs open, the runs, the notices, the text typed and not saved, a plan's
// marks, the scheme — each a store of this one primitive: a value, changed through its owner's own
// functions, read by a view through its hook, every reader drawn again when it changes. Nothing is
// written anywhere.

import { useSyncExternalStore } from "react";

export interface Store<T> {
  /** The value now. */
  get(): T;
  /** The value replaced, every reader told. */
  set(value: T): void;
  /** The value — or what ``select`` reads of it — as a view reads it, drawn again when it changes. */
  use(): T;
  use<S>(select: (value: T) => S): S;
}

export function store<T>(initial: T): Store<T> {
  let value = initial;
  const listeners = new Set<() => void>();
  const subscribe = (l: () => void) => { listeners.add(l); return () => { listeners.delete(l); }; };
  return {
    get: () => value,
    set: (next: T) => { value = next; listeners.forEach((l) => l()); },
    use: <S,>(select?: (value: T) => S) =>
      useSyncExternalStore(subscribe, () => (select ? select(value) : value)) as S & T,
  };
}
