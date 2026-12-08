// The Aptitude Sprint (/me/practice/contests/:id/sprint), on the mock-test screen: the focused layout, the question,
// its options and the palette (McqSection), the server-held timer and the honesty counters of MockAttempt. The server
// holds the questions, the answers and the clock: before the start it sends only how many questions there are; while
// it runs it sends the questions without their answers and the time left by its own clock; every answer is saved at
// once and the reply never says whether it is right. "Submit test" locks the sheet early. When the time is up the
// page asks the server again, which sends the results: the score (+4 right, -1 wrong, 0 skipped), every answer and
// its explanation. Leaving the tab or full screen shows a warning and is counted; it never ends or submits anything.
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { IcAlert, IcArrowLeft, IcMaximize, IcMinimize, IcX } from '../../../components/icons';
import { isTransient } from '../../../services/http';
import { endsAt, secondsLeft, watchHonesty } from '../../../lib/mock';
import { contestsAvailable, duration, finishSprint, getSprint, phaseLine, saveSprintAnswer, sendContestHonesty, signed, sprintItems, sprintQuestions } from '../../../lib/contests/c2';
import { Options, QuestionBody, TestTimer } from './aptitude/parts';
import McqSection from './mock/McqSection';
import { LEFT_BY_BUTTON, NO_FULLSCREEN, useFullscreen, useLeaveWarning } from './MockAttempt';
import '../../../styles/practice.css';

const sleep = (ms) => new Promise((r) => { setTimeout(r, ms); });
const doc = () => (typeof document !== 'undefined' ? document : null);
const BACK = '/me/practice/contests';

export function SprintUnavailable() {
  return (
    <div className="px-soon" data-testid="cs-unavailable">
      <strong>Contests run on the Nm7 server.</strong>
      <span className="small muted">Open nm7.si and sign in to take part. This preview has no server.</span>
    </div>
  );
}

/** The rules line under the title, from the server's own numbers. */
export function SprintRules({ sheet }) {
  const r = sheet.rules || { right: 4, wrong: -1, skipped: 0 };
  return (
    <p className="small muted" data-testid="cs-rules">
      {sheet.count} questions. {signed(r.right)} for a right answer, {signed(r.wrong)} for a wrong one, {r.skipped} for a skipped one. You can change an answer until the time is up; the last one counts. Ties go to whoever settled their answers sooner.
    </p>
  );
}

/** After the end: the score and every question with my answer, the right one and why. */
export function SprintResults({ sheet }) {
  const res = sheet.result;
  const items = Object.fromEntries((sheet.items || []).map((x) => [x.qid, x]));
  return (
    <div className="stack g12" data-testid="cs-results">
      {res
        ? (
          <div className="px-card stack g4" data-testid="cs-score">
            <strong>Your score: {res.score} of {res.max}</strong>
            <span className="small muted">{res.right} right, {res.wrong} wrong, {res.skipped} skipped. Time: {duration(res.time)}</span>
            <span className="xs muted">Ranks become final about 15 minutes after the end, on the contest's leaderboard.</span>
          </div>
        )
        : <p className="px-note" data-testid="cs-score">You did not answer any question in this Sprint. The answers below are open for practice.</p>}
      <ol className="stack g12" style={{ listStyle: 'none', padding: 0, margin: 0 }}>
        {(sheet.questions || []).map((q, k) => {
          const it = items[q.qid] || {};
          const chosen = it.choice ?? null;
          const tag = chosen === null ? 'Skipped' : it.right ? 'Right' : 'Wrong';
          return (
            <li key={q.qid} className="px-card ap-card stack g8" data-testid={`cs-review-${k}`}>
              <div className="ap-q-head">
                <strong className="small">Question {k + 1}</strong>
                <span className={`small ${it.right ? 'px-solved' : 'muted'}`} data-testid={`cs-tag-${k}`}>{tag}</span>
              </div>
              <QuestionBody q={q} />
              <Options q={q} chosen={chosen} locked result name={`cs-r${k}`} />
              {q.explanation && <p className="small" data-testid={`cs-explain-${k}`}>{q.explanation}</p>}
            </li>
          );
        })}
      </ol>
    </div>
  );
}

