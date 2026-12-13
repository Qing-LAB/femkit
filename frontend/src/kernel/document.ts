// A read-only operation's document, for a workspace or a panel (web.md § 8.1): its request made from
// the page's context — each request field the server marks with the context it takes (`context`,
// core.md § 2) — run through the client, and read again when the context changes or a change was
// applied. The page names no field: the request model says which context each field takes.

import { useCallback, useEffect, useState } from "react";
import type { OperationInfo, RunAnswer } from "../generated/schemas";
import { Outcome, server } from "./client";
import type { PageState } from "./state";
import { store } from "./store";

/** The request ``op`` takes from the context ``state``: each field marked with a context, the value
 *  chosen for it. */
export function requestFor(op: OperationInfo, state: PageState): { request: Record<string, string> } {
  const schema = op.request as { properties?: Record<string, { context?: string }> };
  const request: Record<string, string> = {};
  for (const [field, part] of Object.entries(schema.properties ?? {})) {
    if (part.context && state[part.context]) request[field] = state[part.context];
  }
  return { request };
}

// Each apply that ended moves the generation on: every document is read again, since what it shows
// may have changed (web.md § 8.5).
const generation = store(0);

/** Say that a change was applied: every document on the page is read again. */
export function changed(): void {
  generation.set(generation.get() + 1);
}

export type Read = { kind: "waiting" } | { kind: "incomplete" } | Outcome<RunAnswer>;

// A read in flight, by its generation and its request: a document and a chooser asking for the same
// request at once take its one answer, so the server answers it once (web.md § 9.1). It is let go
// when it is answered: a later ask reads again.
const reading = new Map<string, Promise<Outcome<RunAnswer>>>();

function readOnce(op: OperationInfo, request: Record<string, string>, key: string): Promise<Outcome<RunAnswer>> {
  let held = reading.get(key);
  if (!held) {
    held = server.run(op, request).finally(() => reading.delete(key));
    reading.set(key, held);
  }
  return held;
}

/** The document of the read-only operation ``op`` for the context ``state``: waiting while it is
 *  read, incomplete while a context it ``needs`` — as the declaration says what a workspace or a
 *  panel needs — is not chosen, else the client's outcome. */
export function useDocument(op: OperationInfo | undefined, state: PageState, needs: string[] = []): Read {
  const request = op ? requestFor(op, state).request : {};
  const complete = !!op && needs.every((n) => state[n]);
  const key = op ? `${op.name} ${JSON.stringify(request)}` : "";
  const fresh = generation.use();
  const [read, setRead] = useState<{ key: string; outcome: Read }>({ key: "", outcome: { kind: "waiting" } });
  const load = useCallback(async (live: () => boolean) => {
    if (!op) return;
    const outcome = await readOnce(op, request, `${fresh} ${key}`);
    if (live()) setRead({ key, outcome });
  }, [key, fresh]);   // the request is the key's
  useEffect(() => {
    if (!op || !complete) return;
    let alive = true;
    void load(() => alive);
    return () => { alive = false; };
  }, [key, complete, fresh, load]);
  if (!op || !complete) return { kind: "incomplete" };
  return read.key === key ? read.outcome : { kind: "waiting" };
}
