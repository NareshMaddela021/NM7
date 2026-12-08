// Code playground STEP C: project mode, /playground/project (?id= one of my projects) and /playground/p/<pub> (a
// published project, read only). A file tree with folders (new, rename, delete, upload / download as ZIP), the
// project's own test cases (hidden ones are never sent to visitors; their code is checked on the server's sandbox),
// and publishing on the Nm7 profile (its own consent; unpublish any time).
// The code runs in the same engines as a snippet (lib/playground/project/bundle.js makes one job from the files):
// nothing new runs code. This page is its own lazy chunk; ZIP (fflate) and Sucrase load only when used.
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { useLang } from '../../../lib/i18n';
import { LIVE, useAuth } from '../../../lib/auth';
import { runWorker } from '../../../lib/playground/run';
import { ENGINES, PYODIDE_BASE } from '../../../lib/playground/engines';
import { add, remove, rename, starterProject, ENTRY } from '../../../lib/playground/project/tree';
import { bundleJs, bundlePython, bundleWeb } from '../../../lib/playground/project/bundle';
import { jsTests, plainLines, pyTests, readResults } from '../../../lib/playground/project/testrun';
import * as api from '../../../lib/playground/project/api';
import PG from '../../../i18n/playground.json';
import CodeEditor from '../CodeEditor';
import ModeNav, { learnT } from '../ModeNav';
import { modeOf } from '../Modes';
import { OutItem, PreviewFrame } from '../Playground';
import FileTree from './FileTree';
import TestsPanel from './TestsPanel';
import TutorPanel from '../tutor/TutorPanel';
import '../../../styles/playground.css';
import '../../../styles/playground-learn.css';
import { PgHeader, PgMain } from '../PgChrome';
import { usePgPath } from '../pgBase';

const LANGS = ['python', 'javascript', 'web'];
const AUTOSAVE_MS = 1500;
const newId = () => Math.random().toString(36).slice(2, 10);
const fileName = (title) => `${(title || 'project').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'project'}.zip`;

let sucrase;
/** ES modules -> CommonJS for the JavaScript bundle (Sucrase, loaded once, only for JavaScript projects). */
const commonJs = () => (sucrase ||= import('sucrase').then(({ transform }) => (code) => transform(code, { transforms: ['imports'], disableESTransforms: true }).code));
/** "RuntimeError: Traceback ..." from a project run -> just the project's own traceback. */
const cleanPyError = (e) => { const s = String(e || ''); const at = s.indexOf('RuntimeError: Traceback'); return at >= 0 ? s.slice(at + 'RuntimeError: '.length) : s; };
const guessLanguage = (files, fallback) => (files.some((f) => f.path === 'main.py') ? 'python' : files.some((f) => f.path === 'main.js') ? 'javascript' : files.some((f) => f.path === 'index.html') ? 'web' : fallback);

