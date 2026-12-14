// The documents the page holds (web.md § 9.1): a workspace's document, its panels' and its choosers'
// choices, each the answer of a read-only operation (§ 8.1), its request made from the page's context —
// each request field the server marks with the context it takes (`context`, core.md § 2). Each is read
// once and held in the one store (store.ts), by its operation and its request, with the tag its answer
// carries (web.md § 1), and every part that shows it takes the one held: several asking at once take its
// one answer, and a part drawn again, or a workspace opened again, takes what is held while nothing has
// made it old or asked for its check. It is read again whole only:
// - when the context changes its request, which makes it another document;
// - after an action ended (`changed`): at once where a part shows it, else when one next does;
// - at a press of the workspace's Refresh (`refresh`): its document and its panels', sent with no tag.
// At two other moments it is checked: sent with its tag, an answer `unchanged` keeps what is held and
// draws nothing again, and a new answer takes its place:
// - when the page is shown again (`back`): the browser's `visibilitychange` to visible, or the window's
//   `focus`, since an editor in a window beside the browser hides no tab — every document shown at once,
//   each other one when a part next shows it;
// - while its answer says it is live (`live`, api.md § 2.3), at the interval of the motion token
//   `timing.follow`, until an answer says it is not.
// A document held with no tag is read whole where it would be checked, and so is one both made old and
// asked for its check. No view asks the client for a document itself. The page names no field: the
// request model says which context each field takes.

import { useEffect } from "react";
import type { OperationInfo, RunAnswer } from "../generated/schemas";
import { Outcome, server } from "./client";
import type { PageState } from "./state";
import { store } from "./store";
import { measure } from "./tokens";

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

export type Read = { kind: "waiting" } | { kind: "incomplete" } | Outcome<RunAnswer>;

/** A document by its operation and its request: what it is held by. */
function keyOf(op: OperationInfo, request: Record<string, string>): string {
  return `${op.name} ${JSON.stringify(request)}`;
}

// The documents read, each by its operation and its request: the one store's (web.md § 9.1).
const held = store<Record<string, Outcome<RunAnswer>>>({});

/** What the page keeps of a document beside its answer: what it reads, how many parts show it now,
 *  whether it is old — read before an action ended, or asked again while it was read — whether it is
 *  asked for its check, whether it is being read, and whether that read is a check, the tag its answer
 *  carries, and its next check while its answer says it is live. */
interface Kept {
  op: OperationInfo;
  request: Record<string, string>;
  shown: number;
  old: boolean;
  asked: boolean;
  reading: boolean;
  checking: boolean;
  tag: string | null;
  next?: ReturnType<typeof setTimeout>;
}

const kept = new Map<string, Kept>();

/** The document ``key`` read — checked by the tag of the answer held, or read whole where it is old or
 *  held with no tag: a new answer held for every part that shows it, an answer `unchanged` keeping the
 *  one held; read once more where it was made old or asked for its check while it was read and a part
 *  shows it; else, while the answer held says it is live, checked at the interval of `timing.follow`. */
async function read(key: string): Promise<void> {
  const k = kept.get(key)!;
  clearTimeout(k.next);
  k.next = undefined;
  const tag = k.old || !(key in held.get()) ? null : k.tag;
  k.reading = true;
  k.checking = tag !== null;
  k.old = false;
  k.asked = false;
  const answer = await server.read(k.op, k.request, tag);
  k.reading = false;
  k.tag = answer.tag;
  if (answer.outcome.kind !== "unchanged") held.set({ ...held.get(), [key]: answer.outcome });
  const now = held.get()[key];
  if ((k.old || k.asked) && k.shown) void read(key);
  else if (now?.kind === "ok" && now.value.result.live) k.next = setTimeout(() => check(key), measure("motion-follow"));
}

/** The document ``key`` made old: read again whole at once where a part shows it — after the read in
 *  flight, where one is — else when a part next shows it. */
function stale(key: string): void {
  const k = kept.get(key)!;
  clearTimeout(k.next);
  k.next = undefined;
  k.old = true;
  if (k.shown && !k.reading) void read(key);
}

/** The document ``key`` asked for its check: checked at once where a part shows it — after a whole read
 *  in flight, where one is; a check in flight answers it — else when a part next shows it. */
function check(key: string): void {
  const k = kept.get(key)!;
  clearTimeout(k.next);
  k.next = undefined;
  if (k.reading && k.checking) return;
  k.asked = true;
  if (k.shown && !k.reading) void read(key);
}

/** The page shown again — its tab, or its window from an editor beside it: every document held asked for
 *  its check (web.md § 9.1). */
function back(): void {
  for (const key of kept.keys()) check(key);
}

document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") back(); });
window.addEventListener("focus", back);

/** A part shows the document ``key``: read where none is held, or the one held is old or asked for its
 *  check. Returns the end of it. */
function show(key: string, op: OperationInfo, request: Record<string, string>): () => void {
  const k = kept.get(key) ?? { op, request, shown: 0, old: false, asked: false, reading: false, checking: false, tag: null };
  kept.set(key, k);
  k.shown += 1;
  if (!k.reading && (k.old || k.asked || !(key in held.get()))) void read(key);
  return () => { k.shown -= 1; };
}

/** An action ended (web.md § 8.5): every document held made old — those shown read at once, each other
 *  one when it is next shown. */
export function changed(): void {
  for (const key of kept.keys()) stale(key);
}

/** A press of a workspace's Refresh (web.md § 2.2): each document of ``ops`` for the context ``state`` —
 *  the workspace's own and its panels' — read again whole, sent with no tag, where a part shows it. */
export function refresh(ops: (OperationInfo | undefined)[], state: PageState): void {
  const keys = new Set(ops.flatMap((op) => (op ? [keyOf(op, requestFor(op, state).request)] : [])));
  for (const key of keys) if (kept.get(key)?.shown) stale(key);
}

/** The document of the read-only operation ``op`` for the context ``state``, as the store holds it:
 *  waiting while it is first read, incomplete while a context it ``needs`` — as the declaration says
 *  what a workspace, a panel or a chooser needs — is not chosen, else the client's outcome. */
export function useDocument(op: OperationInfo | undefined, state: PageState, needs: string[] = []): Read {
  const request = op ? requestFor(op, state).request : {};
  const key = op && needs.every((n) => state[n]) ? keyOf(op, request) : "";
  const answer = held.use((h) => (key ? h[key] : undefined));
  useEffect(() => (key && op ? show(key, op, request) : undefined), [key]);   // the request is the key's
  if (!key) return { kind: "incomplete" };
  return answer ?? { kind: "waiting" };
}
