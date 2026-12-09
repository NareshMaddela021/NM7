// The SQL Challenge (/me/practice/contests/:id/sql): the coding-practice Problem page in SQL mode. Problems A to D as
// tabs, each with its statement and tables (the sample rows, SQL practice's DataTable), the SQLite editor with paste
// turned off, Run (my rows next to the expected ones on the sample rows) and Submit (every dataset, hidden ones
// included). Both are judged on the Nm7 server, so the browser never decides a verdict and never sees a hidden
// dataset. The server holds the clock: before the start it sends only the outline; when the time is up it refuses
// counted submits, and this page reloads to the ended view (reference queries, explanations and practice submits that
// are never ranked). Leaving the tab or full screen is a warning only. With the explanation, the live nm7 Courses
// lessons the reference query uses (lib/lessons/links lessonsForSql), at most 2.
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { IcAlert, IcArrowLeft, IcCheck, IcPlay, IcUpload, IcX } from '../../../components/icons';
import CodeEditor from '../../playground/CodeEditor';
import { endsAt, secondsLeft, watchHonesty } from '../../../lib/mock';
import { contestsAvailable, getSqlContest, phaseLine, runSql, sendContestHonesty, submitSql } from '../../../lib/contestsC2';
import { Level } from './PracticeHome';
import { onCodeKey } from './Problem';
import { DataTable, Outputs } from './SqlProblem';
import { lessonsForSql } from '../../../lib/lessons/links';
import { LessonChips } from '../courses/LessonLinks';
import { TestTimer } from './aptitude/parts';
import { SprintUnavailable } from './ContestSprint';
import { useLeaveWarning } from './MockAttempt';
import '../../../styles/practice.css';

const sleep = (ms) => new Promise((r) => { setTimeout(r, ms); });
const BACK = '/me/practice/contests';
export const NO_PASTE = 'Paste is turned off in the editor during the contest.';
const VERDICT = { accepted: 'Accepted', wrong: 'Wrong answer', compile_error: 'Error in the query', time_limit: 'Took too long' };

/** A problem tab's state: solved, tried (wrong submits so far) or not tried. */
export function tabState(st) {
  if (!st) return '';
  if (st.solved) return 'Solved';
  return st.wrong ? `${st.wrong} wrong` : st.last ? 'Tried' : '';
}

/** What Run or Submit answered. */
export function SqlVerdict({ res, ordered }) {
  if (!res) return <p className="muted small" data-testid="cq-result">Run tries your query on the sample rows. Submit checks it on every dataset, hidden ones included.</p>;
  if (res.status === 'running') return <p className="px-note" role="status" data-testid="cq-result">{res.kind === 'submit' ? 'Checking every dataset on the server...' : 'Running...'}</p>;
  if (res.status === 'failed') return <p className="px-note bad" role="alert" data-testid="cq-result">{res.error}</p>;
  const v = res.verdict;
  const ok = v.verdict === 'accepted';
  const sample = v.samples?.[0];
  return (
    <div className="stack g8" data-testid="cq-result">
      <strong className={`pp-head ${ok ? 'ok' : 'bad'}`} role="status">
        {ok ? <IcCheck size={16} /> : <IcX size={16} />}
        {res.kind === 'run' ? (ok ? 'Matches the expected output' : VERDICT[v.verdict] || 'Does not match yet') : `${VERDICT[v.verdict] || 'Not accepted'}: ${v.passed} of ${v.total} datasets`}
      </strong>
      {res.kind === 'submit' && v.practice && <span className="small muted" data-testid="cq-practice">Practice: the contest has ended, so this submit is not ranked.</span>}
      {res.kind === 'submit' && !v.practice && v.verdict === 'wrong' && <span className="small muted">A wrong submit adds 5 minutes to your time if you solve this problem later.</span>}
      {res.kind === 'submit' && v.verdict === 'compile_error' && <span className="small muted">An error in the query costs nothing.</span>}
      {v.error && !sample?.got?.error && <pre className="px-note bad" data-testid="cq-error">{v.error}</pre>}
      {sample && <Outputs run={{ got: sample.got, expected: sample.expected, ok: sample.passed }} ordered={ordered} />}
    </div>
  );
}

