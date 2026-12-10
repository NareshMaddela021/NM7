// A college test hall test (PR T), /me/test-hall/:id, on the focused test screen (no dashboard menu or links away).
// The server holds everything that counts: the student's own paper (questions without their answers, problems
// without their hidden tests), the deadline by its own clock, the marks. This page shows the start screen (the rules
// and what the college will see), then the paper in full screen with the time left; every answer is saved on the
// server as it is picked, code is run and judged there, and leaving the tab or full screen (or trying to copy or
// paste, when the college turned that off) is reported. After the college's limit of tab switches the server submits
// the test; at the deadline it submits it too. Flags are for a person to review and never change the score.
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { IcAlert, IcClock, IcLock, IcMaximize } from '../../components/icons';
import { Spinner } from '../../components/ui';
import { http } from '../../services/http';
import { clock, msLeft } from '../../lib/testHall';
import { tt } from '../org/testHallStrings';
import '../../styles/test-hall.css';

const t = tt();
const doc = () => (typeof document !== 'undefined' ? document : null);
const api = (id, rest = '') => `/api/me/college-tests/${encodeURIComponent(id)}${rest}`;

/** One multiple-choice question: the options in the paper's order (radio buttons). */
export function McqItem({ q, n, of, onPick, disabled, name }) {
  return (
    <fieldset className="th-q stack g8" data-testid="th-q">
      <legend className="xs muted">{t('th.me.question', { n, of })}</legend>
      {q.passage && <div className="th-passage small">{q.passage}</div>}
      {q.data && <pre className="th-code small">{typeof q.data === 'string' ? q.data : JSON.stringify(q.data, null, 2)}</pre>}
      <p className="th-q-text">{q.text}</p>
      {q.code && <pre className="th-code small">{q.code}</pre>}
      <div className="stack g4" role="radiogroup" aria-label={q.text}>
        {q.options.map((o, i) => (
          <label key={i} className={`th-opt ${q.choice === i ? 'on' : ''}`}>
            <input type="radio" name={name} checked={q.choice === i} disabled={disabled} onChange={() => onPick(i)} data-testid={`th-opt-${i}`} /> <span>{o}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}

/** One coding or SQL problem: statement, samples, a code box, Run samples and Submit code (judged on the server). */
export function CodeItem({ p, n, of, onRun, onSubmit, busy, disabled, blockPaste, onBlocked }) {
  const langs = p.languages || [];
  const [lang, setLang] = useState(p.saved?.language || langs[0]?.key || 'python');
  const starter = (k) => langs.find((l) => l.key === k)?.starter || '';
  const [code, setCode] = useState(p.saved?.code || starter(lang));
  const [out, setOut] = useState(p.saved?.total ? { passed: p.saved.passed, total: p.saved.total } : null);
  const block = (e) => { if (blockPaste) { e.preventDefault(); onBlocked(e.type === 'paste' ? 'paste' : 'copy'); } };
  return (
    <div className="th-q stack g8" data-testid="th-p">
      <span className="xs muted">{t('th.me.question', { n, of })}</span>
      <strong>{p.title}</strong>
      <p className="small th-pre">{p.statement}</p>
      {(p.samples || []).map((s, i) => <pre key={i} className="th-code small">{`Input:\n${s.stdin || ''}\nOutput:\n${s.expected || ''}`}</pre>)}
      {langs.length > 1 && (
        <label className="field th-narrow"><span className="label">{t('th.me.language')}</span>
          <select className="input" value={lang} disabled={disabled} onChange={(e) => { const k = e.target.value; if (code === starter(lang)) setCode(starter(k)); setLang(k); }} data-testid="th-lang">
            {langs.map((l) => <option key={l.key} value={l.key}>{l.label}</option>)}
          </select>
        </label>
      )}
      <textarea className="input th-editor" spellCheck={false} value={code} disabled={disabled} onChange={(e) => setCode(e.target.value)} onPaste={block} onCopy={block} onCut={block} aria-label={p.title} data-testid="th-code" />
      <div className="row g8">
        <button type="button" className="btn btn-outline og-btn-sm" disabled={busy || disabled} onClick={async () => { const r = await onRun(lang, code); if (r) setOut(r); }} data-testid="th-run">{t('th.me.run')}</button>
        <button type="button" className="btn btn-primary og-btn-sm" disabled={busy || disabled} onClick={async () => { const r = await onSubmit(lang, code); if (r) setOut(r); }} data-testid="th-check">{t('th.me.check')}</button>
        {out && <span className="small" data-testid="th-passed">{t('th.me.passed', { passed: out.passed, total: out.total })}</span>}
      </div>
      {out?.error && <pre className="th-code small">{out.error}</pre>}
    </div>
  );
}

/** The whole paper, read only (the staff's Preview as a student). */
export function PaperPreview({ paper, privacy }) {
  return (
    <div className="stack g16" data-testid="th-paper-preview">
      {privacy && <div className="well small"><strong>{t('th.me.seeTitle')}</strong><p>{privacy}</p></div>}
      {paper.map((s, si) => (
        <section key={s.key} className="stack g8">
          <h3 className="h5">{s.name}</h3>
          {s.items.map((q, i) => (s.kind === 'mcq'
            ? <McqItem key={i} q={q} n={i + 1} of={s.items.length} name={`pv-${si}-${i}`} disabled onPick={() => {}} />
            : q.missing ? null : <div key={i} className="th-q stack g4"><span className="xs muted">{t('th.me.question', { n: i + 1, of: s.items.length })}</span><strong>{q.title}</strong><p className="small th-pre">{q.statement}</p></div>))}
        </section>
      ))}
    </div>
  );
}

/** The start screen: the rules and what the college will see; Start (in full screen) after agreeing. */
export function StartScreen({ v, onStart, busy }) {
  const [agree, setAgree] = useState(false);
  const r = v.test.rules;
  const ph = v.test.phase;
  return (
    <div className="stack g16 th-start" data-testid="th-start">
      <div className="stack g4"><span className="xs muted">{v.test.college}</span><h1 className="h3">{v.test.name}</h1><span className="small muted">{v.test.when}</span></div>
      <div className="mcard stack g8">
        <strong>{t('th.me.rules')}</strong>
        <ul className="small stack g4 th-rules">
          <li>{t('th.me.rule.time', { n: v.test.minutes })}</li>
          <li>{t('th.me.rule.full')}</li>
          <li>{t('th.me.rule.tabs', { n: r.tabLimit })}</li>
          {r.blockCopy && <li>{t('th.me.rule.copy')}</li>}
          <li>{t('th.me.rule.one')}</li>
          <li>{t('th.me.rule.late')}</li>
        </ul>
        <span className="xs muted">{v.test.sections.map((s) => `${s.name}: ${s.count}`).join(' · ')}</span>
      </div>
      <div className="mcard stack g8" data-testid="th-privacy">
        <strong className="row g8"><IcLock size={16} /> {t('th.me.seeTitle')}</strong>
        <p className="small">{v.privacy}</p>
      </div>
      {ph === 'scheduled' && <p className="small" data-testid="th-not-open">{t('th.me.notOpen', { when: v.test.when })}</p>}
      {ph === 'closed' && <p className="small" data-testid="th-closed">{t('th.me.closedText')}</p>}
      {ph === 'open' && (
        <>
          <label className="row g8 small"><input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} data-testid="th-agree" /> {t('th.me.agree')}</label>
          <div><button type="button" className="btn btn-signal" disabled={!agree || busy} onClick={onStart} data-testid="th-begin"><IcMaximize size={16} /> {t('th.me.start')}</button></div>
        </>
      )}
    </div>
  );
}

/** Submitted: the result when the college shows it, else a note. */
export function DoneScreen({ v }) {
  const note = v.submittedBy === 'time' ? t('th.me.byTime') : v.submittedBy === 'tabs' ? t('th.me.byTabs') : t('th.me.submitted');
  return (
    <div className="stack g12 th-start" data-testid="th-done">
      <h1 className="h3">{v.test.name}</h1>
      <p className="small">{note}</p>
      {v.result ? (
        <div className="mcard stack g8" data-testid="th-my-result">
          <strong>{t('th.me.score', v.result)}</strong>
          <ul className="small stack g4">{v.result.sections.map((s) => <li key={s.name}>{s.name}: {s.score}/{s.max}</li>)}</ul>
        </div>
      ) : <p className="small muted" data-testid="th-later">{t('th.me.resultLater')}</p>}
      <div><Link to="/me" className="btn btn-outline og-btn-sm">{t('th.me.home')}</Link></div>
    </div>
  );
}

function useFull() {
  const [on, setOn] = useState(() => !!doc()?.fullscreenElement);
  useEffect(() => {
    const d = doc();
    if (!d?.addEventListener) return undefined;
    const sync = () => setOn(!!d.fullscreenElement);
    d.addEventListener('fullscreenchange', sync);
    return () => d.removeEventListener('fullscreenchange', sync);
  }, []);
  return on;
}

const askFull = async () => {
  const el = doc()?.documentElement;
  if (!el?.requestFullscreen) return false;
  try { await el.requestFullscreen(); return true; } catch { return false; }
};

/** The running test: the paper, the time left, autosave, the safeguards. */
export function Running({ v, id, onDone, send = http, full: fullProp }) {
  const fullNow = useFull();
  const full = fullProp ?? fullNow;
  const canFull = !!doc()?.documentElement?.requestFullscreen;
  const [paper, setPaper] = useState(v.paper);
  const [sec, setSec] = useState(0);
  const [idx, setIdx] = useState(0);
  const [left, setLeft] = useState(() => msLeft(v.deadline, v.now, Date.now()));
  const [warn, setWarn] = useState('');
  const [saving, setSaving] = useState('');
  const [busy, setBusy] = useState(false);
  const [ask, setAsk] = useState(false);
  const received = useRef(Date.now());
  const ended = useRef(false);
  const rules = v.test.rules;

  const finish = useCallback(async (how) => {
    if (ended.current) return;
    ended.current = true;
    try { onDone(await send(api(id, '/submit'), { method: 'POST' }), how); } catch { onDone(null, how); }
  }, [id, onDone, send]);

  const report = useCallback(async (kind) => {
    if (ended.current) return;
    try {
      const r = await send(api(id, '/event'), { method: 'POST', body: { kind } });
      if (kind === 'tab') setWarn(t('th.me.tabWarn', { n: r.honesty.tab, limit: r.tabLimit }));
      if (r.submitted) { ended.current = true; onDone(await send(api(id))); }
    } catch (e) {
      if (e?.status === 409) { ended.current = true; onDone(await send(api(id)).catch(() => null)); }
    }
  }, [id, onDone, send]);

  // the time left by the server's clock; at zero the server is asked again (it submits the test)
  useEffect(() => {
    const tick = setInterval(() => {
      const ms = msLeft(v.deadline, v.now, received.current);
      setLeft(ms);
      if (ms <= 0) { clearInterval(tick); finish('time'); }
    }, 500);
    return () => clearInterval(tick);
  }, [v.deadline, v.now, finish]);

  // leaving the tab, leaving full screen, copy / paste: reported (warnings; the limit is the server's)
  useEffect(() => {
    const d = doc();
    if (!d?.addEventListener) return undefined;
    const vis = () => { if (d.visibilityState === 'hidden') report('tab'); };
    const fs = () => { if (!d.fullscreenElement && !ended.current) report('fullscreen'); };
    const cp = (e) => { if (rules.blockCopy && !(e.target?.dataset?.testid === 'th-code')) { e.preventDefault(); setWarn(t('th.me.copyWarn')); report(e.type === 'paste' ? 'paste' : 'copy'); } };
    const menu = (e) => { if (rules.blockCopy) e.preventDefault(); };
    d.addEventListener('visibilitychange', vis);
    d.addEventListener('fullscreenchange', fs);
    d.addEventListener('copy', cp);
    d.addEventListener('paste', cp);
    d.addEventListener('cut', cp);
    d.addEventListener('contextmenu', menu);
    return () => {
      d.removeEventListener('visibilitychange', vis);
      d.removeEventListener('fullscreenchange', fs);
      d.removeEventListener('copy', cp);
      d.removeEventListener('paste', cp);
      d.removeEventListener('cut', cp);
      d.removeEventListener('contextmenu', menu);
    };
  }, [report, rules.blockCopy]);

  // the browser's own "Leave site?" prompt while the test runs
  useEffect(() => {
    if (typeof window === 'undefined') return undefined;
    const stop = (e) => { e.preventDefault(); e.returnValue = ''; return ''; };
    window.addEventListener('beforeunload', stop);
    return () => window.removeEventListener('beforeunload', stop);
  }, []);

  const pick = async (choice) => {
    setPaper((p) => p.map((s, si) => (si !== sec ? s : { ...s, items: s.items.map((q, qi) => (qi === idx ? { ...q, choice } : q)) })));
    setSaving(t('th.me.saving'));
    try {
      await send(api(id, '/answers'), { method: 'PUT', body: { section: sec, index: idx, choice } });
      setSaving(t('th.me.saved'));
    } catch (e) {
      if (e?.code === 'time_over' || e?.status === 409) { ended.current = true; onDone(await send(api(id)).catch(() => null), 'time'); }
      else setSaving('');
    }
  };
  const code = (path) => async (language, src) => {
    setBusy(true);
    try { return await send(api(id, path), { method: 'POST', body: { section: sec, index: idx, language, code: src } }); } catch (e) {
      if (e?.code === 'time_over') { ended.current = true; onDone(await send(api(id)).catch(() => null), 'time'); }
      else setWarn(e?.message || '');
      return null;
    } finally { setBusy(false); }
  };

  const s = paper[sec];
  const q = s.items[idx];
  const blocked = canFull && !full;
  return (
    <div className="stack g12 th-run" data-nocopy={rules.blockCopy ? 'true' : 'false'} data-testid="th-running" onCopy={(e) => rules.blockCopy && e.preventDefault()}>
      <div className="th-bar row between g8">
        <strong className="th-bar-name">{v.test.name}</strong>
        <span className={`th-timer ${left < 5 * 60000 ? 'low' : ''}`} role="timer" aria-label={t('th.me.timeLeft')} data-testid="th-timer"><IcClock size={16} /> {clock(left)}</span>
        <span className="xs muted" aria-live="polite" data-testid="th-saving">{saving}</span>
        <button type="button" className="btn btn-signal og-btn-sm" onClick={() => setAsk(true)} data-testid="th-submit">{t('th.me.submit')}</button>
      </div>
      {warn && <div className="well small th-warn" role="alert" data-testid="th-warn"><IcAlert size={16} /> {warn}</div>}
      {!canFull && <p className="xs muted">{t('th.me.noFull')}</p>}
      {ask && (
        <div className="th-confirm" role="alertdialog" aria-label={t('th.me.submitAsk')} data-testid="th-confirm">
          <p>{t('th.me.submitAsk')}</p>
          <div className="row g8"><button type="button" className="btn btn-signal" onClick={() => finish('student')} data-testid="th-yes">{t('th.me.submitYes')}</button><button type="button" className="btn btn-outline" onClick={() => setAsk(false)}>{t('th.me.keepGoing')}</button></div>
        </div>
      )}
      {blocked ? (
        <div className="mcard stack g8 th-cover" data-testid="th-full-cover">
          <p>{t('th.me.fullWarn')}</p>
          <div><button type="button" className="btn btn-primary" onClick={askFull} data-testid="th-back-full"><IcMaximize size={16} /> {t('th.me.backFull')}</button></div>
        </div>
      ) : (
        <>
          <div className="th-tabs" role="tablist" aria-label={v.test.name}>
            {paper.map((x, i) => <button key={x.key} type="button" role="tab" aria-selected={i === sec} className="th-tabbtn" onClick={() => { setSec(i); setIdx(0); }} data-testid={`th-sec-tab-${i}`}>{x.name} <span className="xs muted">({x.items.length})</span></button>)}
          </div>
          {q && (s.kind === 'mcq'
            ? <McqItem key={`${sec}:${idx}`} q={q} n={idx + 1} of={s.items.length} name={`q-${sec}-${idx}`} onPick={pick} />
            : q.missing ? null : <CodeItem key={`${sec}:${idx}`} p={q} n={idx + 1} of={s.items.length} busy={busy} blockPaste={rules.blockCopy} onBlocked={(k) => { setWarn(t('th.me.copyWarn')); report(k); }} onRun={code('/run')} onSubmit={code('/code')} />)}
          <div className="row g8">
            <button type="button" className="btn btn-outline og-btn-sm" disabled={idx === 0} onClick={() => setIdx(idx - 1)} data-testid="th-prev">{t('th.me.prev')}</button>
            <button type="button" className="btn btn-outline og-btn-sm" disabled={idx >= s.items.length - 1} onClick={() => setIdx(idx + 1)} data-testid="th-next">{t('th.me.next')}</button>
          </div>
        </>
      )}
    </div>
  );
}

export default function TestHallTake() {
  const { id } = useParams();
  const [v, setV] = useState(null);
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    try { setV(await http(api(id))); } catch (e) { setErr(e?.message || t('th.me.unavailable')); }
  }, [id]);
  useEffect(() => { load(); }, [load]);
  const done = useCallback((next) => {
    const d = doc();
    if (d?.fullscreenElement && d.exitFullscreen) d.exitFullscreen().catch(() => {});
    if (next) setV(next); else load();
  }, [load]);
  if (err) return <div className="th-start stack g8" role="alert"><p>{err}</p><Link to="/me">{t('th.me.home')}</Link></div>;
  if (!v) return <div className="row g12 muted" role="status" style={{ padding: 24 }}><Spinner /> Loading...</div>;
  if (v.status === 'submitted') return <DoneScreen v={v} />;
  if (v.status === 'running') return <Running key={v.startedAt} v={v} id={id} onDone={done} />;
  return (
    <StartScreen v={v} busy={busy} onStart={async () => {
      setBusy(true);
      await askFull();
      try { setV(await http(api(id, '/start'), { method: 'POST', body: { agree: true } })); } catch (e) { setErr(e?.message || ''); } finally { setBusy(false); }
    }} />
  );
}
