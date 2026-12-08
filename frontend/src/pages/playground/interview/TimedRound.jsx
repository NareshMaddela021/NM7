// Code playground STEP D: one timed coding round (/playground/round/:id): a mock interview, a company coding test, a
// college practice set or a drive-day round. Monaco (the playground's editor), the server's timer, Run (the VISIBLE
// samples in Nm7's sandbox), a practice run in the browser for Python, and Submit (the hidden tests run on the server;
// the browser's number is sent as a hint and never used). Hints are off. The code is saved as you type; when the time
// is up the server sends the last saved code itself. With the "Coding replay" consent the editor's typing is recorded
// (only the editor). Strings: src/i18n/rounds.json (this page's own chunk).
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { translate, useLang } from '../../../lib/i18n';
import * as R from '../../../lib/playground/rounds';
import { runWorker } from '../../../lib/playground/run';
import { ENGINES, PYODIDE_BASE } from '../../../lib/playground/engines';
import { createRecorder } from '../../me/trust/codeLib';
import RD from '../../../i18n/rounds.json';
import CodeEditor from '../CodeEditor';
import '../../../styles/playground.css';
import '../../../styles/rounds.css';
import { PgHeader, PgMain } from '../PgChrome';
import { usePgPath } from '../pgBase';

function Results({ results, t }) {
  return (
    <ul className="rd-results" data-testid="rd-results">
      {results.map((r) => (
        <li key={r.name} className={r.passed ? 'rd-ok' : 'rd-bad'}>
          <strong>{r.passed ? t('rd.passed') : t('rd.failed')}: {r.name}</strong>
          {!r.passed && (
            <div className="rd-io">
              <span className="xs muted">{t('rd.yourOutput')}</span><pre className="pg-out">{r.stdout || r.stderr || t('rd.nothing')}</pre>
              <span className="xs muted">{t('rd.expected')}</span><pre className="pg-out">{r.expected}</pre>
            </div>
          )}
        </li>
      ))}
    </ul>
  );
}

/** The self-review report of a mock interview and the person's own notes. */
export function Report({ round, t, onSaved }) {
  const rep = round.report;
  const [form, setForm] = useState({ wentWell: rep.self?.wentWell || '', improve: rep.self?.improve || '', rating: rep.self?.rating || 3 });
  const [msg, setMsg] = useState('');
  const save = async () => {
    try { onSaved(await R.saveReview(round.id, form)); setMsg(t('rd.notesSaved')); } catch (e) { setMsg(e.message); }
  };
  const mins = (ms) => Math.round(ms / 60000);
  return (
    <section className="pg-pane stack g8" aria-label={t('rd.report')} data-testid="rd-report">
      <h2 className="pg-pane-title">{t('rd.report')}</h2>
      <ul className="small rd-list">
        <li>{t('rd.line', { passed: rep.passed, total: rep.total })} ({rep.score}/100)</li>
        <li>{t('rd.timeUsed', { used: mins(rep.usedMs), limit: mins(rep.limitMs) })}{rep.timedOut ? ` · ${t('rd.timedOut')}` : ''}</li>
        <li>{t('rd.runsUsed', { n: rep.runs })}</li>
        <li>{t('rd.typing', { typed: rep.typed, pasted: rep.pasted })}</li>
        {rep.failingSamples.length > 0 && <li>{t('rd.failingSamples', { names: rep.failingSamples.join(', ') })}</li>}
      </ul>
      <p className="xs muted">{t('rd.reportNote')}</p>
      <label className="pg-field small">{t('rd.wentWell')}<textarea className="input" rows={2} maxLength={1000} value={form.wentWell} onChange={(e) => setForm({ ...form, wentWell: e.target.value })} /></label>
      <label className="pg-field small">{t('rd.improve')}<textarea className="input" rows={2} maxLength={1000} value={form.improve} onChange={(e) => setForm({ ...form, improve: e.target.value })} /></label>
      <label className="pg-field small">{t('rd.rating')}
        <select className="input pg-select" value={form.rating} onChange={(e) => setForm({ ...form, rating: Number(e.target.value) })}>
          {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n}</option>)}
        </select>
      </label>
      <div className="row g8"><button type="button" className="btn btn-outline" onClick={save} data-testid="rd-save-notes">{t('rd.saveNotes')}</button><span className="xs muted" aria-live="polite">{msg}</span></div>
    </section>
  );
}

