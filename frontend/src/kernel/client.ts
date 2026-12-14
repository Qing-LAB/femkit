// The client (web.md § 9.1): the only code that talks to the server, and the one reader of its
// answers. Every answer comes back as one outcome — ok, refused, defect, token, unreachable,
// unreadable, and, to a read sent with the tag of the answer held, unchanged — and is never painted
// as data. The token is taken once from the address's fragment and kept in this tab; it is sent in
// the header the server names, never a cookie. An upload's apply streams the file as its body, its
// request and digest in the query; a file an outcome names is taken through its one-time address,
// never the session's token, each read by the field the declaration names (web.md §§ 1, 5, 8.1;
// api.md § 2.3). Every route, the token's key and
// header, the apply's fields, a stream's media type and the keys of its lines, the headers a read's
// tag travels in and the status that says it stands are the server's, by the grammar the bundle
// carries (`addresses`, `grammar`), and each operation's routes are those `GET /api/operations` gives
// it: nothing of the server's grammar is written here.

import type {
  DefectAnswer, Document, Documents, Ended, Image, Lines, LogState, OperationInfo, Page, PlanAnswer, RefusalAnswer,
  RunAnswer, Shown, Started,
} from "../generated/schemas";
import bundle from "../generated/bundle.json";
import { Place, viewer } from "./documents";

export type Outcome<T> =
  | { kind: "ok"; value: T }
  | { kind: "refused"; refusal: RefusalAnswer }
  | { kind: "defect"; defect: DefectAnswer }
  | { kind: "token" }
  | { kind: "unreachable" }
  | { kind: "unreadable"; status: number };

/** A read's outcome: one of the server's answers or, to a read sent with the tag of the answer held,
 *  unchanged — all that answer rested on still stands (web.md § 1). */
export type Checked<T> = Outcome<T> | { kind: "unchanged" };

/** A read's outcome and the tag its answer carries; none where it carries none. */
export interface Answered<T> { outcome: Checked<T>; tag: string | null }

/** One line of an apply's answer, as it streams. */
export type ApplyLine =
  | { kind: "started"; started: Started }
  | { kind: "ended"; ended: Ended }
  | { kind: "refused"; refusal: RefusalAnswer }
  | { kind: "defect"; defect: DefectAnswer };

const KEY = "femkit-token";          // where this tab keeps the token
const said = bundle.grammar;         // the server's grammar, as the bundle carries it (web.md § 8.1)

/** The token the address's fragment holds, by the key the server writes it under; none where it holds
 *  none. */
function given(): string | null {
  return new URLSearchParams(window.location.hash.slice(1)).get(said.token);
}

function takeToken(): string | null {
  const found = given();
  try {
    if (found) {
      sessionStorage.setItem(KEY, found);
      const rest = new URLSearchParams(window.location.hash.slice(1));
      rest.delete(said.token);
      const left = rest.toString();
      history.replaceState(null, "", window.location.pathname + window.location.search + (left ? "#" + left : ""));
    }
    return sessionStorage.getItem(KEY);
  } catch {
    return found;
  }
}

let token: string | null = takeToken();
const refused = new Set<() => void>();
const back = new Set<() => void>();

export function hasToken(): boolean {
  return !!token;
}

export function setToken(value: string): void {
  token = value;
  try { sessionStorage.setItem(KEY, value); } catch { /* the token lives only in this page */ }
  back.forEach((l) => l());
}

/** Be told when the server refuses the token (401), wherever the page asked — the shell asks for it
 *  again; and when a token is given anew — typed, or in the address's fragment. Returns the end of it. */
export function onToken(lost: () => void, again: () => void): () => void {
  refused.add(lost);
  back.add(again);
  return () => { refused.delete(lost); back.delete(again); };
}

// A new token in the address's fragment, as a move within the page brings it: taken, as at the start.
window.addEventListener("hashchange", () => {
  if (!given()) return;
  const held = token;
  token = takeToken();
  if (token && token !== held) back.forEach((l) => l());
});

/** What every request carries: the token, in the header the server reads it from, as its scheme. */
function authorization(): Record<string, string> {
  return { [said.header]: `${said.scheme} ${token ?? ""}` };
}

/** The document viewer's address, in a tab of its own, its token handed over as the page's was. */
export function viewerAddress(place: Place = {}): string {
  return viewer(token ?? "", place);
}

