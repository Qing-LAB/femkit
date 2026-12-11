import { useCallback, useEffect, useState } from "react";
import { hasToken, onToken, Outcome, server, setToken, viewerAddress } from "../kernel/client";
import { Recover } from "./Recover";
import { Declaration, type Declared, useDeclared } from "../kernel/declared";
import { keep } from "../kernel/notify";
import { bind, wear } from "../kernel/theme";
import bundle from "../generated/bundle.json";
import { go, usePage, WORKSPACE } from "../kernel/state";
import { Banner } from "../elements/Banner";
import { Button } from "../elements/Button";
import { CopyLine } from "../elements/CopyLine";
import { Icon } from "../elements/Icon";
import { Input } from "../elements/Input";
import { Notifications } from "../elements/Notifications";
import { Press } from "../elements/Press";
import { Flows } from "../elements/ActionButton";
import { Sentence } from "../elements/Sentence";
import { Tabs } from "../elements/Tabs";
import { Documents } from "../views/Documents";
import { Operations } from "../views/Operations";
import { Workspace } from "../views/Workspace";
import { Breadcrumb, useBack } from "./Breadcrumb";
import { SchemeSwitch } from "./SchemeSwitch";
import "./Shell.css";

// The shell (web.md § 9.4): it reads the declaration and the operations once, then draws the top bar
// — the mark, the breadcrumb, the workspaces from the declaration, the scheme switch, the documents —
// the workspace in view, and the notifications; and asks for the person's theme, which it wears (§ 10.3).
// A workspace showing a document is drawn by the document workspace; one showing none, the registry
// itself, by the Operations view (web.md § 8.1). The document viewer is the same bundle at /docs (§ 2.3).
// A server that answers another digest than the bundle carries serves an older declaration than this
// page was built from: the page draws nothing of it and says so, with the line the server answers that
// restarts it, its own port or socket named, to copy (§ 9.1).

type Lost = "token" | "unreachable" | "unreadable" | "older";

/** Asking for the token (web.md § 5): before it, nothing the server declares can be read, so the gate's
 *  words, icon and mark are the bundle's own, generated beside the declaration — and what it says when
 *  the server does not answer, or answers what the page cannot read. */
function TokenGate({ lost }: { lost: Exclude<Lost, "older"> }) {
  const [value, setValue] = useState("");
  const gate = bundle.gate;
  return (
    <form className="shell__gate" onSubmit={(e) => { e.preventDefault(); setToken(value.trim()); }}>
      <img className="shell__gate-mark" src={bundle.mark} alt="" />
      <p className="shell__gate-says"><Sentence text={gate.says[lost]} /></p>
      <label className="shell__gate-field">
        <span>{gate.label}</span>
        <Input type="password" autoComplete="off" spellCheck={false} value={value} onChange={(e) => setValue(e.target.value)} />
      </label>
      <Button type="submit" tone="primary" icon={gate.icon} disabled={!value.trim()} title={gate.help} aria-label={gate.help} />
    </form>
  );
}

/** A page newer than its server (web.md § 9.1): what the bundle says, in the declaration's words it was
 *  built with, and the line the server answers that restarts it, with its Copy control — where it
 *  answers one; nothing of the older server drawn. */
function Older({ line }: { line: string | null }) {
  return (
    <section className="shell__gate" role="alert">
      <img className="shell__gate-mark" src={bundle.mark} alt="" />
      <p className="shell__gate-says"><Sentence text={bundle.older.says} /></p>
      {line && <CopyLine line={line} copy={bundle.older.copy} />}
    </section>
  );
}

function Bar() {
  const { page } = useDeclared();
  const state = usePage();
  const chosen = state[WORKSPACE] ?? page.workspaces[0].key;
  const docs = page.controls.documents;
  const back = useBack();
  return (
    <header className="shell__bar">
      <Banner app={page.app} back={back} />
      <Breadcrumb />
      <Tabs label={page.app.name} chosen={chosen} choose={(key) => go({ [WORKSPACE]: key })}
            tabs={page.workspaces.map((w) => ({ key: w.key, label: w.title, icon: w.icon, title: w.tagline }))} />
      <span className="shell__spacer" />
      <SchemeSwitch page={page} />
      <Press look="nav" href={viewerAddress({ doc: page.documents.first })} target="_blank" rel="noopener" title={docs.help}>
        <Icon name={docs.icon} size="sm" /><span>{docs.label}</span>
      </Press>
    </header>
  );
}

function Page() {
  const { page } = useDeclared();
  const state = usePage();
  const workspace = page.workspaces.find((w) => w.key === state[WORKSPACE]) ?? page.workspaces[0];
  return (
    <div className="shell">
      <Bar />
      <main className="shell__main">
        <Recover key={workspace.key}>
          {workspace.document ? <Workspace key={workspace.key} workspace={workspace} />
                              : <Operations key={workspace.key} workspace={workspace} />}
        </Recover>
      </main>
      <Flows />
      <Notifications />
    </div>
  );
}

export function Shell() {
  const [declared, setDeclared] = useState<Declared | null>(null);
  const [lost, setLost] = useState<Lost | null>(hasToken() ? null : "token");
  const [restart, setRestart] = useState<string | null>(null);
  const load = useCallback(async () => {
    const [page, operations] = await Promise.all([server.page(), server.operations()]);
    const failed = [page, operations].find((o): o is Exclude<Outcome<never>, { kind: "ok" }> => o.kind !== "ok");
    if (failed) return setLost(failed.kind === "token" ? "token" : failed.kind === "unreachable" ? "unreachable" : "unreadable");
    if (page.kind === "ok" && operations.kind === "ok") {
      if (page.value.digest !== bundle.digest) {
        setRestart(page.value.restart);
        return setLost("older");
      }
      const declared = { page: page.value.page, operations: new Map(operations.value.map((o) => [o.name, o])) };
      keep(declared.page.notices);
      bind(declared.page);
      setDeclared(declared);
      setLost(null);
      void wear(declared.page, declared.operations);
    }
  }, []);
  useEffect(() => { if (!lost) void load(); }, [lost, load]);
  // A token the server refuses, from any route the page asks, brings back the gate; a new one, the page.
  useEffect(() => onToken(() => setLost("token"), () => setLost(null)), []);
  if (lost === "older") return <Older line={restart} />;
  if (lost) return <TokenGate lost={lost} />;
  if (!declared) return null;
  return (
    <Declaration.Provider value={declared}>
      {window.location.pathname.startsWith(bundle.addresses.documents) ? <Documents /> : <Page />}
    </Declaration.Provider>
  );
}
