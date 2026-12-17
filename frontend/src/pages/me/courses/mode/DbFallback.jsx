// SQL course mode (PR CM1): small stand-ins for CM2's Database box and Show tables panel, used only while those
// components (DatabaseBox.jsx and ShowTables.jsx in this folder) are not in the app. They read the same contract
// (sources.js loadDatabase: { sql, meta }), so they show real data as soon as CM2's databases are there.
//   DbBox        the database's one-line description, how its tables link (from -> to), its plain rules, which tables
//                this question uses, and a Show tables link
//   TablesPanel  a tab per table with its sample rows; View schema (column, type, Primary key / Foreign key ->
//                table.col) and Back to rows
import { useEffect, useState } from 'react';
import { IcArrowRight, IcGrid } from '../../../../components/icons';
import { runSql } from '../../../../lib/sql/run';
import { DataTable } from '../../practice/SqlProblem';
import { DB_NAMES, loadDatabase } from './sources';
import { tablesIn } from './courseCheck';

function useDbs(dbIds) {
  const [dbs, setDbs] = useState(undefined);
  const key = (dbIds || []).join(',');
  useEffect(() => {
    let on = true;
    Promise.all((dbIds || []).map((id) => loadDatabase(id).then((d) => (d ? { id, ...d } : null)))).then((list) => on && setDbs(list.filter(Boolean)));
    return () => { on = false; };
  }, [key]); // eslint-disable-line react-hooks/exhaustive-deps
  return dbs;
}

export function DbBox({ dbIds, tables, onShowTables }) {
  const dbs = useDbs(dbIds);
  return (
    <section className="cm-dbbox" aria-label="Database" data-testid="cm-dbbox">
      <div className="cm-dbbox-head"><IcGrid size={16} /><strong>Database: {(dbIds || []).map((d) => dbs?.find((x) => x.id === d)?.meta?.title || DB_NAMES[d] || d).join(', ')}</strong></div>
      {dbs === undefined && <p className="small muted" role="status">Loading the database...</p>}
      {dbs && !dbs.length && <p className="small muted" data-testid="cm-dbbox-soon">The sample database for this question is coming soon.</p>}
      {(dbs || []).map((d) => (
        <div key={d.id} className="stack g8">
          {d.meta?.description && <p className="small">{d.meta.description}</p>}
          {d.meta?.links?.length > 0 && (
            <ul className="cm-links" aria-label="How the tables link" data-testid="cm-dbbox-links">
              {d.meta.links.map((l) => <li key={`${l.from}-${l.to}`}><code>{l.from}</code><IcArrowRight size={13} /><code>{l.to}</code></li>)}
            </ul>
          )}
          {d.meta?.rules?.length > 0 && <ul className="cm-rules small">{d.meta.rules.map((r) => <li key={r}>{r}</li>)}</ul>}
        </div>
      ))}
      {tables?.length > 0 && <p className="small" data-testid="cm-dbbox-uses">This question uses: {tables.map((x) => <code key={x} className="cm-tname">{x}</code>)}</p>}
      {onShowTables && <button type="button" className="btn btn-ghost btn-sm cm-showtables-link" onClick={onShowTables} data-testid="cm-dbbox-show">Show tables</button>}
    </section>
  );
}

export function TablesPanel({ dbIds }) {
  const dbs = useDbs(dbIds);
  const [data, setData] = useState(null); // [{ db, name, columns, rows, schema }]
  const [at, setAt] = useState(0);
  const [schema, setSchema] = useState(false);
  useEffect(() => {
    if (!dbs?.length) return undefined;
    let on = true;
    const jobs = dbs.map((d) => {
      const names = d.meta?.tables?.map((t) => t.name) || tablesIn(d.sql);
      return runSql({ mode: 'preview', setup: d.sql, tables: names }).done.then((r) => (r.status === 'preview' ? r.tables.map((t) => ({ ...t, db: d.id, schema: d.meta?.tables?.find((x) => x.name === t.name)?.columns || t.columns.map((c, k) => ({ name: c, type: t.types?.[k] || '' })) })) : []));
    });
    Promise.all(jobs).then((list) => on && setData(list.flat()));
    return () => { on = false; };
  }, [dbs]);
  if (dbs === undefined) return <p className="small muted" role="status">Loading the tables...</p>;
  if (!dbs.length) return <p className="small muted" data-testid="cm-tables-soon">The sample databases are coming soon.</p>;
  if (!data) return <p className="small muted" role="status">Loading the tables...</p>;
  const cur = data[Math.min(at, data.length - 1)];
  return (
    <div className="cm-tables" data-testid="cm-tables">
      <div className="pp-tabs" role="tablist" aria-label="Tables">
        {data.map((t, k) => <button key={`${t.db}.${t.name}`} type="button" role="tab" aria-selected={k === at} className="pp-tab" onClick={() => { setAt(k); setSchema(false); }} data-testid={`cm-tables-tab-${t.name}`}>{t.name}</button>)}
      </div>
      {cur && (schema
        ? (
          <div className="stack g8" data-testid="cm-schema">
            <DataTable columns={['Column', 'Type', 'Key']} rows={cur.schema.map((c) => [c.name, c.type || '', c.pk ? 'Primary key' : c.fk ? `Foreign key -> ${c.fk}` : ''])} label={`Schema of ${cur.name}`} />
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => setSchema(false)} data-testid="cm-schema-back">Back to rows</button>
          </div>
        )
        : (
          <div className="stack g8">
            <DataTable columns={cur.columns} rows={cur.rows} label={`Table ${cur.name}`} max={50} />
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => setSchema(true)} data-testid="cm-schema-open">View schema</button>
          </div>
        ))}
    </div>
  );
}
