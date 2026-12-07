// The coding section of a mock company test: a tab per problem, the problem's statement (no hints, no solution, no
// links away), the coding practice editor and language picker, Run on the visible cases and Submit on every test
// (the visible and the hidden ones) with the coding practice judge (lib/coding/run.js: Python and JavaScript in this
// browser, Java and C++ on Nm7's code runner). The code is autosaved to the server; each Submit sends its test results.
// A section can also hold SQL questions (type 'sql', SQLite only): those open the SQL workspace (mock/SqlWorkspace).
import { useEffect, useRef, useState } from 'react';
import { IcPlay, IcStop, IcUpload } from '../../../../components/icons';
import CodeEditor from '../../../playground/CodeEditor';
import { problemById } from '../../../../lib/coding';
import { allCases, startCases, withAnswers } from '../../../../lib/coding/cases';
import { LANGS, langById, starterFor } from '../../../../lib/coding/langs';
import { allPassed, runCases, warmUp } from '../../../../lib/coding/run';
import { Level } from '../PracticeHome';
import { onCodeKey } from '../Problem';
import { Description } from '../problem/Question';
import TestPanel from '../problem/TestPanel';
import { SubmitConfirm } from './McqSection';
import SqlWorkspace from './SqlWorkspace';
import useFlusher from './useFlusher';

const SAVE_AFTER_MS = 1500;
const CLIP = 300;
const clip = (s) => String(s ?? '').slice(0, CLIP);

/** A Submit result as the server keeps it: tests passed of all, the verdict and each test's short result. */
export function submission(out, total) {
  if (out.status === 'ok') {
    const passed = out.cases.filter((c) => c.ok === true).length;
    return { passed, total, verdict: allPassed(out) && passed === total ? 'accepted' : 'wrong', cases: out.cases.slice(0, 30).map((c) => ({ ok: c.ok, input: clip(c.input), expected: clip(c.expected), got: clip(c.got), error: clip(c.error) })) };
  }
  if (out.status === 'error' || out.status === 'timeout') return { passed: 0, total, verdict: 'error', cases: [] };
  return null; // stopped, could not load, or the language is not available yet: nothing to keep
}