export default function ContestSprint() {
  const { id } = useParams();
  const [sheet, setSheet] = useState(null);
  const [end, setEnd] = useState(0);
  const [left, setLeft] = useState(null);
  const [err, setErr] = useState('');
  const [warn, setWarn] = useState('');
  const [saving, setSaving] = useState('saved');
  const [busy, setBusy] = useState(false);
  const [askDone, setAskDone] = useState(false);
  const [chosen, setChosen] = useState({}); // qid: choice, as on this screen (for the Submit test confirm)
  const full = useFullscreen();
  const queue = useRef(Promise.resolve());
  const waiting = useRef(0);
  const flushers = useRef(new Set());
  const sheetRef = useRef(null);
  const asking = useRef(false);
  const leftByButton = useRef(false);
  const honesty = useRef({ tab: 0, fullscreen: 0 });
  sheetRef.current = sheet;

  const apply = useCallback((s, receivedAt) => {
    honesty.current = { tab: 0, fullscreen: 0, ...s.honesty };
    setChosen(Object.fromEntries((s.items || []).map((x) => [x.qid, x.choice ?? null])));
    setSheet(s);
    setEnd(endsAt(s.phase === 'upcoming' ? s.startsInMs : s.remainingMs, receivedAt));
  }, []);
  const load = useCallback(async () => {
    const t = Date.now();
    const s = await getSprint(id);
    apply(s, t);
    return s;
  }, [id, apply]);

  useEffect(() => {
    if (!contestsAvailable()) return;
    load().catch((e) => setErr(e.message || 'The contest did not load. Check your connection and try again.'));
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps

  const running = !!sheet && sheet.phase === 'live' && sheet.registered && !sheet.finished;
  const timed = !!sheet && (sheet.phase === 'upcoming' || (sheet.phase === 'live' && sheet.registered));

  // the countdown (to the start, or to the end) from what the server sent
  useEffect(() => {
    if (!timed) return undefined;
    const tick = () => setLeft(secondsLeft(end, Date.now()));
    tick();
    const h = setInterval(tick, 1000);
    return () => clearInterval(h);
  }, [end, timed]);

  // time up (or the start): the saves on their way finish, then the server says what comes next
  useEffect(() => {
    if (left !== 0 || !timed || asking.current || secondsLeft(end, Date.now()) > 0) return;
    asking.current = true;
    (async () => {
      await queue.current;
      const before = sheetRef.current?.phase;
      for (let i = 0; i < 5; i += 1) {
        try {
          const s = await load();
          if (s.phase !== before) break;
        } catch { /* try again */ }
        await sleep(1000 * (i + 1));
      }
    })().finally(() => { asking.current = false; });
  }, [left, timed, end, load]);

  // honesty: warnings only
  useEffect(() => {
    if (!contestsAvailable() || !running) return undefined;
    return watchHonesty(doc(), (kind) => {
      honesty.current = { ...honesty.current, [kind]: (honesty.current[kind] || 0) + 1 };
      const n = honesty.current[kind];
      const byButton = kind === 'fullscreen' && leftByButton.current;
      if (kind === 'fullscreen') leftByButton.current = false;
      const times = `${n} ${n === 1 ? 'time' : 'times'}`;
      setWarn(kind === 'tab'
        ? `You left the contest tab (${times}). This is noted for the contest's review. Your Sprint goes on.`
        : byButton ? LEFT_BY_BUTTON : `You left full screen (${times}). This is noted for the contest's review. Your Sprint goes on.`);
      sendContestHonesty(id, 'sprint', kind).catch(() => {});
    });
  }, [id, running]);
  useLeaveWarning(running);

  /** Saves answers in order; a lost connection is tried again; a refusal (time up, locked) reloads the sheet. */
  const enqueue = useCallback((send) => {
    waiting.current += 1;
    setSaving('saving');
    queue.current = queue.current.then(async () => {
      for (let i = 0; ; i += 1) {
        try { await send(); return true; } catch (e) {
          if (e?.status === 409) { await load().catch(() => {}); return true; }
          if (isTransient(e) && i < 3) { await sleep(1500 * (i + 1)); continue; }
          return false;
        }
      }
    }).then((ok) => {
      waiting.current -= 1;
      setSaving((s) => (!ok ? 'failed' : waiting.current ? 'saving' : s === 'failed' ? 'failed' : 'saved'));
    });
    return queue.current;
  }, [load]);

  // McqSection saves every change; only the answer itself goes to the server (flags and time stay on this screen)
  const onSave = (body) => {
    if (!body.clear && body.choice === undefined) return Promise.resolve();
    const choice = body.clear ? null : body.choice;
    setChosen((c) => ({ ...c, [body.qid]: choice }));
    return enqueue(() => saveSprintAnswer(id, body.qid, choice));
  };
  const onFinish = async () => {
    setBusy(true);
    try {
      flushers.current.forEach((f) => { try { f(); } catch { /* the other saves still go */ } });
      await queue.current;
      const t = Date.now();
      apply(await finishSprint(id), t);
      setAskDone(false);
    } catch (e) {
      if (e?.status === 409) await load().catch(() => {});
      else setErr(e.message || 'The Sprint was not submitted. Check your connection and try again.');
    } finally { setBusy(false); }
  };
  const toggleFullscreen = () => {
    const d = doc();
    if (d?.fullscreenElement) {
      leftByButton.current = true;
      Promise.resolve(d.exitFullscreen?.()).catch(() => { leftByButton.current = false; });
      return;
    }
    const el = d?.documentElement;
    if (typeof el?.requestFullscreen !== 'function') { setWarn(NO_FULLSCREEN); return; }
    Promise.resolve(el.requestFullscreen()).catch(() => setWarn(NO_FULLSCREEN));
  };

  const back = <Link className="px-back" to={BACK}><IcArrowLeft size={16} />Contests</Link>;
  if (!contestsAvailable()) return <div className="stack g16">{back}<SprintUnavailable /></div>;
  if (!sheet) {
    return (
      <div className="stack g16">
        {back}
        {err ? <p className="px-note bad" role="alert">{err}</p> : <p className="muted" role="status">Loading the Sprint...</p>}
      </div>
    );
  }
  const note = phaseLine(sheet);
  if (!running) {
    return (
      // the focused layout fits the window on a wide screen, so this view scrolls inside it
      <div className="stack g16" style={{ flex: 1, minHeight: 0, overflowY: 'auto' }} data-testid="cs-sprint">
        {back}
        <h1 className="h2" data-testid="cs-title">{sheet.title || 'Aptitude Sprint'}</h1>
        <SprintRules sheet={sheet} />
        {sheet.phase === 'upcoming' && <p className="small" data-testid="cs-starts">Starts in <TestTimer left={left ?? Math.ceil(sheet.startsInMs / 1000)} testid="cs-start-left" /></p>}
        {sheet.phase === 'upcoming' && !sheet.registered && <p className="small muted" data-testid="cs-register">Register on the Contests page before the start to take part.</p>}
        {sheet.phase === 'live' && sheet.finished && (
          <p className="px-note" role="status" data-testid="cs-finished">You submitted your Sprint. Results open when the time is up, in <TestTimer left={left ?? 0} testid="cs-left" />.</p>
        )}
        {note && <p className="px-note" data-testid="cs-phase">{note}</p>}
        {err && <p className="px-note bad" role="alert">{err}</p>}
        {(sheet.phase === 'ended' || sheet.phase === 'final') && <SprintResults sheet={sheet} />}
      </div>
    );
  }
  const fullLabel = full ? 'Exit full screen' : 'Full screen';
  const answered = Object.values(chosen).filter((c) => c !== null && c !== undefined).length;
  return (
    <div className="stack g12 mk-run" data-testid="cs-run">
      <div className="ap-run-bar mk-bar">
        <span className="small mk-bar-name"><strong data-testid="cs-title">{sheet.title || 'Aptitude Sprint'}</strong><span className="muted"> · {sheet.count} questions</span></span>
        <TestTimer left={left ?? Math.ceil(sheet.remainingMs / 1000)} testid="cs-left" />
        <span className="xs muted" role="status" data-testid="cs-saved">{saving === 'saving' ? 'Saving...' : saving === 'failed' ? 'Not saved: check your connection' : 'Saved'}</span>
        <button type="button" className="btn btn-outline mk-full" onClick={toggleFullscreen} aria-label={fullLabel} aria-pressed={full} data-testid="cs-full-toggle">
          {full ? <IcMinimize size={16} /> : <IcMaximize size={16} />}<span className="mk-hide-phone">{fullLabel}</span>
        </button>
        <button type="button" className="btn btn-signal mk-submit-test" onClick={() => setAskDone(true)} disabled={busy} data-testid="cs-submit">Submit test</button>
      </div>
      {askDone && (
        <div className="pp-confirm" role="alertdialog" aria-label="Submit your Sprint?" data-testid="cs-confirm">
          <p><strong>Submit your Sprint now?</strong> {answered} of {sheet.count} answered. Your answers lock and your time stops; results open when the contest ends.</p>
          <div className="px-actions">
            <button type="button" className="btn btn-signal" onClick={onFinish} disabled={busy} data-testid="cs-confirm-yes">{busy ? 'Submitting...' : 'Yes, submit'}</button>
            <button type="button" className="btn btn-outline" onClick={() => setAskDone(false)}>Keep going</button>
          </div>
        </div>
      )}
      {warn && (
        <div className="px-note mk-warn" role="alert" data-testid="cs-warn">
          <IcAlert size={16} /> <span>{warn}</span>
          <button type="button" className="mk-x" onClick={() => setWarn('')} aria-label="Close the warning"><IcX size={16} /></button>
        </div>
      )}
      {err && <p className="px-note bad" role="alert">{err}</p>}
      <McqSection section={{ name: 'the Sprint', questions: sprintQuestions(sheet), items: sprintItems(sheet) }} onSave={onSave} onSubmit={onFinish} last busy={busy} flushers={flushers} />
    </div>
  );
}
