// SQL course mode (PR CM1), screen e): one course coding question in the SAME workspace as the SQL practice problem
// page (practice/SqlProblem.jsx): its panels and classes (.pp-ws, .sq-grid, .pp-pane, .pp-tabs), the shared editor
// (problem/PracticeEditor), the drag handles (problem/Divider: question | answer, editor / result), Run, Debug and the
// yellow Submit, and its result tabs (Result, Compare from practice/sqlResults CompareView).
// Only light shared files are imported here (never SqlProblem itself, whose chunk carries several MB of catalogs).
//   top          back to the lesson's coding list, Previous / Next question
//   left tabs    Description (number and title such as 3.2.1, level, Solved, the question, the Database box, exactly 3
//                examples with Input, Output and Why, hints), Tutorial (the steps to solve, why, the full answer),
//                Hints, Discuss (coming soon), My submissions
//   editor bar   SQLite (MySQL and Pandas coming soon), Show tables, Format, Reset, Focus, Full screen
//   under it     Reset DB, Saved, Debug, Run, Submit
// The question runs on a fresh copy of its database each time (CM2's file), checked 3 ways for a score out of 10
// (courseCheck.js). A wrong Submit opens Compare. The SQL being written follows the student to other devices
// (codeStore.js: saved to the account a moment after typing, the newer copy opens). Checks and scores are recorded
// through questionStore.js:
// the course questions are a separate set, never written into Practice. The Assignment opens here too.
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcCheck, IcPlay, IcStop, IcX } from '../../../../components/icons';
import { runSql } from '../../../../lib/sql/run';
import { formatSql, isBlankSql } from '../../../../lib/sql/formatSql';
import PracticeEditor from '../../practice/problem/PracticeEditor';
import Divider, { clampTo } from '../../practice/problem/Divider';
import { useFullscreen } from '../../practice/problem/EditorTools';
import { CompareView, SQL_SPLIT } from '../../practice/sqlResults';
import ResultGrid from './ResultGrid';
import { CHECK_NAMES, checkResult, judgedOf } from './courseCheck';
import { loadDatabase, loadDatabaseBox, loadShowTables } from './sources';
import { questionPath } from './items';
import { questionState, recordSubmit, saveCode, useQuestionStore as useLocalCourse } from './questionStore';
import { DbBox, TablesPanel } from './DbFallback';
import { flushCode, keepCode, loadCode, localCode } from './codeStore';
import { useEdgeFade } from './edgeFade';

const TABS = [['desc', 'Description'], ['tutorial', 'Tutorial'], ['hints', 'Hints'], ['discuss', 'Discuss'], ['subs', 'My submissions']];
const RESULT_TABS = [['result', 'Result'], ['compare', 'Compare']];
const DIALECTS = [{ id: 'sqlite', label: 'SQLite' }, { id: 'mysql', label: 'MySQL (coming soon)', disabled: true }, { id: 'pandas', label: 'Pandas (coming soon)', disabled: true }];
const STATUS = { timeout: 'Your query took longer than 10 seconds and was stopped.', loadfail: 'SQLite did not load. Check your connection and try again.', stopped: 'Stopped.' };
const VERDICT = { accepted: 'Accepted', wrong: 'Wrong answer', error: 'Error' };
const PREF = 'nm7-sqlcourse-ws'; // { split } in this browser (the course's own, so Practice's layout never changes)
const readPref = () => { try { return JSON.parse(localStorage.getItem(PREF) || '{}') || {}; } catch { return {}; } };
const savePref = (v) => { try { localStorage.setItem(PREF, JSON.stringify(v)); } catch { /* not remembered */ } };
/** The question | answer split, as the mock sets it (the practice page's bar and steps, its own limits). */
export const WS_SPLIT = { ...SQL_SPLIT, min: 28, max: 65, def: 42 };
const fitSplit = clampTo(WS_SPLIT.min, WS_SPLIT.max, WS_SPLIT.def);

/** An example's Input or Output text as tables: blocks split by a blank line; in the Input each block starts with the
 *  table's name; then a header line and one line per row, cells split by " | "; "(no rows)" means none. null when a
 *  line does not split into the header's cells (the text is then shown as it is). */
export function exampleTables(text, named) {
  const out = [];
  for (const block of String(text || '').trim().split(/\n\s*\n/)) {
    const lines = block.split('\n');
    const name = named ? lines.shift() : null;
    if (!lines.length) return null;
    const head = lines[0].split(' | ');
    const rows = lines.slice(1).filter((l) => l.trim() !== '(no rows)').map((l) => l.split(' | '));
    if (rows.some((r) => r.length !== head.length)) return null;
    out.push({ name, head, rows });
  }
  return out;
}