export default function TimedRound() {
  const pg = usePgPath();
  const { id } = useParams();
  const [t0, lang] = useLang();
  const t = useCallback((k, v) => translate(lang, k, v, RD), [lang]);
  const [round, setRound] = useState(null);
  const [fetchedAt, setFetchedAt] = useState(0);
  const [err, setErr] = useState('');
  const [language, setLanguage] = useState('');
  const [code, setCode] = useState('');
  const [docKey, setDocKey] = useState(0);
  const [results, setResults] = useState(null);
  const [runsLeft, setRunsLeft] = useState(0);
  const [busy, setBusy] = useState('');
  const [msg, setMsg] = useState('');
  const [saved, setSaved] = useState('');
  const [left, setLeft] = useState(0);
  const [practice, setPractice] = useState(null);
  const rec = useRef(null);
  const pasting = useRef(false);
  const blurs = useRef({ n: 0, ms: 0, at: 0 });
  const codeRef = useRef('');

  const take = useCallback((r) => { const at = Date.now(); setRound(r); setFetchedAt(at); setRunsLeft(r.runsLeft); setLeft(R.leftMs(r, at)); }, []);

  useEffect(() => {
    let dead = false;
    R.getRound(id).then((r) => {
      if (dead) return;
      take(r);
      const first = r.draft?.language || r.languages[0]?.key;
      const text = r.draft?.source ?? r.languages.find((l) => l.key === first)?.starter ?? '';
      setLanguage(first); setCode(text); codeRef.current = text; setDocKey((k) => k + 1);
      rec.current = createRecorder(text, first, { keep: !!r.consent?.given, maxEvents: r.replayMax?.events, maxBytes: r.replayMax?.bytes });
    }, (e) => { if (!dead) setErr(e.message); });
    return () => { dead = true; };
  }, [id, take]);

  const done = !!round?.submission;
  // the server's clock, shown every second; at zero the server sends the last saved code (we ask it to)
  useEffect(() => {
    if (!round || done) return undefined;
    const tick = () => {
      const l = R.leftMs(round, fetchedAt);
      setLeft(l);
      if (l <= 0) R.getRound(id).then(take, () => {});
    };
    tick();
    const iv = setInterval(tick, 1000);
    return () => clearInterval(iv);
  }, [round, fetchedAt, done, id, take]);

  // saved as they type (2 s after the last key)
  useEffect(() => {
    if (!round || done || !language) return undefined;
    const iv = setTimeout(() => { R.saveDraft(id, language, code).then(() => setSaved(t('rd.saved')), (e) => setSaved(e.code === 'time_up' ? t('rd.timeUp') : t('rd.notSaved'))); }, 2000);
    return () => clearTimeout(iv);
  }, [code, language, id, round, done, t]);

  // a queued submission: ask again every 15 s
  useEffect(() => {
    const st = round?.submission?.status;
    if (st !== 'queued' && st !== 'running') return undefined;
    const iv = setInterval(() => R.getRound(id).then(take, () => {}), 15_000);
    return () => clearInterval(iv);
  }, [round?.submission?.status, id, take]);

  const onChange = (_name, next) => { rec.current?.edit(codeRef.current, next, pasting.current); pasting.current = false; codeRef.current = next; setCode(next); setSaved(''); };
  const pick = (k) => {
    if (k === language) return;
    const starter = round.languages.find((l) => l.key === language)?.starter;
    if (code !== starter && !window.confirm(t('rd.switchConfirm'))) return;
    const s = round.languages.find((l) => l.key === k)?.starter || '';
    setLanguage(k); setCode(s); codeRef.current = s; setDocKey((n) => n + 1); setResults(null); setPractice(null);
    rec.current?.set(s, k);
  };
  const run = async () => {
    setBusy('run'); setMsg('');
    try { const r = await R.runSamples(id, language, code); setResults(r.results); setRunsLeft(r.runsLeft); } catch (e) { setMsg(e.message); } finally { setBusy(''); }
  };
  const runHere = async () => {
    const eng = ENGINES[language];
    if (!eng) return;
    setBusy('here'); setMsg('');
    const out = [];
    for (const s of round.samples) {
      const lines = [];
      const r = runWorker(eng.make, { code, stdin: s.stdin, base: PYODIDE_BASE }, { timeoutMs: eng.timeoutMs, loadTimeoutMs: eng.loadTimeoutMs, onOut: (x) => { if (x.stream === 'stdout') lines.push(x.text); } });
      const res = await r.done;
      const stdout = lines.join('\n');
      out.push({ name: s.name, passed: res.status === 'ok' && R.sameOutput(stdout, s.expected), stdout, stderr: res.error || '', expected: s.expected });
    }
    setPractice(out); setBusy('');
  };
  const submit = async () => {
    if (!window.confirm(t('rd.submitConfirm'))) return;
    setBusy('submit'); setMsg('');
    try {
      const body = { language, source: code, stats: rec.current?.counters() || {}, blurs: blurs.current.n, blurMs: blurs.current.ms };
      const data = rec.current?.data();
      if (data) body.replay = data;
      const hint = R.practiceScore(practice);
      if (hint !== null) body.clientScore = hint; // a hint only: the server's hidden tests decide
      take(await R.submitRound(id, body));
    } catch (e) { setMsg(e.message); } finally { setBusy(''); }
  };
  const onBlur = () => { rec.current?.mark('b'); blurs.current.n += 1; blurs.current.at = Date.now(); };
  const onFocus = () => { rec.current?.mark('f'); if (blurs.current.at) blurs.current.ms += Date.now() - blurs.current.at; blurs.current.at = 0; };

  const sub = round?.submission;
  return (
    <>
      <PgHeader t0={t0} lang={lang} />
      <PgMain className="pg-page stack g12" data-testid="rd-page">
        <p className="small"><Link to={pg('/interview')}>{t('rd.back')}</Link> · <Link to={pg('/tests')}>{t('rd.testsTitle')}</Link></p>
        {err && <p className="error" role="alert">{err}</p>}
        {!round && !err && <p className="muted" role="status">{t('rd.loading')}</p>}
        {round && (
          <>
            <div className="row g12 pg-top">
              <div className="pg-head">
                <h1 className="pg-title">{round.title}</h1>
                <p className="small muted pg-intro">{t(`rd.kind.${round.kind}`)}{round.label ? ` · ${round.label}` : ''} · {t('rd.hintsOff')}</p>
              </div>
              {!done && <div role="timer" aria-label={t('rd.timeLeft')} className={`rd-clock${left < 5 * 60_000 ? ' rd-low' : ''}`} data-testid="rd-clock">{R.clock(left)}</div>}
            </div>
            <section className="pg-pane"><pre className="rd-statement small">{round.statement}</pre></section>
            <details className="pg-pane small" open>
              <summary className="rd-summary">{t('rd.samples', { n: round.samples.length, hidden: round.hiddenCount })}</summary>
              {round.samples.map((s) => (
                <div key={s.name} className="rd-io"><strong className="xs">{s.name}</strong><span className="xs muted">{t('rd.input')}</span><pre className="pg-out">{s.stdin}</pre><span className="xs muted">{t('rd.expected')}</span><pre className="pg-out">{s.expected}</pre></div>
              ))}
            </details>
            {sub ? (
              <section className="pg-pane stack g8" role="status" data-testid="rd-result">
                <strong>{sub.status === 'done' ? t('rd.line', { passed: sub.passed, total: sub.total }) : t('rd.waiting')}</strong>
                {sub.timedOut && <span className="small">{t('rd.timedOutNote')}</span>}
                {sub.note && <span className="small">{sub.note}</span>}
                {sub.status === 'done' && sub.failingSamples.length > 0 && <span className="small">{t('rd.failingSamples', { names: sub.failingSamples.join(', ') })}</span>}
              </section>
            ) : (
              <>
                <div className="row g8 pg-actions">
                  <label className="pg-field small">{t('rd.language')}
                    <select className="input pg-select" value={language} onChange={(e) => pick(e.target.value)} data-testid="rd-lang">
                      {round.languages.map((l) => <option key={l.key} value={l.key}>{l.label}</option>)}
                    </select>
                  </label>
                  <span className="xs muted" aria-live="polite">{saved}</span>
                </div>
                <span className="xs muted">{round.consent?.given ? t('rd.recording', { title: round.consent.title }) : t('rd.notRecording')}</span>
                <div onPasteCapture={() => { pasting.current = true; }} onBlurCapture={onBlur} onFocusCapture={onFocus}>
                  <CodeEditor files={[{ name: R.FILE[language] || 'main.txt', text: code }]} active={R.FILE[language] || 'main.txt'} onChange={onChange}
                    dark={false} fontSize={14} readOnly={left <= 0} docKey={`${docKey}`} label={t('rd.editor')} loadingText={t('rd.editorLoading')} failedText={t('rd.editorFailed')} />
                </div>
                {practice && <><p className="small">{t('rd.practiceNote')}</p><Results results={practice} t={t} /></>}
                {results && <Results results={results} t={t} />}
                {msg && <p className="error" role="alert">{msg}</p>}
                {left <= 0 && <p className="small" role="alert">{t('rd.timeUp')}</p>}
                <div className="row g8 pg-actions">
                  <button type="button" className="btn btn-outline" disabled={!!busy || runsLeft <= 0 || left <= 0} onClick={run} data-testid="rd-run">{busy === 'run' ? t('rd.running') : t('rd.run')}</button>
                  {R.BROWSER.has(language) && <button type="button" className="btn btn-ghost" disabled={!!busy} onClick={runHere} data-testid="rd-run-here">{busy === 'here' ? t('rd.running') : t('rd.runHere')}</button>}
                  <button type="button" className="btn btn-signal" disabled={!!busy || !code.trim()} onClick={submit} data-testid="rd-submit">{busy === 'submit' ? t('rd.checking') : t('rd.submit')}</button>
                  <span className="xs muted">{t('rd.limits', { n: runsLeft, s: round.limits.cpuS, mb: round.limits.memoryMb })}</span>
                </div>
              </>
            )}
            {round.report && <Report round={round} t={t} onSaved={take} />}
          </>
        )}
      </PgMain>
    </>
  );
}
