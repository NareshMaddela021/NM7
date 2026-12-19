// SQL course mode: a result table in the course editor (Your output, Expected), drawn like Practice's DataTable
// (practice/sqlResults.jsx, same classes) but with the course's number rule (lib/lessons/engine.js cellText): a whole number
// in a REAL column shows as 9.0, as SQLite prints it, not 9.
import { cellText, realColumns } from '../../../../lib/lessons/engine';

export default function ResultGrid({ columns = [], rows = [], label, max = 200, testid }) {
  const shown = rows.slice(0, max);
  const real = realColumns(columns, shown);
  return (
    <div className="sq-table-wrap" data-testid={testid}>
      <table className="sq-table" aria-label={label}>
        <thead><tr>{columns.map((c, k) => <th key={k} scope="col">{c}</th>)}</tr></thead>
        <tbody>
          {shown.map((r, i) => <tr key={i}>{r.map((v, j) => <td key={j} className={v == null ? 'sq-null' : typeof v === 'number' ? 'sq-num' : undefined}>{cellText(v, real[j])}</td>)}</tr>)}
          {!rows.length && <tr><td colSpan={Math.max(1, columns.length)} className="muted small">No rows</td></tr>}
        </tbody>
      </table>
    </div>
  );
}