async function send(path: string, body?: unknown, more: Record<string, string> = {}): Promise<Response | Outcome<never>> {
  // A file is sent as itself, streamed, under its own type (web.md § 5); any other body as JSON.
  const file = body instanceof Blob ? body : null;
  const type = file ? file.type || "application/octet-stream" : "application/json";
  try {
    const response = await fetch(path, {
      method: body === undefined ? "GET" : "POST",
      headers: { ...authorization(), ...more, ...(body === undefined ? {} : { "Content-Type": type }) },
      body: body === undefined ? undefined : file ?? JSON.stringify(body),
      credentials: "omit",
    });
    if (response.status === 401) refused.forEach((l) => l());     // one place for every route the page asks
    return response;
  } catch {
    return { kind: "unreachable" };
  }
}

/** Whether ``data``, a line or an answer the server sent, is of the kind its key tells (web.md § 1). */
function is(data: unknown, key: string): boolean {
  return !!data && typeof data === "object" && key in data;
}

/** A JSON answer read once, by the one rule every route's answer follows (web.md § 1). */
function read<T>(status: number, data: any): Outcome<T> {
  if (status === 401) return { kind: "token" };
  if (is(data, said.lines.refused)) return { kind: "refused", refusal: data };
  if (is(data, said.lines.defect)) return { kind: "defect", defect: data };
  if (status >= 400) return { kind: "unreadable", status };
  return { kind: "ok", value: data as T };
}

/** A route's JSON answer, read by the one rule, and the headers it came with — none where none came;
 *  sent with ``tag``, in the header the server names, unchanged where it answers that the tag stands. */
async function answer<T>(path: string, body?: unknown, tag?: string): Promise<{ outcome: Checked<T>; headers?: Headers }> {
  const response = await send(path, body, tag ? { [said.tag.check]: tag } : {});
  if (!(response instanceof Response)) return { outcome: response };
  if (response.status === 401) return { outcome: { kind: "token" } };
  if (tag && response.status === said.tag.unchanged) return { outcome: { kind: "unchanged" }, headers: response.headers };
  try {
    return { outcome: read<T>(response.status, await response.json()), headers: response.headers };
  } catch {
    return { outcome: { kind: "unreadable", status: response.status } };
  }
}

/** A route's answer to a request sent with no tag, which is never unchanged. */
async function ask<T>(path: string, body?: unknown): Promise<Outcome<T>> {
  return (await answer<T>(path, body)).outcome as Outcome<T>;
}

/** Whether a response streams its answer, a JSON document a line, by the media type the server names. */
function streams(response: Response): boolean {
  return (response.headers.get("Content-Type") ?? "").split(";")[0].trim() === said.stream;
}

/** Each JSON line of a streamed answer as it arrives; an empty line only keeps it alive. */
async function* jsonLines(response: Response): AsyncGenerator<any> {
  const reader = response.body!.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let at: number;
    while ((at = buffer.indexOf("\n")) >= 0) {
      const line = buffer.slice(0, at).trim();
      buffer = buffer.slice(at + 1);
      if (line) yield JSON.parse(line);
    }
  }
  if (buffer.trim()) yield JSON.parse(buffer);
}

type Route = keyof typeof bundle.addresses.routes;
const PART = /\{([^{}:?]+)(?::[^{}]*)?\}/g;     // a part a request fills, `{name}` or `{name:path}` (core.md § 2.1)

/** The route ``name`` of the API (web.md § 1), as the bundle carries its grammar, each part filled by its
 *  name from ``values``. */
function route(name: Route, values: Record<string, string> = {}): string {
  return bundle.addresses.api + bundle.addresses.routes[name].replace(PART, (_, part: string) => values[part]);
}

/** A run's operation directory, `<subject>/<time>`, as the event and tail routes take it. */
function directory(address: string): Record<string, string> {
  const at = address.lastIndexOf("/");
  return { subject: address.slice(0, at), at: address.slice(at + 1) };
}

/** The declaration, the digest of the declaration and schemas the server serves, which it answers with
 *  it in the answer's `ETag`, and the line that restarts that server, in the header the bundle names —
 *  none from a server that answers none (web.md § 9.1). */
export interface Served { page: Page; digest: string | null; restart: string | null }

/** The file an outcome names for the person to take away, its one-time address and its name read by
 *  the fields the declaration names (`download`; api.md § 2.3); none for any other outcome. */
export function fileOf(outcome: Shown, download: Page["download"]): Taken | null {
  const held = outcome as unknown as Record<string, unknown>;
  const address = held[download.address], name = held[download.name];
  return typeof address === "string" && address && typeof name === "string" ? { address, name } : null;
}

/** A file outcome the page can take: its one-time address and its name, both there. */
type Taken = { address: string; name: string };

/** The file at a one-time ``address`` taken as the browser's download, under ``name``: the address carries
 *  its own token, so no header goes with it, and a download cut short is the browser's failed one. */
