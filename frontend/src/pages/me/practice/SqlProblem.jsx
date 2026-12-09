// One SQL Practice problem (/me/practice/sql/:id): the task, the tables with their sample rows, 3 examples, hints,
// the model answer, my submissions; the editor (autosaved per dialect), Run (the sample rows: your output next to the
// expected one) and Submit (the sample rows and 2-3 hidden datasets). Everything runs in this browser: SQLite (sql.js,
// the default), PostgreSQL (PGlite) or Pandas (Pyodide), picked in the dialect list and remembered per person.
// The editor's toolbar is one row: the dialect and the coding page's More menu (Format, Reset, Dark, font size, Full
// screen, Layouts, Focus mode; problem/MoreMenu, remembered the same way), and Previous / Next (or Next topic) at the
// top. On a computer the page fits the window like the coding page (.pp-fit, lib/practiceFit).
// Two drag handles (problem/Divider, as on the coding page): question | answer, and editor / result; arrow keys move
// them, double-click resets them, both are remembered and both are hidden while the panels stack on a phone.
// On a wide screen the page is the coding page's fixed height (.pp-grid): the question scrolls inside its panel and
// the editor, Run / Submit and the result stay in view; at 900px and under the panels stack and the page scrolls.
// Description ends with the 3 hints (closed) and Similar questions.
// The result has three tabs: Result, Compare (your rows next to the expected ones, with a row diff by the judge's own
// rules from lib/sql/diff; SQLite only) and Steps (coming soon). Debug (next to Run, as on the coding page) opens the
// Debug layout with Compare; a wrong Submit opens Compare on the first failing dataset, hidden ones included.
// nm7 Courses (K3): "Review: <lesson>" under the statement; after 2 wrong Submits it moves under the editor as a
// suggestion. Only a live lesson is linked.
// Run selected (with a selection in the editor; Ctrl+Shift+Enter or Cmd+Shift+Enter) runs only the selected SELECT,
// and Run a CTE (a query that starts with WITH) runs the CTEs up to the one picked, both on the sample rows only, in
// the Result tab ("Selected part", "CTE: <name>"). Neither is a run or a submission: nothing is judged or saved.
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcBug, IcCheck, IcEdit, IcPlay, IcRefresh, IcStop, IcUpload, IcX } from '../../../components/icons';
import { LEVEL_NAME } from '../../../lib/coding';
import { useProblem } from '../../../lib/codingStore';
import { judgeRuns, loadDataset, loadProblem, loadSimilar, loadTopic, setupOf, setupsFor, sqlNeighbours, sqlNextTopicStart, sqlTopicById, topicOfId } from '../../../lib/sql';
import { DIALECTS, dialectById, hasDialects, loadDialectAnswers, otherKind, pgSetupsFor, starterFor } from '../../../lib/sql/dialects';
import { LAYOUTS, usePracticePrefs } from '../../../lib/practicePrefs';
import { formatCode } from '../../../lib/coding/formatCode';
import { formatSql, isBlankSql } from '../../../lib/sql/formatSql';
import { runSql } from '../../../lib/sql/run';
import { DIFF_CAP, columnsMessage, diffResults, orderColumns } from '../../../lib/sql/diff';
import { SELECT_FULL, cteNames, cteQuery, normalizeSelection } from '../../../lib/sql/sqlParts';
import CodeEditor from '../../playground/CodeEditor';
import { Hints, SimilarList } from './problem/Question';
import Divider, { clampTo } from './problem/Divider';
import { useFullscreen, usePhone } from './problem/EditorTools';
import MoreMenu from './problem/MoreMenu';
import { NotesPanel } from './problem/TestPanel';
import DailyBack from './DailyBack';
import { ReviewLesson } from '../courses/LessonLinks';
import { reviewLesson } from '../../../lib/lessons/links';
import { TRIES_FOR_SOLUTION, wrongTries } from '../../../lib/basics';
import SharePrompt from '../../../components/SharePrompt';
import PracticeShare from '../../../components/PracticeShare';
import '../../../styles/practice.css';

