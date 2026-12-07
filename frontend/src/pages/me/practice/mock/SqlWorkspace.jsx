// An SQL question in a mock company test (SQLite only): the task, the tables with their sample rows and the examples
// (SQL practice's own Tables), the editor, Run on the sample rows (your output next to the expected one, as in SQL
// practice) and Submit on the sample rows and every hidden dataset with the SQL practice judge (lib/sql: the sql.js
// worker, judgeRuns and sameResult). Submit shows only which datasets passed, never a hidden dataset's expected rows.
// The query is autosaved to the server; each Submit sends the per-dataset result (the server checks the problem is in
// this attempt and keeps the result short). No hints, model answer or links away during the test.
import { useEffect, useRef, useState } from 'react';
import { IcCheck, IcPlay, IcStop, IcUpload, IcX } from '../../../../components/icons';
import CodeEditor from '../../../playground/CodeEditor';
import { judgeRuns, loadDataset, loadProblem, setupOf, setupsFor } from '../../../../lib/sql';
import { starterFor } from '../../../../lib/sql/dialects';
import { isBlankSql } from '../../../../lib/sql/formatSql';
import { runSql } from '../../../../lib/sql/run';
import { sqlSubmission } from '../../../../lib/mock';
import { Level } from '../PracticeHome';
import { onCodeKey } from '../Problem';
import { Outputs, Tables, caseName } from '../SqlProblem';
import useFlusher from './useFlusher';

const SAVE_AFTER_MS = 1500;
const STATUS = { timeout: 'Your query took longer than 10 seconds and was stopped.', loadfail: 'SQLite did not load. Check your connection and try again.', stopped: 'Stopped.' };

