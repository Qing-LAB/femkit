import { useEffect, useState } from "react";
import type { LogState, Step } from "../generated/schemas";
import bundle from "../generated/bundle.json";
import { server } from "../kernel/client";
import { useSaying } from "../kernel/declared";
import { measure } from "../kernel/tokens";
import { Badge } from "./Badge";
import { Sentence } from "./Sentence";
import { Steps } from "./Steps";
import "./Progress.css";

// A run's steps as they go (web.md § 9.2): the operation's event log as the server folds it
// (`LogState`, core.md § 6) — each step said as the run's start line states it (``steps``, web.md § 1),
// under its heading, once above the steps that share it (api.md § 3), marked by the colour the
// declaration binds its word to — and the running step's last lines, read as often as the theme says.
// A stream refused, or one that ends before its run did, is said.

export function Progress({ address, steps, label }: { address: string; steps: Step[]; label?: string }) {
  const [state, setState] = useState<LogState | null>(null);
  const [lost, setLost] = useState<"unreachable" | "unreadable" | null>(null);
  const [lines, setLines] = useState<string[]>([]);
  const runningWord = useSaying("running");
  useEffect(() => {
    let live = true;
    (async () => {
      for await (const line of server.events(address)) {
        if (!live) return;
        if (line.kind === "state") setState(line.state); else setLost(line.why);
      }
    })();
    return () => { live = false; };
  }, [address]);
  const running = state?.running ?? null;
  useEffect(() => {
    if (!running) return;
    let live = true;
    const look = () => server.tail(address, running).then((o) => { if (live && o.kind === "ok") setLines(o.value.lines); });
    void look();
    const timer = setInterval(look, measure("motion-poll"));
    return () => { live = false; clearInterval(timer); };
  }, [address, running]);
  const stated = new Map(steps.map((s) => [s.id, s]));
  return (
    <div className="progress">
      <div className="progress__head">
        <span className="progress__what">{label ?? address}</span>
        <span data-outcome={state?.outcome ?? undefined}><Badge toned={!!state?.outcome}>{state?.outcome ?? runningWord}</Badge></span>
      </div>
      <Steps steps={state?.steps ?? []} under={(s) => stated.get(s.id)?.under} list="progress__steps" item={(s) => (
        <li key={s.id} className="progress__step" data-outcome={s.outcome}>{stated.get(s.id)?.describe ?? s.id}</li>
      )} />
      {running && lines.length > 0 && <pre className="progress__log">{lines.join("\n")}</pre>}
      {lost && <p className="progress__lost"><Sentence text={bundle.gate.says[lost]} /></p>}
    </div>
  );
}
