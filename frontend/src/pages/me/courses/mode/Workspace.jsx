// SQL course mode (PR CM1), screen e): one course coding question (or the Assignment) in the one coding layout every
// coding question uses (practice/problem/CodingLayout.jsx, the same as the Practice problem page and the DSA course).
// Only light shared files are imported here (never SqlProblem itself, whose chunk carries several MB of catalogs).
//   top          back to the lesson's coding list, Previous / Next (the question before or after, else the course unit)
//   left tabs    Description (number and title such as 3.2.1, level, Solved, the question, the Database box, 3 examples
//                with Input, Output and Explanation, the constraints), Tutorial (the steps to solve, why, then the full
//                answer), Hints (one at a time), Discuss, My submissions
//   right        SQLite (the one database the course runs on) and More, the editor, Testcase (the sample tables the
//                query runs on, Reset DB) / Test result (Result and Compare), and the footer with Debug, Run, Submit
// The question runs on a fresh copy of its database each time (CM2's file), checked 3 ways for a score out of 10
// (courseCheck.js). A wrong Submit opens Compare. The SQL being written follows the student to other devices
// (codeStore.js: saved to the account a moment after typing, the newer copy opens). Checks and scores are recorded
// through questionStore.js: the course questions are a separate set, never written into Practice.
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcCheck, IcX } from '../../../../components/icons';
import { runSql } from '../../../../lib/sql/run';
import { formatSql, isBlankSql } from '../../../../lib/sql/formatSql';
import CodingLayout from '../../practice/problem/CodingLayout';
import { ExampleBlock, HintSteps, SubmissionList, Tutorial } from '../../practice/problem/CodingParts';
import Discuss from '../../practice/problem/Discuss';
import { threadId } from '../../../../lib/discuss';
import { CompareView } from '../../practice/sqlResults';
import ResultGrid from './ResultGrid';
import { CHECK_NAMES, checkResult, judgedOf } from './courseCheck';
import { loadDatabase, loadDatabaseBox, loadShowTables } from './sources';
import { questionNav } from './items';
import { questionState, recordSubmit, saveCode, useQuestionStore as useLocalCourse } from './questionStore';
import { DbBox, TablesPanel } from './DbFallback';
import { flushCode, keepCode, loadCode, localCode } from './codeStore';
import { useQuestionNotes } from '../../../../lib/questionNotes';

const RESULT_TABS = [['result', 'Result'], ['compare', 'Compare']];
const STATUS = { timeout: 'Your query took longer than 10 seconds and was stopped.', loadfail: 'SQLite did not load. Check your connection and try again.', stopped: 'Stopped.' };
const VERDICT = { accepted: 'Accepted', wrong: 'Wrong answer', error: 'Error' };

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

/** An example's Input or Output: small tables that scroll sideways inside their own box when wide. */
function ExamplePart({ text, named = false }) {
  const tables = exampleTables(text, named);
  if (!tables) return <pre className="cl-pre">{text}</pre>;
  return tables.map((t, k) => (
    <div key={k} className="cm-ex-t">
      {t.name && <span className="cm-mut cm-mono">{t.name}</span>}
      <div className="cm-ex-scroll">
        <table className="cm-ex-tbl">
          <thead><tr>{t.head.map((c, j) => <th key={j} scope="col">{c}</th>)}</tr></thead>
          <tbody>{t.rows.length ? t.rows.map((r, i) => <tr key={i}>{r.map((v, j) => <td key={j}>{v}</td>)}</tr>) : <tr><td colSpan={t.head.length} className="cm-mut">(no rows)</td></tr>}</tbody>
        </table>
      </div>
    </div>
  ));
}
export const starterOf = (q) => `-- Write your SQL here (SQLite)\n-- Tables: ${(q?.tables || []).join(', ')}\n`;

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