export function take(address: string, name: string): void {
  const link = document.createElement("a");
  link.href = address;
  link.download = name;
  link.rel = "noopener";
  link.click();
}

/** One line of an event stream: the log's fold as it changes, or the stream lost before the run ended. */
export type EventLine = { kind: "state"; state: LogState } | { kind: "lost"; why: "unreachable" | "unreadable" };

/** A read-only operation's answer and the tag it carries, none where it carries none (web.md §§ 1, 9.1).
 *  Sent with ``tag``, the tag of the answer held, it is a check, answered unchanged while all that answer
 *  rested on still stands; sent with none, a whole read, which is never unchanged. */
function readOperation(op: OperationInfo, request: unknown): Promise<{ outcome: Outcome<RunAnswer>; tag: string | null }>;
function readOperation(op: OperationInfo, request: unknown, tag: string | null): Promise<Answered<RunAnswer>>;
async function readOperation(op: OperationInfo, request: unknown, tag: string | null = null): Promise<Answered<RunAnswer>> {
  const { outcome, headers } = await answer<RunAnswer>(op.routes.run, request, tag ?? undefined);
  return { outcome, tag: outcome.kind === "unchanged" ? tag : headers?.get(said.tag.answer) ?? null };
}

export const server = {
  async page(): Promise<Outcome<Served>> {
    const { outcome, headers } = await answer<Page>(route("page"));
    if (outcome.kind !== "ok") return outcome as Outcome<never>;
    const tag = (headers?.get(said.tag.answer) ?? "").replace(/^W\//, "").replace(/"/g, "");
    return { kind: "ok", value: { page: outcome.value, digest: tag || null,
                                  restart: headers?.get(bundle.older.header) || null } };
  },
  operations: () => ask<OperationInfo[]>(route("operations")),
  read: readOperation,
  plan: (op: OperationInfo, request: unknown) => ask<PlanAnswer>(op.routes.plan, request),

  /** An apply's answer: each run as it starts, then how it ended — or, before any run, a refusal; a
   *  stream that ends before saying how the run ended is lost. An operation that takes an upload is
   *  sent ``file`` as its body, its request and digest in the query (web.md § 1). */
  async *apply(op: OperationInfo, request: unknown, digest: string, file?: File): AsyncGenerator<ApplyLine | Outcome<never>> {
    const path = op.routes.apply, body = { [said.apply.request]: request, [said.apply.digest]: digest };
    const response = file
      ? await send(path + "?" + new URLSearchParams({ [said.apply.request]: JSON.stringify(request), [said.apply.digest]: digest }), file)
      : await send(path, body);
    if (!(response instanceof Response)) { yield response; return; }
    if (!response.ok || !streams(response)) {
      let data: any = null;
      try { data = await response.json(); } catch { /* unreadable */ }
      const once = read<Ended>(response.status, data);
      yield once.kind === "ok" ? { kind: "ended", ended: once.value } : once;
      return;
    }
    let ended = false;
    try {
      for await (const line of jsonLines(response)) {
        if (is(line, said.lines.started)) yield { kind: "started", started: line };
        else if (is(line, said.lines.refused)) { ended = true; yield { kind: "refused", refusal: line }; }
        else if (is(line, said.lines.defect)) { ended = true; yield { kind: "defect", defect: line }; }
        else { ended = true; yield { kind: "ended", ended: line }; }
      }
    } catch { /* the stream broke: said below */ }
    if (!ended) yield { kind: "unreachable" };
  },

  /** An operation's event log, folded, as it changes (core.md § 6); a stream refused, or one that ends
   *  before its run did, said as lost. */
  async *events(address: string): AsyncGenerator<EventLine> {
    const response = await send(route("events", directory(address)));
    if (!(response instanceof Response)) { yield { kind: "lost", why: "unreachable" }; return; }
    if (!response.ok) { yield { kind: "lost", why: "unreadable" }; return; }
    let last: LogState | null = null;
    try {
      for await (const line of jsonLines(response)) {
        if (is(line, said.lines.refused)) { yield { kind: "lost", why: "unreadable" }; return; }
        last = line as LogState;
        yield { kind: "state", state: last };
      }
    } catch { /* the stream broke: said below */ }
    if (!last || !(last.ended || last.interrupted)) yield { kind: "lost", why: "unreachable" };
  },
  tail: (address: string, step: string) => ask<Lines>(route("tail", { ...directory(address), step: encodeURIComponent(step) })),
  documents: () => ask<Documents>(route("docs")),
  document: (path: string) => ask<Document | Image>(route("doc", { path: path.split("/").map(encodeURIComponent).join("/") })),
};
