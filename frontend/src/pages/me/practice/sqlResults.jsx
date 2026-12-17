// The SQL result views shared by SQL Practice (SqlProblem, ContestSql, the mock workspace) and the SQL course mode's
// workspace: a result table (DataTable), the outputs of one run, the verdict line and Compare (your rows next to the
// expected ones with a row diff). A file of its own, with no SQL problems or catalogs in it, so the course workspace
// can show these without loading SqlProblem's chunk (which carries the coding catalogs, several MB).
import { IcCheck, IcX } from '../../../components/icons';
import { DIFF_CAP, columnsMessage, diffResults } from '../../../lib/sql/diff';

export const VERDICT = { accepted: 'Accepted', wrong: 'Wrong answer', error: 'Error' };
export const STATUS_TEXT = { timeout: 'Your query took longer than 10 seconds and was stopped.', loadfail: 'SQLite did not load. Check your connection and try again.', stopped: 'Stopped.' };
export const LOADFAIL = { postgres: 'PostgreSQL did not load. Check your connection and try again.', pandas: 'Python and pandas did not load. Check your connection and try again.' };

export const SQL_SPLIT = { min: 25, max: 70, def: 50, step: 2 };

/** "Sample rows", or "Hidden test 1/2" (n: how many hidden datasets the run had). */
export const caseName = (k, n) => (k === 0 ? 'Sample rows' : `Hidden test ${k}/${n}`);
const MARK = { missing: 'sq-row-missing', extra: 'sq-row-extra' };

/** A result table; NULL shown as NULL. marks: per row '' | 'missing' (red) | 'extra' (yellow). */
export function DataTable({ columns = [], rows = [], label, max = 200, testid, marks }) {
  return (
    <div className="sq-table-wrap" data-testid={testid}>
      <table className="sq-table" aria-label={label}>
        <thead><tr>{columns.map((c, k) => <th key={k} scope="col">{c}</th>)}</tr></thead>
        <tbody>
          {rows.slice(0, max).map((r, i) => <tr key={i} className={MARK[marks?.[i]]}>{r.map((v, j) => <td key={j} className={v == null ? 'sq-null' : typeof v === 'number' ? 'sq-num' : undefined}>{v == null ? 'NULL' : String(v)}</td>)}</tr>)}
          {!rows.length && <tr><td colSpan={Math.max(1, columns.length)} className="muted small">No rows</td></tr>}
        </tbody>
      </table>
    </div>
  );
}

export const rowsText = (r) => (r?.error ? '' : `${r.total ?? r.rows.length} row${(r.total ?? r.rows.length) === 1 ? '' : 's'}, ${r.columns.length} column${r.columns.length === 1 ? '' : 's'}`);

export { columnsMessage };

/** Why two results differ, in one line. */
export function whyDifferent(got, exp) {
  if (!got || !exp || got.error || exp.error) return '';
  if (got.columns.length < exp.columns.length && got.indexed) return `Your DataFrame has ${got.columns.length} column${got.columns.length === 1 ? '' : 's'}; the answer has ${exp.columns.length}. The index is not compared: did you forget .reset_index()?`;
  if (got.columns.length !== exp.columns.length) return columnsMessage(got.columns.length, exp.columns);
  if (got.rows.length !== exp.rows.length) return `Your query returns ${got.rows.length} row${got.rows.length === 1 ? '' : 's'}; the answer has ${exp.rows.length}.`;
  return 'Same size, but some values (or the row order) are different.';
}

export function Outputs({ run, ordered }) {
  return (
    <div className="stack g12">
      {run.got.error
        ? <div className="stack g4"><span className="small muted">Error</span><pre className="px-note bad" role="alert" data-testid="sq-error">{run.got.error}</pre></div>
        : <div className="stack g4"><span className="small muted">Your output · {rowsText(run.got)}</span><DataTable {...run.got} label="Your output" testid="sq-got" /></div>}
      {run.expected.error
        ? <pre className="px-note bad">The model answer failed here: {run.expected.error}</pre>
        : <div className="stack g4"><span className="small muted">Expected · {rowsText(run.expected)}</span><DataTable {...run.expected} label="Expected output" testid="sq-expected" /></div>}
      {!run.ok && !run.got.error && <p className="small" data-testid="sq-why">{whyDifferent(run.got, run.expected)}</p>}
      <p className="xs muted">{ordered ? 'Row order counts here: the question asks for an order.' : 'Row order does not matter here. Column names do not need to match; the values do.'}</p>
    </div>
  );
}

export const LOADING = { postgres: 'Starting PostgreSQL (the first time takes a few seconds)...', pandas: 'Loading Python and pandas (the first time can take a minute)...' };

/** Running, or a run that did not finish (error, time limit, Stop): one line. */
export function NotReady({ res, testid }) {
  if (res.status === 'running') return <p className="px-note" role="status" data-testid={testid}>{LOADING[res.dialect] ? `${LOADING[res.dialect]} ` : ''}{res.kind === 'submit' ? 'Checking every dataset...' : 'Running...'}</p>;
  return <p className="px-note bad" role="alert" data-testid={testid}>{res.error || (res.status === 'loadfail' && LOADFAIL[res.dialect]) || STATUS_TEXT[res.status] || 'Something went wrong.'}</p>;
}

