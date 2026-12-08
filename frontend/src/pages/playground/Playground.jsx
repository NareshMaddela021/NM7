// Code playground STEP A: /playground (and /playground/s/<token>, a shared snippet, read only). Write code in Monaco,
// press Run, see the output. Every engine is open source and served from nm7.si, loaded only when it is needed:
//   HTML / CSS / JS and React -> the sandboxed preview frame (lib/playground/preview.js, public/engines/preview)
//   JavaScript, TypeScript, Python (Pyodide), SQLite (sql.js), PostgreSQL (PGlite) -> a web worker that is thrown away
//   after each run (lib/playground/engines.js, engine-*.js)
// Signed-in people can save (with the "playground_code" consent), autosave, see versions, share a read-only link,
// fork and delete (backend app/playground/snippets.py). This page, the editor and the strings
// (src/i18n/playground.json) are their own chunks: nothing here is in the main bundle.
import { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { translate, useLang } from '../../lib/i18n';
import { LIVE, useAuth } from '../../lib/auth';
import { DEFAULT_INPUT, LANGUAGES, languageOf, starter } from '../../lib/playground/templates';
import { TIMEOUT_MS, runWorker } from '../../lib/playground/run';
import { ENGINES, PYODIDE_BASE } from '../../lib/playground/engines';
import { FRAME_SRC, SANDBOX, fromFrame, reactJob, reactLibs, webJob } from '../../lib/playground/preview';
import * as api from '../../lib/playground/api';
import PG from '../../i18n/playground.json';
import CodeEditor from './CodeEditor';
import { PAGES } from '../../content/featurePages';
import FeatureSections, { Answer, LastUpdated } from '../features/FeatureSections';
import { useLiveAbout } from '../features/featureHooks';
import OutItem from './OutItem';
import ModeNav from './ModeNav';

const Modes = lazy(() => import('./Modes')); // STEP C: /playground/<mode> (project, notebook, ...), each its own chunk
import '../../styles/playground.css';
import { PgHeader, PgMain } from './PgChrome';
import { ME_PG, usePgPath } from './pgBase';

const PREFS = 'nm7-playground-prefs';
const AUTOSAVE_MS = 1500;
const readPrefs = () => { try { return JSON.parse(localStorage.getItem(PREFS)) || {}; } catch { return {}; } };
const writePrefs = (p) => { try { localStorage.setItem(PREFS, JSON.stringify(p)); } catch { /* private mode */ } };
const asMap = (files) => Object.fromEntries(files.map((f) => [f.name, f.text]));
const newId = () => Math.random().toString(36).slice(2, 10);

/** The preview: a fresh sandboxed frame per run. It sends the job when the frame says it is ready, and passes on
 * console lines, errors and "done" (only from that frame: see preview.fromFrame). */
export function PreviewFrame({ job, onEvent, title }) {
  const frame = useRef(null);
  const ev = useRef(onEvent);
  ev.current = onEvent;
  useEffect(() => {
    if (!job) return undefined;
    const onMessage = (e) => {
      const m = fromFrame(e, frame.current?.contentWindow);
      if (!m) return;
      if (m.type === 'nm7-ready') frame.current.contentWindow.postMessage({ ...job, origin: window.location.origin }, '*');
      else ev.current?.(m);
    };
    window.addEventListener('message', onMessage);
    return () => window.removeEventListener('message', onMessage);
  }, [job]);
  if (!job) return null;
  return <iframe key={job.id} ref={frame} className="pg-frame" src={FRAME_SRC} sandbox={SANDBOX} title={title} referrerPolicy="no-referrer" data-testid="pg-frame" />;
}

export { OutItem }; // the project page reuses it

/** /playground/* (App.jsx): the snippet playground, or a STEP C mode (/playground/project, ...). One route, so the
 * main bundle doesn't grow with the modes. */
export default function Playground() {
  const { '*': sub, token } = useParams(); // Entry.jsx: s/<token> keeps the parent's splat, so check token first
  return sub && !token ? <Suspense fallback={null}><Modes /></Suspense> : <SnippetPlayground />;
}

function SnippetPlayground() {
  const pg = usePgPath();
  const inMe = pg('') === ME_PG; // inside the dashboard: no "About the playground" page text under the editor
  const [t0, lang] = useLang();
  const t = useCallback((k, v) => translate(lang, k, v, PG), [lang]);
  const { token } = useParams();
  const [search, setSearch] = useSearchParams();
  const sid = search.get('id');
  const navigate = useNavigate();
  const { user } = useAuth();
  const canSave = LIVE && !!user;

  const [language, setLanguage] = useState('web');
  const [files, setFiles] = useState(() => starter('web'));
  const [active, setActive] = useState('index.html');
  const [docKey, setDocKey] = useState(0);
  const [stdin, setStdin] = useState('');
  const [out, setOut] = useState([]);
  const [result, setResult] = useState(null);
  const [running, setRunning] = useState(false);
  const [phase, setPhase] = useState(''); // 'starting': Python / SQLite / PostgreSQL is loading
  const [loadingPkgs, setLoadingPkgs] = useState(null); // Python packages being loaded: ['NumPy', 'scikit-learn']
  const [job, setJob] = useState(null);
  const [prefs, setPrefs] = useState(readPrefs);
  const [full, setFull] = useState(false);
  const [title, setTitle] = useState('');
  const [snip, setSnip] = useState(null);
  const [shared, setShared] = useState(null); // a shared snippet (read only)
  const [missing, setMissing] = useState('');
  const [saveState, setSaveState] = useState('');
  const [consent, setConsent] = useState(null);
  const [ticked, setTicked] = useState(false);
  const [mine, setMine] = useState(null);
  const [panel, setPanel] = useState('');
  const [copied, setCopied] = useState(false);
  const editor = useRef(null);
  const box = useRef(null);
  const stopRef = useRef(null);
  const runStart = useRef(0);
  const runningRef = useRef(false);
  const dirty = useRef(false);
  const readOnly = !!shared;
  const dark = prefs.dark ?? false;
  const fontSize = prefs.fontSize ?? 14;
  const engine = languageOf(language)?.engine;

  const setPref = (k, v) => setPrefs((p) => { const n = { ...p, [k]: v }; writePrefs(n); return n; });

  /** Shows a set of files in the editor (a template, a saved snippet, a version). */
  const load = useCallback((lng, fs, opts = {}) => {
    setLanguage(lng);
    setFiles(fs);
    setActive(fs[0]?.name || '');
    setDocKey((k) => k + 1);
    setOut([]);
    setResult(null);
    setJob(null);
    if (opts.stdin !== undefined) setStdin(opts.stdin);
    dirty.current = false;
  }, []);

  // a shared link (/playground/s/<token>), or one of my snippets (?id=)
  useEffect(() => {
    let dead = false;
    setMissing('');
    if (token) {
      api.sharedSnippet(token).then((s) => {
        if (dead) return;
        setShared(s);
        setSnip(null);
        setTitle(s.title);
        load(s.language, s.files, { stdin: '' });
      }, () => { if (!dead) setMissing(t('pg.sharedMissing')); });
    } else if (sid && canSave) {
      api.getSnippet(sid).then((s) => {
        if (dead) return;
        setShared(null);
        setSnip(s);
        setTitle(s.title);
        load(s.language, s.files, { stdin: '' });
      }, () => { if (!dead) setMissing(t('pg.notFound')); });
    } else {
      setShared(null);
    }
    return () => { dead = true; };
  }, [token, sid, canSave]); // eslint-disable-line react-hooks/exhaustive-deps

  // my saved list and the consent text
  const refreshMine = useCallback(() => {
    if (!canSave) return;
    api.listSnippets().then((r) => { setMine(r.items); setConsent(r.consent); }, () => {});
  }, [canSave]);
  useEffect(refreshMine, [refreshMine]);

  // full screen (the browser's, else a CSS one)
  useEffect(() => {
    const f = () => setFull(!!document.fullscreenElement);
    document.addEventListener('fullscreenchange', f);
    return () => document.removeEventListener('fullscreenchange', f);
  }, []);
  const toggleFull = () => {
    if (document.fullscreenElement) document.exitFullscreen?.();
    else if (box.current?.requestFullscreen) box.current.requestFullscreen().catch(() => setFull((x) => !x));
    else setFull((x) => !x);
  };

  const onEdit = useCallback((name, text) => {
    dirty.current = true;
    setFiles((fs) => fs.map((f) => (f.name === name ? { ...f, text } : f)));
  }, []);

  // autosave: a saved snippet of mine, 1.5 s after typing stops (no new version)
  useEffect(() => {
    if (!snip || readOnly || !canSave || !dirty.current) return undefined;
    const tm = setTimeout(() => {
      setSaveState('saving');
      api.saveSnippet(snip.id, { title, files, snapshot: false }).then(
        (s) => { setSnip(s); setSaveState('autosaved'); dirty.current = false; },
        () => setSaveState('failed'),
      );
    }, AUTOSAVE_MS);
    return () => clearTimeout(tm);
  }, [files, title]); // eslint-disable-line react-hooks/exhaustive-deps

  const pickLanguage = (lng) => {
    if (lng === language && !snip && !shared) return;
    stop();
    setSnip(null);
    setShared(null);
    setTitle('');
    if (token) navigate(pg(''));
    else if (sid) setSearch({}, { replace: true });
    load(lng, starter(lng), { stdin: DEFAULT_INPUT[lng] || '' });
  };

  const reset = () => {
    if (!window.confirm(t('pg.resetConfirm'))) return;
    dirty.current = true;
    const fs = starter(language);
    setFiles(fs);
    setActive(fs[0].name);
    setDocKey((k) => k + 1);
  };

  // --- running ---------------------------------------------------------------------------------------------------
  const add = (stream, text) => setOut((o) => [...o, { stream, text }]);
  const addItem = (m) => setOut((o) => [...o, m.kind ? m : { stream: m.stream, text: m.text }]);
  const finish = (r) => {
    runningRef.current = false;
    setRunning(false);
    setPhase('');
    setLoadingPkgs(null);
    stopRef.current = null;
    setResult(r);
  };
  function stop() {
    if (stopRef.current) stopRef.current();
    else if (runningRef.current) { setJob(null); finish({ status: 'stopped', ms: Math.round(performance.now() - runStart.current) }); }
  }

  const onFrame = useCallback((m) => {
    if (m.type === 'nm7-console') add(m.level === 'log' ? 'stdout' : 'stderr', m.text);
    else if (m.type === 'nm7-error') add('stderr', m.text);
    else if (m.type === 'nm7-done' && runningRef.current) finish({ status: 'ok', ms: Math.round(performance.now() - runStart.current) });
  }, []);

  const run = async () => {
    if (running) return;
    setOut([]);
    setResult(null);
    setRunning(true);
    setPhase('');
    setLoadingPkgs(null);
    runningRef.current = true;
    runStart.current = performance.now();
    const fm = asMap(files);
    try {
      if (language === 'web') {
        setJob(webJob(fm, newId()));
      } else if (language === 'react') {
        const [{ fromJsx }, libs] = await Promise.all([import('../../lib/playground/transpile'), reactLibs()]);
        let code;
        try { code = fromJsx(fm['App.jsx'] || ''); } catch (e) { finish({ status: 'error', error: String(e.message || e), ms: 0 }); return; }
        setJob(reactJob(code, libs, fm['style.css'], newId()));
      } else {
        const eng = ENGINES[language];
        let code = fm[eng.file] || '';
        if (eng.ts) {
          const { fromTypeScript } = await import('../../lib/playground/transpile');
          const typeErrors = editor.current?.errors('main.ts') || [];
          if (typeErrors.length) add('stderr', [t('pg.typeErrors'), ...typeErrors].join('\n'));
          try { code = fromTypeScript(fm['main.ts'] || ''); } catch (e) { finish({ status: 'error', error: String(e.message || e), ms: 0 }); return; }
        }
        if (eng.loadTimeoutMs) setPhase('starting');
        const r = runWorker(eng.make, { code, stdin: eng.stdin ? stdin : '', base: PYODIDE_BASE },
          { timeoutMs: eng.timeoutMs, loadTimeoutMs: eng.loadTimeoutMs, onOut: addItem, onReady: () => { setPhase(''); setLoadingPkgs(null); }, onLoading: setLoadingPkgs });
        stopRef.current = r.stop;
        finish(await r.done);
      }
    } catch {
      finish({ status: 'error', error: t('pg.engineFailed', { name: languageOf(language)?.label || language }), ms: 0 });
    }
  };

  // --- saving ----------------------------------------------------------------------------------------------------
  const save = async () => {
    if (!canSave || readOnly) return;
    if (!snip && !consent?.granted && !ticked) { setSaveState('consent'); return; }
    setSaveState('saving');
    try {
      if (snip) {
        setSnip(await api.saveSnippet(snip.id, { title, files, snapshot: true }));
      } else {
        const s = await api.createSnippet({ title, language, files, consent: ticked });
        setSnip(s);
        setTitle(s.title);
        setSearch({ id: s.id }, { replace: true });
        setConsent((c) => (c ? { ...c, granted: true } : c));
      }
      dirty.current = false;
      setSaveState('saved');
      refreshMine();
    } catch {
      setSaveState('failed');
    }
  };

  const fork = async () => {
    if (!canSave) { navigate(`/login?next=${encodeURIComponent(window.location.pathname)}`); return; }
    if (!consent?.granted && !ticked) { setSaveState('consent'); return; }
    try {
      const s = await api.forkSnippet({ token, consent: ticked });
      setConsent((c) => (c ? { ...c, granted: true } : c));
      navigate(pg(`?id=${encodeURIComponent(s.id)}`));
      refreshMine();
    } catch {
      setSaveState('failed');
    }
  };

  const openVersion = async (n) => {
    const v = await api.getVersion(snip.id, n).catch(() => null);
    if (!v) return;
    load(language, v.files);
    dirty.current = true; // autosave keeps it as the current code; Save keeps it as a new version
    setPanel('');
  };

  const toggleShare = async (on) => {
    const s = await api.shareSnippet(snip.id, on).catch(() => null);
    if (s) { setSnip(s); setCopied(false); refreshMine(); }
  };
  const copyLink = () => navigator.clipboard?.writeText(api.shareLink(snip.shareToken)).then(() => setCopied(true), () => {});

  const remove = async (id) => {
    if (!window.confirm(t('pg.deleteConfirm'))) return;
    await api.deleteSnippet(id).catch(() => null);
    if (snip?.id === id) { setSnip(null); setTitle(''); setSearch({}, { replace: true }); }
    refreshMine();
  };

  const outItems = useMemo(() => out.filter((l) => l.kind || l.stream === 'stdout'), [out]);
  const errLines = useMemo(() => out.filter((l) => l.stream === 'stderr'), [out]);
  const engineName = ENGINES[language]?.name || languageOf(language)?.label || language;
  const status = result && (result.status === 'timeout' ? t('pg.timeout', { s: (ENGINES[language]?.timeoutMs || TIMEOUT_MS) / 1000 })
    : result.status === 'loadfail' ? t('pg.engineFailed', { name: engineName })
    : result.status === 'stopped' ? t('pg.stopped') : t('pg.time', { ms: result.ms }));
  const saveText = { saving: t('pg.saving'), saved: t('pg.saved'), autosaved: t('pg.autosaved'), failed: t('pg.saveFailed'), consent: t('pg.consentNeeded') }[saveState] || '';
  const fmtWhen = (ms) => new Date(ms).toLocaleString(lang === 'en' ? 'en-IN' : `${lang}-IN`, { dateStyle: 'medium', timeStyle: 'short' });

  return (
    <>
      <PgHeader t0={t0} lang={lang} />
      <PgMain id="main" className="pg-page" data-testid="playground">
        <div ref={box} className={`pg-shell${full ? ' pg-full' : ''}${dark ? ' pg-dark' : ''}`}>
          <div className="pg-top row g12">
            <div className="stack g4 pg-head">
              <h1 className="pg-title">{t('pg.title')}</h1>
              {!full && <p className="muted xs pg-intro">{t('pg.intro')} <Link to={pg('/interview')} data-testid="pg-mock">{t('pg.mock')}</Link></p>}
              {!full && !readOnly && <ModeNav lang={lang} />}
            </div>
            <label className="pg-field">
              <span className="xs muted">{t('pg.language')}</span>
              <select className="input pg-select" value={language} onChange={(e) => pickLanguage(e.target.value)} data-testid="pg-language">
                {LANGUAGES.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
              </select>
            </label>
            <div className="row g8 pg-actions">
              {running
                ? <button type="button" className="btn btn-outline" onClick={stop} data-testid="pg-stop">{t('pg.stop')}</button>
                : <button type="button" className="btn btn-ink" onClick={run} data-testid="pg-run">{t('pg.run')}</button>}
              <button type="button" className="btn btn-ghost" onClick={toggleFull} aria-pressed={full}>{full ? t('pg.exitFullscreen') : t('pg.fullscreen')}</button>
            </div>
          </div>

          {missing && <p className="error" role="alert" data-testid="pg-missing">{missing}</p>}
          {readOnly && (
            <div className="pg-banner row g8" data-testid="pg-readonly">
              <span>{t('pg.readOnly')}</span>
              {canSave && !consent?.granted && <label className="row g4 xs"><input type="checkbox" checked={ticked} onChange={(e) => setTicked(e.target.checked)} />{t('pg.consent')}</label>}
              <button type="button" className="btn btn-outline" onClick={fork} data-testid="pg-fork">{t('pg.fork')}</button>
            </div>
          )}

          <div className="pg-tools row g8">
            <div className="row g4 pg-tabs" role="tablist" aria-label={t('pg.files')}>
              {files.map((f) => (
                <button key={f.name} type="button" role="tab" aria-selected={f.name === active} className={`pg-tab${f.name === active ? ' on' : ''}`} onClick={() => setActive(f.name)}>{f.name}</button>
              ))}
            </div>
            <div className="row g4 pg-editbar">
              <button type="button" className="btn btn-ghost pg-small" onClick={() => editor.current?.format()} disabled={readOnly}>{t('pg.format')}</button>
              <button type="button" className="btn btn-ghost pg-small" onClick={() => editor.current?.find()}>{t('pg.find')}</button>
              <button type="button" className="btn btn-ghost pg-small" onClick={() => editor.current?.replace()} disabled={readOnly}>{t('pg.replace')}</button>
              <button type="button" className="btn btn-ghost pg-small" onClick={() => setPref('dark', !dark)} aria-pressed={dark}>{dark ? t('pg.light') : t('pg.dark')}</button>
              <label className="row g4 xs">{t('pg.fontSize')}
                <select className="input pg-select pg-small" value={fontSize} onChange={(e) => setPref('fontSize', Number(e.target.value))}>
                  {[12, 13, 14, 16, 18, 20].map((n) => <option key={n} value={n}>{n}</option>)}
                </select>
              </label>
              {!readOnly && <button type="button" className="btn btn-ghost pg-small" onClick={reset} data-testid="pg-reset">{t('pg.reset')}</button>}
            </div>
          </div>

          <div className="pg-body">
            <CodeEditor ref={editor} files={files} active={active} onChange={onEdit} dark={dark} fontSize={fontSize} readOnly={readOnly}
              docKey={docKey} label={t('pg.title')} loadingText={t('pg.loadingEditor')} failedText={t('pg.editorFailed')} />
            <div className="pg-side stack g8">
              {engine === 'frame' ? (
                <section className="pg-pane pg-preview-pane" aria-label={t('pg.preview')}>
                  <h2 className="pg-pane-title">{t('pg.preview')}</h2>
                  <PreviewFrame job={job} onEvent={onFrame} title={t('pg.preview')} />
                </section>
              ) : ENGINES[language]?.stdin && (
                <label className="pg-pane stack g4">
                  <span className="pg-pane-title">{t('pg.input')} <span className="xs muted">{t('pg.inputHint')}</span></span>
                  <textarea className="input pg-stdin" rows={3} value={stdin} onChange={(e) => setStdin(e.target.value)} data-testid="pg-stdin" spellCheck={false} />
                </label>
              )}
              <section className="pg-pane" aria-label={engine === 'frame' ? t('pg.console') : t('pg.output')}>
                <h2 className="pg-pane-title">{engine === 'frame' ? t('pg.console') : t('pg.output')}</h2>
                <div className="pg-out" data-testid="pg-out" aria-live="polite">
                  {outItems.length ? outItems.map((l, i) => <OutItem key={i} item={l} n={i + 1} t={t} />)
                    : (phase === 'starting' ? (loadingPkgs?.length ? t('pg.loadingPackages', { names: loadingPkgs.join(', ') }) : t('pg.starting', { name: engineName })) : running ? t('pg.running') : result ? t('pg.nothing') : t('pg.noOutput'))}
                </div>
              </section>
              {(errLines.length > 0 || result?.error) && (
                <section className="pg-pane" aria-label={t('pg.errors')}>
                  <h2 className="pg-pane-title">{t('pg.errors')}</h2>
                  <pre className="pg-out pg-err" data-testid="pg-err">{[...errLines.map((l) => l.text), result?.error].filter(Boolean).join('\n')}</pre>
                </section>
              )}
              {status && <p className="xs muted" data-testid="pg-status" role="status">{status}</p>}
            </div>
          </div>

          <div className="pg-save row g8">
            {canSave && !readOnly && (
              <>
                <label className="pg-field">
                  <span className="xs muted">{t('pg.titleLabel')}</span>
                  <input className="input" value={title} maxLength={80} onChange={(e) => { dirty.current = true; setTitle(e.target.value); }} data-testid="pg-title" />
                </label>
                {!snip && consent && !consent.granted && (
                  <label className="row g4 xs pg-consent" title={consent.text}>
                    <input type="checkbox" checked={ticked} onChange={(e) => setTicked(e.target.checked)} data-testid="pg-consent" />
                    <span><strong>{t('pg.consent')}</strong>. {consent.text}</span>
                  </label>
                )}
                <button type="button" className="btn btn-ink" onClick={save} data-testid="pg-save">{t('pg.save')}</button>
                {snip && <button type="button" className="btn btn-outline" onClick={() => setPanel(panel === 'versions' ? '' : 'versions')}>{t('pg.versions')}</button>}
                {snip && <button type="button" className="btn btn-outline" onClick={() => setPanel(panel === 'share' ? '' : 'share')}>{t('pg.share')}</button>}
                <button type="button" className="btn btn-outline" onClick={() => setPanel(panel === 'mine' ? '' : 'mine')}>{t('pg.mine')}</button>
              </>
            )}
            {!user && LIVE && <Link className="btn btn-outline" to={`/login?next=${encodeURIComponent('/playground')}`}>{t('pg.signIn')}</Link>}
            {!LIVE && <span className="xs muted">{t('pg.demo')}</span>}
            {saveText && <span className={`xs ${saveState === 'failed' || saveState === 'consent' ? 'error' : 'muted'}`} role="status" data-testid="pg-save-state">{saveText}</span>}
          </div>

          {panel === 'versions' && snip && (
            <section className="card-sm stack g8 pg-panel" aria-label={t('pg.versions')}>
              <p className="xs muted">{t('pg.versionsNote')}</p>
              {snip.versions.map((v) => (
                <div key={v.n} className="row g8"><span>{t('pg.version', { n: v.n, when: fmtWhen(v.at) })}</span><button type="button" className="btn btn-ghost pg-small" onClick={() => openVersion(v.n)}>{t('pg.restore')}</button></div>
              ))}
            </section>
          )}
          {panel === 'share' && snip && (
            <section className="card-sm stack g8 pg-panel" aria-label={t('pg.share')}>
              <p className="xs">{t('pg.shareText')}</p>
              {snip.shareToken ? (
                <div className="row g8">
                  <input className="input pg-link" readOnly value={api.shareLink(snip.shareToken)} aria-label={t('pg.share')} data-testid="pg-link" />
                  <button type="button" className="btn btn-outline pg-small" onClick={copyLink}>{copied ? t('pg.copied') : t('pg.copy')}</button>
                  <button type="button" className="btn btn-ghost pg-small" onClick={() => toggleShare(false)}>{t('pg.shareOff')}</button>
                </div>
              ) : <button type="button" className="btn btn-outline" onClick={() => toggleShare(true)} data-testid="pg-share-on">{t('pg.shareMake')}</button>}
            </section>
          )}
          {panel === 'mine' && (
            <section className="card-sm stack g8 pg-panel" aria-label={t('pg.mine')}>
              <div className="row g8"><button type="button" className="btn btn-outline pg-small" onClick={() => { setPanel(''); pickLanguage(language); }}>{t('pg.new')}</button></div>
              {mine?.length ? mine.map((s) => (
                <div key={s.id} className="row g8">
                  <Link to={pg(`?id=${encodeURIComponent(s.id)}`)} onClick={() => setPanel('')}>{s.title}</Link>
                  <span className="xs muted">{languageOf(s.language)?.label || s.language} · {fmtWhen(s.updatedAt)}</span>
                  <button type="button" className="btn btn-ghost pg-small" onClick={() => remove(s.id)}>{t('pg.delete')}</button>
                </div>
              )) : <p className="xs muted">{t('pg.none')}</p>}
            </section>
          )}

          {!full && <p className="xs muted pg-foot">{t('pg.privacy')} <Link to="/privacy">{t('pg.privacyLink')}</Link></p>}
        </div>
        {!full && !token && !inMe && <PlaygroundAbout />}
      </PgMain>
    </>
  );
}

/** Round G2: what the playground is, how it works, safety and questions, under the editor (words in
 * src/content/featurePages.js, the same as /llms-full.txt). English only, like the other official pages. */
function PlaygroundAbout() {
  const live = useLiveAbout().data?.live || null;
  return (
    <section className="stack g24 pg-about" lang="en" aria-labelledby="pg-about-h" style={{ maxWidth: 760, margin: '40px auto 24px' }} data-testid="pg-about">
      <div className="stack g8">
        <LastUpdated />
        <h2 id="pg-about-h" style={{ fontSize: 24 }}>About the Nm7 code playground</h2>
        <Answer page={PAGES.playground} />
      </div>
      <FeatureSections page={PAGES.playground} live={live} />
    </section>
  );
}
