import { Fragment } from "react";
import type * as schemas from "../generated/schemas";
import { piecesOf } from "../kernel/sentence";
import "./Sentence.css";

// A sentence the server wrote (web.md §§ 9.1, 9.2): a refusal's or a finding's, as its template and its
// values — each value drawn from its pieces, a piece set apart as code — or a text of femkit's own, a
// word between backticks as code. The one renderer of the server's sentences.

export function Sentence({ text }: { text: string | schemas.Sentence }) {
  return (
    <>{piecesOf(text).map((p, i) => (p.code ? <code key={i} className="sentence__code">{p.text}</code>
                                            : <Fragment key={i}>{p.text}</Fragment>))}</>
  );
}
