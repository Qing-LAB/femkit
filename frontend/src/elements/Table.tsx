import type { Table as TablePart } from "../generated/schemas";
import { isAction } from "../kernel/action";
import { useSaying } from "../kernel/declared";
import { ActionButton } from "./ActionButton";
import { Help } from "./Help";
import "./Table.css";

// A table (web.md §§ 7.5, 9.2): its columns named, each with its help on its head; a cell holds the
// text its report wrote, or an action — the row's own next step, drawn as that action.

export function Table({ table }: { table: TablePart }) {
  const none = useSaying("none");
  return (
    <div className="table">
      <table>
        <thead><tr>{table.columns.map((c) => <th key={c.key}>{c.label}<Help help={c.help} /></th>)}</tr></thead>
        <tbody>{table.rows.map((row, n) => (
          <tr key={n}>{table.columns.map((c) => <td key={c.key}><Cell value={row[c.key]} none={none} /></td>)}</tr>
        ))}</tbody>
      </table>
    </div>
  );
}

/** A cell as its report wrote it (web.md §§ 7.5, 9.2): its text as it is, an empty one as the
 *  declaration's word for none; an action drawn as that action. The page joins no list and writes no
 *  number itself. */
function Cell({ value, none }: { value: TablePart["rows"][number][string] | undefined; none: string }) {
  if (value !== undefined && isAction(value)) return <ActionButton action={value} />;
  return <>{typeof value === "string" && value !== "" ? value : none}</>;
}