const TABS = [['desc', 'Description'], ['hints', 'Hints'], ['solution', 'Solution'], ['subs', 'My submissions']];
const RESULT_TABS = [['result', 'Result'], ['compare', 'Compare']];
const VERDICT = { accepted: 'Accepted', wrong: 'Wrong answer', error: 'Error' };
const STATUS_TEXT = { timeout: 'Your query took longer than 10 seconds and was stopped.', loadfail: 'SQLite did not load. Check your connection and try again.', stopped: 'Stopped.' };
const LOADFAIL = { postgres: 'PostgreSQL did not load. Check your connection and try again.', pandas: 'Python and pandas did not load. Check your connection and try again.' };
const LANG_NAME = { sql: 'SQLite', postgres: 'PostgreSQL', pandas: 'Pandas' };
const PG_TYPE = (col, type) => (/^REAL$/i.test(type) ? 'NUMERIC' : /^TEXT$/i.test(type) && /_(date|on)$/.test(col) ? 'DATE' : /^TEXT$/i.test(type) && /_(time|at)$/.test(col) ? 'TIMESTAMP' : type);
const PD_TYPE = { INTEGER: 'int', REAL: 'float', TEXT: 'str' };
const colType = (dialect, col, type) => (dialect === 'postgres' ? PG_TYPE(col, type) : dialect === 'pandas' ? PD_TYPE[String(type).toUpperCase()] || type : type);
/** The layouts SQL offers: the coding page's four (Debug: question | answer | the result with Compare open). */
export const SQL_LAYOUTS = LAYOUTS;
/** Nothing to run: only spaces and comments (SQL: -- and block comments; Pandas: #). */
export const isBlankAnswer = (dialect, code) => (dialect === 'pandas' ? !String(code || '').split('\n').some((l) => l.trim() && !l.trim().startsWith('#')) : isBlankSql(code));
/** The two drag handles (remembered in lib/practicePrefs as sqlSplit and sqlEditor): the question panel's width in %,
 *  and the editor's height in px (Default layout only, where the result is under the editor). */
export const SQL_SPLIT = { min: 25, max: 70, def: 50, step: 2 };
export const SQL_EDITOR = { min: 200, max: 720, def: 320, step: 20 };
/** On a wide screen the grid is the window's height (as on the coding page): the result under the editor keeps at
 *  least this many px (the same number as .sq-right's last row in practice.css), so the editor handle stops there. */
export const SQL_RESULT_MIN = 140;
const DIVIDER_Y = 22; // the editor handle's row: 10px plus the column's 12px gaps less its -6px margins
/** The tallest editor that leaves the result its minimum: the column's bottom less the answer panel's bar and buttons
 *  under the editor, the handle and the result. No measured column (stacked, or not laid out): SQL_EDITOR.max. */
export function editorRoom(column, pane, editorEl) {
  const c = column?.getBoundingClientRect?.();
  const p = pane?.getBoundingClientRect?.();
  const e = editorEl?.getBoundingClientRect?.();
  if (!c || !p || !e || !c.height) return SQL_EDITOR.max;
  return Math.floor(c.bottom - e.top - (p.bottom - e.bottom) - DIVIDER_Y - SQL_RESULT_MIN);
}
const fitSplit = clampTo(SQL_SPLIT.min, SQL_SPLIT.max, SQL_SPLIT.def);
const fitEditor = clampTo(SQL_EDITOR.min, SQL_EDITOR.max, SQL_EDITOR.def);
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

const rowsText = (r) => (r?.error ? '' : `${r.total ?? r.rows.length} row${(r.total ?? r.rows.length) === 1 ? '' : 's'}, ${r.columns.length} column${r.columns.length === 1 ? '' : 's'}`);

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

const LOADING = { postgres: 'Starting PostgreSQL (the first time takes a few seconds)...', pandas: 'Loading Python and pandas (the first time can take a minute)...' };

/** Running, or a run that did not finish (error, time limit, Stop): one line. */
function NotReady({ res, testid }) {
  if (res.status === 'running') return <p className="px-note" role="status" data-testid={testid}>{LOADING[res.dialect] ? `${LOADING[res.dialect]} ` : ''}{res.kind === 'submit' ? 'Checking every dataset...' : 'Running...'}</p>;
  return <p className="px-note bad" role="alert" data-testid={testid}>{res.error || (res.status === 'loadfail' && LOADFAIL[res.dialect]) || STATUS_TEXT[res.status] || 'Something went wrong.'}</p>;
}

/** Debug in PostgreSQL and Pandas. */
export const SQLITE_ONLY = 'Debug works in SQLite for now. Switch the dialect to SQLite to run a selected part or a CTE.';
const IS_MAC = typeof navigator !== 'undefined' && /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent || '');
/** Run selected's shortcut, as this computer writes it. */
export const RUN_SELECTED_KEYS = IS_MAC ? 'Cmd+Shift+Enter' : 'Ctrl+Shift+Enter';
/** Ctrl+Shift+Enter (Cmd on a Mac). */
export const isRunSelectedKey = (e) => e.key === 'Enter' && e.shiftKey && (e.ctrlKey || e.metaKey) && !e.altKey;

