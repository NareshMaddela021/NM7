// SQL course mode (PR CM1), screen e): one course coding question in the SAME workspace as the SQL practice problem
// page (practice/SqlProblem.jsx): its panels and classes (.pp-ws, .sq-grid, .pp-pane, .pp-tabs), the shared editor
// (problem/PracticeEditor), the drag handles (problem/Divider: question | answer, editor / result), Run, Debug and the
// yellow Submit, and its result tabs (Result, Compare from SqlProblem CompareView, Steps coming soon).
//   top          back to the lesson's coding list, Previous / Next question
//   left tabs    Description (number and title such as 3.2.1, level, Solved, the question, the Database box, exactly 3
//                examples with Input, Output and Why, hints), Tutorial (the steps to solve, why, the full answer),
//                Hints, Discuss (coming soon), My submissions
//   editor bar   SQLite (MySQL and Pandas coming soon), Show tables, Format, Reset, Focus, Full screen
//   under it     Reset DB, Saved, Debug, Run, Submit
// The question runs on a fresh copy of its database each time (CM2's file), checked 3 ways for a score out of 10
// (courseCheck.js). A wrong Submit opens Compare. Code, checks and scores are kept in this browser (localStore.js):
// the course questions are a separate set, never written into Practice. The Assignment opens here too.
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcBug, IcCheck, IcFocus, IcGrid, IcMaximize, IcMinimize, IcPlay, IcRefresh, IcStop, IcUpload, IcX } from '../../../../components/icons';
import { runSql } from '../../../../lib/sql/run';
import { formatSql, isBlankSql } from '../../../../lib/sql/formatSql';
import PracticeEditor from '../../practice/problem/PracticeEditor';
import { Hints } from '../../practice/problem/Question';
import Divider, { clampTo } from '../../practice/problem/Divider';
import { useFullscreen } from '../../practice/problem/EditorTools';
import { CompareView, DataTable, SQL_EDITOR, SQL_SPLIT, editorRoom } from '../../practice/SqlProblem';
import { CHECK_NAMES, checkResult, judgedOf } from './courseCheck';
import { loadDatabase, loadDatabaseBox, loadShowTables } from './sources';
import { questionPath } from './items';
import { questionState, saveCode, saveSubmit, useLocalCourse } from './localStore';
import { DbBox, TablesPanel } from './DbFallback';

