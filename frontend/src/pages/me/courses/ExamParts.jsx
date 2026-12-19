// nm7 Courses (PR L3): the pieces the course exam and the grand assignment pages share: a table of rows, the SQL box
// (write a query and run it on the task's own tables in this browser, lib/sql/run.js; nothing is judged here: the
// server checks it). The certificate's verify code with Copy link is CertLink in ../CourseCertCard.jsx.
import { useEffect, useRef, useState } from 'react';
import { IcPlay, IcStop } from '../../../components/icons';
import { runSql } from '../../../lib/sql/run';
import { cellText, realColumns, setupSql } from '../../../lib/lessons/engine';

/** One table: { columns: [names], rows } (a task's table or a result) or { error }. */
export function Rows({ r, label, testid, t }) {
  if (!r) return null;
  if (r.error) return <pre className="cx-error" data-testid={testid}>{r.error}</pre>;
  const n = r.rows.length;
  const real = realColumns(r.columns, r.rows);
  return (
    <div className="cx-table cx-res cx-plain ex-table" role="table" aria-label={label} data-testid={testid}>
      <div className="cx-thead"><span className="cx-tname">{label}</span><span className="cx-count">{t('ex.rows', { n })}</span></div>
      <div className="cx-tgrid" style={{ '--cols': r.columns.length }}>
        <div role="row" className="cx-row cx-head">{r.columns.map((c, j) => <span role="columnheader" className="cx-cell" key={`${c}${j}`}>{c}</span>)}</div>
        {r.rows.map((row, k) => (
          <div role="row" className="cx-row" key={k}>{row.map((v, j) => <span role="cell" className="cx-cell" key={j}>{v === null ? <span className="cx-null">NULL</span> : cellText(v, real[j])}</span>)}</div>
        ))}
      </div>
    </div>
  );
}

/** A task's tables (lesson format: { name, columns: [[name, type]], rows }). */
export function TaskTables({ tables, t, testid = 'ex-tables' }) {
  return (
    <div className="ex-tables" data-testid={testid}>
      {(tables || []).map((x) => <Rows key={x.name} r={{ columns: x.columns.map((c) => c[0]), rows: x.rows }} label={t('ex.table', { t: x.name })} t={t} />)}
    </div>
  );
}

/** The SQL box: a plain editor and Run (in this browser, on the tables). onChange(text); children: the buttons that
 *  send it (Save, Check). */
export function SqlBox({ id, tables, value, onChange, onBlur, t, children, disabled }) {
  const [res, setRes] = useState(null);
  const [running, setRunning] = useState(false);
  const job = useRef(null);
  useEffect(() => () => job.current?.stop(), []);
  const run = async () => {
    job.current?.stop();
    setRunning(true);
    const r = runSql({ mode: 'check', setups: [setupSql({ tables })], answer: 'SELECT 1', user: value });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    setRunning(false);
    setRes(out.status === 'ok' ? out.runs[0].got : out.status === 'error' ? { error: out.error } : null);
  };
  return (
    <div className="stack g8">
      <label className="field">
        <span className="label">{t('ex.yourQuery')}</span>
        <textarea className="input ex-sql" rows={6} spellCheck={false} autoCapitalize="off" autoCorrect="off" value={value}
          onChange={(e) => onChange(e.target.value)} onBlur={onBlur} disabled={disabled} data-testid={`${id}-sql`} />
      </label>
      <div className="row g8 wrap">
        {running
          ? <button type="button" className="btn btn-outline" onClick={() => { job.current?.stop(); setRunning(false); }}><IcStop size={16} />{t('cx.stop')}</button>
          : <button type="button" className="btn btn-outline" onClick={run} disabled={disabled || !value.trim()} data-testid={`${id}-run`}><IcPlay size={16} />{t('ex.run')}</button>}
        {children}
      </div>
      {res && <Rows r={res} label={t('ex.yourRows')} testid={`${id}-rows`} t={t} />}
    </div>
  );
}
