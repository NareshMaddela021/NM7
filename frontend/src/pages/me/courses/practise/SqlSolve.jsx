// nm7 Courses (PR L7), Coding practice inside the lesson, SQL: one of the lesson's SQL practice problems solved right
// there. Left: the question and the tables with their sample rows. Right: the SQL practice editor (the same one as Try
// it and the SQL problem page), Run (my rows on the sample rows) and Check (every dataset, hidden ones included: the
// SQL practice judge, lib/sql judgeRuns), the result and "Correct, problem solved" or "Not yet". A Check is a
// submission of that problem in Practice (lib/codingStore useProblem: PUT /api/me/coding/<id>), so a solve here counts
// in Practice too (points, streak, readiness), once: the server gives a problem's points only the first time.
import { useEffect, useRef, useState } from 'react';
import { IcCheckCircle, IcInfo, IcPlay, IcStop, IcUpload } from '../../../../components/icons';
import { judgeRuns, loadDataset, loadProblem, setupOf, setupsFor } from '../../../../lib/sql';
import { runSql } from '../../../../lib/sql/run';
import { useProblem } from '../../../../lib/codingStore';
import CodeEditor from '../../../playground/CodeEditor';
import PracticeEditor from '../../practice/problem/PracticeEditor';
import { ResultTable, TRY_DATABASES } from '../ResultTable';