const TABS = [['desc', 'Description'], ['tutorial', 'Tutorial'], ['hints', 'Hints'], ['discuss', 'Discuss'], ['subs', 'My submissions']];
const RESULT_TABS = [['result', 'Result'], ['compare', 'Compare']];
const DIALECTS = [{ id: 'sqlite', label: 'SQLite' }, { id: 'mysql', label: 'MySQL (coming soon)', disabled: true }, { id: 'pandas', label: 'Pandas (coming soon)', disabled: true }];
const STATUS = { timeout: 'Your query took longer than 10 seconds and was stopped.', loadfail: 'SQLite did not load. Check your connection and try again.', stopped: 'Stopped.' };
const VERDICT = { accepted: 'Accepted', wrong: 'Wrong answer', error: 'Error' };
const PREF = 'nm7-sqlcourse-ws'; // { split, editor } in this browser (the course's own, so Practice's layout never changes)
const readPref = () => { try { return JSON.parse(localStorage.getItem(PREF) || '{}') || {}; } catch { return {}; } };
const savePref = (v) => { try { localStorage.setItem(PREF, JSON.stringify(v)); } catch { /* not remembered */ } };
const fitSplit = clampTo(SQL_SPLIT.min, SQL_SPLIT.max, SQL_SPLIT.def);
const fitEditor = clampTo(SQL_EDITOR.min, SQL_EDITOR.max, SQL_EDITOR.def);
export const starterOf = (q) => `-- Write your SQL here (SQLite)\n-- Tables: ${(q?.tables || []).join(', ')}\n`;
const when = (ms) => { try { return ms ? new Date(ms).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' }) : ''; } catch { return ''; } };

/** CM2's component when it is in the app, else the fallback. */
function useMaybe(load) {
  const [C, setC] = useState(undefined);
  useEffect(() => { let on = true; load().then((x) => on && setC(() => x || null)); return () => { on = false; }; }, [load]);
  return C;
}

function Checks({ check }) {
  return (
    <ul className="cm-checks" data-testid="cm-checks">
      {CHECK_NAMES.map((n, k) => (
        <li key={n} data-ok={check.passed[k] || undefined} data-testid={`cm-check-${k + 1}`}>{check.passed[k] ? <IcCheck size={14} label="Passed" /> : <IcX size={14} label="Not passed" />}{n}</li>
      ))}
    </ul>
  );
}

function ResultBody({ res }) {
  if (!res) return <p className="muted" data-testid="cm-result">Press Run to see your rows next to the expected ones, or Submit to check your answer.</p>;
  if (res.status === 'running') return <p className="px-note" role="status" data-testid="cm-result">{res.kind === 'submit' ? 'Checking...' : 'Running...'}</p>;
  if (res.status !== 'ok') return <p className="px-note bad" role="alert" data-testid="cm-result">{res.error || STATUS[res.status] || 'Something went wrong.'}</p>;
  const { run, check } = res;
  return (
    <div className="stack g12" data-testid="cm-result">
      <p className="row g8 wrap">
        <strong className={`pp-head ${check.verdict === 'accepted' ? 'ok' : 'bad'}`} role="status" data-testid="cm-verdict">{res.kind === 'submit' ? VERDICT[check.verdict] : check.verdict === 'accepted' ? 'Matches the expected output' : 'Does not match yet'}</strong>
        <span className="muted small" data-testid="cm-score">{check.checks}/3 checks · {check.score}/10</span>
      </p>
      <Checks check={check} />
      {run.got.error
        ? <pre className="px-note bad" role="alert" data-testid="cm-error">{run.got.error}</pre>
        : <div className="stack g4"><span className="small muted">Your output</span><DataTable {...run.got} label="Your output" testid="cm-got" /></div>}
      {!run.expected.error && <div className="stack g4"><span className="small muted">Expected</span><DataTable {...run.expected} label="Expected output" testid="cm-expected" /></div>}
    </div>
  );
}

function Tutorial({ q }) {
  const [show, setShow] = useState(false);
  const tut = q.tutorial || {};
  return (
    <div className="stack g12" data-testid="cm-tutorial">
      {tut.steps?.length > 0 && <div className="stack g4"><strong className="small">Steps to solve</strong><ol className="cm-steps">{tut.steps.map((s) => <li key={s}>{s}</li>)}</ol></div>}
      {tut.why && <div className="stack g4"><strong className="small">Why it works</strong><p>{tut.why}</p></div>}
      {show
        ? <div className="stack g4" data-testid="cm-answer"><strong className="small">Full answer</strong><pre className="px-pre">{tut.answer || q.solution}</pre></div>
        : <button type="button" className="btn btn-outline" onClick={() => setShow(true)} data-testid="cm-show-answer">Show the full answer</button>}
    </div>
  );
}

function Submissions({ list }) {
  if (!list?.length) return <p className="muted" data-testid="cm-subs">No submissions yet. Press Submit to check your query.</p>;
  return (
    <ul className="pp-subs" data-testid="cm-subs">
      {[...list].reverse().map((s, k) => (
        <li key={k} className="pp-sub">
          <span className={`pp-verdict ${s.verdict === 'accepted' ? 'ok' : 'bad'}`}>{s.verdict === 'accepted' ? <IcCheck size={14} /> : <IcX size={14} />}{VERDICT[s.verdict] || s.verdict}</span>
          <span>{s.checks}/3 checks</span><span>{s.score}/10</span><span className="muted small">{when(s.at)}</span>
        </li>
      ))}
    </ul>
  );
}

export default function Workspace({ question: q, list, item, listItem, phone, assignment = false }) {
  const local = useLocalCourse();
  const st = questionState(local, q.id);
  const [code, setCode] = useState(() => st.code ?? starterOf(q));
  const [docV, setDocV] = useState(0);
  const [db, setDb] = useState(undefined); // the question's database SQL, or null
  const [tab, setTab] = useState('desc');
  const [resTab, setResTab] = useState('result');
  const [res, setRes] = useState(null);
  const [tables, setTables] = useState(false);
  const [focus, setFocus] = useState(false);
  const [note, setNote] = useState('');
  const [pref, setPref] = useState(readPref);
  const job = useRef(null);
  const grid = useRef(null);
  const right = useRef(null);
  const answer = useRef(null);
  const editorBox = useRef(null);
  const root = useRef(null);
  const editor = useRef(null);
  const Box = useMaybe(loadDatabaseBox);
  const Tables = useMaybe(loadShowTables);
  const say = (text) => { setNote(text); setTimeout(() => setNote((n) => (n === text ? '' : n)), 4000); };
  const [full, fullscreen] = useFullscreen(root, () => say('Full screen is not available in this browser.'));
  useEffect(() => { let on = true; loadDatabase(q.db).then((d) => on && setDb(d?.sql || null)); return () => { on = false; job.current?.stop(); }; }, [q.db]);
  useEffect(() => { const t = setTimeout(() => saveCode(q.id, code), 400); return () => clearTimeout(t); }, [q.id, code]);
  useEffect(() => { // CM2's Database box may send this to open Show tables
    const on = () => setTables(true);
    window.addEventListener('sqlcourse-show-tables', on);
    return () => window.removeEventListener('sqlcourse-show-tables', on);
  }, []);
  const set = (p) => setPref((x) => { const n = { ...x, ...p }; savePref(n); return n; });
  const go = useCallback(async (kind) => {
    job.current?.stop();
    if (!db) { setRes({ status: 'error', kind, error: 'The sample database for this question is not in the app yet.' }); return; }
    if (isBlankSql(code)) { setRes({ status: 'error', kind, error: 'Write a query first.' }); return; }
    setRes({ status: 'running', kind });
    const r = runSql({ mode: 'check', setups: [db], answer: q.solution, user: code });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    if (out.status !== 'ok') { setRes({ ...out, kind }); return; }
    const run = out.runs[0];
    const check = checkResult(run.got, run.expected, !!q.orderMatters);
    const judged = judgedOf(run, check);
    setRes({ status: 'ok', kind, run, check, judged, ordered: !!q.orderMatters });
    if (kind === 'submit') {
      saveSubmit(q.id, { checks: check.checks, score: check.score, verdict: check.verdict });
      if (check.verdict !== 'accepted') setResTab('compare'); // a wrong answer opens Compare
    }
  }, [db, code, q]);
  const format = () => {
    const tidy = formatSql(code);
    if (tidy.trim() === code.trim()) { say('Your SQL is already tidy.'); return; }
    if (!editor.current?.replaceAll?.(tidy)) { setCode(tidy); setDocV((v) => v + 1); }
    say('Formatted: keywords in capitals, each clause on its own line.');
  };
  const debug = () => { setResTab('compare'); if (!res) go('run'); };
  const resetDb = async () => { const d = await loadDatabase(q.db); setDb(d?.sql || null); say('The sample data is back as it was. Every run starts from a fresh copy.'); };
  const at = list.findIndex((x) => x.id === q.id);
  const prev = at > 0 ? list[at - 1] : null;
  const next = at >= 0 && at < list.length - 1 ? list[at + 1] : null;
  const focusOn = focus && !phone;
  const resizable = !phone && !focusOn;
  const split = fitSplit(pref.split);
  const editorH = fitEditor(pref.editor);
  const fitEditorRoom = (n) => Math.max(SQL_EDITOR.min, Math.min(fitEditor(n), editorRoom(right.current, answer.current, editorBox.current)));
  const running = res?.status === 'running';
  const dbIds = [q.db].filter(Boolean);
  const BoxC = Box || DbBox;
  const TablesC = Tables || TablesPanel;
  const tool = (testid, icon, label, onClick, pressed) => <button type="button" className="pp-tool" onClick={onClick} aria-pressed={pressed} data-testid={testid}>{icon}{label}</button>;
  return (
    <div className="cm-wsroot" data-testid="cm-workspace">
      <nav className="pp-top" aria-label="Questions">
        <Link className="px-back" to={listItem.path} data-testid="cm-ws-back"><IcArrowLeft size={16} />{assignment ? `${item.display} Coding practice` : `${item.display} Coding practice: all questions`}</Link>
        <span className="row g8">
          {prev && <Link className="btn btn-outline pp-navbtn" to={questionPath(listItem, prev.id)} data-testid="cm-ws-prev"><IcArrowLeft size={16} />Previous</Link>}
          {next && <Link className="btn btn-outline pp-navbtn" to={questionPath(listItem, next.id)} data-testid="cm-ws-next">Next<IcArrowRight size={16} /></Link>}
        </span>
      </nav>
      <div className={`pp-ws sq-ws cm-ws ${full ? 'pp-full' : ''}`} ref={root} data-focus={focusOn ? '1' : undefined}>
        <div className={`pp-grid sq-grid ${focusOn ? 'sq-focus' : ''} ${resizable ? 'sq-split' : ''}`} ref={grid} style={resizable ? { '--sq-split': `${split}%` } : undefined}>
          {!focusOn && (
            <section className="pp-pane" aria-label="Question">
              <div className="pp-tabs" role="tablist" aria-label="Question">
                {TABS.map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={tab === k} className="pp-tab" onClick={() => setTab(k)} data-testid={`cm-tab-${k}`}>{l}</button>)}
              </div>
              <div className="pp-body stack g16">
                {tab === 'desc' && (
                  <>
                    <div className="stack g8">
                      <h2 className="pp-title" data-testid="cm-q-title">{q.display} {q.title}</h2>
                      <span className="row g8">
                        {assignment && <span className="cm-part-chip">Assignment</span>}
                        <span className={`px-lv px-lv-${String(q.level || 'easy').toLowerCase()}`} data-testid="cm-q-level">{q.level}</span>
                        {st.solved && <span className="px-solved" data-testid="cm-q-solved"><IcCheck size={14} />Solved</span>}
                      </span>
                    </div>
                    <p data-testid="cm-q-prompt">{q.prompt}</p>
                    {Box === undefined ? <div className="cm-wait cm-wait-sm" aria-busy="true" /> : <BoxC dbIds={dbIds} tables={q.tables || []} onShowTables={() => setTables(true)} />}
                    {(q.examples || []).slice(0, 3).map((e, k) => (
                      <div key={k} className="stack g4 pp-example" data-testid={`cm-example-${k + 1}`}>
                        <strong className="small">Example {k + 1}</strong>
                        <pre className="px-pre">{`Input: ${e.input}\nOutput: ${e.output}`}</pre>
                        {e.why && <p className="small muted">Why: {e.why}</p>}
                      </div>
                    ))}
                    {q.hints?.length > 0 && <div className="stack g8"><strong className="small">Hints</strong><Hints hints={q.hints} idPrefix="cm-dhint" /></div>}
                  </>
                )}
                {tab === 'tutorial' && <Tutorial q={q} />}
                {tab === 'hints' && <Hints hints={q.hints || []} idPrefix="cm-hint" />}
                {tab === 'discuss' && <p className="muted" data-testid="cm-ws-discuss">Discussion is coming soon.</p>}
                {tab === 'subs' && <Submissions list={st.subs} />}
              </div>
            </section>
          )}
          {resizable && <Divider value={split} min={SQL_SPLIT.min} max={SQL_SPLIT.max} def={SQL_SPLIT.def} step={SQL_SPLIT.step} set={(n) => set({ split: n })} boxRef={grid} label="Resize the question panel" testid="cm-ws-divider" />}
          <div className="sq-right" ref={right}>
            <section className="pp-pane" aria-label="Your answer" ref={answer}>
              <PracticeEditor toolsLabel="Answer tools" picker={{ label: 'Dialect', value: 'sqlite', options: DIALECTS, onChange: () => {}, testid: 'cm-dialect' }}
                onFormat={format} formatTestid="cm-format" onReset={() => { setCode(starterOf(q)); setDocV((v) => v + 1); }} resetTestid="cm-reset"
                extra={(
                  <>
                    {tool('cm-showtables', <IcGrid size={16} />, tables ? 'Hide tables' : 'Show tables', () => setTables(!tables), tables)}
                    {!phone && tool('cm-focus', <IcFocus size={16} />, focusOn ? 'Exit focus' : 'Focus', () => setFocus(!focusOn), focusOn)}
                    {!phone && tool('cm-full', full ? <IcMinimize size={16} /> : <IcMaximize size={16} />, full ? 'Exit full screen' : 'Full screen', fullscreen)}
                  </>
                )}
                boxRef={editorBox} boxClass={`sq-editor ${!phone ? 'sq-sized' : ''}`} boxStyle={!phone ? { '--sq-editor-h': `${editorH}px` } : undefined}
                editorRef={editor} file="query.sql" text={code} docKey={`${q.id}:${docV}`} onChange={setCode} tabSize={2} label={`SQL for ${q.title}`} plain={{ testid: 'cm-code' }}>
                {note && <p className="px-note pp-flash" role="status" data-testid="cm-note">{note}</p>}
                {tables && <div className="cm-tables-box" data-testid="cm-tables-box">{Tables === undefined ? <div className="cm-wait cm-wait-sm" aria-busy="true" /> : <TablesC dbIds={dbIds} />}</div>}
              </PracticeEditor>
              <div className="pp-actions">
                <button type="button" className="btn btn-outline" onClick={resetDb} data-testid="cm-resetdb"><IcRefresh size={16} />Reset DB</button>
                <span className="xs muted" data-testid="cm-saved">Saved</span>
                <button type="button" className="btn btn-outline" onClick={debug} disabled={db === undefined} data-testid="cm-debug"><IcBug size={16} />Debug</button>
                {running
                  ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); job.current = null; setRes(null); }}><IcStop size={16} />Stop</button>
                  : <button type="button" className="btn btn-outline" onClick={() => go('run')} disabled={db === undefined} data-testid="cm-run"><IcPlay size={16} />Run</button>}
                <button type="button" className="btn btn-signal" onClick={() => go('submit')} disabled={db === undefined || running} data-testid="cm-submit"><IcUpload size={16} />Submit</button>
              </div>
            </section>
            {!phone && <Divider axis="y" value={editorH} min={SQL_EDITOR.min} max={SQL_EDITOR.max} def={SQL_EDITOR.def} step={SQL_EDITOR.step} clamp={fitEditorRoom} set={(n) => set({ editor: n })} boxRef={editorBox} label="Resize the editor" testid="cm-ws-divider-y" />}
            <section className="pp-pane" aria-label="Result" data-testid="cm-result-pane">
              <div className="pp-tabs" role="tablist" aria-label="Result">
                {RESULT_TABS.map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={resTab === k} className="pp-tab" onClick={() => setResTab(k)} data-testid={`cm-rtab-${k}`}>{l}</button>)}
                <button type="button" role="tab" aria-selected="false" aria-disabled="true" disabled className="pp-tab" title="Coming soon" data-testid="cm-rtab-steps">Steps<span className="xs muted">Coming soon</span></button>
              </div>
              <div className="pp-body">
                {resTab === 'compare'
                  ? <CompareView res={res} dialect="sqlite" />
                  : <ResultBody res={res} />}
              </div>
            </section>
          </div>
        </div>
      </div>
    </div>
  );
}
