// One SQL Practice problem (/me/practice/sql/:id): the task, the tables with their sample rows, 3 examples, hints,
// the model answer, my submissions; the SQL editor (autosaved), Run (the sample rows: your output next to the expected
// one) and Submit (the sample rows and 2-3 hidden datasets). Queries run in this browser with SQLite (sql.js).
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { IcArrowLeft, IcCheck, IcPlay, IcRefresh, IcStop, IcUpload, IcX } from '../../../components/icons';
import { LEVEL_NAME } from '../../../lib/coding';
import { useProblem } from '../../../lib/codingStore';
import { STARTER, judgeRuns, loadDataset, loadProblem, setupOf, setupsFor, sqlTopicById, topicOfId } from '../../../lib/sql';
import { runSql } from '../../../lib/sql/run';
import CodeEditor from '../../playground/CodeEditor';
import { Hints } from './problem/Question';
import '../../../styles/practice.css';

const TABS = [['desc', 'Description'], ['hints', 'Hints'], ['solution', 'Solution'], ['subs', 'My submissions']];
const VERDICT = { accepted: 'Accepted', wrong: 'Wrong answer', error: 'Error' };
const STATUS_TEXT = { timeout: 'Your query took longer than 10 seconds and was stopped.', loadfail: 'SQLite did not load. Check your connection and try again.', stopped: 'Stopped.' };
const runName = (k) => (k === 0 ? 'Sample rows' : `Hidden dataset ${k}`);

/** A result table; NULL shown as NULL. */
export function DataTable({ columns = [], rows = [], label, max = 200, testid }) {
  return (
    <div className="sq-table-wrap" data-testid={testid}>
      <table className="sq-table" aria-label={label}>
        <thead><tr>{columns.map((c, k) => <th key={k} scope="col">{c}</th>)}</tr></thead>
        <tbody>
          {rows.slice(0, max).map((r, i) => <tr key={i}>{r.map((v, j) => <td key={j} className={v == null ? 'sq-null' : typeof v === 'number' ? 'sq-num' : undefined}>{v == null ? 'NULL' : String(v)}</td>)}</tr>)}
          {!rows.length && <tr><td colSpan={Math.max(1, columns.length)} className="muted small">No rows</td></tr>}
        </tbody>
      </table>
    </div>
  );
}

const rowsText = (r) => (r?.error ? '' : `${r.total ?? r.rows.length} row${(r.total ?? r.rows.length) === 1 ? '' : 's'}, ${r.columns.length} column${r.columns.length === 1 ? '' : 's'}`);

/** Why two results differ, in one line. */
export function whyDifferent(got, exp) {
  if (!got || !exp || got.error || exp.error) return '';
  if (got.columns.length !== exp.columns.length) return `Your query returns ${got.columns.length} column${got.columns.length === 1 ? '' : 's'}; the answer has ${exp.columns.length}.`;
  if (got.rows.length !== exp.rows.length) return `Your query returns ${got.rows.length} row${got.rows.length === 1 ? '' : 's'}; the answer has ${exp.rows.length}.`;
  return 'Same size, but some values (or the row order) are different.';
}

