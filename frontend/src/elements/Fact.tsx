import type { Fact as FactPart } from "../generated/schemas";
import { Badge } from "./Badge";
import { Sentence } from "./Sentence";
import "./Fact.css";

// What a person reads of a node, as its operation builds it (web.md § 7.6): its label and its
// value, a block word where it is a state's — a value femkit wrote by its message renderer drawn by
// the one renderer of the server's sentences, each value it set apart as code.

export function Fact({ fact }: { fact: FactPart }) {
  return (
    <div className="fact">
      <dt className="fact__label">{fact.label}</dt>
      <dd className="fact__value" data-shows={fact.shows ?? undefined}>
        {fact.shows ? <Badge toned>{fact.value}</Badge> : <Sentence text={fact.value} />}
      </dd>
    </div>
  );
}
