// One SQL Practice problem (/me/practice/sql/:id): the task, the tables with their sample rows, 3 examples, hints,
// the model answer, my submissions; the editor (autosaved per dialect), Run (the sample rows: your output next to the
// expected one) and Submit (the sample rows and 2-3 hidden datasets). Everything runs in this browser: SQLite (sql.js,
// the default), PostgreSQL (PGlite) or Pandas (Pyodide), picked in the dialect list and remembered per person.
// The editor's toolbar has the coding page's tools (Format, Dark, font size, Full screen, Layouts, Focus mode; shared
// from problem/EditorTools and remembered the same way), and Previous / Next (or Next topic) at the top.
// Two drag handles (problem/Divider, as on the coding page): question | answer, and editor / result; arrow keys move
// them, double-click resets them, both are remembered and both are hidden while the panels stack on a phone.
// On a wide screen the page is the coding page's fixed height (.pp-grid): the question scrolls inside its panel and
// the editor, Run / Submit and the result stay in view; at 900px and under the panels stack and the page scrolls.
// Description ends with the 3 hints (closed) and Similar questions.
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcCheck, IcEdit, IcPlay, IcRefresh, IcStop, IcUpload, IcX } from '../../../components/icons';
import { LEVEL_NAME } from '../../../lib/coding';
import { useProblem } from '../../../lib/codingStore';
import { judgeRuns, loadDataset, loadProblem, loadSimilar, loadTopic, setupOf, setupsFor, sqlNeighbours, sqlNextTopicStart, sqlTopicById, topicOfId } from '../../../lib/sql';
import { DIALECTS, dialectById, hasDialects, loadDialectAnswers, otherKind, pgSetupsFor, starterFor } from '../../../lib/sql/dialects';
import { LAYOUTS, usePracticePrefs } from '../../../lib/practicePrefs';
import { formatCode } from '../../../lib/coding/formatCode';
import { formatSql, isBlankSql } from '../../../lib/sql/formatSql';
import { runSql } from '../../../lib/sql/run';
import CodeEditor from '../../playground/CodeEditor';
import { Hints, SimilarList } from './problem/Question';
import Divider, { clampTo } from './problem/Divider';
import { ViewTools, useFullscreen, usePhone } from './problem/EditorTools';
import { NotesPanel } from './problem/TestPanel';
import '../../../styles/practice.css';

const TABS = [['desc', 'Description'], ['hints', 'Hints'], ['solution', 'Solution'], ['subs', 'My submissions']];
const VERDICT = { accepted: 'Accepted', wrong: 'Wrong answer', error: 'Error' };
const STATUS_TEXT = { timeout: 'Your query took longer than 10 seconds and was stopped.', loadfail: 'SQLite did not load. Check your connection and try again.', stopped: 'Stopped.' };
const LOADFAIL = { postgres: 'PostgreSQL did not load. Check your connection and try again.', pandas: 'Python and pandas did not load. Check your connection and try again.' };
const LANG_NAME = { sql: 'SQLite', postgres: 'PostgreSQL', pandas: 'Pandas' };
const PG_TYPE = (col, type) => (/^REAL$/i.test(type) ? 'NUMERIC' : /^TEXT$/i.test(type) && /_(date|on)$/.test(col) ? 'DATE' : /^TEXT$/i.test(type) && /_(time|at)$/.test(col) ? 'TIMESTAMP' : type);
const PD_TYPE = { INTEGER: 'int', REAL: 'float', TEXT: 'str' };
const colType = (dialect, col, type) => (dialect === 'postgres' ? PG_TYPE(col, type) : dialect === 'pandas' ? PD_TYPE[String(type).toUpperCase()] || type : type);
/** The layouts SQL offers: the coding page's, without Debug (a remembered Debug shows as Default here). */
export const SQL_LAYOUTS = LAYOUTS.filter((l) => l.id !== 'debug');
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

/** "You returned 3 columns; 2 are expected (name, city)." ("1 column", "1 is expected" when there is one.) */
export const columnsMessage = (n, expected) => `You returned ${n} column${n === 1 ? '' : 's'}; ${expected.length} ${expected.length === 1 ? 'is' : 'are'} expected (${expected.join(', ')}).`;

