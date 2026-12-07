// A mock company test while it runs (/me/practice/mock/attempt/:id). The server holds the attempt: it sent the
// current section (questions without answers) and the time left by its own clock. This page counts that time down,
// autosaves every answer, and when the time is up it asks the server again, which closes the section and starts the
// next one (the answers stay). A refresh or a lost connection resumes here with the server's time left.
// Leaving the tab or full screen shows a warning and is counted for the report; it never ends or submits the test.
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcAlert, IcArrowLeft, IcCheck, IcMaximize, IcX } from '../../../components/icons';
import { isTransient } from '../../../services/http';
import { endsAt, secondsLeft, watchHonesty } from '../../../lib/mock';
import { getAttempt, mockAvailable, saveAnswer, saveCode, sendHonesty, submitSection } from '../../../lib/mock/api';
import { TestTimer } from './aptitude/parts';
import McqSection from './mock/McqSection';
import CodingSection from './mock/CodingSection';
import '../../../styles/practice.css';

const sleep = (ms) => new Promise((r) => { setTimeout(r, ms); });
const STEP_NAME = { done: 'done', current: 'now', upcoming: 'next' };

export function NotAvailable() {
  return (
    <div className="px-soon" data-testid="mk-unavailable">
      <strong>Mock tests run on the Nm7 server.</strong>
      <span className="small muted">Open nm7.si and sign in to take one. This preview has no server.</span>
    </div>
  );
}

function Steps({ sections }) {
  return (
    <ol className="mk-steps" aria-label="Sections" data-testid="mk-steps">
      {sections.map((s, k) => (
        <li key={s.id} data-state={s.state} aria-current={s.state === 'current' ? 'step' : undefined}>
          <span className="mk-step-n">{s.state === 'done' ? <IcCheck size={14} /> : k + 1}</span>
          <span className="small">{s.name}<span className="sr-only">, {STEP_NAME[s.state]}</span></span>
        </li>
      ))}
    </ol>
  );
}