function Workspace({ entry, onSave, run, Editor, flushers }) {
  const p = problemById(entry.pid);
  const [lang, setLang] = useState(entry.lang || 'python');
  const [codes, setCodes] = useState(() => ({ [entry.lang || 'python']: entry.code || '' }));
  const [cases, setCases] = useState(() => startCases(p).map((c) => ({ args: c.args })));
  const [tab, setTab] = useState('cases');
  const [res, setRes] = useState(null);
  const [last, setLast] = useState(entry.result || null);
  const [editorState, setEditorState] = useState('loading');
  const timer = useRef(null);
  const job = useRef(null);
  const pending = useRef(null);
  const code = codes[lang] || starterFor(p, lang);
  const flush = () => { if (pending.current) { clearTimeout(timer.current); onSave(pending.current); pending.current = null; } };
  useEffect(() => () => { flush(); job.current?.stop(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useFlusher(flushers, flush);
  useEffect(() => { warmUp(lang); }, [lang]);
  const setCode = (text) => {
    setCodes((c) => ({ ...c, [lang]: text }));
    pending.current = { pid: entry.pid, lang, code: text };
    clearTimeout(timer.current);
    timer.current = setTimeout(flush, SAVE_AFTER_MS);
  };
  const go = async (kind) => {
    job.current?.stop();
    flush();
    const list = kind === 'submit' ? allCases(p) : withAnswers(p, cases);
    const at = Date.now();
    setTab('result');
    setRes({ status: 'running', kind, at });
    const r = run({ lang, code, p, cases: list });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    setRes({ ...out, kind, at });
    if (kind === 'submit') {
      const sub = submission(out, list.length);
      if (sub) { setLast(sub); onSave({ pid: entry.pid, lang, code, result: sub }); }
    }
  };
  if (!p) return <p className="px-note bad" role="alert">This problem did not load. Refresh the page.</p>;
  const L = langById(lang);
  const running = res?.status === 'running';
  return (
    <div className="mk-coding" data-testid={`mk-problem-${entry.pid}`}>
      <section className="pp-pane pp-question mk-statement" aria-label="The problem">
        <div className="pp-body"><Description p={p} exam /></div>
      </section>
      <div className="stack g8 mk-code">
        <div className="pp-bar" role="toolbar" aria-label="Code tools">
          <label className="pp-lang">
            <span className="sr-only">Language</span>
            <select className="input" value={lang} onChange={(e) => { flush(); setLang(e.target.value); setRes(null); onSave({ pid: entry.pid, lang: e.target.value, code: codes[e.target.value] || starterFor(p, e.target.value) }); }} data-testid="mk-lang">
              {LANGS.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
            </select>
          </label>
          {last && <span className={`small ${last.verdict === 'accepted' ? 'px-solved' : 'muted'}`} data-testid="mk-last">Last submit: {last.passed} of {last.total} tests passed</span>}
        </div>
        <div className="pp-editor mk-editor">
          {editorState === 'failed'
            ? <textarea className="px-code pp-plain" value={code} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" onChange={(e) => setCode(e.target.value)} onKeyDown={(e) => onCodeKey(e, setCode)} aria-label={`${L.label} code for ${p.title}`} data-testid="mk-code" />
            : <Editor files={[{ name: L.file, text: code }]} active={L.file} docKey={`mock:${entry.pid}:${lang}`} onChange={(_, text) => setCode(text)} tabSize={lang === 'python' || lang === 'java' ? 4 : 2}
                label={`${L.label} code for ${p.title}`} loadingText="Loading the editor..." failedText="The editor did not load." onState={setEditorState} />}
        </div>
        <TestPanel p={p} tab={tab} setTab={setTab} cases={cases} setCases={setCases} res={res} loadingPython={false} />
        <div className="pp-actions">
          {running
            ? <button type="button" className="btn btn-ink" onClick={() => job.current?.stop()}><IcStop size={16} />Stop</button>
            : <button type="button" className="btn btn-outline" onClick={() => go('run')} data-testid="mk-run"><IcPlay size={16} />Run</button>}
          <button type="button" className="btn btn-signal" onClick={() => go('submit')} disabled={running} data-testid="mk-code-submit"><IcUpload size={16} />Submit code</button>
        </div>
      </div>
    </div>
  );
}

export default function CodingSection({ section, onSave, onSubmit, last, busy, submitAs, flushers, run = runCases, sqlRun, Editor = CodeEditor }) {
  const [k, setK] = useState(0);
  const [confirm, setConfirm] = useState(false);
  const [problems, setProblems] = useState(() => section.problems.map((x) => ({ ...x })));
  const entry = problems[k];
  /** Keeps this page's copy in step (switching problems shows the latest code) and saves to the server. */
  const save = (body) => {
    setProblems((ps) => ps.map((x) => (x.pid === body.pid ? { ...x, ...(body.lang ? { lang: body.lang } : {}), ...(body.code !== undefined ? { code: body.code } : {}), ...(body.result ? { result: body.result } : {}) } : x)));
    onSave(body);
  };
  const done = problems.filter((x) => x.result).length;
  const hasSql = problems.some((x) => x.type === 'sql');
  const hasCode = problems.some((x) => x.type !== 'sql');
  return (
    <div className="stack g12 mk-codingsec" data-testid="mk-codingsec">
      {confirm && (
        <SubmitConfirm name={submitAs?.name || section.name} extra={submitAs?.extra} counts={{ answered: done, flaggedAnswered: 0, flagged: 0 }} total={problems.length} last={last} busy={busy}
          onYes={onSubmit} onNo={() => setConfirm(false)} />
      )}
      <div className="row g8 wrap" style={{ justifyContent: 'space-between' }}>
        <div className="pp-cases" role="tablist" aria-label="Problems">
          {problems.map((x, i) => (
            <button key={x.pid} type="button" role="tab" aria-selected={i === k} className="pp-case" onClick={() => setK(i)} data-testid={`mk-ptab-${i}`}>
              {x.type === 'sql' ? 'SQL' : 'Problem'} {i + 1} <Level level={x.level} />
            </button>
          ))}
        </div>
        <button type="button" className="btn btn-outline" onClick={() => setConfirm(true)} data-testid="mk-submit">Submit section</button>
      </div>
      {hasCode && <p className="small muted" style={{ margin: 0 }}>Run checks your code on the example cases. Submit code checks it on every test, hidden ones too; your last submit counts. Each problem is worth 10 marks, in part for the tests passed.</p>}
      {hasSql && <p className="small muted" style={{ margin: 0 }} data-testid="mk-sql-rules">SQL questions use SQLite. Run checks your query on the sample rows; Submit query checks it on the hidden datasets too. Each SQL question is worth 10 marks, in part for the datasets passed.</p>}
      {entry.type === 'sql'
        ? <SqlWorkspace key={entry.pid} entry={entry} onSave={save} Editor={Editor} flushers={flushers} {...(sqlRun ? { run: sqlRun } : {})} />
        : <Workspace key={entry.pid} entry={entry} onSave={save} run={run} Editor={Editor} flushers={flushers} />}
    </div>
  );
}
