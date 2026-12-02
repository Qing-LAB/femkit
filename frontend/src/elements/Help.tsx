import { useId, useState } from "react";
import type { Help as HelpPart } from "../generated/schemas";
import { viewerAddress } from "../kernel/client";
import { ManualPlace } from "./ManualPlace";
import { Sentence } from "./Sentence";
import "./Help.css";

// A help (web.md §§ 7.1, 9.2): its sentence on hover and on keyboard focus, and `?` opening the manual's
// chapter that explains it in the document viewer, at its section where it names one — never a
// contract. The words are the server's.

export function Help({ help }: { help?: HelpPart | null }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  if (!help) return null;
  const chapter = help.manual;
  const address = chapter ? viewerAddress({ doc: chapter.document, at: chapter.at ?? undefined }) : undefined;
  return (
    <span className="help" onMouseEnter={() => setOpen(true)} onMouseLeave={() => setOpen(false)}>
      <a className="help__mark" href={address}
         target="_blank" rel="noopener noreferrer" aria-describedby={id} tabIndex={0}
         onFocus={() => setOpen(true)} onBlur={() => setOpen(false)}
         onClick={(e) => { if (!chapter) e.preventDefault(); e.stopPropagation(); }}>?</a>
      <span id={id} role="tooltip" className={`help__tip ${open ? "help__tip--open" : ""}`}>
        <Sentence text={help.sentence} />
        {chapter && <span className="help__where"><ManualPlace chapter={chapter} /></span>}
      </span>
    </span>
  );
}