const LANG = 'sql'; // SQLite's key in My code (lib/sql/dialectList.js)
const STATUS = { timeout: 'Your query took longer than 10 seconds and was stopped.', loadfail: 'SQLite did not load. Check your connection and try again.', stopped: 'Stopped.' };
/** The SQL practice page's starter for SQLite (lib/sql/dialects.js starterFor), without loading that file here. */
export const sqlStarter = (p) => `-- Write your SQL here (SQLite)\n-- Tables: ${(p?.tables || []).join(', ')}\n`;
const blank = (code) => !String(code || '').replace(/--[^\n]*/g, '').replace(/\/\*[\s\S]*?\*\//g, '').trim();

export default function SqlSolve({ id, n, t, solved, onSolved, Editor = CodeEditor }) {
  const [p, setP] = useState(undefined);
  const [ds, setDs] = useState(null);
  const [tables, setTables] = useState(null); // the sample rows: [{ name, columns, rows }] | { error }
  const [res, setRes] = useState(null); // { kind, status: 'running' | 'ok' | 'error', judged, got, expected, error }
  const [version, setVersion] = useState(0);
  const store = useProblem(id);
  const job = useRef(null);
  useEffect(() => {
    let on = true;
    setP(undefined); setDs(null); setTables(null); setRes(null);
    loadProblem(id).then(async (x) => {
      if (!on) return;
      setP(x);
      if (!x) return;
      const d = await loadDataset(x.dataset);
      if (!on) return;
      setDs(d);
      const r = await runSql({ mode: 'preview', setup: setupOf(d), tables: x.tables }).done;
      if (on) setTables(r.status === 'preview' ? r.tables : { error: STATUS[r.status] || r.error || 'The tables did not load.' });
    }, () => on && setP(null));
    return () => { on = false; job.current?.stop(); };
  }, [id]);
  if (p === undefined) return <p className="muted" role="status">{t('cx.loadingProblems')}</p>;
  if (!p) return <p className="mcard mcard-tight" role="alert">This problem is not here yet.</p>;
  const saved = store.saved;
  const code = saved ? saved.codes[LANG] || sqlStarter(p) : '';
  const isSolved = !!solved || !!saved?.solved;
  const go = async (kind) => {
    if (!ds || !saved) return;
    job.current?.stop();
    if (blank(code)) { setRes({ kind, status: 'error', error: 'Write a query first.' }); return; }
    const at = Date.now();
    setRes({ kind, status: 'running' });
    const r = runSql({ mode: 'check', setups: setupsFor(p, ds, kind === 'check' ? 'submit' : 'run'), answer: p.answer, user: code, after: p.after });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    if (out.status !== 'ok') { setRes({ kind, status: 'error', error: STATUS[out.status] || out.error || 'Something went wrong.' }); return; }
    const judged = judgeRuns(out.runs, !!p.ordered);
    const first = judged.cases[0] || {};
    setRes({ kind, status: 'ok', judged, got: first.got, expected: first.expected });
    if (kind !== 'check') return;
    // the same submission as Submit on the SQL problem page: it counts in Practice, once
    const sub = { lang: LANG, verdict: judged.verdict, passed: judged.passed, total: judged.total, ms: Date.now() - at };
    if (judged.verdict === 'accepted') { store.passed(LANG, code, sub); onSolved?.(id); } else store.submitted(LANG, code, sub);
  };
  const reset = () => { store.setCode(LANG, sqlStarter(p)); setVersion((v) => v + 1); setRes(null); };
  const right = res?.kind === 'check' && res.status === 'ok' && res.judged.verdict === 'accepted';
  const wrong = res?.kind === 'check' && res.status === 'ok' && !right;
  return (
    <div className="ip-solve" data-testid={`ip-solve-${n}`}>
      <div className="ip-left stack g12">
        <h3 className="ip-title" data-testid="ip-title">{p.title}</h3>
        <p className="cx-narration" data-testid="ip-q">{p.text}</p>
        <div className="stack g12 cx-try-tables" data-testid="ip-tables">
          {!tables ? <p className="small muted" role="status">Loading the tables...</p>
            : tables.error ? <p className="cx-feedback cx-feedback-wrong">{tables.error}</p>
              : tables.map((x) => <ResultTable key={x.name} r={{ columns: x.columns, rows: x.rows.slice(0, 20) }} label={`Table: ${x.name}`} testid={`ip-table-${x.name}`} t={t} />)}
          <span className="xs muted">These are the sample rows. Check also tries your query on {p.checks?.length || 2} hidden sets of rows.</span>
        </div>
      </div>
      <div className="ip-right stack g12">
        <div className="pp-pane cx-try-editor" data-testid="ip-editor">
          <PracticeEditor toolsLabel={t('cx.tools')} picker={{ label: t('cx.database'), value: 'sqlite', options: TRY_DATABASES, onChange: () => {}, testid: 'ip-db' }}
            onReset={reset} resetTestid="ip-reset" resetLabel={t('cx.reset')} ready={!!saved} waiting="Loading your code..."
            file="query.sql" text={code} docKey={`${id}:${version}`} onChange={(v) => store.setCode(LANG, v)} tabSize={2} label={`Your SQL for ${p.title}`}
            loadingText={t('cx.editorLoading')} failedText={t('cx.editorFailed')} plain={{ testid: 'ip-code' }} Editor={Editor} />
        </div>
        <div className="cx-controls">
          {res?.status === 'running'
            ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); job.current = null; setRes(null); }} data-testid="ip-stop"><IcStop size={16} />{t('cx.stop')}</button>
            : <button type="button" className="btn btn-outline" onClick={() => go('run')} disabled={!ds || !saved} data-testid="ip-run"><IcPlay size={16} />Run</button>}
          <button type="button" className="btn btn-signal" onClick={() => go('check')} disabled={!ds || !saved || res?.status === 'running'} data-testid="ip-check"><IcUpload size={16} />Check</button>
        </div>
        <div aria-live="polite">
          {res?.status === 'running' && <p className="small muted" role="status" data-testid="ip-running">{res.kind === 'check' ? 'Checking every set of rows...' : 'Running...'}</p>}
          {res?.status === 'error' && <p className="cx-feedback cx-feedback-wrong" role="alert" data-testid="ip-error">{res.error}</p>}
          {right && <p className="cx-feedback cx-feedback-right" data-testid="ip-verdict" data-state="right"><IcCheckCircle size={18} /><span><strong>Correct, problem solved.</strong> It counts in Practice too.</span></p>}
          {wrong && <p className="cx-feedback cx-feedback-hint" data-testid="ip-verdict" data-state="wrong"><IcInfo size={18} /><span><strong>Not yet.</strong> {res.judged.passed} of {res.judged.total} sets of rows match. Compare your rows with the expected ones and try again.</span></p>}
          {!res && isSolved && <p className="cx-feedback cx-feedback-right" data-testid="ip-solved-before"><IcCheckCircle size={18} /><span>You solved this problem.</span></p>}
          {store.error && <p className="xs muted" role="alert">{store.error}</p>}
        </div>
        {res?.status === 'ok' && <ResultTable r={res.got} label={t('cx.yours')} testid="ip-got" t={t} />}
        {res?.status === 'ok' && (res.kind === 'run' || wrong) && res.expected && !res.expected.error && <ResultTable r={res.expected} label={t('cx.expected')} testid="ip-expected" t={t} />}
      </div>
    </div>
  );
}