function Statement({ p }) {
  return (
    <section className="pp-pane pp-question" aria-label="The problem" data-testid="cq-statement">
      <div className="pp-body stack g12">
        <div className="stack g4">
          <strong className="pp-title">{p.letter}. {p.title}</strong>
          <span className="row g8"><Level level={p.level} /><span className="xs muted">{p.points} points · SQL · SQLite</span></span>
        </div>
        <p data-testid="cq-text">{p.statement}</p>
        {(p.tables || []).map((t) => (
          <div key={t.name} className="stack g4">
            <strong className="small">{t.name}</strong>
            <DataTable columns={t.columns} rows={t.rows} label={`Table ${t.name}`} testid={`cq-table-${t.name}`} />
          </div>
        ))}
        {(p.samples || []).map((s) => s.note && <p key={s.name} className="small muted">{s.name}: {s.note}</p>)}
        <p className="xs muted">{p.hiddenCount} hidden datasets are checked on Submit. {p.ordered ? 'Row order counts here.' : 'Row order does not matter here.'}</p>
        {p.solutions?.sql && (
          <div className="stack g4" data-testid="cq-solution">
            <strong className="small">Reference query</strong>
            <pre className="px-pre">{p.solutions.sql}</pre>
            {p.explanation && <p className="small">{p.explanation}</p>}
            <LessonChips lessons={lessonsForSql(p.solutions.sql)} testid="cq-lessons" />
          </div>
        )}
      </div>
    </section>
  );
}

