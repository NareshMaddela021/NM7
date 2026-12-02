// One piece of playground output: a printed line, a result table (SQL) or a picture (a Matplotlib figure, PNG only).
// An empty printed line (print() or the '\n' in print('\nText')) keeps its height: an empty div would have none.
export default function OutItem({ item, n, t }) {
  if (item.kind === 'image') return <img className="pg-img" src={item.src} alt={t('pg.figure', { n })} />;
  if (item.kind === 'table') {
    return (
      <div className="pg-table-wrap">
        <table className="pg-table">
          <thead><tr>{item.columns.map((c, i) => <th key={i} scope="col">{c}</th>)}</tr></thead>
          <tbody>{item.rows.map((r, i) => <tr key={i}>{r.map((v, j) => <td key={j}>{v === null ? 'NULL' : String(v)}</td>)}</tr>)}</tbody>
        </table>
        <p className="xs muted pg-rows">{item.total > item.rows.length ? t('pg.rowsOf', { shown: item.rows.length, n: item.total }) : t('pg.rows', { n: item.total })}</p>
      </div>
    );
  }
  return <div className="pg-line">{item.text || <br />}</div>;
}
