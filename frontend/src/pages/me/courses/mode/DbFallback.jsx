// SQL course mode (PR CM1): small stand-ins for CM2's Database box and Show tables panel, used only while those
// components (DatabaseBox.jsx and ShowTables.jsx in this folder) are not in the app. They read the same contract
// (sources.js loadDatabase: { sql, meta }), so they show real data as soon as CM2's databases are there.
//   DbBox        the database's one-line description, how its tables link (from -> to), its plain rules, which tables
//                this question uses, and a Show tables link
//   TablesPanel  a tab per table with its sample rows; View schema (column, type, Primary key / Foreign key ->
//                table.col) and Back to rows
import { useEffect, useState } from 'react';
import { IcArrowLeft, IcArrowRight } from '../../../../components/icons';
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
  const uses = tables || [];
  return (
    <section className="cm-dbbox" aria-label="Database" data-testid="cm-dbbox">
      <div className="cm-dbbox-head">
        <b>Database: {(dbIds || []).map((d) => dbs?.find((x) => x.id === d)?.meta?.title || DB_NAMES[d] || d).join(', ')}</b>
        {onShowTables && <button type="button" className="cm-lnkb" onClick={onShowTables} data-testid="cm-dbbox-show">Show tables</button>}
      </div>
      {dbs === undefined && <p className="cm-mut" role="status">Loading the database...</p>}
      {dbs && !dbs.length && <p className="cm-mut" data-testid="cm-dbbox-soon">The sample database for this question is coming soon.</p>}
      {(dbs || []).map((d) => (
        <div key={d.id}>
          {d.meta?.description && <p>{d.meta.description}</p>}
          {d.meta?.links?.length > 0 && (
            <ul className="cm-links" aria-label="How the tables link" data-testid="cm-dbbox-links">
              {d.meta.links.map((l) => <li key={`${l.from}-${l.to}`}><code>{l.from}</code><IcArrowRight size={13} /><code>{l.to}</code></li>)}
            </ul>
          )}
          {d.meta?.rules?.length > 0 && <ul className="cm-dbrules">{d.meta.rules.map((r) => <li key={r}>{r}</li>)}</ul>}
        </div>
      ))}
      {uses.length > 0 && (
        <p className="cm-mut cm-dbuses" data-testid="cm-dbbox-uses">
          This question uses {uses.map((x, k) => <span key={x}>{k > 0 && (k === uses.length - 1 ? ' and ' : ', ')}<b>{x}</b></span>)}. Open Show tables in the editor to see every row and column.
        </p>
      )}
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
      <div className="cm-tdr-tabs" role="tablist" aria-label="Tables">
        {data.map((t, k) => <button key={`${t.db}.${t.name}`} type="button" role="tab" aria-selected={k === at} className="cm-tdr-tab" onClick={() => { setAt(k); setSchema(false); }} data-testid={`cm-tables-tab-${t.name}`}>{t.name}</button>)}
      </div>
      {cur && (
        <>
          <div className="cm-tdr-row">
            <span className="cm-mut">{schema ? 'Columns and keys' : `${cur.rows.length} rows`}</span>
            {schema
              ? <button type="button" className="cm-lnkb" onClick={() => setSchema(false)} data-testid="cm-schema-back"><IcArrowLeft size={12} />Back to rows</button>
              : <button type="button" className="cm-lnkb" onClick={() => setSchema(true)} data-testid="cm-schema-open">View schema</button>}
          </div>
          <div className="cm-tdr-body" data-testid={schema ? 'cm-schema' : undefined}>
            {schema
              ? <DataTable columns={['Column', 'Type', 'Key']} rows={cur.schema.map((c) => [c.name, c.type || '', c.pk ? 'Primary key' : c.fk ? `Foreign key -> ${c.fk}` : ''])} label={`Schema of ${cur.name}`} />
              : <DataTable columns={cur.columns} rows={cur.rows} label={`Table ${cur.name}`} max={50} />}
          </div>
        </>
      )}
    </div>
  );
}
