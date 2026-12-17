// SQL course mode (PR CM2): the Database box on every course coding question. For each database: its one-line
// description, a diagram of how its tables link (a box per table, a line per link with its verb in a diamond and
// 1 / n at the ends, as in the approved mock), the plain
// rules ("A department has many students."), which tables this question uses, and Show tables. Show tables calls
// onShowTables(dbId, table) when the page has its own panel (the editor's Show tables), else opens ShowTables here.
import { useEffect, useMemo, useState } from 'react';
import { loadMeta } from '../../../../lib/sqlcourse/db';
import { SHOW_SCALE, erLayout } from '../../../../lib/sqlcourse/erLayout';
import ShowTables from './ShowTables';
import '../../../../styles/sqlcourse-db.css';

/** The diagram as words, for screen readers: "departments has students (students.dept to departments.dept); ...". */
export function diagramLabel(meta) {
  const links = (meta.links || []).map((l) => `${l.to.split('.')[0]} ${l.verb || 'links to'} ${l.from.split('.')[0]} (${l.from} to ${l.to})`);
  return `How the tables of ${meta.title} link: ${links.length ? links.join('; ') : 'no links'}.`;
}

/** The mock's diagram: a small rounded box per table (the question's tables highlighted), a line per link with a
 *  filled diamond holding its verb, "1" next to the table pointed at and "n" next to the table with the key. Drawn at
 *  its own size, and shrunk to fit a narrow screen. */
export function ErDiagram({ meta, used = [] }) {
  const lay = useMemo(() => erLayout(meta), [meta]);
  const on = new Set(used);
  return (
    <svg className="sdb-er" viewBox={`0 0 ${lay.width} ${lay.height}`} style={{ width: Math.round(lay.width * SHOW_SCALE) }} role="img" aria-label={diagramLabel(meta)} data-testid={`sdb-er-${meta.id}`}>
      {lay.lines.map((l) => (
        <g key={`${l.from}>${l.to}`} data-testid="sdb-er-link">
          <path d={l.path} className="sdb-er-line" fill="none" />
          <polygon points={`${l.mid.x - l.half},${l.mid.y} ${l.mid.x},${l.mid.y - 13} ${l.mid.x + l.half},${l.mid.y} ${l.mid.x},${l.mid.y + 13}`} className="sdb-er-dia" />
          <text x={l.mid.x} y={l.mid.y + 3.5} textAnchor="middle" className="sdb-er-verb" data-testid="sdb-er-verb">{l.verb}</text>
          <text x={l.one.x} y={l.one.y} className="sdb-er-card" textAnchor={l.one.anchor}>1</text>
          <text x={l.many.x} y={l.many.y} className="sdb-er-card" textAnchor={l.many.anchor}>n</text>
        </g>
      ))}
      {lay.boxes.map((b) => (
        <g key={b.name} className={on.has(b.name) ? 'sdb-er-box sdb-er-used' : 'sdb-er-box'} data-testid={`sdb-er-box-${b.name}`}>
          <rect x={b.x} y={b.y} width={b.w} height={b.h} rx="6" className="sdb-er-rect" />
          <text x={b.x + b.w / 2} y={b.y + 20} textAnchor="middle" className="sdb-er-name">{b.name}</text>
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
    <div className="sdb-one" data-testid={`sdb-box-${dbId}`}>
      <div className="sdb-head">
        <strong>Database: {meta.title}</strong>
        <button type="button" className="sdb-link" onClick={show} aria-expanded={onShowTables ? undefined : open} data-testid={`sdb-show-${dbId}`}>
          {open ? 'Hide tables' : 'Show tables'}
        </button>
      </div>
      <p className="sdb-desc">{meta.description}</p>
      <ErDiagram meta={meta} used={used} />
      <ul className="sdb-rules" aria-label="How the tables link">
        {meta.rules.map((r) => <li key={r}>{r}</li>)}
      </ul>
      {used.length > 0 && (
        <p className="sdb-uses" data-testid={`sdb-uses-${dbId}`}>
          This question uses {used.map((t, k) => <span key={t}>{k ? (k === used.length - 1 ? ' and ' : ', ') : ''}<b>{t}</b></span>)}. Open Show tables{onShowTables ? ' in the editor' : ''} to see every row and column.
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
