// The client (web.md § 9.1): the only code that talks to the server, and the one reader of its
// answers. Every answer comes back as one outcome — ok, refused, defect, token, unreachable,
// unreadable — and is never painted as data. The token is taken once from the address's
// fragment and kept in this tab; it is sent as a Bearer header, never a cookie. An upload's apply
// streams the file as its body, its request and digest in the query; a file an outcome names is
// taken through its one-time address, never the session's token, each read by the field the
// declaration names (web.md §§ 1, 5, 8.1; api.md § 2.3). Every route is the declaration's, by the
// grammar the bundle carries (`addresses`): no path is written here.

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

/** One line of an apply's answer, as it streams. */
export type ApplyLine =
  | { kind: "started"; started: Started }
  | { kind: "ended"; ended: Ended }
  | { kind: "refused"; refusal: RefusalAnswer }
  | { kind: "defect"; defect: DefectAnswer };

const KEY = "femkit-token";

function takeToken(): string | null {
  const match = window.location.hash.match(/token=([A-Za-z0-9_-]+)/);
  try {
    if (match) {
      sessionStorage.setItem(KEY, match[1]);
      const rest = window.location.hash.slice(1).split("&").filter((p) => !p.startsWith("token=")).join("&");
      history.replaceState(null, "", window.location.pathname + window.location.search + (rest ? "#" + rest : ""));
    }
    return sessionStorage.getItem(KEY);
  } catch {
    return match ? match[1] : null;
  }
}

let token: string | null = takeToken();
const refused = new Set<() => void>();
const given = new Set<() => void>();

export function hasToken(): boolean {
  return !!token;
}

export function setToken(value: string): void {
  token = value;
  try { sessionStorage.setItem(KEY, value); } catch { /* the token lives only in this page */ }
  given.forEach((l) => l());
}

/** Be told when the server refuses the token (401), wherever the page asked — the shell asks for it
 *  again; and when a token is given anew — typed, or in the address's fragment. Returns the end of it. */
export function onToken(lost: () => void, back: () => void): () => void {
  refused.add(lost);
  given.add(back);
  return () => { refused.delete(lost); given.delete(back); };
}

// A new `#token=` in the address, as a move within the page brings it: taken, as at the start.
window.addEventListener("hashchange", () => {
  if (!/token=/.test(window.location.hash)) return;
  const held = token;
  token = takeToken();
  if (token && token !== held) given.forEach((l) => l());
});

/** What every request carries: the token, as a Bearer header. */
export function authorization(): string {
  return `Bearer ${token ?? ""}`;
}

/** The document viewer's address, in a tab of its own, its token handed over as the page's was. */
export function viewerAddress(place: Place = {}): string {
  return viewer(token ?? "", place);
}

async function send(path: string, body?: unknown): Promise<Response | Outcome<never>> {
  // A file is sent as itself, streamed, under its own type (web.md § 5); any other body as JSON.
  const file = body instanceof Blob ? body : null;
  const type = file ? file.type || "application/octet-stream" : "application/json";
  try {
    const response = await fetch(path, {
      method: body === undefined ? "GET" : "POST",
      headers: { Authorization: authorization(), ...(body === undefined ? {} : { "Content-Type": type }) },
      body: body === undefined ? undefined : file ?? JSON.stringify(body),
      credentials: "omit",
    });
    if (response.status === 401) refused.forEach((l) => l());     // one place for every route the page asks
    return response;
  } catch {
    return { kind: "unreachable" };
  }
}

/** A JSON answer read once, by the one rule every route's answer follows (web.md § 1). */
function read<T>(status: number, data: any): Outcome<T> {
  if (status === 401) return { kind: "token" };
  if (data && typeof data === "object" && "refused" in data) return { kind: "refused", refusal: data };
  if (data && typeof data === "object" && "defect" in data) return { kind: "defect", defect: data };
  if (status >= 400) return { kind: "unreadable", status };
  return { kind: "ok", value: data as T };
}

async function ask<T>(path: string, body?: unknown): Promise<Outcome<T>> {
  const response = await send(path, body);
  if (!(response instanceof Response)) return response;
  if (response.status === 401) return { kind: "token" };
  try {
    return read<T>(response.status, await response.json());
  } catch {
    return { kind: "unreadable", status: response.status };
  }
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

/** An operation's command words as its routes take them: one part, its steps joined. */
const words = (said: string[]) => ({ words: said.join("/") });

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

export const server = {
  async page(): Promise<Outcome<Served>> {
    const response = await send(route("page"));
    if (!(response instanceof Response)) return response;
    if (response.status === 401) return { kind: "token" };
    let data: unknown;
    try { data = await response.json(); } catch { return { kind: "unreadable", status: response.status }; }
    const answer = read<Page>(response.status, data);
    if (answer.kind !== "ok") return answer;
    const tag = (response.headers.get("ETag") ?? "").replace(/^W\//, "").replace(/"/g, "");
    return { kind: "ok", value: { page: answer.value, digest: tag || null,
                                  restart: response.headers.get(bundle.older.header) || null } };
  },
  operations: () => ask<OperationInfo[]>(route("operations")),
  run: (said: string[], request: unknown) => ask<RunAnswer>(route("run", words(said)), request),
  plan: (said: string[], request: unknown) => ask<PlanAnswer>(route("plan", words(said)), request),

  /** An apply's answer: each run as it starts, then how it ended — or, before any run, a refusal; a
   *  stream that ends before saying how the run ended is lost. An operation that takes an upload is
   *  sent ``file`` as its body, its request and digest in the query (web.md § 1). */
  async *apply(said: string[], request: unknown, digest: string, file?: File): AsyncGenerator<ApplyLine | Outcome<never>> {
    const path = route("apply", words(said));
    const response = file
      ? await send(path + "?" + new URLSearchParams({ request: JSON.stringify(request), digest }), file)
      : await send(path, { request, digest });
    if (!(response instanceof Response)) { yield response; return; }
    if (!response.ok || !(response.headers.get("Content-Type") ?? "").includes("ndjson")) {
      let data: any = null;
      try { data = await response.json(); } catch { /* unreadable */ }
      const once = read<Ended>(response.status, data);
      yield once.kind === "ok" ? { kind: "ended", ended: once.value } : once;
      return;
    }
    let ended = false;
    try {
      for await (const line of jsonLines(response)) {
        if ("operation" in line) yield { kind: "started", started: line };
        else if ("refused" in line) { ended = true; yield { kind: "refused", refusal: line }; }
        else if ("defect" in line) { ended = true; yield { kind: "defect", defect: line }; }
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
        if ("refused" in line) { yield { kind: "lost", why: "unreadable" }; return; }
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
