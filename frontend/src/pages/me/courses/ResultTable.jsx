// nm7 Courses: a result table (a lesson table, my rows, the expected rows) and the database picker's list, shared by
// Try it (TryIt.jsx) and the SQL Assignment (Assignment.jsx).
import { DIALECTS } from '../../../lib/sql/dialectList';
import { cellText, realColumns } from '../../../lib/lessons/engine';

export function ResultTable({ r, label, testid, t }) {
  if (!r) return null;
  if (r.error) return <pre className="cx-error" data-testid={testid}>{r.error}</pre>;
  const real = realColumns(r.columns, r.rows);
  return (
    <div className="cx-table cx-res cx-plain" role="table" aria-label={label} data-testid={testid}>
      <div className="cx-thead"><span className="cx-tname">{label}</span><span className="cx-count">{t ? (r.rows.length === 1 ? t('cx.row1') : t('cx.rows', { n: r.rows.length })) : `${r.rows.length} ${r.rows.length === 1 ? 'row' : 'rows'}`}</span></div>
      <div className="cx-tgrid" style={{ '--cols': r.columns.length }}>
        <div role="row" className="cx-row cx-head">{r.columns.map((c, j) => <span role="columnheader" className="cx-cell" key={c + j}>{c}</span>)}</div>
        {r.rows.map((row, k) => (
          <div role="row" className="cx-row" key={k}>{row.map((v, j) => <span role="cell" className="cx-cell" key={j}>{v === null ? <span className="cx-null">NULL</span> : cellText(v, real[j])}</span>)}</div>
        ))}
      </div>
    </div>
  );
}

/** The database picker's list: SQLite, the others coming soon (lesson answers are SQLite). */
export const TRY_DATABASES = DIALECTS.map((d) => ({ id: d.id, label: d.id === 'sqlite' ? d.label : `${d.label} (coming soon)`, disabled: d.id !== 'sqlite' }));