/** One run's outcome: running, a judged result, or why it did not finish. */
function SqlResult({ res }) {
  if (!res) return <p className="muted small" data-testid="mk-sql-result">Run tries your query on the sample rows. Submit checks it on the hidden datasets too; your last submit counts.</p>;
  if (res.status === 'running') return <p className="px-note" role="status" data-testid="mk-sql-result">{res.kind === 'submit' ? 'Checking every dataset...' : 'Running...'}</p>;
  if (res.status !== 'ok') return <p className="px-note bad" role="alert" data-testid="mk-sql-result">{res.error || STATUS[res.status] || 'Something went wrong.'}</p>;
  const j = res.judged;
  if (res.kind === 'run') {
    return (
      <div className="stack g8" data-testid="mk-sql-result">
        <strong className={`pp-head ${j.verdict === 'accepted' ? 'ok' : 'bad'}`} role="status">{j.verdict === 'accepted' ? 'Matches the expected output' : j.verdict === 'error' ? 'Error' : 'Does not match yet'}</strong>
        <Outputs run={j.cases[0]} ordered={res.ordered} />
      </div>
    );
  }
  return (
    <div className="stack g8" data-testid="mk-sql-result">
      <strong className={`pp-head ${j.verdict === 'accepted' ? 'ok' : 'bad'}`} role="status">{j.verdict === 'accepted' ? 'Accepted' : j.verdict === 'error' ? 'Error' : 'Wrong answer'}: {j.passed} of {j.total} datasets</strong>
      <ul className="mk-cases">
        {j.cases.map((c, k) => (
          <li key={k} data-ok={c.ok ? 'yes' : 'no'}>
            <span className={`pp-verdict ${c.ok ? 'ok' : 'bad'}`}>{c.ok ? <IcCheck size={14} /> : <IcX size={14} />}{caseName(k, j.total - 1)}</span>
            {c.got?.error && <span className="small mk-case-text">error: {c.got.error}</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function SqlWorkspace({ entry, onSave, run = runSql, Editor = CodeEditor, flushers }) {
  const [p, setP] = useState(undefined);
  const [ds, setDs] = useState(null);
  const [preview, setPreview] = useState(null);
  const [code, setCodeState] = useState(entry.code || '');
  const [res, setRes] = useState(null);
  const [last, setLast] = useState(entry.result || null);
  const [editorState, setEditorState] = useState('loading');
  const timer = useRef(null);
  const job = useRef(null);
  const pending = useRef(null);
  const flush = () => { if (pending.current) { clearTimeout(timer.current); onSave(pending.current); pending.current = null; } };
  useEffect(() => () => { flush(); job.current?.stop(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useFlusher(flushers, flush);

  useEffect(() => {
    let on = true;
    loadProblem(entry.pid).then(async (x) => {
      if (!on) return;
      setP(x);
      if (!x) return;
      if (!entry.code) setCodeState(starterFor('sqlite', x));
      const d = await loadDataset(x.dataset);
      if (!on) return;
      setDs(d);
      const r = await run({ mode: 'preview', setup: setupOf(d), tables: x.tables }).done;
      if (on) setPreview(r.status === 'preview' ? { tables: r.tables } : { error: STATUS[r.status] || r.error || 'The tables did not load.' });
    }, () => on && setP(null));
    return () => { on = false; };
  }, [entry.pid]); // eslint-disable-line react-hooks/exhaustive-deps

  const setCode = (text) => {
    setCodeState(text);
    pending.current = { pid: entry.pid, lang: 'sqlite', code: text };
    clearTimeout(timer.current);
    timer.current = setTimeout(flush, SAVE_AFTER_MS);
  };
  const go = async (kind) => {
    if (!p || !ds) return;
    job.current?.stop();
    flush();
    if (isBlankSql(code)) { setRes({ status: 'error', kind, error: 'Write a query first.' }); return; }
    setRes({ status: 'running', kind });
    const r = run({ mode: 'check', setups: setupsFor(p, ds, kind), answer: p.answer, user: code, after: p.after });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    if (out.status !== 'ok') {
      setRes({ ...out, kind });
      if (kind === 'submit' && out.status === 'error') {
        const sub = { passed: 0, total: 1 + (p.checks?.length || 0), verdict: 'error', cases: [{ ok: false, input: caseName(0), expected: '', got: '', error: String(out.error || '').slice(0, 300) }] };
        setLast(sub); onSave({ pid: entry.pid, lang: 'sqlite', code, result: sub });
      }
      return;
    }
    const judged = judgeRuns(out.runs, !!p.ordered);
    setRes({ status: 'ok', kind, judged, ordered: !!p.ordered });
    if (kind === 'submit') {
      const sub = sqlSubmission(judged, caseName);
      setLast(sub);
      onSave({ pid: entry.pid, lang: 'sqlite', code, result: sub });
    }
  };

  if (p === undefined) return <p className="muted" role="status">Loading the question...</p>;
  if (!p) return <p className="px-note bad" role="alert">This question did not load. Refresh the page.</p>;
  const running = res?.status === 'running';
  return (
    <div className="mk-coding" data-testid={`mk-sql-${entry.pid}`}>
      <section className="pp-pane pp-question mk-statement" aria-label="The question">
        <div className="pp-body stack g12">
          <div className="stack g4">
            <strong className="pp-title">{p.title}</strong>
            <span className="row g8"><Level level={p.level} /><span className="xs muted">SQL · SQLite</span></span>
          </div>
          <p data-testid="mk-sql-text">{p.text}</p>
          <Tables preview={preview} p={p} dialect="sqlite" />
          {(p.examples || []).map((e, k) => (
            <div key={k} className="stack g4 pp-example">
              <strong className="small">Example {k + 1}</strong>
              <pre className="px-pre">{`${e.input}\n-> ${e.output}`}</pre>
            </div>
          ))}
        </div>
      </section>
      <div className="stack g8 mk-code">
        <div className="pp-bar" role="toolbar" aria-label="Query tools">
          <span className="small">SQLite</span>
          {last && <span className={`small ${last.verdict === 'accepted' ? 'px-solved' : 'muted'}`} data-testid="mk-sql-last">Last submit: {last.passed} of {last.total} datasets passed</span>}
        </div>
        <div className="pp-editor mk-editor">
          {editorState === 'failed'
            ? <textarea className="px-code pp-plain" value={code} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" onChange={(e) => setCode(e.target.value)} onKeyDown={(e) => onCodeKey(e, setCode)} aria-label={`SQL for ${p.title}`} data-testid="mk-sql-code" />
            : <Editor files={[{ name: 'query.sql', text: code }]} active="query.sql" docKey={`mock:${entry.pid}:sqlite`} onChange={(_, text) => setCode(text)} tabSize={2}
                label={`SQL for ${p.title}`} loadingText="Loading the editor..." failedText="The editor did not load." onState={setEditorState} />}
        </div>
        <SqlResult res={res} />
        <div className="pp-actions">
          {running
            ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); job.current = null; setRes({ status: 'stopped', kind: res.kind }); }}><IcStop size={16} />Stop</button>
            : <button type="button" className="btn btn-outline" onClick={() => go('run')} disabled={!ds} data-testid="mk-sql-run"><IcPlay size={16} />Run</button>}
          <button type="button" className="btn btn-signal" onClick={() => go('submit')} disabled={running || !ds} data-testid="mk-sql-submit"><IcUpload size={16} />Submit query</button>
        </div>
      </div>
    </div>
  );
}