/** Run selected or Run a CTE: the rows of that part on the sample rows, never judged. */
function PartResult({ part, onBack }) {
  return (
    <div className="stack g12" data-testid="sq-part">
      <span className="row g8 wrap">
        <strong className="pp-head" data-testid="sq-part-label">{part.label}</strong>
        <span className="muted small">Sample rows</span>
      </span>
      {part.status === 'running' && <p className="px-note" role="status">Running...</p>}
      {part.status === 'ok' && (part.result.error
        ? <pre className="px-note bad" role="alert" data-testid="sq-part-error">{part.result.error}</pre>
        : <div className="stack g4"><span className="small muted">{rowsText(part.result)}</span><DataTable {...part.result} label={part.label} testid="sq-part-rows" /></div>)}
      {part.status !== 'ok' && part.status !== 'running' && <NotReady res={part} testid="sq-part-error" />}
      <p className="xs muted">Only this part, on the sample rows. It is not a run or a submission: nothing is checked or saved.</p>
      {onBack && <button type="button" className="btn btn-outline btn-sm sq-part-back" onClick={onBack} data-testid="sq-part-back">Show the last run</button>}
    </div>
  );
}

function VerdictLine({ res }) {
  const j = res.judged;
  const head = res.kind === 'submit' ? VERDICT[j.verdict] : j.verdict === 'accepted' ? 'Matches the expected output' : j.verdict === 'error' ? 'Error' : 'Does not match yet';
  return (
    <p className="row g8 wrap">
      <strong className={`pp-head ${j.verdict === 'accepted' ? 'ok' : 'bad'}`} role="status" data-testid="sq-verdict">{head}</strong>
      {res.kind === 'submit' && <span className="muted small">{j.passed} / {j.total} datasets</span>}
    </p>
  );
}

function Result({ res }) {
  if (!res) return <p className="muted" data-testid="sq-result">Press Run to try your answer on the sample rows, or Submit to check it on the hidden datasets too.</p>;
  if (res.status !== 'ok') return <NotReady res={res} testid="sq-result" />;
  const j = res.judged;
  const show = j.firstBad >= 0 ? j.firstBad : 0;
  return (
    <div className="stack g12" data-testid="sq-result">
      <VerdictLine res={res} />
      {res.kind === 'submit' && <span className="small muted">{j.firstBad >= 0 ? `First difference: ${caseName(show, j.total - 1)}` : caseName(0)}</span>}
      <Outputs run={j.cases[show]} ordered={res.ordered} />
    </div>
  );
}

/** The input tables of a hidden test (shown in Compare when that test is the one picked). */
function HiddenTables({ data }) {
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

export function Tables({ preview, p, dialect }) {
  if (!preview) return <p className="muted small" role="status">Loading the tables...</p>;
  if (preview.error) return <p className="px-note bad small">{preview.error}</p>;
  return (
    <div className="stack g12" data-testid="sq-tables">
      {preview.tables.map((t) => (
        <div key={t.name} className="stack g4">
          <span className="small"><strong><code>{t.name}</code></strong> <span className="muted">({t.columns.map((c, k) => `${c} ${colType(dialect, c, t.types[k] || '')}`.trim()).join(', ')})</span></span>
          <DataTable columns={t.columns} rows={t.rows} label={`Table ${t.name}`} max={20} />
        </div>
      ))}
      <span className="xs muted">These are the sample rows. Submit also checks your answer on {p.checks?.length || 2} hidden datasets with different rows.</span>
      {dialect === 'pandas' && <span className="xs muted" data-testid="sq-pandas-how">In Pandas, each table arrives as a DataFrame with the same name: write solve({p.tables.join(', ')}) that returns a DataFrame. Dates are text (use pd.to_datetime for date maths); NULL is NaN. The index is not compared.</span>}
    </div>
  );
}

function Solution({ p, dialect, answers }) {
  const [show, setShow] = useState(false);
  const extra = answers?.[p.id];
  const answer = dialect === 'postgres' ? extra?.postgres : dialect === 'pandas' ? extra?.pandas : p.answer;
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
      <span className="small muted">Model answer · {dialectById(dialect).label}</span>
      {answer ? <pre className="px-pre" data-testid="sq-answer-code">{answer}</pre> : <p className="muted small">Loading...</p>}
      {dialect === 'pandas' && extra?.pandasNote && <p className="small">{extra.pandasNote}</p>}
      <div className="stack g4"><strong className="small">How it works</strong><p>{p.how}</p></div>
      <div className="stack g4"><strong className="small">Common mistake</strong><p>{p.commonMistake}</p></div>
      {p.mysql && <div className="stack g4"><strong className="small">In MySQL</strong><p>{p.mysql}</p></div>}
    </div>
  );
}

