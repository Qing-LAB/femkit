import type * as schemas from "../generated/schemas";
import { Sentence } from "./Sentence";
import "./Text.css";

// One line a person reads.

export function Text({ block }: { block: schemas.Text }) {
  return <p className="text"><Sentence text={block.text} /></p>;
}