export default function ContestSql({ Editor = CodeEditor }) {
  const { id } = useParams();
  const [page, setPage] = useState(null);
  const [cur, setCur] = useState(0);
  const [codes, setCodes] = useState({});
  const [res, setRes] = useState({});
  const [end, setEnd] = useState(0);
  const [left, setLeft] = useState(null);
  const [err, setErr] = useState('');
  const [warn, setWarn] = useState('');
  const [editorState, setEditorState] = useState('loading');
  const asking = useRef(false);
  const honesty = useRef({ tab: 0, fullscreen: 0 });
  const pageRef = useRef(null);
  pageRef.current = page;

  const load = useCallback(async () => {
    const t = Date.now();
    const s = await getSqlContest(id);
    honesty.current = { tab: 0, fullscreen: 0, ...s.honesty };
    setPage(s);
    setEnd(endsAt(s.phase === 'upcoming' ? s.startsInMs : s.remainingMs, t));
    return s;
  }, [id]);
  useEffect(() => {
    if (!contestsAvailable()) return;
    load().catch((e) => setErr(e.message || 'The contest did not load. Check your connection and try again.'));
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps

  const live = !!page && page.phase === 'live' && page.registered;
  const timed = !!page && (page.phase === 'upcoming' || live);
  useEffect(() => {
    if (!timed) return undefined;
    const tick = () => setLeft(secondsLeft(end, Date.now()));
    tick();
    const h = setInterval(tick, 1000);
    return () => clearInterval(h);
  }, [end, timed]);
  useEffect(() => {
    if (left !== 0 || !timed || asking.current || secondsLeft(end, Date.now()) > 0) return;
    asking.current = true;
    (async () => {
      const before = pageRef.current?.phase;
      for (let i = 0; i < 5; i += 1) {
        try { if ((await load()).phase !== before) break; } catch { /* try again */ }
        await sleep(1000 * (i + 1));
      }
    })().finally(() => { asking.current = false; });
  }, [left, timed, end, load]);
  useEffect(() => {
    if (!contestsAvailable() || !live) return undefined;
    return watchHonesty(typeof document !== 'undefined' ? document : null, (kind) => {
      honesty.current = { ...honesty.current, [kind]: (honesty.current[kind] || 0) + 1 };
      const n = honesty.current[kind];
      setWarn(`You left the ${kind === 'tab' ? 'contest tab' : 'full screen'} (${n} ${n === 1 ? 'time' : 'times'}). This is noted for the contest's review. Your contest goes on.`);
      sendContestHonesty(id, 'sql', kind).catch(() => {});
    });
  }, [id, live]);
  useLeaveWarning(live);

  const problems = page?.problems || [];
  const p = problems[cur];
  const code = p ? (codes[p.id] ?? p.languages?.[0]?.starter ?? '') : '';
  const setCode = (text) => setCodes((c) => ({ ...c, [p.id]: text }));
  const go = async (kind) => {
    if (!p) return;
    const pid = p.id;
    setRes((r) => ({ ...r, [pid]: { status: 'running', kind } }));
    try {
      const v = await (kind === 'run' ? runSql(id, pid, code) : submitSql(id, pid, code));
      setRes((r) => ({ ...r, [pid]: { status: 'ok', kind, verdict: v } }));
      if (kind === 'submit') load().catch(() => {});
    } catch (e) {
      setRes((r) => ({ ...r, [pid]: { status: 'failed', kind, error: e?.status === 409 ? 'Time is up. The contest has ended, so this was not counted.' : e.message || 'That did not reach the server. Try again.' } }));
      if (e?.status === 409) load().catch(() => {});
    }
  };
  const blockPaste = (e) => { e.preventDefault(); e.stopPropagation(); setWarn(NO_PASTE); };

  const back = <Link className="px-back" to={BACK}><IcArrowLeft size={16} />Contests</Link>;
  if (!contestsAvailable()) return <div className="stack g16">{back}<SprintUnavailable /></div>;
  if (!page) return <div className="stack g16">{back}{err ? <p className="px-note bad" role="alert">{err}</p> : <p className="muted" role="status">Loading the SQL Challenge...</p>}</div>;
  const note = phaseLine(page);
  const r = p ? res[p.id] : null;
  const working = r?.status === 'running';
  return (
    <div className="stack g12" data-testid="cq-page">
      {!live && back}
      <div className="ap-run-bar mk-bar">
        <span className="small mk-bar-name"><strong data-testid="cq-title">{page.title || 'SQL Challenge'}</strong><span className="muted"> · {page.outline.length} problems</span></span>
        {page.phase === 'upcoming' && <span className="small">Starts in <TestTimer left={left ?? Math.ceil(page.startsInMs / 1000)} testid="cq-start-left" /></span>}
        {live && <TestTimer left={left ?? Math.ceil(page.remainingMs / 1000)} testid="cq-left" />}
      </div>
      {note && <p className="px-note" data-testid="cq-phase">{note}</p>}
      {page.phase === 'upcoming' && !page.registered && <p className="small muted" data-testid="cq-register">Register on the Contests page before the start to take part.</p>}
      {page.phase === 'upcoming' && (
        <ul className="stack g4" data-testid="cq-outline">
          {page.outline.map((o) => <li key={o.id} className="small">Problem {o.letter} · <Level level={o.level} /> · {o.points} points</li>)}
        </ul>
      )}
      {warn && (
        <div className="px-note mk-warn" role="alert" data-testid="cq-warn">
          <IcAlert size={16} /> <span>{warn}</span>
          <button type="button" className="mk-x" onClick={() => setWarn('')} aria-label="Close the warning"><IcX size={16} /></button>
        </div>
      )}
      {err && <p className="px-note bad" role="alert">{err}</p>}
      {problems.length > 0 && (
        <div className="pp-cases" role="tablist" aria-label="Problems">
          {problems.map((x, k) => (
            <button key={x.id} type="button" role="tab" aria-selected={k === cur} className="pp-case" onClick={() => setCur(k)} data-testid={`cq-tab-${x.letter}`}>
              {x.letter}. {x.title}{tabState(page.status?.[x.id]) ? <span className="xs muted"> ({tabState(page.status[x.id])})</span> : null}
            </button>
          ))}
        </div>
      )}
      {p && (
        <div className="mk-coding">
          <Statement p={p} />
          <div className="stack g8 mk-code">
            <div className="pp-bar" role="toolbar" aria-label="Query tools"><span className="small">SQLite</span></div>
            <div className="pp-editor mk-editor" onPasteCapture={blockPaste} data-testid="cq-editor">
              {editorState === 'failed'
                ? <textarea className="px-code pp-plain" value={code} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" onChange={(e) => setCode(e.target.value)} onKeyDown={(e) => onCodeKey(e, setCode)} aria-label={`SQL for ${p.title}`} data-testid="cq-code" />
                : <Editor files={[{ name: 'query.sql', text: code }]} active="query.sql" docKey={`contest:${id}:${p.id}`} onChange={(_, text) => setCode(text)} tabSize={2}
                    label={`SQL for ${p.title}`} loadingText="Loading the editor..." failedText="The editor did not load." onState={setEditorState} />}
            </div>
            <SqlVerdict res={r} ordered={p.ordered} />
            <div className="pp-actions">
              <button type="button" className="btn btn-outline" onClick={() => go('run')} disabled={working} data-testid="cq-run"><IcPlay size={16} />Run</button>
              <button type="button" className="btn btn-signal" onClick={() => go('submit')} disabled={working} data-testid="cq-submit"><IcUpload size={16} />{live ? 'Submit' : 'Submit (practice)'}</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