function Submissions({ list }) {
  const mine = list.filter((s) => LANG_NAME[s.lang]);
  if (!mine.length) return <p className="muted">No submissions yet. Press Submit to check your query on every dataset.</p>;
  return (
    <ul className="pp-subs">
      {mine.map((s, k) => (
        <li key={k} className="pp-sub">
          <span className={`pp-verdict ${s.verdict === 'accepted' ? 'ok' : 'bad'}`}>{s.verdict === 'accepted' ? <IcCheck size={14} /> : <IcX size={14} />}{VERDICT[s.verdict] || s.verdict}</span>
          <span>{s.passed} / {s.total} datasets</span>
          <span className="small">{LANG_NAME[s.lang]}</span>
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
  const [nav, setNav] = useState(null);
  const [focus, setFocus] = useState(false);
  const [note, setNote] = useState('');
  const [similar, setSimilar] = useState([]);
  const [resTab, setResTab] = useState('result');
  const [cmpAt, setCmpAt] = useState(0);
  const [hidden, setHidden] = useState(null);
  const [part, setPart] = useState(null);
  const [sel, setSel] = useState({ key: '', text: '' });
  const job = useRef(null);
  const partJob = useRef(null);
  const grid = useRef(null);
  const editorBox = useRef(null);
  const editor = useRef(null);
  const root = useRef(null);
  const right = useRef(null);
  const answer = useRef(null);
  const phone = usePhone();
  const store = useProblem(id);
  const saved = store.saved;
  const [prefs, setPrefs] = usePracticePrefs();
  const [prevLayout, setPrevLayout] = useState(() => (prefs.layout === 'debug' ? 'default' : prefs.layout));
  const [answers, setAnswers] = useState(null);
  const topicId = topicOfId(id);
  const extraLive = hasDialects(topicId);
  const dialect = extraLive ? dialectById(prefs.sqlDialect).id : 'sqlite';
  const D = dialectById(dialect);
  const code = saved && p ? saved.codes[D.lang] || starterFor(dialect, p) : '';
  const other = saved && p ? otherKind(dialect, code, p, prefs.sqlLast) : null;
  const { dark, fontSize } = prefs;
  const layout = phone || !SQL_LAYOUTS.some((l) => l.id === prefs.layout) ? 'default' : prefs.layout;
  const focusOn = focus && !phone;
  const split = fitSplit(prefs.sqlSplit);
  const editorH = fitEditor(prefs.sqlEditor);
  const say = (text) => { setNote(text); if (text) setTimeout(() => setNote((n) => (n === text ? '' : n)), 4000); };
  const [full, fullscreen] = useFullscreen(root, () => say('Full screen is not available in this browser.'));

  // Previous / Next in this topic; after its last problem, the next live topic's first Easy problem
  useEffect(() => {
    let on = true;
    setNav(null);
    loadTopic(topicOfId(id)).then(async (list) => {
      const n = sqlNeighbours(list, id);
      if (!on) return;
      const last = !n.next && list.some((x) => x.id === id);
      setNav({ ...n, nextStart: last ? undefined : null });
      if (!last) return;
      const start = await sqlNextTopicStart(topicOfId(id)).catch(() => null);
      if (on) setNav((v) => ({ ...v, nextStart: start }));
    }, () => on && setNav({ prev: null, next: null, nextStart: null }));
    return () => { on = false; };
  }, [id]);

  useEffect(() => {
    let on = true;
    if (dialect !== 'sqlite' && extraLive) loadDialectAnswers(topicId).then((a) => on && setAnswers(a), () => on && setAnswers({}));
    return () => { on = false; };
  }, [dialect, extraLive, topicId]);

  const pick = (to) => { setPrefs({ sqlDialect: to, ...(to !== 'pandas' ? { sqlLast: to } : {}) }); setRes(null); setPart(null); };
  const switchTo = (to) => { store.setCode(dialectById(to).lang, code); pick(to); setResetKey((k) => k + 1); };

  useEffect(() => {
    let on = true;
    setP(undefined); setDs(null); setPreview(null); setRes(null); setTab('desc'); setSimilar([]); setResTab('result'); setCmpAt(0); setHidden(null); setPart(null);
    loadProblem(id).then(async (x) => {
      if (!on) return;
      setP(x);
      if (!x) return;
      loadSimilar(x).then((list) => on && setSimilar(list), () => {});
      const d = await loadDataset(x.dataset);
      if (!on) return;
      setDs(d);
      const r = await runSql({ mode: 'preview', setup: setupOf(d), tables: x.tables }).done;
      if (on) setPreview(r.status === 'preview' ? { tables: r.tables } : { error: STATUS_TEXT[r.status] || r.error || 'The tables did not load.' });
    }, () => on && setP(null));
    return () => { on = false; job.current?.stop(); partJob.current?.stop(); };
  }, [id]);

  const go = useCallback(async (kind) => {
    if (!p || !ds || !saved) return;
    job.current?.stop();
    partJob.current?.stop(); partJob.current = null; setPart(null);
    if (isBlankAnswer(dialect, code)) { job.current = null; setRes({ status: 'error', kind, error: 'Write a query first.' }); return; }
    const at = Date.now();
    setRes({ status: 'running', kind, dialect });
    let a = null;
    if (dialect !== 'sqlite') {
      try { a = (await loadDialectAnswers(topicId))[p.id]; } catch { a = null; }
      if (!a) { setRes({ status: 'error', kind, error: `The ${D.label} answer for this problem did not load. Try again, or switch to SQLite.` }); return; }
    }
    const tables = [...String(ds.schema).matchAll(/CREATE TABLE\s+(\w+)/gi)].map((m) => m[1]);
    const r = runSql(dialect === 'postgres'
      ? { mode: 'check', dialect, setups: pgSetupsFor(p, ds, kind, a.pgChecks), answer: a.postgres, user: code, after: p.after, tables }
      : dialect === 'pandas'
        ? { mode: 'check', dialect, setups: setupsFor(p, ds, kind), answer: a.pandas, user: code, names: p.tables }
        : { mode: 'check', setups: setupsFor(p, ds, kind), answer: p.answer, user: code, after: p.after });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    if (out.status !== 'ok') { setRes({ ...out, kind, dialect }); return; }
    const judged = judgeRuns(out.runs, !!p.ordered);
    setRes({ status: 'ok', kind, judged, ordered: !!p.ordered });
    setCmpAt(judged.firstBad >= 0 ? judged.firstBad : 0);
    if (kind === 'submit' && judged.verdict === 'wrong' && dialect === 'sqlite') setResTab('compare'); // the first failing dataset, hidden or not; other dialects stay on Result (Compare is SQLite only)
    if (kind === 'submit') {
      const sub = { lang: D.lang, verdict: judged.verdict, passed: judged.passed, total: judged.total, ms: Date.now() - at };
      if (judged.verdict === 'accepted') store.passed(D.lang, code, sub); else store.submitted(D.lang, code, sub);
    }
  }, [p, ds, saved, code, store, dialect, D, topicId]);

  // Run selected and Run a CTE: one read-only SELECT on the sample rows (never the hidden datasets), in the Result tab.
  // Not a run or a submission: res, the store (solved, streaks, attempts) and Compare stay as they were.
  const docKey = p ? `${p.id}:${dialect}:${resetKey}` : '';
  const ctes = useMemo(() => (dialect === 'pandas' ? null : cteNames(code)), [dialect, code]);
  const selected = sel.key === docKey ? sel.text : '';
  const hasSel = !!selected.trim();
  const runPart = useCallback((label, sql, kind) => {
    if (!ds || res?.status === 'running') return;
    partJob.current?.stop();
    setResTab('result');
    if (dialect !== 'sqlite') { partJob.current = null; setPart({ status: 'error', label, error: SQLITE_ONLY }); return; }
    if (!sql) { partJob.current = null; setPart({ status: 'ok', label, result: { error: SELECT_FULL } }); return; }
    setPart({ status: 'running', label });
    const r = runSql({ mode: 'part', setup: setupOf(ds), sql, kind, ctes: ctes?.ctes.map((c) => c.name) || [] });
    partJob.current = r;
    r.done.then((out) => {
      if (partJob.current !== r) return;
      partJob.current = null;
      setPart(out.status === 'part' ? { status: 'ok', label, result: out.result } : { ...out, label, dialect });
    });
  }, [ds, res, dialect, ctes]);
  const runSelected = useCallback(() => {
    const text = editor.current?.selectedText?.() || selected;
    if (!text.trim()) return;
    const n = dialect === 'sqlite' ? normalizeSelection(text) : { sql: text };
    if (n.error) { partJob.current?.stop(); partJob.current = null; setResTab('result'); setPart({ status: 'ok', label: 'Selected part', result: { error: n.error } }); return; }
    runPart('Selected part', n.sql, 'selection');
  }, [selected, dialect, runPart]);
  const runCte = (i) => { const c = ctes?.ctes[i]; if (c) runPart(`CTE: ${c.name}`, cteQuery(code, ctes, i), 'cte'); };
  // Ctrl+Shift+Enter (Cmd on a Mac) anywhere on the workspace, the editor included: caught before the editor's own
  // binding (insert a line above) only while something is selected
  const keyRef = useRef(null);
  keyRef.current = (e) => {
    if (!isRunSelectedKey(e) || !hasSel || !ds || res?.status === 'running') return;
    e.preventDefault(); e.stopPropagation();
    runSelected();
  };
  useEffect(() => {
    const el = root.current;
    if (!el) return undefined;
    const on = (e) => keyRef.current?.(e);
    el.addEventListener('keydown', on, true);
    return () => el.removeEventListener('keydown', on, true);
  }, [p]);

  // Compare on a hidden test shows that test's tables: the same rows the judge used, from the dataset file
  const debugOpen = layout === 'debug';
  const hiddenCheck = dialect === 'sqlite' && res?.status === 'ok' && cmpAt > 0 && (resTab === 'compare' || debugOpen) && ds ? p?.checks?.[cmpAt - 1] : null;
  const hiddenKey = hiddenCheck ? `${p.id}:${cmpAt}` : '';
  const hiddenHave = hidden?.key;
  useEffect(() => {
    if (!hiddenKey || hiddenHave === hiddenKey) return undefined;
    let on = true;
    const r = runSql({ mode: 'preview', setup: setupOf(ds, hiddenCheck.base, hiddenCheck.extra), tables: p.tables });
    r.done.then((x) => { if (on) setHidden({ key: hiddenKey, data: x.status === 'preview' ? { tables: x.tables } : { error: STATUS_TEXT[x.status] || x.error || 'The tables did not load.' } }); });
    return () => { on = false; r.stop(); };
  }, [hiddenKey, hiddenHave, hiddenCheck, ds, p]);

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
  // nm7 Courses (K3): the lesson that teaches this problem's idea (live lessons only), suggested after 2 wrong Submits
  // (the same count that opens a Programming basics solution: lib/basics wrongTries)
  const review = reviewLesson({ topic: topic?.id, answer: p.answer });
  const nudge = !!review && !saved?.solved && wrongTries(saved?.submissions) >= TRIES_FOR_SOLUTION;
  const running = res?.status === 'running';
  const format = () => {
    const tidy = dialect === 'pandas' ? formatCode('python', code) : formatSql(code);
    if (tidy === code || tidy.trim() === code.trim()) { say(dialect === 'pandas' ? 'Your code is already tidy.' : 'Your SQL is already tidy.'); return; }
    if (!editor.current?.replaceAll(tidy)) store.setCode(D.lang, tidy);
    say(dialect === 'pandas' ? 'Formatted: indentation in steps of 4, no spaces at line ends.' : 'Formatted: keywords in capitals, each clause on its own line.');
  };
  const setLayout = (to) => { if (to === 'debug') setResTab('compare'); else setPrevLayout(to); setPrefs({ layout: to }); };
  /** Debug: Compare, in the Debug layout (on a phone, the Compare tab under the editor); runs once if nothing ran yet.
   *  Pressed again (Close debug), back to the layout from before. */
  const debug = () => {
    setResTab('compare');
    if (!phone) {
      if (debugOpen) { setPrefs({ layout: prevLayout === 'debug' ? 'default' : prevLayout }); return; }
      setPrevLayout(layout);
      setPrefs({ layout: 'debug' });
      setFocus(false);
    }
    if (!res) go('run');
  };
  const three = !focusOn && layout !== 'default';
  const resizable = !phone && !focusOn; // the question | answer handle (hidden by CSS too while the panels stack)
  const tall = !phone && !three; // the editor / result handle: only where the result sits under the editor
  // the editor handle's limit: 200-720px, and never so tall that the result drops under its minimum
  const fitEditorRoom = (n) => Math.max(SQL_EDITOR.min, Math.min(fitEditor(n), editorRoom(right.current, answer.current, editorBox.current)));
  const resultPane = (
    <section className="pp-pane" aria-label="Result" data-testid="sq-result-pane">
      <div className="pp-tabs" role="tablist" aria-label="Result">
        {RESULT_TABS.map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={resTab === k} className="pp-tab" onClick={() => setResTab(k)} data-testid={`sq-rtab-${k}`}>{l}</button>)}
        <button type="button" role="tab" aria-selected="false" aria-disabled="true" disabled className="pp-tab" title="Coming soon" data-testid="sq-rtab-steps">Steps<span className="xs muted">Coming soon</span></button>
      </div>
      <div className="pp-body">
        {resTab === 'compare'
          ? <CompareView res={res} dialect={dialect} at={cmpAt} setAt={setCmpAt} hidden={hidden?.key === hiddenKey ? hidden.data : null} orderBy={orderColumns(p.answer)} />
          : part ? <PartResult part={part} onBack={res ? () => setPart(null) : null} /> : <Result res={res} />}
      </div>
    </section>
  );
  const T = topicOfId(id);
  return (
    <div className="stack g12 sq-page pp-fit">
      <DailyBack />
      <nav className="pp-top" aria-label="Problems">
        <Link className="px-back" to={`/me/practice/sql?topic=${topic?.id || ''}`}><IcArrowLeft size={16} />{topic ? `${topic.n}. ${topic.name}` : 'SQL practice'}</Link>
        {nav && (
          <span className="row g8">
            {nav.prev ? <Link className="btn btn-outline pp-navbtn" to={`/me/practice/sql/${nav.prev.id}`} data-testid="px-prev" aria-label="Previous problem"><IcArrowLeft size={16} />Previous</Link> : null}
            {nav.next ? <Link className="btn btn-outline pp-navbtn" to={`/me/practice/sql/${nav.next.id}`} data-testid="px-next" aria-label="Next problem">Next<IcArrowRight size={16} /></Link> : null}
            {!nav.next && nav.nextStart ? <Link className="btn btn-outline pp-navbtn" to={`/me/practice/sql/${nav.nextStart.id}`} data-testid="px-next-topic" aria-label={`Next topic: ${sqlTopicById(topicOfId(nav.nextStart.id))?.name || ''}`}>Next topic<IcArrowRight size={16} /></Link> : null}
            {!nav.next && nav.nextStart === null && T ? <Link className="btn btn-outline pp-navbtn" to="/me/practice/sql" data-testid="px-all-topics">Back to all topics</Link> : null}
          </span>
        )}
      </nav>
      <div className={`pp-ws sq-ws ${full ? 'pp-full' : ''}`} ref={root} data-testid="sq-workspace" data-layout={layout} data-focus={focusOn ? '1' : undefined}>
        <div className={`pp-grid sq-grid ${focusOn ? 'sq-focus' : three ? 'sq-wide' : ''} ${resizable ? 'sq-split' : ''}`} ref={grid} style={resizable ? { '--sq-split': `${split}%` } : undefined}>
          {!focusOn && (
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
                    {!nudge && <ReviewLesson lesson={review} />}
                    <Tables preview={preview} p={p} dialect={dialect} />
                    {p.examples.map((e, k) => (
                      <div key={k} className="stack g4 pp-example">
                        <strong className="small">Example {k + 1}</strong>
                        <pre className="px-pre">{`${e.input}\n-> ${e.output}`}</pre>
                        {e.explanation && <p className="small muted">{e.explanation}</p>}
                      </div>
                    ))}
                    {p.mysql && <p className="small muted">In MySQL: {p.mysql}</p>}
                    {dialect === 'pandas' && answers?.[p.id]?.pandasNote && <p className="small" data-testid="sq-pandas-note">In Pandas: {answers[p.id].pandasNote}</p>}
                    {p.hints?.length > 0 && <div className="stack g8" data-testid="sq-desc-hints"><strong className="small">Hints</strong><Hints hints={p.hints} idPrefix="sq-dhint" /></div>}
                    <SimilarList items={similar} base="/me/practice/sql" testid="sq-similar" />
                  </>
                )}
                {tab === 'hints' && <Hints hints={p.hints} idPrefix="sq-hint" />}
                {tab === 'solution' && <Solution key={p.id} p={p} dialect={dialect} answers={answers} />}
                {tab === 'subs' && <Submissions list={saved?.submissions || []} />}
              </div>
            </section>
          )}
          {resizable && <Divider value={split} min={SQL_SPLIT.min} max={SQL_SPLIT.max} def={SQL_SPLIT.def} step={SQL_SPLIT.step} set={(n) => setPrefs({ sqlSplit: n })} boxRef={grid} label="Resize the question panel" testid="sq-divider" />}
          <div className={`sq-right ${three ? 'sq-three' : ''}`} ref={right}>
            <section className="pp-pane" aria-label="Your answer" ref={answer}>
              <div className="pp-bar" role="toolbar" aria-label="Answer tools">
                <label className="pp-lang">
                  <span className="sr-only">Dialect</span>
                  <select className="input" value={dialect} onChange={(e) => pick(e.target.value)} data-testid="sq-dialect">
                    {DIALECTS.map((d) => {
                      const off = d.soon || (d.id !== 'sqlite' && !extraLive);
                      return <option key={d.id} value={d.id} disabled={off}>{off ? `${d.label} (coming soon)` : d.label}</option>;
                    })}
                  </select>
                </label>
                <MoreMenu
                  tools={(close) => (
                    <>
                      <button type="button" className="pp-tool" onClick={() => { format(); close(); }} disabled={!saved} data-testid="sq-format"><IcEdit size={16} />Format</button>
                      <button type="button" className="pp-tool" onClick={() => { store.setCode(D.lang, starterFor(dialect, p)); setResetKey((k) => k + 1); close(); }} disabled={!saved} data-testid="sq-reset"><IcRefresh size={16} />Reset</button>
                    </>
                  )}
                  dark={dark} fontSize={fontSize} setPrefs={setPrefs} phone={phone} full={full} onFullscreen={fullscreen} layout={layout} setLayout={setLayout} focus={focusOn} setFocus={setFocus} layouts={SQL_LAYOUTS}
                />
              </div>
              {note && <p className="px-note pp-flash" role="status" data-testid="sq-note">{note}</p>}
              {D.note && <p className="xs muted sq-dialect-note" data-testid="sq-dialect-note">{D.note}</p>}
              {other && (
                <p className="px-note small row g8 wrap" data-testid="sq-other-lang">
                  <span>This looks like {other === 'pandas' ? 'Pandas (Python)' : 'SQL'}.</span>
                  <button type="button" className="btn btn-outline btn-sm" onClick={() => switchTo(other)} data-testid="sq-other-lang-yes">Switch to {dialectById(other).label}</button>
                </p>
              )}
              <div ref={editorBox} className={`pp-editor sq-editor ${dark ? 'dark' : ''} ${tall ? 'sq-sized' : ''}`} style={tall ? { '--sq-editor-h': `${editorH}px` } : undefined}>
                {!saved ? <p className="muted pg-editor-note" role="status">Loading your SQL...</p>
                  : editorState === 'failed'
                    ? <textarea className="px-code pp-plain" value={code} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" onChange={(e) => store.setCode(D.lang, e.target.value)} onSelect={(e) => setSel({ key: docKey, text: e.target.value.slice(e.target.selectionStart, e.target.selectionEnd) })} aria-label={`${D.label} for ${p.title}`} data-testid="sq-code" />
                    : <CodeEditor ref={editor} files={[{ name: D.file, text: code }]} active={D.file} docKey={docKey} onChange={(_, text) => store.setCode(D.lang, text)} dark={dark} fontSize={fontSize} tabSize={D.mode === 'python' ? 4 : 2} onSelection={(text) => setSel({ key: docKey, text })}
                        label={`${D.label} for ${p.title}`} loadingText="Loading the editor..." failedText="The editor did not load." onState={setEditorState} />}
              </div>
              <div className="pp-actions">
                <button type="button" className="btn btn-outline" onClick={debug} disabled={!saved || !ds} data-testid="sq-debug-btn"><IcBug size={16} />{debugOpen && !phone ? 'Close debug' : 'Debug'}</button>
                {running
                  ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); }}><IcStop size={16} />Stop</button>
                  : <button type="button" className="btn btn-outline" onClick={() => go('run')} disabled={!saved || !ds} data-testid="sq-run"><IcPlay size={16} />Run</button>}
                {hasSel && <button type="button" className="btn btn-outline" onClick={runSelected} disabled={!saved || !ds || running} title={`Run only the selected SQL on the sample rows (${RUN_SELECTED_KEYS})`} aria-keyshortcuts="Control+Shift+Enter Meta+Shift+Enter" data-testid="sq-run-selected"><IcPlay size={16} />Run selected</button>}
                {ctes && (
                  <label className="pp-lang">
                    <span className="sr-only">Run a CTE</span>
                    <select className="input" value="" onChange={(e) => { if (e.target.value !== '') runCte(Number(e.target.value)); }} disabled={!saved || !ds || running} data-testid="sq-run-cte">
                      <option value="">Run a CTE</option>
                      {ctes.ctes.map((c, i) => <option key={`${i}:${c.name}`} value={i}>{c.name}</option>)}
                    </select>
                  </label>
                )}
                <button type="button" className="btn btn-signal" onClick={() => go('submit')} disabled={!saved || !ds || running} data-testid="sq-submit"><IcUpload size={16} />Submit</button>
                <span className="xs muted">{store.error ? <span className="error">{store.error}</span> : store.saving ? 'Saving...' : 'Saved'}</span>
              </div>
              {nudge && <ReviewLesson lesson={review} nudge />}
              <PracticeShare share={store.share} />
              {res?.kind === 'submit' && res.judged?.verdict === 'accepted' && <SharePrompt what={{ kind: 'solve', item: p.id, title: p.title }} label="Share this solve" text="Solved. Nice work!" challenge={p.id} title={p.title} testid="sq-share" />}
            </section>
            {three
              ? <div className="sq-side">{layout === 'notes' && <NotesPanel notes={saved?.notes || ''} setNotes={store.setNotes} saving={store.saving} />}{resultPane}</div>
              : <>{tall && <Divider axis="y" value={editorH} min={SQL_EDITOR.min} max={SQL_EDITOR.max} def={SQL_EDITOR.def} step={SQL_EDITOR.step} clamp={fitEditorRoom} set={(n) => setPrefs({ sqlEditor: n })} boxRef={editorBox} label="Resize the editor" testid="sq-divider-y" />}{resultPane}</>}
          </div>
        </div>
      </div>
    </div>
  );
}