function Compare({ run, ordered }) {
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

function Result({ res }) {
  if (!res) return <p className="muted" data-testid="sq-result">Press Run to try your query on the sample rows, or Submit to check it on the hidden datasets too.</p>;
  if (res.status === 'running') return <p className="px-note" role="status" data-testid="sq-result">{res.kind === 'submit' ? 'Checking every dataset...' : 'Running...'}</p>;
  if (res.status !== 'ok') return <p className="px-note bad" role="alert" data-testid="sq-result">{res.error || STATUS_TEXT[res.status] || 'Something went wrong.'}</p>;
  const j = res.judged;
  const head = res.kind === 'submit' ? VERDICT[j.verdict] : j.verdict === 'accepted' ? 'Matches the expected output' : j.verdict === 'error' ? 'Error' : 'Does not match yet';
  const show = j.firstBad >= 0 ? j.firstBad : 0;
  return (
    <div className="stack g12" data-testid="sq-result">
      <p className="row g8 wrap">
        <strong className={`pp-head ${j.verdict === 'accepted' ? 'ok' : 'bad'}`} role="status" data-testid="sq-verdict">{head}</strong>
        {res.kind === 'submit' && <span className="muted small">{j.passed} / {j.total} datasets</span>}
      </p>
      {res.kind === 'submit' && <span className="small muted">{j.firstBad >= 0 ? `First difference: ${runName(show)}` : runName(0)}</span>}
      <Compare run={j.cases[show]} ordered={res.ordered} />
    </div>
  );
}

function Tables({ preview, p }) {
  if (!preview) return <p className="muted small" role="status">Loading the tables...</p>;
  if (preview.error) return <p className="px-note bad small">{preview.error}</p>;
  return (
    <div className="stack g12" data-testid="sq-tables">
      {preview.tables.map((t) => (
        <div key={t.name} className="stack g4">
          <span className="small"><strong><code>{t.name}</code></strong> <span className="muted">({t.columns.map((c, k) => `${c} ${t.types[k] || ''}`.trim()).join(', ')})</span></span>
          <DataTable columns={t.columns} rows={t.rows} label={`Table ${t.name}`} max={20} />
        </div>
      ))}
      <span className="xs muted">These are the sample rows. Submit also checks your query on {p.checks?.length || 2} hidden datasets with different rows.</span>
    </div>
  );
}

function Solution({ p }) {
  const [show, setShow] = useState(false);
  if (!show) {
    return (
      <div className="stack g8">
        <p className="muted small">Try the hints first. The model answer is one way to solve it; any query that gives the same rows is right.</p>
        <button type="button" className="btn btn-outline" onClick={() => setShow(true)} data-testid="sq-show-answer">Show the model answer</button>
      </div>
    );
  }
  return (
    <div className="stack g12" data-testid="sq-answer">
      <pre className="px-pre">{p.answer}</pre>
      <div className="stack g4"><strong className="small">How it works</strong><p>{p.how}</p></div>
      <div className="stack g4"><strong className="small">Common mistake</strong><p>{p.commonMistake}</p></div>
      {p.mysql && <div className="stack g4"><strong className="small">In MySQL</strong><p>{p.mysql}</p></div>}
    </div>
  );
}

function Submissions({ list }) {
  const mine = list.filter((s) => s.lang === 'sql');
  if (!mine.length) return <p className="muted">No submissions yet. Press Submit to check your query on every dataset.</p>;
  return (
    <ul className="pp-subs">
      {mine.map((s, k) => (
        <li key={k} className="pp-sub">
          <span className={`pp-verdict ${s.verdict === 'accepted' ? 'ok' : 'bad'}`}>{s.verdict === 'accepted' ? <IcCheck size={14} /> : <IcX size={14} />}{VERDICT[s.verdict] || s.verdict}</span>
          <span>{s.passed} / {s.total} datasets</span>
          <span className="muted small">{s.at ? new Date(s.at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' }) : ''}</span>
        </li>
      ))}
    </ul>
  );
}

export default function SqlProblem() {
  const { id } = useParams();
  const [p, setP] = useState(undefined);
  const [ds, setDs] = useState(null);
  const [preview, setPreview] = useState(null);
  const [tab, setTab] = useState('desc');
  const [res, setRes] = useState(null);
  const [editorState, setEditorState] = useState('loading');
  const [resetKey, setResetKey] = useState(0);
  const job = useRef(null);
  const store = useProblem(id);
  const saved = store.saved;
  const code = saved ? saved.codes.sql || STARTER : '';

  useEffect(() => {
    let on = true;
    setP(undefined); setDs(null); setPreview(null); setRes(null); setTab('desc');
    loadProblem(id).then(async (x) => {
      if (!on) return;
      setP(x);
      if (!x) return;
      const d = await loadDataset(x.dataset);
      if (!on) return;
      setDs(d);
      const r = await runSql({ mode: 'preview', setup: setupOf(d), tables: x.tables }).done;
      if (on) setPreview(r.status === 'preview' ? { tables: r.tables } : { error: STATUS_TEXT[r.status] || r.error || 'The tables did not load.' });
    }, () => on && setP(null));
    return () => { on = false; job.current?.stop(); };
  }, [id]);

  const go = useCallback(async (kind) => {
    if (!p || !ds || !saved) return;
    job.current?.stop();
    const at = Date.now();
    setRes({ status: 'running', kind });
    const r = runSql({ mode: 'check', setups: setupsFor(p, ds, kind), answer: p.answer, user: code, after: p.after });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    if (out.status !== 'ok') { setRes({ ...out, kind }); return; }
    const judged = judgeRuns(out.runs, !!p.ordered);
    setRes({ status: 'ok', kind, judged, ordered: !!p.ordered });
    if (kind === 'submit') {
      const sub = { lang: 'sql', verdict: judged.verdict, passed: judged.passed, total: judged.total, ms: Date.now() - at };
      if (judged.verdict === 'accepted') store.passed('sql', code, sub); else store.submitted('sql', code, sub);
    }
  }, [p, ds, saved, code, store]);

  if (p === undefined) return <p className="muted" role="status">Loading the problem...</p>;
  if (p === null) {
    return (
      <div className="stack g12">
        <Link className="px-back" to="/me/practice/sql"><IcArrowLeft size={16} />SQL practice</Link>
        <p>This problem is not here. It may be in a topic that is coming soon.</p>
      </div>
    );
  }
  const topic = sqlTopicById(topicOfId(p.id));
  const running = res?.status === 'running';
  return (
    <div className="stack g12 sq-page">
      <Link className="px-back" to={`/me/practice/sql?topic=${topic?.id || ''}`}><IcArrowLeft size={16} />{topic ? `${topic.n}. ${topic.name}` : 'SQL practice'}</Link>
      <div className="sq-grid">
        <section className="pp-pane" aria-label="Question">
          <div className="pp-tabs" role="tablist" aria-label="Question">
            {TABS.map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={tab === k} className="pp-tab" onClick={() => setTab(k)} data-testid={`sq-tab-${k}`}>{l}</button>)}
          </div>
          <div className="pp-body stack g16">
            {tab === 'desc' && (
              <>
                <div className="stack g8">
                  <h1 className="pp-title">{p.code}. {p.title}</h1>
                  <span className="row g8"><span className={`px-lv px-lv-${p.level}`}>{LEVEL_NAME[p.level]}</span>{saved?.solved && <span className="px-solved"><IcCheck size={14} />Solved</span>}</span>
                </div>
                <p data-testid="sq-text">{p.text}</p>
                <Tables preview={preview} p={p} />
                {p.examples.map((e, k) => (
                  <div key={k} className="stack g4 pp-example">
                    <strong className="small">Example {k + 1}</strong>
                    <pre className="px-pre">{`${e.input}\n-> ${e.output}`}</pre>
                    {e.explanation && <p className="small muted">{e.explanation}</p>}
                  </div>
                ))}
                {p.mysql && <p className="small muted">In MySQL: {p.mysql}</p>}
              </>
            )}
            {tab === 'hints' && <Hints hints={p.hints} idPrefix="sq-hint" />}
            {tab === 'solution' && <Solution key={p.id} p={p} />}
            {tab === 'subs' && <Submissions list={saved?.submissions || []} />}
          </div>
        </section>
        <section className="pp-pane" aria-label="Your SQL">
          <div className="pp-bar" role="toolbar" aria-label="SQL tools">
            <span className="small muted">SQLite</span>
            <button type="button" className="pp-tool" onClick={() => { store.setCode('sql', STARTER); setResetKey((k) => k + 1); }} disabled={!saved} data-testid="sq-reset"><IcRefresh size={16} />Reset</button>
          </div>
          <div className="pp-editor sq-editor">
            {!saved ? <p className="muted pg-editor-note" role="status">Loading your SQL...</p>
              : editorState === 'failed'
                ? <textarea className="px-code pp-plain" value={code} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" onChange={(e) => store.setCode('sql', e.target.value)} aria-label={`SQL for ${p.title}`} data-testid="sq-code" />
                : <CodeEditor files={[{ name: 'query.sql', text: code }]} active="query.sql" docKey={`${p.id}:${resetKey}`} onChange={(_, text) => store.setCode('sql', text)} fontSize={14} tabSize={2}
                    label={`SQL for ${p.title}`} loadingText="Loading the editor..." failedText="The editor did not load." onState={setEditorState} />}
          </div>
          <div className="pp-actions">
            {running
              ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); }}><IcStop size={16} />Stop</button>
              : <button type="button" className="btn btn-outline" onClick={() => go('run')} disabled={!saved || !ds} data-testid="sq-run"><IcPlay size={16} />Run</button>}
            <button type="button" className="btn btn-signal" onClick={() => go('submit')} disabled={!saved || !ds || running} data-testid="sq-submit"><IcUpload size={16} />Submit</button>
            <span className="xs muted">{store.error ? <span className="error">{store.error}</span> : store.saving ? 'Saving...' : 'Saved'}</span>
          </div>
          <div className="pp-body"><Result res={res} /></div>
        </section>
      </div>
    </div>
  );
}
