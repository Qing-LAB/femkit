// Uploads (web.md §§ 1, 5; api.md § 2.3): a file the person picks for a request field the server
// declares an upload (its schema's `upload` annotation). The plan is made from the file's description
// alone — its name, size and SHA-256 — so nothing is sent before the plan is shown; the file itself is
// held here, never in a request, and streamed as the apply's body.

import type { OperationInfo, Upload } from "../generated/schemas";
import { Num, type Value } from "./toml";

const held = new Map<string, File>();     // each file picked, by its description as a request holds it

function hex(digest: ArrayBuffer): string {
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

/** The field of ``op``'s request that takes an upload, as its schema declares; none for any other. */
export function uploadField(op: OperationInfo): string | undefined {
  const schema = op.request as { properties?: Record<string, { upload?: boolean }> };
  return Object.entries(schema.properties ?? {}).find(([, p]) => p.upload === true)?.[0];
}

/** A file picked: its description, as a request field takes it, the file held until its apply. */
export async function describe(file: File): Promise<Value> {
  const sha256 = hex(await crypto.subtle.digest("SHA-256", await file.arrayBuffer()));
  const described: Upload = { name: file.name, size: file.size, sha256 };
  held.set(JSON.stringify(described), file);
  return { name: described.name, size: new Num(String(described.size)), sha256: described.sha256 };
}

/** The file ``request`` describes in ``op``'s upload field, to stream as its apply's body; none where the
 *  operation takes no upload. */
export function uploaded(op: OperationInfo, request: Record<string, unknown>): File | undefined {
  const field = uploadField(op);
  return field === undefined ? undefined : held.get(JSON.stringify(request[field]));
}