export default function ProjectPage() {
  const pg = usePgPath();
  const [t0, lang] = useLang();
  const t = useMemo(() => learnT(lang, PG), [lang]);
  const route = modeOf(useParams()['*']); // /playground/* (Modes.jsx): /playground/p/<pub> is a published project
  const pub = route.mode === 'p' ? route.rest || undefined : undefined;
  const [search, setSearch] = useSearchParams();
  const pid = search.get('id');
  const navigate = useNavigate();
  const { user } = useAuth();
  const canSave = LIVE && !!user;

  const first = useMemo(() => starterProject('python'), []);
  const [language, setLanguage] = useState('python');
  const [files, setFiles] = useState(first.files);
  const [folders, setFolders] = useState(first.folders);
  const [tests, setTests] = useState(first.tests);
  const [active, setActive] = useState('main.py');
  const [docKey, setDocKey] = useState(0);
  const [stdin, setStdin] = useState('Asha');
  const [out, setOut] = useState([]);
  const [result, setResult] = useState(null);
  const [running, setRunning] = useState(false);
  const [phase, setPhase] = useState('');
  const [job, setJob] = useState(null);
  const [testResults, setTestResults] = useState(null);
  const [lastRun, setLastRun] = useState(''); // 'tests': the Output pane says the results are in the Tests panel
  const [hiddenResult, setHiddenResult] = useState(null);
  const [title, setTitle] = useState('');
  const [proj, setProj] = useState(null);
  const [view, setView] = useState(null); // a published project (read only)
  const [missing, setMissing] = useState('');
  const [consent, setConsent] = useState(null);
  const [ticked, setTicked] = useState(false);
  const [tickPub, setTickPub] = useState(false);
  const [mine, setMine] = useState(null);
  const [panel, setPanel] = useState('');
  const [saveState, setSaveState] = useState('');
  const [zipNote, setZipNote] = useState('');
  const [copied, setCopied] = useState(false);
  const stopRef = useRef(null);
  const runningRef = useRef(false);
  const runStart = useRef(0);
  const dirty = useRef(false);
  const upload = useRef(null);
  const readOnly = !!view;

  const load = useCallback((lng, p) => {
    setLanguage(lng);
    setFiles(p.files);
    setFolders(p.folders || []);
    setTests(p.tests || []);
    setActive(p.files.find((f) => f.path === ENTRY[lng])?.path || p.files[0]?.path || '');
    setDocKey((k) => k + 1);
    setOut([]); setResult(null); setJob(null); setTestResults(null); setHiddenResult(null);
    dirty.current = false;
  }, []);

  useEffect(() => {
    let dead = false;
    setMissing('');
    if (pub) {
      api.publishedProject(pub).then((p) => { if (!dead) { setView(p); setProj(null); setTitle(p.title); load(p.language, p); } },
        () => { if (!dead) setMissing(t('pgl.p.missing')); });
    } else if (pid && canSave) {
      api.getProject(pid).then((p) => { if (!dead) { setView(null); setProj(p); setTitle(p.title); load(p.language, p); } },
        () => { if (!dead) setMissing(t('pgl.p.notFound')); });
    } else setView(null);
    return () => { dead = true; };
  }, [pub, pid, canSave]); // eslint-disable-line react-hooks/exhaustive-deps

  const refreshMine = useCallback(() => {
    if (!canSave) return;
    api.listProjects().then((r) => { setMine(r.items); setConsent(r.consent); }, () => {});
  }, [canSave]);
  useEffect(refreshMine, [refreshMine]);

  const body = () => ({ title, files, folders, tests });
  useEffect(() => {
    if (!proj || readOnly || !canSave || !dirty.current) return undefined;
    const tm = setTimeout(() => {
      setSaveState('saving');
      api.saveProject(proj.id, body()).then((p) => { setProj(p); setSaveState('autosaved'); dirty.current = false; }, () => setSaveState('failed'));
    }, AUTOSAVE_MS);
    return () => clearTimeout(tm);
  }, [files, folders, tests, title]); // eslint-disable-line react-hooks/exhaustive-deps

  const touch = () => { dirty.current = true; };
  const onEdit = useCallback((name, text) => { dirty.current = true; setFiles((fs) => fs.map((f) => (f.path === name ? { ...f, text } : f))); }, []);

  const onTree = (kind, path, to) => {
    let r;
    if (kind === 'delete') r = remove(files, folders, path);
    else if (kind === 'rename') r = rename(files, folders, path, to);
    else r = add(files, folders, to, kind === 'new-folder' ? 'folder' : 'file');
    if (r.error) return r.error;
    touch();
    setFiles(r.files);
    setFolders(r.folders);
    if (kind === 'new-file') setActive(r.files[r.files.length - 1].path);
    else if (kind === 'rename' && r.map?.[active]) setActive(r.map[active]);
    else if (kind === 'delete' && !r.files.some((f) => f.path === active)) setActive(r.files[0]?.path || '');
    setDocKey((k) => k + 1);
    return '';
  };

  const pickLanguage = (lng) => {
    if (proj || view) { setProj(null); setView(null); setTitle(''); if (pub) navigate(pg('/project')); else setSearch({}, { replace: true }); }
    load(lng, starterProject(lng));
    setStdin(lng === 'python' ? 'Asha' : lng === 'javascript' ? 'Ravi' : '');
  };

  // --- running ---------------------------------------------------------------------------------------------------
  const finish = (r) => { runningRef.current = false; setRunning(false); setPhase(''); stopRef.current = null; setResult(r); };
  const stop = () => {
    if (stopRef.current) stopRef.current();
    else if (runningRef.current) { setJob(null); finish({ status: 'stopped', ms: Math.round(performance.now() - runStart.current) }); }
  };
  const begin = () => { setOut([]); setResult(null); setRunning(true); setPhase(''); runningRef.current = true; runStart.current = performance.now(); };

  /** One worker run of `code`; output lines go to `sink`. */
  const work = async (code, input, sink) => {
    const eng = ENGINES[language];
    if (eng.loadTimeoutMs) setPhase('starting');
    const r = runWorker(eng.make, { code, stdin: input, base: PYODIDE_BASE },
      { timeoutMs: eng.timeoutMs, loadTimeoutMs: eng.loadTimeoutMs, onOut: sink, onReady: () => setPhase('') });
    stopRef.current = r.stop;
    const done = await r.done;
    return language === 'python' && done.error ? { ...done, error: cleanPyError(done.error) } : done;
  };

  const run = async () => {
    if (running) return;
    begin();
    setLastRun('run');
    try {
      if (language === 'web') { setJob({ type: 'nm7-run', id: newId(), html: bundleWeb(files), css: '', js: '', libs: [] }); return; }
      const code = language === 'python' ? bundlePython(files) : bundleJs(files, await commonJs());
      finish(await work(code, stdin, (m) => setOut((o) => [...o, m])));
    } catch (e) {
      finish({ status: 'error', error: String(e?.message || e), ms: 0 });
    }
  };

  const runTests = async () => {
    if (running || !tests.length) return;
    begin();
    setLastRun('tests');
    setTestResults(null);
    const lines = [];
    try {
      const code = language === 'python' ? pyTests(files, tests) : jsTests(files, tests, await commonJs());
      const r = await work(code, '', (m) => { lines.push(m); if (!m.kind && !String(m.text).includes('__nm7_test__')) setOut((o) => [...o, m]); });
      setTestResults(readResults(lines, tests));
      finish(r);
    } catch (e) {
      finish({ status: 'error', error: String(e?.message || e), ms: 0 });
    }
  };

  const checkHidden = async () => {
    const source = proj?.source;
    if (!source || running) return;
    setHiddenResult(null);
    setRunning(true);
    try {
      const code = language === 'python' ? bundlePython(files, 'main.py', '__import__("tempfile").mkdtemp()') : bundleJs(files, await commonJs());
      setHiddenResult(await api.checkHidden({ project: source, language, source: code }));
    } catch (e) {
      setHiddenResult({ error: e?.message || t('pgl.tests.checkFailed') });
    } finally {
      setRunning(false);
    }
  };

  const onFrame = useCallback((m) => {
    if (m.type === 'nm7-console') setOut((o) => [...o, { stream: m.level === 'log' ? 'stdout' : 'stderr', text: m.text }]);
    else if (m.type === 'nm7-error') setOut((o) => [...o, { stream: 'stderr', text: m.text }]);
    else if (m.type === 'nm7-done' && runningRef.current) finish({ status: 'ok', ms: Math.round(performance.now() - runStart.current) });
  }, []);

  // --- saving, publishing, ZIP ---------------------------------------------------------------------------------------
  const save = async () => {
    if (!canSave || readOnly) return;
    if (!proj && !consent?.keep?.granted && !ticked) { setSaveState('consent'); return; }
    setSaveState('saving');
    try {
      if (proj) setProj(await api.saveProject(proj.id, body()));
      else {
        const p = await api.createProject({ ...body(), language, consent: ticked });
        setProj(p); setTitle(p.title);
        setSearch({ id: p.id }, { replace: true });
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
    if (!consent?.keep?.granted && !ticked) { setSaveState('consent'); return; }
    try {
      const p = await api.forkProject(view.pub, ticked);
      navigate(pg(`/project?id=${encodeURIComponent(p.id)}`));
      refreshMine();
    } catch { setSaveState('failed'); }
  };

  const setPublished = async (on) => {
    if (on && !consent?.publish?.granted && !tickPub) return;
    const p = await api.publishProject(proj.id, on, tickPub).catch(() => null);
    if (p) { setProj(p); setCopied(false); refreshMine(); }
  };
  const copyLink = () => navigator.clipboard?.writeText(api.publishedLink(proj.pub)).then(() => setCopied(true), () => {});

  const removeProject = async (id) => {
    if (!window.confirm(t('pgl.p.deleteConfirm'))) return;
    await api.deleteProject(id).catch(() => null);
    if (proj?.id === id) { setProj(null); setTitle(''); setSearch({}, { replace: true }); }
    refreshMine();
  };

  const download = async () => {
    const z = await import('../../../lib/playground/project/zip');
    z.saveBytes(z.zipProject(files, folders), fileName(title));
  };
  const onUpload = async (e) => {
    const f = e.target.files?.[0];
    e.target.value = '';
    if (!f) return;
    const z = await import('../../../lib/playground/project/zip');
    const r = z.unzipProject(new Uint8Array(await f.arrayBuffer()));
    if (r.error) { setZipNote(t(`pgl.zip.err.${r.error}`)); return; }
    if (!window.confirm(t('pgl.zip.replace'))) return;
    const lng = proj ? language : guessLanguage(r.files, language);
    touch();
    load(lng, { files: r.files, folders: r.folders, tests });
    dirty.current = true;
    setZipNote(r.skipped.length ? t('pgl.zip.skipped', { n: r.skipped.length, names: r.skipped.slice(0, 5).map((s) => s.name).join(', ') }) : t('pgl.zip.done', { n: r.files.length }));
  };

  const outItems = useMemo(() => plainLines(out).filter((l) => l.kind || l.stream === 'stdout'), [out]);
  const errLines = useMemo(() => out.filter((l) => l.stream === 'stderr'), [out]);
  const engineName = ENGINES[language]?.name || 'HTML';
  const status = result && (result.status === 'timeout' ? t('pg.timeout', { s: (ENGINES[language]?.timeoutMs || 10_000) / 1000 })
    : result.status === 'loadfail' ? t('pg.engineFailed', { name: engineName })
    : result.status === 'stopped' ? t('pg.stopped') : t('pg.time', { ms: result.ms }));
  const saveText = { saving: t('pg.saving'), saved: t('pg.saved'), autosaved: t('pg.autosaved'), failed: t('pg.saveFailed'), consent: t('pg.consentNeeded') }[saveState] || '';
  const editorFiles = useMemo(() => files.map((f) => ({ name: f.path, text: f.text })), [files]);
  const fmtWhen = (ms) => new Date(ms).toLocaleString(lang === 'en' ? 'en-IN' : `${lang}-IN`, { dateStyle: 'medium', timeStyle: 'short' });

  return (
    <>
      <PgHeader t0={t0} lang={lang} />
      <PgMain id="main" className="pg-page" data-testid="playground-project">
        <div className="pg-shell">
          <div className="pg-top row g12">
            <div className="stack g4 pg-head">
              <h1 className="pg-title">{readOnly ? title : t('pgl.p.title')}</h1>
              <p className="muted xs pg-intro">{readOnly ? t('pgl.p.publishedIntro') : t('pgl.p.intro')}</p>
              {!readOnly && <ModeNav lang={lang} />}
            </div>
            {!readOnly && (
              <label className="pg-field">
                <span className="xs muted">{t('pg.language')}</span>
                <select className="input pg-select" value={language} onChange={(e) => pickLanguage(e.target.value)} disabled={!!proj} data-testid="pgl-language">
                  {LANGS.map((l) => <option key={l} value={l}>{t(`pgl.lang.${l}`)}</option>)}
                </select>
              </label>
            )}
            <div className="row g8 pg-actions">
              {running && language !== 'web'
                ? <button type="button" className="btn btn-outline" onClick={stop} data-testid="pg-stop">{t('pg.stop')}</button>
                : <button type="button" className="btn btn-ink" onClick={run} data-testid="pg-run">{t('pg.run')}</button>}
            </div>
          </div>

          {missing && <p className="error" role="alert">{missing}</p>}
          {readOnly && (
            <div className="pg-banner row g8" data-testid="pgl-readonly">
              <span>{t('pgl.p.readOnly')}</span>
              {canSave && !consent?.keep?.granted && <label className="row g4 xs"><input type="checkbox" checked={ticked} onChange={(e) => setTicked(e.target.checked)} />{t('pg.consent')}</label>}
              <button type="button" className="btn btn-outline" onClick={fork} data-testid="pgl-fork">{t('pg.fork')}</button>
            </div>
          )}

          <div className="pgl-body">
            <FileTree files={files} folders={folders} active={active} onOpen={setActive} onChange={onTree} readOnly={readOnly} t={t} />
            <CodeEditor files={editorFiles} active={active} onChange={onEdit} dark={false} fontSize={14} readOnly={readOnly}
              docKey={docKey} label={t('pgl.p.title')} loadingText={t('pg.loadingEditor')} failedText={t('pg.editorFailed')} />
            <div className="pg-side stack g8">
              {language === 'web' ? (
                <section className="pg-pane pg-preview-pane" aria-label={t('pg.preview')}>
                  <h2 className="pg-pane-title">{t('pg.preview')}</h2>
                  <PreviewFrame job={job} onEvent={onFrame} title={t('pg.preview')} />
                </section>
              ) : (
                <label className="pg-pane stack g4">
                  <span className="pg-pane-title">{t('pg.input')}</span>
                  <textarea className="input pg-stdin" rows={2} value={stdin} onChange={(e) => setStdin(e.target.value)} spellCheck={false} data-testid="pg-stdin" />
                </label>
              )}
              <section className="pg-pane" aria-label={language === 'web' ? t('pg.console') : t('pg.output')}>
                <h2 className="pg-pane-title">{language === 'web' ? t('pg.console') : t('pg.output')}</h2>
                <div className="pg-out" data-testid="pg-out" aria-live="polite">
                  {outItems.length ? outItems.map((l, i) => <OutItem key={i} item={l} n={i + 1} t={t} />)
                    : (phase === 'starting' ? t('pg.starting', { name: engineName }) : running ? t('pg.running') : result ? (lastRun === 'tests' ? t('pgl.tests.outNote') : t('pg.nothing')) : t('pg.noOutput'))}
                </div>
              </section>
              {(errLines.length > 0 || result?.error) && (
                <section className="pg-pane" aria-label={t('pg.errors')}>
                  <h2 className="pg-pane-title">{t('pg.errors')}</h2>
                  <pre className="pg-out pg-err" data-testid="pg-err">{[...errLines.map((l) => l.text), result?.error].filter(Boolean).join('\n')}</pre>
                </section>
              )}
              {status && <p className="xs muted" role="status">{status}</p>}
              {language !== 'web' && !readOnly && (
                <TutorPanel language={language} code={files.find((f) => f.path === active)?.text || ''} lang={lang} t={t}
                  error={[...errLines.map((l) => l.text), result?.error].filter(Boolean).join('\n')} />
              )}
              {language !== 'web' && (
                <TestsPanel tests={tests} onChange={(x) => { touch(); setTests(x); }} results={testResults} running={running} onRun={runTests}
                  readOnly={readOnly} hiddenCount={view?.hiddenCount || 0} canCheckHidden={!!proj?.source && canSave}
                  onCheckHidden={checkHidden} hiddenResult={hiddenResult} t={t} />
              )}
            </div>
          </div>
          <p className="xs muted">{t(`pgl.p.limits.${language}`)}</p>

          <div className="pg-save row g8">
            {!readOnly && (
              <>
                <button type="button" className="btn btn-outline" onClick={download} data-testid="pgl-download">{t('pgl.zip.download')}</button>
                <button type="button" className="btn btn-outline" onClick={() => upload.current?.click()} data-testid="pgl-upload">{t('pgl.zip.upload')}</button>
                <input ref={upload} type="file" accept=".zip,application/zip" hidden onChange={onUpload} />
              </>
            )}
            {readOnly && <button type="button" className="btn btn-outline" onClick={download}>{t('pgl.zip.download')}</button>}
            {canSave && !readOnly && (
              <>
                <label className="pg-field">
                  <span className="xs muted">{t('pg.titleLabel')}</span>
                  <input className="input" value={title} maxLength={80} onChange={(e) => { touch(); setTitle(e.target.value); }} data-testid="pg-title" />
                </label>
                {!proj && consent && !consent.keep.granted && (
                  <label className="row g4 xs pg-consent">
                    <input type="checkbox" checked={ticked} onChange={(e) => setTicked(e.target.checked)} data-testid="pg-consent" />
                    <span><strong>{t('pg.consent')}</strong>. {consent.keep.text}</span>
                  </label>
                )}
                <button type="button" className="btn btn-ink" onClick={save} data-testid="pg-save">{t('pg.save')}</button>
                {proj && <button type="button" className="btn btn-outline" onClick={() => setPanel(panel === 'publish' ? '' : 'publish')} data-testid="pgl-publish-open">{t('pgl.pub.title')}</button>}
                <button type="button" className="btn btn-outline" onClick={() => setPanel(panel === 'mine' ? '' : 'mine')}>{t('pgl.p.mine')}</button>
              </>
            )}
            {!user && LIVE && <Link className="btn btn-outline" to={`/login?next=${encodeURIComponent('/playground/project')}`}>{t('pg.signIn')}</Link>}
            {!LIVE && <span className="xs muted">{t('pg.demo')}</span>}
            {saveText && <span className={`xs ${saveState === 'failed' || saveState === 'consent' ? 'error' : 'muted'}`} role="status">{saveText}</span>}
            {zipNote && <span className="xs muted" role="status" data-testid="pgl-zip-note">{zipNote}</span>}
          </div>

          {panel === 'publish' && proj && (
            <section className="card-sm stack g8 pg-panel" aria-label={t('pgl.pub.title')} data-testid="pgl-publish">
              <p className="xs">{t('pgl.pub.text')}</p>
              {proj.pub ? (
                <div className="row g8">
                  <input className="input pg-link" readOnly value={api.publishedLink(proj.pub)} aria-label={t('pgl.pub.title')} />
                  <button type="button" className="btn btn-outline pg-small" onClick={copyLink}>{copied ? t('pg.copied') : t('pg.copy')}</button>
                  <button type="button" className="btn btn-ghost pg-small" onClick={() => setPublished(false)} data-testid="pgl-unpublish">{t('pgl.pub.off')}</button>
                </div>
              ) : (
                <>
                  {!consent?.publish?.granted && (
                    <label className="row g4 xs pg-consent">
                      <input type="checkbox" checked={tickPub} onChange={(e) => setTickPub(e.target.checked)} data-testid="pgl-publish-consent" />
                      <span><strong>{consent?.publish?.title}</strong>. {consent?.publish?.text}</span>
                    </label>
                  )}
                  <button type="button" className="btn btn-ink" onClick={() => setPublished(true)} disabled={!consent?.publish?.granted && !tickPub} data-testid="pgl-publish-on">{t('pgl.pub.on')}</button>
                </>
              )}
              <p className="xs muted">{t('pgl.pub.profileNote')} <Link to="/me/share">{t('pgl.pub.profileLink')}</Link></p>
            </section>
          )}
          {panel === 'mine' && (
            <section className="card-sm stack g8 pg-panel" aria-label={t('pgl.p.mine')}>
              <div className="row g8"><button type="button" className="btn btn-outline pg-small" onClick={() => { setPanel(''); pickLanguage(language); }}>{t('pgl.p.new')}</button></div>
              {mine?.length ? mine.map((p) => (
                <div key={p.id} className="row g8">
                  <Link to={pg(`/${p.kind === 'notebook' ? 'notebook' : 'project'}?id=${encodeURIComponent(p.id)}`)} onClick={() => setPanel('')}>{p.title}</Link>
                  <span className="xs muted">{t(`pgl.lang.${p.language}`)} · {fmtWhen(p.updatedAt)}{p.pub ? ` · ${t('pgl.pub.isOn')}` : ''}</span>
                  <button type="button" className="btn btn-ghost pg-small" onClick={() => removeProject(p.id)}>{t('pg.delete')}</button>
                </div>
              )) : <p className="xs muted">{t('pgl.p.none')}</p>}
            </section>
          )}
          <p className="xs muted pg-foot">{t('pg.privacy')} <Link to="/privacy#playground">{t('pg.privacyLink')}</Link></p>
        </div>
      </PgMain>
    </>
  );
}