/** One example's Input and Output: small tables that scroll sideways inside their own box when wide. */
function ExampleIo({ input, output }) {
  const part = (label, text, named) => {
    const tables = exampleTables(text, named);
    return (
      <div className="cm-ex-part">
        <b>{label}</b>
        {!tables ? <pre className="cm-pre">{text}</pre> : tables.map((t, k) => (
          <div key={k} className="cm-ex-t">
            {t.name && <span className="cm-mut cm-mono">{t.name}</span>}
            <div className="cm-ex-scroll">
              <table className="cm-ex-tbl">
                <thead><tr>{t.head.map((c, j) => <th key={j} scope="col">{c}</th>)}</tr></thead>
                <tbody>{t.rows.length ? t.rows.map((r, i) => <tr key={i}>{r.map((v, j) => <td key={j}>{v}</td>)}</tr>) : <tr><td colSpan={t.head.length} className="cm-mut">(no rows)</td></tr>}</tbody>
              </table>
            </div>
          </div>
        ))}
      </div>
    );
  };
  return <div className="cm-ex-io">{part('Input', input, true)}{part('Output', output, false)}</div>;
}
export const starterOf = (q) => `-- Write your SQL here (SQLite)\n-- Tables: ${(q?.tables || []).join(', ')}\n`;
const when = (ms) => { try { return ms ? new Date(ms).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' }) : ''; } catch { return ''; } };

/** Starts loading the editor (Monaco) before a question opens: the coding list calls it when a row is pointed at. */
export const preloadEditor = () => import('../../../playground/monaco').catch(() => null);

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
  if (!res) return <p className="muted" data-testid="cm-result">Run your query to see the rows here.</p>;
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
        : <div className="stack g4"><span className="small muted">Your output</span><ResultGrid {...run.got} label="Your output" testid="cm-got" /></div>}
      {!run.expected.error && <div className="stack g4"><span className="small muted">Expected</span><ResultGrid {...run.expected} label="Expected output" testid="cm-expected" /></div>}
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
  const [code, setCode] = useState(() => localCode(item.lessonId, q.id)?.sql ?? st.code ?? starterOf(q));
  const typed = useRef(false); // the student changed the code on this visit (the account's copy then never replaces it)
  const shown = useRef(code);
  shown.current = code;
  const edit = useCallback((text) => { typed.current = true; setCode(text); }, []);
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
  const qTabs = useRef(null);
  const Box = useMaybe(loadDatabaseBox);
  const Tables = useMaybe(loadShowTables);
  const say = (text) => { setNote(text); setTimeout(() => setNote((n) => (n === text ? '' : n)), 4000); };
  const [full, fullscreen] = useFullscreen(root, () => say('Full screen is not available in this browser.'));
  useEffect(() => { let on = true; loadDatabase(q.db).then((d) => on && setDb(d?.sql || null)); return () => { on = false; job.current?.stop(); }; }, [q.db]);
  useEffect(() => { const t = setTimeout(() => saveCode(q.id, code), 400); return () => clearTimeout(t); }, [q.id, code]);
  useEffect(() => { if (typed.current) keepCode(item.lessonId, q.id, code); }, [item.lessonId, q.id, code]);
  useEffect(() => { // the newer of the account's copy and this browser's, unless the student already typed
    let on = true;
    loadCode(item.lessonId, q.id).then((c) => {
      if (!on || typed.current || !c || c.sql === shown.current) return;
      setCode(c.sql); setDocV((v) => v + 1);
    });
    return () => { on = false; flushCode(); };
  }, [item.lessonId, q.id]);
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
      recordSubmit(q.id, code, { checks: check.checks, score: check.score, verdict: check.verdict });
      if (check.verdict !== 'accepted') setResTab('compare'); // a wrong answer opens Compare
    }
  }, [db, code, q]);
  const format = () => {
    const tidy = formatSql(code);
    if (tidy.trim() === code.trim()) { say('Your SQL is already tidy.'); return; }
    if (!editor.current?.replaceAll?.(tidy)) { edit(tidy); setDocV((v) => v + 1); }
    say('Formatted: keywords in capitals, each clause on its own line.');
  };
  const debug = () => { setResTab('compare'); if (!res) go('run'); };
  const resetDb = async () => { const d = await loadDatabase(q.db); setDb(d?.sql || null); say('The sample data is back as it was. Every run starts from a fresh copy.'); };
  const at = list.findIndex((x) => x.id === q.id);
  const prev = at > 0 ? list[at - 1] : null;
  const next = at >= 0 && at < list.length - 1 ? list[at + 1] : null;
  const focusOn = focus && !phone;
  useEdgeFade(qTabs, tab, focusOn); // the question tabs: a fade where more tabs are, the picked one in sight
  const resizable = !phone && !focusOn;
  const split = fitSplit(pref.split);
  const running = res?.status === 'running';
  const dbIds = [q.db].filter(Boolean);
  const BoxC = Box || DbBox;
  const TablesC = Tables || TablesPanel;
  const back = assignment ? item : listItem;
  const solvedNow = res?.kind === 'submit' && res.status === 'ok' ? res.check.verdict === 'accepted' : null;
  return (
    <div className="cm-wsroot" data-testid="cm-workspace">
      <nav className="cm-pqtop" aria-label="Questions">
        <Link className="cm-pqback" to={back.path} data-testid="cm-ws-back"><IcArrowLeft size={15} />{back.title}</Link>
        <span className="cm-pqnav">
          {prev
            ? <Link className="cm-btn cm-btn-sm" to={questionPath(listItem, prev)} data-testid="cm-ws-prev"><IcArrowLeft size={13} />Previous</Link>
            : <button type="button" className="cm-btn cm-btn-sm" disabled><IcArrowLeft size={13} />Previous</button>}
          {next
            ? <Link className="cm-btn cm-btn-sm" to={questionPath(listItem, next)} data-testid="cm-ws-next">Next<IcArrowRight size={13} /></Link>
            : <Link className="cm-btn cm-btn-sm" to={back.path} data-testid="cm-ws-list">{assignment ? 'Back' : 'Back to list'}</Link>}
        </span>
      </nav>
      <div className={`cm-pqws ${full ? 'pp-full' : ''}`} ref={root} data-focus={focusOn ? '1' : undefined}>
        <div className={`cm-pqgrid ${resizable ? 'cm-pqsplit' : ''}`} ref={grid} style={resizable ? { '--cm-split': `${split}%` } : undefined}>
          {!focusOn && (
            <section className="cm-panel cm-pqq" aria-label="Question">
              <div className="cm-tabs" role="tablist" aria-label="Question" ref={qTabs} data-testid="cm-qtabs">
                {TABS.map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={tab === k} className="cm-tab" onClick={() => setTab(k)} data-testid={`cm-tab-${k}`}>{l}</button>)}
              </div>
              <div className="cm-desc">
                {tab === 'desc' && (
                  <>
                    <h2 className="cm-qtitle" data-testid="cm-q-title">{q.display}. {q.title}</h2>
                    <div className="cm-qmeta">
                      <span className={`cm-lv cm-lv-${String(q.level || 'easy').toLowerCase()}`} data-testid="cm-q-level">{q.level}</span>
                      {st.solved && <span className="cm-solved" data-testid="cm-q-solved"><IcCheck size={12} />Solved</span>}
                    </div>
                    <p data-testid="cm-q-prompt">{q.prompt}</p>
                    {Box === undefined ? <div className="cm-wait cm-wait-sm" aria-busy="true" /> : <BoxC dbIds={dbIds} tables={q.tables || []} onShowTables={() => setTables(true)} />}
                    {(q.examples || []).slice(0, 3).map((e, k) => (
                      <div key={k} className="cm-example" data-testid={`cm-example-${k + 1}`}>
                        <b className="cm-ex-h">Example {k + 1}</b>
                        <ExampleIo input={e.input} output={e.output} />
                        {e.why && <p className="cm-mut cm-why"><b>Why:</b> {e.why}</p>}
                      </div>
                    ))}
                    {q.hints?.length > 0 && <div className="cm-example"><b className="cm-ex-h">Hints</b>{q.hints.map((h, k) => <details key={h} className="cm-hint" data-testid={`cm-dhint-${k + 1}`}><summary>Hint {k + 1}</summary>{h}</details>)}</div>}
                  </>
                )}
                {tab === 'tutorial' && <Tutorial q={q} />}
                {tab === 'hints' && (q.hints || []).map((h, k) => <details key={h} className="cm-hint" open data-testid={`cm-hint-${k + 1}`}><summary>Hint {k + 1}</summary>{h}</details>)}
                {tab === 'discuss' && <p className="cm-mut" data-testid="cm-ws-discuss">Questions and answers from other students appear here.</p>}
                {tab === 'subs' && <Submissions list={st.subs} />}
              </div>
            </section>
          )}
          {resizable && <Divider value={split} min={WS_SPLIT.min} max={WS_SPLIT.max} def={WS_SPLIT.def} step={WS_SPLIT.step} set={(n) => set({ split: n })} boxRef={grid} label="Resize the question panel" testid="cm-ws-divider" />}
          <div className="cm-pqr" ref={right}>
            <section className="cm-panel cm-pqed" aria-label="Your answer" ref={answer}>
              <div className="cm-pqtools" role="toolbar" aria-label="Answer tools">
                <label><span className="sr-only">Dialect</span>
                  <select className="cm-pqsel" value="sqlite" onChange={() => {}} aria-label="Dialect" data-testid="cm-dialect">
                    {DIALECTS.map((o) => <option key={o.id} value={o.id} disabled={o.disabled}>{o.label}</option>)}
                  </select>
                </label>
                <span className="cm-pqtools-r">
                  <button type="button" className="cm-ibtn" aria-pressed={tables} onClick={() => setTables(!tables)} data-testid="cm-showtables">{tables ? 'Hide tables' : 'Show tables'}</button>
                  <button type="button" className="cm-ibtn" onClick={format} data-testid="cm-format">Format</button>
                  <button type="button" className="cm-ibtn" onClick={() => { edit(starterOf(q)); setDocV((v) => v + 1); }} data-testid="cm-reset">Reset</button>
                  {!phone && <button type="button" className="cm-ibtn" aria-pressed={focusOn} onClick={() => setFocus(!focusOn)} title="Focus mode" data-testid="cm-focus">{focusOn ? 'Exit focus' : 'Focus'}</button>}
                  {!phone && <button type="button" className="cm-ibtn" aria-pressed={full} onClick={fullscreen} title="Full screen" data-testid="cm-full">{full ? 'Exit full screen' : 'Full screen'}</button>}
                </span>
              </div>
              {/* under the toolbar (however many lines it takes): the drawer opens over the editor, never over the buttons */}
              <div className="cm-pqbody">
                {tables && (
                  <div className="cm-tdr" data-testid="cm-tables-box">
                    {Tables === undefined ? <div className="cm-wait cm-wait-sm" aria-busy="true" /> : <TablesC dbIds={dbIds} />}
                  </div>
                )}
                {note && <p className="cm-flash" role="status" data-testid="cm-note">{note}</p>}
                <div className="cm-ed cm-pqeditor">
                  <PracticeEditor toolsLabel="Answer tools" darkEditor boxRef={editorBox}
                    editorRef={editor} file="query.sql" text={code} docKey={`${q.id}:${docV}`} onChange={edit} tabSize={2} label={`SQL for ${q.title}`} plain={{ testid: 'cm-code' }} />
                </div>
              </div>
              <div className="cm-pqact">
                <button type="button" className="cm-btn cm-btn-sm" onClick={resetDb} title="Put the sample tables back to how they started" data-testid="cm-resetdb">Reset DB</button>
                <span className="cm-mut cm-saved" data-testid="cm-saved">Saved</span>
                <button type="button" className="cm-btn" onClick={debug} disabled={db === undefined} data-testid="cm-debug">Debug</button>
                {running
                  ? <button type="button" className="cm-btn" onClick={() => { job.current?.stop(); job.current = null; setRes(null); }}><IcStop size={14} />Stop</button>
                  : <button type="button" className="cm-btn" onClick={() => go('run')} disabled={db === undefined} data-testid="cm-run"><IcPlay size={14} />Run</button>}
                <button type="button" className="cm-btn cm-btn-sig" onClick={() => go('submit')} disabled={db === undefined || running} data-testid="cm-submit">Submit</button>
              </div>
            </section>
            <section className="cm-panel cm-pqres" aria-label="Result" data-testid="cm-result-pane">
              <div className="cm-tabs" role="tablist" aria-label="Result">
                {RESULT_TABS.map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={resTab === k} className="cm-tab" onClick={() => setResTab(k)} data-testid={`cm-rtab-${k}`}>{l}</button>)}
              </div>
              <div className="cm-pqres-body">
                {resTab === 'compare'
                  ? <CompareView res={res} dialect="sqlite" />
                  : <ResultBody res={res} />}
                {solvedNow === true && <div className="cm-ok cm-resmsg" data-testid="cm-accepted"><IcCheck size={14} />Accepted. All 3 checks passed.</div>}
                {solvedNow === false && <div className="cm-no cm-resmsg" data-testid="cm-wrong">Wrong answer. Compare shows which rows differ.</div>}
              </div>
            </section>
          </div>
        </div>
      </div>
    </div>
  );
}
