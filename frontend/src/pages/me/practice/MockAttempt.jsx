// A mock company test while it runs (/me/practice/mock/attempt/:id). The server holds the attempt: it sent the
// current section (questions without answers) and the time left by its own clock. This page counts that time down,
// autosaves every answer, and when the time is up it asks the server again, which closes the section and starts the
// next one (the answers stay). A refresh or a lost connection resumes here with the server's time left.
// Leaving the tab or full screen shows a warning and is counted for the report; it never ends or submits the test.
// Sections of a shared-timer block (Accenture-style) start together and share one deadline: tabs move between them
// (the server checks the move), Submit ends the whole block, and when its time is up the next section starts by itself.
// It runs in the focused layout (MockFocusLayout: no dashboard menu or links away). Full screen is a toggle that
// follows the browser's fullscreenchange (leaving it, by the button or Esc, is one full-screen exit for the report).
// "Submit test" saves what is pending, then the server ends this and every later section (later ones unanswered, 0
// time) and the report opens. While the test runs, closing or reloading the tab asks first (beforeunload).
// An essay section (Infosys- and Wipro-style) shows the essay box with paste turned off; its text autosaves, and is
// saved once more when the time is up (each section's flush), before the server moves on.
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcAlert, IcArrowLeft, IcCheck, IcMaximize, IcMinimize, IcX } from '../../../components/icons';
import { isTransient } from '../../../services/http';
import { blockOf, endsAt, secondsLeft, sectionsLeft, submitTestText, watchHonesty } from '../../../lib/mock';
import { getAttempt, mockAvailable, openSection, saveAnswer, saveCode, saveEssay, sendHonesty, submitSection, submitTest } from '../../../lib/mock/api';
import { TestTimer } from './aptitude/parts';
import McqSection from './mock/McqSection';
import CodingSection from './mock/CodingSection';
import EssaySection from './mock/EssaySection';
import '../../../styles/practice.css';

const sleep = (ms) => new Promise((r) => { setTimeout(r, ms); });
const STEP_NAME = { done: 'done', current: 'now', upcoming: 'next' };
const doc = () => (typeof document !== 'undefined' ? document : null);
export const LEFT_BY_BUTTON = 'You left full screen. This is shown on your report. Your test goes on.';
export const NO_FULLSCREEN = 'Full screen is not available in this browser. You can carry on.';

/** True while the page is in full screen, from the browser's fullscreenchange event. */
export function useFullscreen() {
  const [on, setOn] = useState(() => !!doc()?.fullscreenElement);
  useEffect(() => {
    const d = doc();
    if (!d?.addEventListener) return undefined;
    const sync = () => setOn(!!d.fullscreenElement);
    sync();
    d.addEventListener('fullscreenchange', sync);
    return () => d.removeEventListener('fullscreenchange', sync);
  }, []);
  return on;
}

/** The browser's own "Leave site?" prompt while `on` (a running test); removed when it ends or the page closes. */
export function useLeaveWarning(on) {
  useEffect(() => {
    if (!on || typeof window === 'undefined') return undefined;
    const ask = (e) => { e.preventDefault(); e.returnValue = ''; return ''; };
    window.addEventListener('beforeunload', ask);
    return () => window.removeEventListener('beforeunload', ask);
  }, [on]);
}

/** The "Submit test" confirm. */
function SubmitTestConfirm({ left, onYes, onNo, busy }) {
  return (
    <div className="pp-confirm" role="alertdialog" aria-label="Submit the whole test?" data-testid="mk-test-confirm">
      <p>{submitTestText(left)}</p>
      <div className="px-actions">
        <button type="button" className="btn btn-signal" onClick={onYes} disabled={busy} data-testid="mk-test-yes">{busy ? 'Submitting...' : 'Yes, submit the test'}</button>
        <button type="button" className="btn btn-outline" onClick={onNo} disabled={busy} data-testid="mk-test-no">Keep going</button>
      </div>
    </div>
  );
}

export function NotAvailable() {
  return (
    <div className="px-soon" data-testid="mk-unavailable">
      <strong>Mock tests run on the Nm7 server.</strong>
      <span className="small muted">Open nm7.si and sign in to take one. This preview has no server.</span>
    </div>
  );
}

function Steps({ sections, current }) {
  return (
    <ol className="mk-steps" aria-label="Sections" data-testid="mk-steps">
      {sections.map((s, k) => (
        <li key={s.id} data-state={s.state} aria-current={k === current ? 'step' : undefined}>
          <span className="mk-step-n">{s.state === 'done' ? <IcCheck size={14} /> : k + 1}</span>
          <span className="small">{s.name}<span className="sr-only">, {STEP_NAME[s.state]}</span></span>
        </li>
      ))}
    </ol>
  );
}