export default function MockAttempt({ codingProps }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [view, setView] = useState(null);
  const [end, setEnd] = useState(0);
  const [left, setLeft] = useState(null);
  const [err, setErr] = useState('');
  const [note, setNote] = useState('');
  const [warn, setWarn] = useState('');
  const [saving, setSaving] = useState('saved');
  const [busy, setBusy] = useState(false);
  const queue = useRef(Promise.resolve());
  const waiting = useRef(0);
  const viewRef = useRef(null);
  const asking = useRef(false);
  const honesty = useRef({ tab: 0, fullscreen: 0 });
  viewRef.current = view;

  const apply = useCallback((v, receivedAt, how = 'time') => {
    if (v.status === 'finished') { navigate(`/me/practice/mock/report/${encodeURIComponent(id)}`, { replace: true }); return; }
    const was = viewRef.current;
    if (was && v.section.index !== was.section.index) {
      setNote(how === 'submit'
        ? `${was.section.name} is submitted. ${v.section.name} has started.`
        : `Time is up for ${was.section.name}. Your answers are saved. ${v.section.name} has started.`);
    }
    honesty.current = { tab: 0, fullscreen: 0, ...v.honesty };
    viewRef.current = v;
    setView(v);
    setEnd(endsAt(v.section.remainingMs, receivedAt));
  }, [id, navigate]);

  const load = useCallback(async () => {
    const t = Date.now();
    const v = await getAttempt(id);
    apply(v, t);
    return v;
  }, [id, apply]);

  useEffect(() => {
    if (!mockAvailable()) return;
    setErr('');
    load().catch((e) => setErr(e.message || 'The test did not load. Check your connection and try again.'));
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps

  /** Saves in order, one at a time; a lost connection is tried again; a refusal (time up) reloads the attempt. */
  const enqueue = useCallback((send) => {
    waiting.current += 1;
    setSaving('saving');
    queue.current = queue.current.then(async () => {
      for (let i = 0; ; i += 1) {
        try {
          const r = await send();
          if (r && viewRef.current && (r.status !== 'running' || r.current !== viewRef.current.section.index)) await load();
          return true;
        } catch (e) {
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

  // the countdown: from the time left the server sent
  useEffect(() => {
    if (!view) return undefined;
    const tick = () => setLeft(secondsLeft(end, Date.now()));
    tick();
    const h = setInterval(tick, 1000);
    return () => clearInterval(h);
  }, [end, view]);

  // time up: let the saves on their way finish, then the server closes the section and sends the next one
  useEffect(() => {
    if (left !== 0 || !view || asking.current || secondsLeft(end, Date.now()) > 0) return;
    asking.current = true;
    (async () => {
      await queue.current;
      for (let i = 0; i < 5; i += 1) {
        const before = viewRef.current?.section.index;
        try {
          const v = await load();
          if (v.status !== 'running' || v.section.index !== before || v.section.remainingMs > 0) break;
        } catch { /* try again */ }
        await sleep(1000 * (i + 1));
      }
    })().finally(() => { asking.current = false; });
  }, [left, view, end, load]);

  // honesty: warnings only
  useEffect(() => {
    if (!mockAvailable()) return undefined;
    return watchHonesty(typeof document !== 'undefined' ? document : null, (kind) => {
      if (!viewRef.current) return;
      honesty.current = { ...honesty.current, [kind]: (honesty.current[kind] || 0) + 1 };
      const n = honesty.current[kind];
      setWarn(kind === 'tab'
        ? `You left the test tab (${n} ${n === 1 ? 'time' : 'times'}). This is shown on your report. Your test goes on.`
        : `You left full screen (${n} ${n === 1 ? 'time' : 'times'}). This is shown on your report. Your test goes on.`);
      sendHonesty(id, kind).catch(() => {});
    });
  }, [id]);

  // the section is fixed when the change is made, so a save still queued when the section moves on goes to its own section
  const onSaveAnswer = (body) => { const section = viewRef.current.section.index; return enqueue(() => saveAnswer(id, { section, ...body })); };
  const onSaveCode = (body) => { const section = viewRef.current.section.index; return enqueue(() => saveCode(id, { section, ...body })); };
  const onSubmit = async () => {
    setBusy(true);
    try {
      await queue.current;
      const t = Date.now();
      apply(await submitSection(id, viewRef.current.section.index), t, 'submit');
    } catch (e) {
      if (e?.status === 409) await load().catch(() => {});
      else setErr(e.message || 'The section was not submitted. Try again.');
    } finally { setBusy(false); }
  };
  const fullscreen = () => {
    const el = typeof document !== 'undefined' ? document.documentElement : null;
    el?.requestFullscreen?.().catch(() => setWarn('Full screen is not available in this browser. You can carry on.'));
  };

  if (!mockAvailable()) return <div className="stack g16"><MeHead title="Mock company tests" /><NotAvailable /></div>;
  if (!view) {
    return (
      <div className="stack g16">
        <Link className="px-back" to="/me/practice/mock"><IcArrowLeft size={16} />Mock company tests</Link>
        {err ? <p className="px-note bad" role="alert">{err}</p> : <p className="muted" role="status">Loading your test...</p>}
      </div>
    );
  }
  const sec = view.section;
  const last = sec.index === view.sections.length - 1;
  return (
    <div className="stack g12 mk-run" data-testid="mk-run">
      <div className="ap-run-bar mk-bar">
        <span className="small mk-bar-name"><strong>{sec.name}</strong><span className="muted"> · Section {sec.index + 1} of {view.sections.length}</span></span>
        <TestTimer left={left ?? Math.ceil(sec.remainingMs / 1000)} testid="mk-left" />
        <span className="xs muted" role="status" data-testid="mk-saved">{saving === 'saving' ? 'Saving...' : saving === 'failed' ? 'Not saved: check your connection' : 'Saved'}</span>
        <button type="button" className="btn btn-outline mk-full" onClick={fullscreen} aria-label="Full screen"><IcMaximize size={16} /><span className="mk-hide-phone">Full screen</span></button>
      </div>
      <Steps sections={view.sections} />
      {note && <p className="px-note" role="status" data-testid="mk-note">{note}</p>}
      {warn && (
        <div className="px-note mk-warn" role="alert" data-testid="mk-warn">
          <IcAlert size={16} /> <span>{warn}</span>
          <button type="button" className="mk-x" onClick={() => setWarn('')} aria-label="Close the warning"><IcX size={16} /></button>
        </div>
      )}
      {err && <p className="px-note bad" role="alert">{err}</p>}
      {sec.kind === 'coding'
        ? <CodingSection key={sec.index} section={sec} onSave={onSaveCode} onSubmit={onSubmit} last={last} busy={busy} {...codingProps} />
        : <McqSection key={sec.index} section={sec} passages={view.passages} onSave={onSaveAnswer} onSubmit={onSubmit} last={last} busy={busy} />}
    </div>
  );
}