export function VerdictLine({ res }) {
  const j = res.judged;
  const head = res.kind === 'submit' ? VERDICT[j.verdict] : j.verdict === 'accepted' ? 'Matches the expected output' : j.verdict === 'error' ? 'Error' : 'Does not match yet';
  return (
    <p className="row g8 wrap">
      <strong className={`pp-head ${j.verdict === 'accepted' ? 'ok' : 'bad'}`} role="status" data-testid="sq-verdict">{head}</strong>
      {res.kind === 'submit' && <span className="muted small">{j.passed} / {j.total} datasets</span>}
    </p>
  );
}

/** The input tables of a hidden test (shown in Compare when that test is the one picked). */
export function HiddenTables({ data }) {
  if (!data) return <p className="muted small" role="status">Loading the tables of this test...</p>;
  if (data.error) return <p className="px-note bad small">{data.error}</p>;
  return (
    <div className="stack g8" data-testid="sq-hidden-tables">
      <span className="small muted">The tables in this hidden test</span>
      {data.tables.map((t) => (
        <div key={t.name} className="stack g4">
          <span className="small"><strong><code>{t.name}</code></strong> <span className="muted">({t.columns.join(', ')})</span></span>
          <DataTable columns={t.columns} rows={t.rows} label={`Table ${t.name} in this hidden test`} max={50} />
        </div>
      ))}
    </div>
  );
}

/** Compare: one dataset's result next to the expected one, the differing rows marked, and why they differ. */
export function CompareView({ res, dialect, at = 0, setAt = () => {}, hidden, orderBy = '' }) {
  if (dialect !== 'sqlite') return <p className="px-note" data-testid="sq-compare">Debug works in SQLite for now. Switch the dialect to SQLite to compare your result row by row.</p>;
  if (!res) return <p className="muted" data-testid="sq-compare">Press Run to compare your result with the expected one on the sample rows, or Submit to compare it on every dataset.</p>;
  if (res.status !== 'ok') return <NotReady res={res} testid="sq-compare" />;
  const j = res.judged;
  const k = Math.min(Math.max(0, at), j.cases.length - 1);
  const c = j.cases[k];
  const n = j.total - 1;
  const d = diffResults(c.got, c.expected, { ordered: res.ordered, orderBy });
  const cols = c.expected.columns || c.got.columns || [];
  const cut = [c.got, c.expected].some((r) => r && !r.error && r.total > r.rows.length);
  return (
    <div className="stack g12" data-testid="sq-compare">
      <VerdictLine res={res} />
      {j.cases.length > 1 && (
        <div className="pp-cases" role="tablist" aria-label="Datasets">
          {j.cases.map((x, i) => (
            <button key={i} type="button" role="tab" aria-selected={i === k} className={`pp-case ${x.ok ? 'ok' : 'bad'}`} onClick={() => setAt(i)} data-testid={`sq-case-${i}`}>
              {x.ok ? <IcCheck size={14} /> : <IcX size={14} />}{caseName(i, n)}
            </button>
          ))}
        </div>
      )}
      <strong className="small" data-testid="sq-compare-name">{caseName(k, n)}</strong>
      {k > 0 && <HiddenTables data={hidden} />}
      {c.got.error && <pre className="px-note bad" role="alert">{c.got.error}</pre>}
      <p className={`px-note ${d.same ? 'ok' : ''}`} data-testid="sq-diff-message">{d.message}</p>
      {d.notes.map((t, i) => <p key={i} className="small" data-testid="sq-diff-note">{t}</p>)}
      {!c.got.error && !c.expected.error && (
        <div className="sq-compare">
          <div className="stack g4"><span className="small muted">Your result · {rowsText(c.got)}</span><DataTable {...c.got} marks={d.gotMarks} label="Your result" testid="sq-cmp-got" /></div>
          <div className="stack g4"><span className="small muted">Expected · {rowsText(c.expected)}</span><DataTable {...c.expected} marks={d.expMarks} label="Expected result" testid="sq-cmp-expected" /></div>
        </div>
      )}
      {d.items.length > 0 && (
        <div className="stack g4" data-testid="sq-diff-list">
          <span className="small muted">Differences ({d.total})</span>
          <DataTable columns={['Difference', ...cols]} rows={d.items.map((x) => [x.type === 'missing' ? 'Missing' : 'Extra', ...x.row])} marks={d.items.map((x) => x.type)} label="Differences" max={DIFF_CAP} />
          {d.more > 0 && <span className="small muted" data-testid="sq-diff-more">and {d.more} more</span>}
          <span className="xs muted">Red: expected rows your result is missing. Yellow: rows in your result that are not expected.</span>
        </div>
      )}
      {cut && <span className="xs muted">Only the first 500 rows of each result are compared.</span>}
    </div>
  );
}
