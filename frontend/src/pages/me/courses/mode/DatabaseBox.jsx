// SQL course mode (PR CM2): the Database box on every course coding question. For each database: its one-line
// description, a diagram of how its tables link (boxes with their keys, a line per link marked 1 and many), the plain
// rules ("A department has many students."), which tables this question uses, and Show tables. Show tables calls
// onShowTables(dbId, table) when the page has its own panel (the editor's Show tables), else opens ShowTables here.
import { useEffect, useMemo, useState } from 'react';
import { IcGrid } from '../../../../components/icons';
import { loadMeta } from '../../../../lib/sqlcourse/db';
import { erLayout } from '../../../../lib/sqlcourse/erLayout';
import ShowTables from './ShowTables';
import '../../../../styles/sqlcourse-db.css';

/** The diagram as words, for screen readers: "students.dept links to departments.dept; ...". */
export function diagramLabel(meta) {
  const links = (meta.links || []).map((l) => `${l.from} links to ${l.to}`);
  return `How the tables of ${meta.title} link: ${links.length ? links.join('; ') : 'no links'}.`;
}

export function ErDiagram({ meta, used = [] }) {
  const lay = useMemo(() => erLayout(meta), [meta]);
  const on = new Set(used);
  return (
    <svg className="sdb-er" viewBox={`0 0 ${lay.width} ${lay.height}`} role="img" aria-label={diagramLabel(meta)} data-testid={`sdb-er-${meta.id}`}>
      <g className="sdb-er-lines">
        {lay.lines.map((l) => (
          <g key={`${l.from}>${l.to}`} data-testid="sdb-er-link">
            <path d={l.path} className="sdb-er-line" fill="none" />
            <text x={l.one.x} y={l.one.y} className="sdb-er-card" textAnchor={l.one.anchor}>1</text>
            <text x={l.many.x} y={l.many.y} className="sdb-er-card" textAnchor={l.many.anchor}>{l.cols.length > 1 ? `many (${l.cols.length} keys)` : 'many'}</text>
          </g>
        ))}
      </g>
      {lay.boxes.map((b) => (
        <g key={b.name} transform={`translate(${b.x} ${b.y})`} className={on.size && !on.has(b.name) ? 'sdb-er-box sdb-er-dim' : on.has(b.name) ? 'sdb-er-box sdb-er-used' : 'sdb-er-box'} data-testid={`sdb-er-box-${b.name}`}>
          <rect width={b.w} height={b.h} rx="8" className="sdb-er-rect" />
          <path d={`M0 ${lay.head} H${b.w}`} className="sdb-er-sep" />
          <text x="10" y="17" className="sdb-er-name">{b.name}</text>
          {b.keys.map((k, i) => (
            <g key={k.name} transform={`translate(0 ${lay.head + 15 + i * lay.row})`}>
              <text x="10" className="sdb-er-col">{k.name}</text>
              <text x={b.w - 10} textAnchor="end" className="sdb-er-tag">{k.tag}</text>
              {k.fk && <title>{`Foreign key -> ${k.fk}`}</title>}
            </g>
          ))}
          {b.more > 0 && <text x="10" y={lay.head + 15 + b.keys.length * lay.row} className="sdb-er-more">+ {b.more} more column{b.more === 1 ? '' : 's'}</text>}
        </g>
      ))}
    </svg>
  );
}

function OneDb({ dbId, tables, onShowTables, run }) {
  const [meta, setMeta] = useState(null);
  const [failed, setFailed] = useState(false);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    let on = true;
    setMeta(null); setFailed(false);
    loadMeta(dbId).then((m) => { if (on) setMeta(m); }, () => { if (on) setFailed(true); });
    return () => { on = false; };
  }, [dbId]);
  if (failed) return <p className="small muted">The database details did not load.</p>;
  if (!meta) return <p className="small muted" role="status">Loading the database...</p>;
  const names = new Set(meta.tables.map((t) => t.name));
  const used = tables.filter((t) => names.has(t));
  const show = () => (onShowTables ? onShowTables(dbId, used[0] || meta.tables[0].name) : setOpen((o) => !o));
  return (
    <div className="sdb-one stack g8" data-testid={`sdb-box-${dbId}`}>
      <div className="sdb-head">
        <strong>Database: {meta.title}</strong>
        <button type="button" className="sdb-link" onClick={show} aria-expanded={onShowTables ? undefined : open} data-testid={`sdb-show-${dbId}`}>
          <IcGrid size={14} /> {open ? 'Hide tables' : 'Show tables'}
        </button>
      </div>
      <p className="sdb-desc">{meta.description}</p>
      <ErDiagram meta={meta} used={used} />
      <ul className="sdb-rules" aria-label="How the tables link">
        {meta.rules.map((r) => <li key={r}>{r}</li>)}
      </ul>
      {used.length > 0 && (
        <p className="sdb-uses small" data-testid={`sdb-uses-${dbId}`}>
          <span className="muted">This question uses: </span>
          {used.map((t) => <code key={t} className="sdb-used">{t}</code>)}
        </p>
      )}
      {open && !onShowTables && <ShowTables dbIds={[dbId]} initialTable={used[0]} {...(run ? { run } : {})} />}
    </div>
  );
}

/** dbIds: the question's database(s); tables: the tables the question uses (highlighted in the diagram); run: the
 *  SQLite runner for the inline Show tables (lib/sql/run.js runSql by default; tests pass a stub). */
export default function DatabaseBox({ dbIds = [], tables = [], onShowTables, run }) {
  const ids = dbIds.filter(Boolean);
  if (!ids.length) return null;
  return (
    <section className="sdb-box stack g12" aria-label="Database" data-testid="sdb-box">
      {ids.map((id) => <OneDb key={id} dbId={id} tables={tables} onShowTables={onShowTables} run={run} />)}
    </section>
  );
}
