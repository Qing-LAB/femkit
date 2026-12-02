// The person's theme (web.md § 10.3): what their theme.toml changes of femkit's, asked once the page
// holds its token of the read-only operation the declaration names (`theme`), and applied as a sheet of
// its own after the page's tokens — the custom properties the page already uses, so nothing is rebuilt
// and no element knows it. Its findings are said in the notice stack. A token given anew asks again,
// the one sheet replaced.

import type { OperationInfo, Page } from "../generated/schemas";
import { server } from "./client";
import { notify } from "./notify";
import { adopt } from "./styles";

let worn: CSSStyleSheet | null = null;

/** Ask for the person's theme and wear it: its text applied after the tokens, its findings said. */
export async function wear(page: Page, operations: Map<string, OperationInfo>): Promise<void> {
  const op = operations.get(page.theme.operation);
  if (!op) return;
  const read = await server.run(op.words, {});
  if (read.kind !== "ok") return;
  const css = (read.value.result as Record<string, unknown>)[page.theme.sheet];
  const text = typeof css === "string" ? css : "";
  if (worn) worn.replaceSync(text);
  else if (text) worn = adopt(text);
  const findings = read.value.result.issues ?? [];
  if (findings.length) notify("bad", findings.map((i) => i.message).join(page.says.between), op.words.join(" "));
}
