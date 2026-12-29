import type * as schemas from "../generated/schemas";
import "./Code.css";

// Text a person copies as it is: a diagram's source, a file's lines.

export function Code({ block }: { block: schemas.Code }) {
  return <pre className="code">{block.text}</pre>;
}