/** Why two results differ, in one line. */
export function whyDifferent(got, exp) {
  if (!got || !exp || got.error || exp.error) return '';
  if (got.columns.length < exp.columns.length && got.indexed) return `Your DataFrame has ${got.columns.length} column${got.columns.length === 1 ? '' : 's'}; the answer has ${exp.columns.length}. The index is not compared: did you forget .reset_index()?`;
  if (got.columns.length !== exp.columns.length) return columnsMessage(got.columns.length, exp.columns);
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

const LOADING = { postgres: 'Starting PostgreSQL (the first time takes a few seconds)...', pandas: 'Loading Python and pandas (the first time can take a minute)...' };

function Result({ res }) {
  if (!res) return <p className="muted" data-testid="sq-result">Press Run to try your answer on the sample rows, or Submit to check it on the hidden datasets too.</p>;
  if (res.status === 'running') return <p className="px-note" role="status" data-testid="sq-result">{LOADING[res.dialect] ? `${LOADING[res.dialect]} ` : ''}{res.kind === 'submit' ? 'Checking every dataset...' : 'Running...'}</p>;
  if (res.status !== 'ok') return <p className="px-note bad" role="alert" data-testid="sq-result">{res.error || (res.status === 'loadfail' && LOADFAIL[res.dialect]) || STATUS_TEXT[res.status] || 'Something went wrong.'}</p>;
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

function Tables({ preview, p, dialect }) {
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
  const job = useRef(null);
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

  const pick = (to) => { setPrefs({ sqlDialect: to, ...(to !== 'pandas' ? { sqlLast: to } : {}) }); setRes(null); };
  const switchTo = (to) => { store.setCode(dialectById(to).lang, code); pick(to); setResetKey((k) => k + 1); };

  useEffect(() => {
    let on = true;
    setP(undefined); setDs(null); setPreview(null); setRes(null); setTab('desc'); setSimilar([]);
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
    return () => { on = false; job.current?.stop(); };
  }, [id]);

  const go = useCallback(async (kind) => {
    if (!p || !ds || !saved) return;
    job.current?.stop();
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
    if (kind === 'submit') {
      const sub = { lang: D.lang, verdict: judged.verdict, passed: judged.passed, total: judged.total, ms: Date.now() - at };
      if (judged.verdict === 'accepted') store.passed(D.lang, code, sub); else store.submitted(D.lang, code, sub);
    }
  }, [p, ds, saved, code, store, dialect, D, topicId]);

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
  const format = () => {
    const tidy = dialect === 'pandas' ? formatCode('python', code) : formatSql(code);
    if (tidy === code || tidy.trim() === code.trim()) { say(dialect === 'pandas' ? 'Your code is already tidy.' : 'Your SQL is already tidy.'); return; }
    if (!editor.current?.replaceAll(tidy)) store.setCode(D.lang, tidy);
    say(dialect === 'pandas' ? 'Formatted: indentation in steps of 4, no spaces at line ends.' : 'Formatted: keywords in capitals, each clause on its own line.');
  };
  const setLayout = (to) => setPrefs({ layout: to });
  const three = !focusOn && layout !== 'default';
  const resizable = !phone && !focusOn; // the question | answer handle (hidden by CSS too while the panels stack)
  const tall = !phone && !three; // the editor / result handle: only where the result sits under the editor
  // the editor handle's limit: 200-720px, and never so tall that the result drops under its minimum
  const fitEditorRoom = (n) => Math.max(SQL_EDITOR.min, Math.min(fitEditor(n), editorRoom(right.current, answer.current, editorBox.current)));
  const resultPane = <section className="pp-pane" aria-label="Result"><div className="pp-body"><Result res={res} /></div></section>;
  const T = topicOfId(id);
  return (
    <div className="stack g12 sq-page">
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
                <button type="button" className="pp-tool" onClick={format} disabled={!saved} data-testid="sq-format"><IcEdit size={16} />Format</button>
                <button type="button" className="pp-tool" onClick={() => { store.setCode(D.lang, starterFor(dialect, p)); setResetKey((k) => k + 1); }} disabled={!saved} data-testid="sq-reset"><IcRefresh size={16} />Reset</button>
                <ViewTools dark={dark} fontSize={fontSize} setPrefs={setPrefs} phone={phone} full={full} onFullscreen={fullscreen} layout={layout} setLayout={setLayout} focus={focusOn} setFocus={setFocus} layouts={SQL_LAYOUTS} />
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
                    ? <textarea className="px-code pp-plain" value={code} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" onChange={(e) => store.setCode(D.lang, e.target.value)} aria-label={`${D.label} for ${p.title}`} data-testid="sq-code" />
                    : <CodeEditor ref={editor} files={[{ name: D.file, text: code }]} active={D.file} docKey={`${p.id}:${dialect}:${resetKey}`} onChange={(_, text) => store.setCode(D.lang, text)} dark={dark} fontSize={fontSize} tabSize={D.mode === 'python' ? 4 : 2}
                        label={`${D.label} for ${p.title}`} loadingText="Loading the editor..." failedText="The editor did not load." onState={setEditorState} />}
              </div>
              <div className="pp-actions">
                {running
                  ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); }}><IcStop size={16} />Stop</button>
                  : <button type="button" className="btn btn-outline" onClick={() => go('run')} disabled={!saved || !ds} data-testid="sq-run"><IcPlay size={16} />Run</button>}
                <button type="button" className="btn btn-signal" onClick={() => go('submit')} disabled={!saved || !ds || running} data-testid="sq-submit"><IcUpload size={16} />Submit</button>
                <span className="xs muted">{store.error ? <span className="error">{store.error}</span> : store.saving ? 'Saving...' : 'Saved'}</span>
              </div>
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
