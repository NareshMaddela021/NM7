// SQL course mode (PR CM2): the Show tables panel of the course editor. A tab per table with its rows; View schema
// lists each column with its type, key (Primary key, or Foreign key -> table.col) and plain meaning, under the table's
// one-line meaning (both from the database's meta); Back to rows returns. With more
// than one database (chapter 3, 5 and 10), a row of buttons picks the database first. The rows come from the same
// in-browser SQLite worker as Practice > SQL (lib/sql/run.js, mode 'preview'), built from the database's sample .sql.
// sandbox (optional, lib/sqlcourse/db.js makeSandbox): show the rows with the student's kept changes, reload them
// after each change, and offer Reset DB.
import { useEffect, useMemo, useState } from 'react';
import { IcKey, IcLink, IcRefresh } from '../../../../components/icons';
import { DB_TITLES, loadMeta, loadSql } from '../../../../lib/sqlcourse/db';
import { runSql } from '../../../../lib/sql/run';
import { cellText, realColumns } from '../../../../lib/lessons/engine';
import '../../../../styles/sqlcourse-db.css';

const MAX_ROWS = 100;
const LOAD_FAIL = 'The tables did not load. Check your connection and try again.';

export function keyText(col) {
  if (col.pk && col.fk) return `Primary key, Foreign key -> ${col.fk}`;
  if (col.pk) return 'Primary key';
  if (col.fk) return `Foreign key -> ${col.fk}`;
  return '';
}

function Rows({ data }) {
  const rows = data.rows.slice(0, MAX_ROWS);
  const real = realColumns(data.columns, rows);
  return (
    <div className="sdb-rows stack g4">
      <div className="sdb-scroll" tabIndex={0} role="region" aria-label={`Rows of ${data.name}`}>
        <table className="sdb-table" data-testid="sdb-rows">
          <thead><tr>{data.columns.map((c) => <th key={c} scope="col">{c}</th>)}</tr></thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={i}>{r.map((v, j) => <td key={j} className={v == null ? 'sdb-null' : undefined}>{cellText(v, real[j])}</td>)}</tr>
            ))}
          </tbody>
        </table>
      </div>
      {data.rows.length > MAX_ROWS && <span className="xs muted">Showing the first {MAX_ROWS} of {data.rows.length} rows. Run a SELECT to see the rest.</span>}
    </div>
  );
}

function Schema({ table }) {
  return (
    <div className="stack g4">
      {table.description && <p className="small muted" data-testid="sdb-table-desc">{table.description}</p>}
      <div className="sdb-scroll" tabIndex={0} role="region" aria-label={`Schema of ${table.name}`}>
        <table className="sdb-table" data-testid="sdb-schema">
          <thead><tr><th scope="col">Column</th><th scope="col">Type</th><th scope="col">Key</th><th scope="col">Meaning</th></tr></thead>
          <tbody>
            {table.columns.map((c) => (
              <tr key={c.name}>
                <td><code>{c.name}</code></td>
                <td>{c.type}</td>
                <td>{(c.pk || c.fk) && <span className="sdb-key">{c.pk ? <IcKey size={13} /> : <IcLink size={13} />}{keyText(c)}</span>}</td>
                <td className="sdb-desc">{c.description || ''}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default function ShowTables({ dbIds = [], initialDb, initialTable, sandbox = null, run = runSql }) {
  const ids = useMemo(() => dbIds.filter(Boolean), [dbIds]);
  const [db, setDb] = useState(initialDb && ids.includes(initialDb) ? initialDb : ids[0]);
  const [meta, setMeta] = useState(null);
  const [data, setData] = useState(null); // { tables } | { error }
  const [tab, setTab] = useState(initialTable || null);
  const [schema, setSchema] = useState(false);
  const [version, setVersion] = useState(0);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => { if (!ids.includes(db)) setDb(ids[0]); }, [ids, db]);
  useEffect(() => sandbox?.onChange?.(() => setVersion((x) => x + 1)), [sandbox]);

  useEffect(() => {
    if (!db) return undefined;
    let on = true;
    setMeta(null); setData(null);
    (async () => {
      try {
        const m = await loadMeta(db);
        if (!on) return;
        setMeta(m);
        setTab((t) => (m.tables.some((x) => x.name === t) ? t : m.tables[0]?.name));
        const setup = sandbox && sandbox.dbId === db ? await sandbox.setup() : await loadSql(db);
        const r = await run({ mode: 'preview', setup, tables: m.tables.map((t) => t.name) }).done;
        if (on) setData(r.status === 'preview' ? { tables: r.tables } : { error: r.error || LOAD_FAIL });
      } catch {
        if (on) setData({ error: LOAD_FAIL });
      }
    })();
    return () => { on = false; };
  }, [db, sandbox, version, attempt, run]);

  if (!ids.length) return null;
  const table = meta?.tables.find((t) => t.name === tab) || null;
  const rows = data?.tables?.find((t) => t.name === tab) || null;

  return (
    <section className="sdb-show stack g8" aria-label="Show tables" data-testid="sdb-show">
      {ids.length > 1 && (
        <div className="sdb-dbs" role="group" aria-label="Database">
          {ids.map((id) => (
            <button key={id} type="button" className="sdb-chip" aria-pressed={id === db} onClick={() => { setDb(id); setSchema(false); }} data-testid={`sdb-db-${id}`}>
              {DB_TITLES[id] || id}
            </button>
          ))}
        </div>
      )}
      {!meta ? <p className="muted small" role="status">Loading the tables...</p> : (
        <>
          <div className="sdb-tabs" role="tablist" aria-label={`Tables in ${meta.title}`}>
            {meta.tables.map((t) => (
              <button key={t.name} type="button" role="tab" id={`sdb-tab-${db}-${t.name}`} aria-selected={t.name === tab} aria-controls="sdb-panel"
                className="sdb-tab" onClick={() => setTab(t.name)} data-testid={`sdb-tab-${t.name}`}>
                {t.name}
              </button>
            ))}
          </div>
          <div className="stack g8" role="tabpanel" id="sdb-panel" aria-labelledby={table ? `sdb-tab-${db}-${table.name}` : undefined}>
            <div className="sdb-bar">
              <span className="small"><strong><code>{tab}</code></strong>{rows && !schema && <span className="muted"> · {rows.rows.length} rows</span>}</span>
              <span className="sdb-bar-btns">
                {sandbox && sandbox.dbId === db && sandbox.changed && (
                  <button type="button" className="btn btn-outline btn-sm" onClick={() => sandbox.reset()} data-testid="sdb-reset"><IcRefresh size={14} /> Reset DB</button>
                )}
                <button type="button" className="btn btn-outline btn-sm" onClick={() => setSchema((s) => !s)} data-testid="sdb-schema-toggle">
                  {schema ? 'Back to rows' : 'View schema'}
                </button>
              </span>
            </div>
            {schema ? (table && <Schema table={table} />)
              : !data ? <p className="muted small" role="status">Loading the rows...</p>
                : data.error ? (
                  <div className="stack g8">
                    <p className="sdb-error small" role="alert">{data.error}</p>
                    <button type="button" className="btn btn-outline btn-sm sdb-self" onClick={() => setAttempt((a) => a + 1)}>Try again</button>
                  </div>
                )
                  : rows ? <Rows data={rows} /> : <p className="muted small">This table is empty.</p>}
            {sandbox && sandbox.dbId === db && sandbox.changed && !schema && <span className="xs muted">These rows include your changes. Reset DB brings back the sample data.</span>}
          </div>
        </>
      )}
    </section>
  );
}