/** The sections of a shared-timer block: one tab each; the one on screen is selected. */
function BlockTabs({ view, onOpen, busy }) {
  const idx = blockOf(view.sections, view.section.index);
  const name = view.blocks?.[view.section.block]?.name || 'This block';
  return (
    <div className="stack g4" data-testid="mk-block">
      <span className="xs muted">{name}: one timer for these sections. Move between them as you like until the time is up.</span>
      <div className="pp-cases" role="tablist" aria-label={`Sections of ${name}`}>
        {idx.map((i) => (
          <button key={i} type="button" role="tab" aria-selected={i === view.section.index} className="pp-case" disabled={busy} onClick={() => i !== view.section.index && onOpen(i)} data-testid={`mk-block-tab-${i}`}>
            {view.sections[i].name} <span className="xs muted">({view.sections[i].count})</span>
          </button>
        ))}
      </div>
    </div>
  );
}

/** What a time-up or submit note calls the part that ended: the block's name, or the section's. */
const partName = (v) => (v.section.block ? v.blocks?.[v.section.block]?.name || v.section.name : v.section.name);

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
  const [over, setOver] = useState(false);
  const [askTest, setAskTest] = useState(false);
  const full = useFullscreen();
  const queue = useRef(Promise.resolve());
  const flushers = useRef(new Set()); // each section's "save what is still waiting" (code typed, time on a question)
  const leftByButton = useRef(false);
  const waiting = useRef(0);
  const viewRef = useRef(null);
  const asking = useRef(false);
  const honesty = useRef({ tab: 0, fullscreen: 0 });
  viewRef.current = view;

  const apply = useCallback((v, receivedAt, how = 'time') => {
    if (v.status === 'finished') { setOver(true); navigate(`/me/practice/mock/report/${encodeURIComponent(id)}`, { replace: true }); return; }
    const was = viewRef.current;
    const sameBlock = was && was.section.block && was.section.block === v.section.block;
    if (was && v.section.index !== was.section.index && !sameBlock) {
      setNote(how === 'submit'
        ? `${partName(was)} is submitted. ${partName(v)} has started.`
        : `Time is up for ${partName(was)}. Your answers are saved. ${partName(v)} has started.`);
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
      flushers.current.forEach((f) => { try { f(); } catch { /* the other saves still go */ } }); // the essay (or code) typed in the last moments goes first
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
      const byButton = kind === 'fullscreen' && leftByButton.current;
      if (kind === 'fullscreen') leftByButton.current = false;
      setWarn(kind === 'tab'
        ? `You left the test tab (${n} ${n === 1 ? 'time' : 'times'}). This is shown on your report. Your test goes on.`
        : byButton ? LEFT_BY_BUTTON
          : `You left full screen (${n} ${n === 1 ? 'time' : 'times'}). This is shown on your report. Your test goes on.`);
      sendHonesty(id, kind).catch(() => {});
    });
  }, [id]);

  // the section is fixed when the section is shown (each section's page gets its own save), so a save still queued, or
  // flushed as the page closes, when the section moves on goes to its own section
  const onSaveAnswer = (section, body) => enqueue(() => saveAnswer(id, { section, ...body }));
  const onSaveCode = (section, body) => enqueue(() => saveCode(id, { section, ...body }));
  const onSaveEssay = (section, body) => enqueue(() => saveEssay(id, { section, ...body }));
  /** Another section of the shared-timer block: the saves on their way first, then the server moves (or refuses). */
  const onOpen = async (n) => {
    setBusy(true);
    try {
      await queue.current;
      const t = Date.now();
      apply(await openSection(id, n), t, 'open');
    } catch (e) {
      if (e?.status === 409) await load().catch(() => {});
      else setErr(e.message || 'That section did not open. Try again.');
    } finally { setBusy(false); }
  };
  /** Sends what each section still holds (code typed in the last moments, time on the question) into the save queue. */
  const flushAll = () => { flushers.current.forEach((f) => { try { f(); } catch { /* the other saves still go */ } }); };
  const onSubmit = async () => {
    setBusy(true);
    try {
      flushAll();
      await queue.current;
      const t = Date.now();
      apply(await submitSection(id, viewRef.current.section.index), t, 'submit');
    } catch (e) {
      if (e?.status === 409) await load().catch(() => {});
      else setErr(e.message || 'The section was not submitted. Try again.');
    } finally { setBusy(false); }
  };
  /** Submit test (after the confirm): the pending saves first, then the server ends the test; the report opens. */
  const onSubmitTest = async () => {
    setBusy(true);
    try {
      flushAll();
      await queue.current;
      const t = Date.now();
      const r = await submitTest(id);
      setAskTest(false);
      apply(r, t, 'submit');
    } catch (e) {
      if (e?.status === 409) await load().catch(() => {});
      else setErr(e.message || 'The test was not submitted. Check your connection and try again.');
    } finally { setBusy(false); }
  };
  const toggleFullscreen = () => {
    const d = doc();
    if (d?.fullscreenElement) {
      // the fullscreenchange that follows counts the exit (once), as an Esc does
      leftByButton.current = true;
      Promise.resolve(d.exitFullscreen?.()).catch(() => { leftByButton.current = false; });
      return;
    }
    const el = d?.documentElement;
    if (typeof el?.requestFullscreen !== 'function') { setWarn(NO_FULLSCREEN); return; }
    Promise.resolve(el.requestFullscreen()).catch(() => setWarn(NO_FULLSCREEN));
  };
  useLeaveWarning(!!view && !over && view.status === 'running');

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
  const block = blockOf(view.sections, sec.index);
  const last = Math.max(...block) === view.sections.length - 1;
  const blockName = sec.block ? view.blocks?.[sec.block]?.name || '' : '';
  const submitAs = blockName ? { name: blockName, extra: `This ends every section of ${blockName}: ${block.map((i) => view.sections[i].name).join(', ')}.` } : null;
  const fullLabel = full ? 'Exit full screen' : 'Full screen';
  return (
    <div className="stack g12 mk-run" data-testid="mk-run">
      <div className="ap-run-bar mk-bar">
        <span className="small mk-bar-name"><strong data-testid="mk-test-name">{view.name}</strong><span className="muted"> · {sec.name} · Section {sec.index + 1} of {view.sections.length}{blockName ? ` · shared timer: ${blockName}` : ''}</span></span>
        <TestTimer left={left ?? Math.ceil(sec.remainingMs / 1000)} testid="mk-left" />
        <span className="xs muted" role="status" data-testid="mk-saved">{saving === 'saving' ? 'Saving...' : saving === 'failed' ? 'Not saved: check your connection' : 'Saved'}</span>
        <button type="button" className="btn btn-outline mk-full" onClick={toggleFullscreen} aria-label={fullLabel} aria-pressed={full} data-testid="mk-full-toggle">
          {full ? <IcMinimize size={16} /> : <IcMaximize size={16} />}<span className="mk-hide-phone">{fullLabel}</span>
        </button>
        <button type="button" className="btn btn-signal mk-submit-test" onClick={() => setAskTest(true)} disabled={busy} data-testid="mk-submit-test">Submit test</button>
      </div>
      {askTest && <SubmitTestConfirm left={sectionsLeft(view.sections)} busy={busy} onYes={onSubmitTest} onNo={() => setAskTest(false)} />}
      <Steps sections={view.sections} current={sec.index} />
      {note && <p className="px-note" role="status" data-testid="mk-note">{note}</p>}
      {warn && (
        <div className="px-note mk-warn" role="alert" data-testid="mk-warn">
          <IcAlert size={16} /> <span>{warn}</span>
          <button type="button" className="mk-x" onClick={() => setWarn('')} aria-label="Close the warning"><IcX size={16} /></button>
        </div>
      )}
      {err && <p className="px-note bad" role="alert">{err}</p>}
      {block.length > 1 && <BlockTabs view={view} onOpen={onOpen} busy={busy} />}
      {sec.kind === 'essay' && <EssaySection key={sec.index} section={sec} onSave={(b) => onSaveEssay(sec.index, b)} onSubmit={onSubmit} last={last} busy={busy} flushers={flushers} />}
      {sec.kind === 'essay' ? null : sec.kind === 'coding'
        ? <CodingSection key={sec.index} section={sec} onSave={(b) => onSaveCode(sec.index, b)} onSubmit={onSubmit} last={last} busy={busy} submitAs={submitAs} flushers={flushers} {...codingProps} />
        : <McqSection key={sec.index} section={sec} passages={view.passages} onSave={(b) => onSaveAnswer(sec.index, b)} onSubmit={onSubmit} last={last} busy={busy} submitAs={submitAs} flushers={flushers} />}
    </div>
  );
}
