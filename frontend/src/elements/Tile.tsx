import type { ReactNode } from "react";
import { Icon } from "./Icon";
import "./Tile.css";

// A card to press (web.md § 9.2), a primitive: its icon, its name and the word beside it, its detail
// beneath — pressed whole, or, where it carries what more may be done (`foot`, its actions), by its
// head alone, those at its foot. `dashed`: one that starts something new.

export function Tile({ icon, name, word, detail, title, onPress, dashed, foot }: {
  icon?: string; name: ReactNode; word?: ReactNode; detail?: ReactNode; title?: string; onPress?: () => void;
  dashed?: boolean; foot?: ReactNode;
}) {
  const head = (
    <>
      <span className="tile__icon"><Icon name={icon} /></span>
      <span className="tile__title"><span className="tile__name">{name}</span>{word}</span>
      {detail && <span className="tile__detail">{detail}</span>}
    </>
  );
  if (!foot) {
    return <button type="button" className={`tile ${dashed ? "tile--dashed" : ""}`} title={title} onClick={onPress}>{head}</button>;
  }
  return (
    <div className={`tile tile--held ${dashed ? "tile--dashed" : ""}`}>
      {onPress ? <button type="button" className="tile__head tile__head--press" title={title} onClick={onPress}>{head}</button>
               : <div className="tile__head">{head}</div>}
      <div className="tile__foot">{foot}</div>
    </div>
  );
}