export default function Workspace({ question: q, list, item, listItem, items = [], assignment = false }) {
  const local = useLocalCourse();
  const st = questionState(local, q.id);
  const [code, setCode] = useState(() => localCode(item.lessonId, q.id)?.sql ?? st.code ?? starterOf(q));
  const typed = useRef(false); // the student changed the code on this visit (the account's copy then never replaces it)
  const shown = useRef(code);
  shown.current = code;
  const edit = useCallback((text) => { typed.current = true; setCode(text); }, []);
  const [docV, setDocV] = useState(0);
  const [db, setDb] = useState(undefined); // the question's database SQL, or null
  const [resTab, setResTab] = useState('result');
  const [res, setRes] = useState(null);
  const notes = useQuestionNotes(`sql:${q.id}`);
  const [note, setNote] = useState('');
  const job = useRef(null);
  const editor = useRef(null);
  const Box = useMaybe(loadDatabaseBox);
  const Tables = useMaybe(loadShowTables);
  const say = (text) => { setNote(text); setTimeout(() => setNote((n) => (n === text ? '' : n)), 4000); };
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
  const [bottomTab, setBottomTab] = useState('cases');
  useEffect(() => { // CM2's Database box may send this to open the sample tables
    const on = () => setBottomTab('cases');
    window.addEventListener('sqlcourse-show-tables', on);
    return () => window.removeEventListener('sqlcourse-show-tables', on);
  }, []);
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
  const debug = () => { setResTab('compare'); go('run'); };
  const resetDb = async () => { const d = await loadDatabase(q.db); setDb(d?.sql || null); say('The sample data is back as it was. Every run starts from a fresh copy.'); };
  const at = list.findIndex((x) => x.id === q.id);
  const nav = questionNav(items, assignment ? item : listItem, list, at);
  const running = res?.status === 'running';
  const dbIds = [q.db].filter(Boolean);
  const BoxC = Box || DbBox;
  const TablesC = Tables || TablesPanel;
  const back = assignment ? item : listItem;
  const solvedNow = res?.kind === 'submit' && res.status === 'ok' ? res.check.verdict === 'accepted' : null;
  const solved = st.solved || solvedNow === true;
  const tut = q.tutorial || {};
  const tabs = {
    desc: (
      <div className="stack g12" data-testid="cm-desc">
        <h1 className="pp-title" data-testid="cm-q-title">{q.display}. {q.title}</h1>
        <div className="row g8 wrap">
          <span className={`cm-lv cm-lv-${String(q.level || 'easy').toLowerCase()}`} data-testid="cm-q-level">{q.level}</span>
          {solved && <span className="px-solved" data-testid="cm-q-solved"><IcCheck size={14} />Solved</span>}
        </div>
        <p className="px-text" data-testid="cm-q-prompt">{q.prompt}</p>
        {Box === undefined ? <div className="cm-wait cm-wait-sm" aria-busy="true" /> : <BoxC dbIds={dbIds} tables={q.tables || []} onShowTables={() => setBottomTab('cases')} />}
        {(q.examples || []).slice(0, 3).map((e, k) => (
          <ExampleBlock key={k} n={k + 1} inputNode={<ExamplePart text={e.input} named />} outputNode={<ExamplePart text={e.output} />} explanation={e.why} />
        ))}
        <div className="stack g4" data-testid="cm-constraints">
          <strong className="small">Constraints</strong>
          <ul className="cl-steps">
            <li>Write one SQLite query. It runs on a fresh copy of the sample tables each time.</li>
            {q.tables?.length > 0 && <li>Tables: {q.tables.join(', ')}.</li>}
            <li>{q.orderMatters ? 'The order of the rows matters.' : 'The order of the rows does not matter.'}</li>
            <li>Submit checks the columns, the rows and the values: 3 checks for a score out of 10.</li>
          </ul>
        </div>
      </div>
    ),
    tutorial: <Tutorial key={q.id} steps={tut.steps || []} why={tut.why || ''} locked={!solved}
      solution={<pre className="px-pre px-code" data-testid="cm-answer">{tut.answer || q.solution}</pre>} />,
    hints: <HintSteps key={q.id} hints={q.hints || []} />,
    discuss: <Discuss qid={threadId('sql', q.id)} />,
    subs: <SubmissionList rows={[...(st.subs || [])].reverse().map((s) => ({ verdict: s.verdict, detail: `${s.checks}/3 checks · ${s.score}/10`, at: s.at }))} empty="No submissions yet. Press Submit to check your query." />,
  };
  const top = (
    <nav className="cl-top cm-pqtop" aria-label="Questions">
      <Link className="cm-pqback" to={back.path} data-testid="cm-ws-back"><IcArrowLeft size={15} />{back.title}</Link>
      <span className="cl-nav">
        {nav.prev ? <Link className="btn btn-outline btn-sm" to={nav.prev.path} data-testid="cm-ws-prev" aria-label={`Previous: ${nav.prev.title}`}><IcArrowLeft size={14} />Previous</Link> : <button type="button" className="btn btn-outline btn-sm" disabled data-testid="cm-ws-prev-off"><IcArrowLeft size={14} />Previous</button>}
        {nav.next ? <Link className="btn btn-outline btn-sm" to={nav.next.path} data-testid="cm-ws-next" aria-label={`Next: ${nav.next.title}`}>Next<IcArrowRight size={14} /></Link> : <button type="button" className="btn btn-outline btn-sm" disabled data-testid="cm-ws-next-off">Next<IcArrowRight size={14} /></button>}
      </span>
    </nav>
  );
  const testcase = (
    <div className="stack g8" data-testid="cm-tables-box">
      <div className="row g8 wrap" style={{ justifyContent: 'space-between' }}>
        <span className="small muted">Your query runs on these sample tables (a fresh copy every time).</span>
        <button type="button" className="btn btn-outline btn-sm" onClick={resetDb} title="Put the sample tables back to how they started" data-testid="cm-resetdb">Reset DB</button>
      </div>
      {Tables === undefined ? <div className="cm-wait cm-wait-sm" aria-busy="true" /> : <TablesC dbIds={dbIds} />}
    </div>
  );
  const result = (
    <div className="stack g8">
      <div className="pp-cases" role="tablist" aria-label="Result">
        {RESULT_TABS.map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={resTab === k} className="pp-case" onClick={() => setResTab(k)} data-testid={`cm-rtab-${k}`}>{l}</button>)}
      </div>
      {resTab === 'compare' ? <CompareView res={res} dialect="sqlite" /> : <ResultBody res={res} />}
      {solvedNow === true && <p className="px-note ok" data-testid="cm-accepted"><IcCheck size={14} />Accepted. All 3 checks passed.</p>}
      {solvedNow === false && <p className="px-note bad" data-testid="cm-wrong">Wrong answer. Compare shows which rows differ.</p>}
    </div>
  );
  return (
    <CodingLayout testid="cm-workspace" top={top} tabs={tabs} bottomTab={bottomTab} setBottomTab={setBottomTab}
      picker={{ fixed: 'SQLite' }}
      ed={{ file: 'query.sql', text: code, docKey: `${q.id}:${docV}`, onChange: edit, label: `SQL for ${q.title}`, editorRef: editor, plainTestid: 'cm-code' }}
      onFormat={format} onReset={() => { edit(starterOf(q)); setDocV((v) => v + 1); say('Back to the starter code.'); }}
      notice={note ? <p className="px-note" role="status" data-testid="cm-note">{note}</p> : null}
      testcase={testcase} result={result} saved="Saved" langLabel="SQLite" running={running} disabled={db === undefined}
      onRun={() => go('run')} onSubmit={() => go('submit')} onDebug={debug} onStop={() => { job.current?.stop(); job.current = null; setRes(null); }}
      notes={notes} debugPanel={(
        <section className="pp-pane pp-debug" aria-label="Debug" data-testid="pp-debug">
          <div className="pp-tabs"><span className="pp-tab" aria-selected="true">Compare</span></div>
          <div className="pp-body"><CompareView res={res} dialect="sqlite" /></div>
        </section>
      )} />
  );
}
