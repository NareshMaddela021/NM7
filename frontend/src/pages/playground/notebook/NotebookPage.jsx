// Code playground STEP C: the Python notebook, /playground/notebook (?id= one of my saved notebooks). Code and text
// cells; a cell's printed lines, its last value, pandas tables and Matplotlib charts show under it. One Python worker
// stays for the session (lib/playground/notebook/kernel.js, engine-notebook.js), so variables carry from cell to
// cell; the sample datasets (public/engines/datasets/, served from nm7.si) are in its folder. Saved as a project of
// kind "notebook" (the same consent as saved code), downloadable as a .ipynb file. Its own lazy chunk.
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useLang } from '../../../lib/i18n';
import { LIVE, useAuth } from '../../../lib/auth';
import { PYODIDE_BASE } from '../../../lib/playground/engines';
import { CELL_TIMEOUT_MS, makeNotebook, startKernel } from '../../../lib/playground/notebook/kernel';
import { DATASETS, DATASET_BASE, FILE, MAX_CELLS, fromFile, fromIpynb, importsOf, newCell, starterCells, toFile, toIpynb } from '../../../lib/playground/notebook/notebook';
import * as api from '../../../lib/playground/project/api';
import PG from '../../../i18n/playground.json';
import ModeNav, { learnT } from '../ModeNav';
import { OutItem } from '../Playground';
import '../../../styles/playground.css';
import '../../../styles/playground-learn.css';
import { PgHeader, PgMain } from '../PgChrome';
import { usePgPath } from '../pgBase';

const AUTOSAVE_MS = 2000;

function saveText(text, name, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement('a');
  a.href = url; a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function Cell({ cell, n, out, st, running, onChange, onRun, onAct, t }) {
  const [editing, setEditing] = useState(!cell.src);
  const rows = Math.min(30, Math.max(2, cell.src.split('\n').length));
  const keys = (e) => { if (e.key === 'Enter' && e.shiftKey) { e.preventDefault(); onRun(); } };
  return (
    <section className={`pgl-cell pgl-cell-${cell.type}`} aria-label={t(cell.type === 'code' ? 'pgl.nb.codeCell' : 'pgl.nb.textCell', { n })} data-testid="pgl-cell">
      <div className="row between g8 pgl-cell-bar">
        <span className="xs muted">{cell.type === 'code' ? `[${st?.n ?? ' '}]` : t('pgl.nb.text')}</span>
        <span className="row g4">
          {cell.type === 'code'
            ? <button type="button" className="btn btn-ghost pg-small" onClick={onRun} disabled={running} data-testid="pgl-run-cell">{t('pgl.nb.run')}</button>
            : <button type="button" className="btn btn-ghost pg-small" onClick={() => setEditing(!editing)}>{editing ? t('pgl.nb.done') : t('pgl.nb.edit')}</button>}
          <button type="button" className="pgl-icon" onClick={() => onAct('up')} aria-label={t('pgl.nb.up')}>{t('pgl.nb.upShort')}</button>
          <button type="button" className="pgl-icon" onClick={() => onAct('down')} aria-label={t('pgl.nb.down')}>{t('pgl.nb.downShort')}</button>
          <button type="button" className="pgl-icon" onClick={() => onAct('delete')} aria-label={t('pgl.nb.delete')}>x</button>
        </span>
      </div>
      {cell.type === 'text' && !editing
        ? <p className="pgl-cell-text" onDoubleClick={() => setEditing(true)}>{cell.src || t('pgl.nb.emptyText')}</p>
        : <textarea className="input pgl-cell-src" rows={rows} value={cell.src} spellCheck={false} onKeyDown={keys}
            onChange={(e) => onChange(e.target.value)} aria-label={t('pgl.nb.source', { n })} />}
      {cell.type === 'code' && (out?.length > 0 || st?.error || st?.note) && (
        <div className="pgl-cell-out" aria-live="polite">
          {out.map((o, i) => (o.kind === 'value' ? <pre key={i} className="pgl-value">{o.text}</pre>
            : o.stream === 'stderr' ? <pre key={i} className="pg-err pgl-stderr">{o.text}</pre>
              : <OutItem key={i} item={o} n={i + 1} t={t} />))}
          {st?.error && <pre className="pg-err" data-testid="pgl-cell-error">{st.error}</pre>}
          {st?.note && <p className="xs muted" role="status">{st.note}</p>}
        </div>
      )}
    </section>
  );
}

export default function NotebookPage() {
  const pg = usePgPath();
  const [t0, lang] = useLang();
  const t = useMemo(() => learnT(lang, PG), [lang]);
  const [search, setSearch] = useSearchParams();
  const pid = search.get('id');
  const { user } = useAuth();
  const canSave = LIVE && !!user;

  const [cells, setCells] = useState(starterCells);
  const [outs, setOuts] = useState({});
  const [sts, setSts] = useState({});
  const [kstate, setKstate] = useState('off'); // off | starting | ready | dead | failed
  const [busy, setBusy] = useState('');
  const [title, setTitle] = useState('');
  const [proj, setProj] = useState(null);
  const [consent, setConsent] = useState(null);
  const [ticked, setTicked] = useState(false);
  const [mine, setMine] = useState(null);
  const [panel, setPanel] = useState('');
  const [saveState, setSaveState] = useState('');
  const [missing, setMissing] = useState('');
  const kernel = useRef(null);
  const counter = useRef(0);
  const dirty = useRef(false);
  const opener = useRef(null);
  const cellsRef = useRef(cells);
  cellsRef.current = cells;

  useEffect(() => () => kernel.current?.stop(), []);

  useEffect(() => {
    if (!pid || !canSave) return undefined;
    let dead = false;
    api.getProject(pid).then((p) => {
      if (dead) return;
      const f = p.files.find((x) => x.path === FILE);
      setProj(p); setTitle(p.title); setCells(fromFile(f?.text || '')); setOuts({}); setSts({});
      dirty.current = false;
    }, () => { if (!dead) setMissing(t('pgl.p.notFound')); });
    return () => { dead = true; };
  }, [pid, canSave]); // eslint-disable-line react-hooks/exhaustive-deps

  const refreshMine = useCallback(() => {
    if (!canSave) return;
    api.listProjects().then((r) => { setMine(r.items.filter((p) => p.kind === 'notebook')); setConsent(r.consent); }, () => {});
  }, [canSave]);
  useEffect(refreshMine, [refreshMine]);

  const body = () => ({ title, files: [{ path: FILE, text: toFile(cells) }], folders: [], tests: [] });
  useEffect(() => {
    if (!proj || !canSave || !dirty.current) return undefined;
    const tm = setTimeout(() => {
      setSaveState('saving');
      api.saveProject(proj.id, body()).then((p) => { setProj(p); setSaveState('autosaved'); dirty.current = false; }, () => setSaveState('failed'));
    }, AUTOSAVE_MS);
    return () => clearTimeout(tm);
  }, [cells, title]); // eslint-disable-line react-hooks/exhaustive-deps

  const edit = (fn) => { dirty.current = true; setCells(fn); };

  /** The kernel, started when the first cell runs (Python and the packages the cells import load first). */
  const ensureKernel = async () => {
    if (kernel.current && !kernel.current.dead) { await kernel.current.ready; return kernel.current; }
    setKstate('starting');
    const datasets = Object.fromEntries(await Promise.all(DATASETS.map((d) => fetch(DATASET_BASE + d.name).then((r) => (r.ok ? r.text() : '')).catch(() => '').then((x) => [d.name, x]))));
    const k = startKernel(makeNotebook, { base: PYODIDE_BASE, imports: importsOf(cellsRef.current), datasets });
    kernel.current = k;
    counter.current = 0;
    try { await k.ready; setKstate('ready'); return k; } catch { setKstate('failed'); return null; }
  };

  const runCell = async (id) => {
    const c = cellsRef.current.find((x) => x.id === id);
    if (!c || c.type !== 'code') return 'ok';
    setBusy(id);
    setOuts((o) => ({ ...o, [id]: [] }));
    setSts((s) => ({ ...s, [id]: { n: '*' } }));
    const k = await ensureKernel();
    if (!k) { setBusy(''); setSts((s) => ({ ...s, [id]: { error: t('pg.engineFailed', { name: 'Python' }) } })); return 'failed'; }
    const r = await k.run(id, c.src, { timeoutMs: CELL_TIMEOUT_MS, onOut: (m) => setOuts((o) => ({ ...o, [id]: [...(o[id] || []), m] })) });
    counter.current += 1;
    const st = { n: counter.current, ms: r.ms };
    if (r.status === 'error') st.error = r.error;
    else if (r.status === 'timeout') { st.error = t('pgl.nb.timeout', { s: CELL_TIMEOUT_MS / 1000 }); setKstate('dead'); }
    else if (r.status === 'stopped') { st.note = t('pgl.nb.stopped'); setKstate('dead'); }
    else if (r.status === 'restart') st.note = t('pgl.nb.needsRestart', { names: r.packages.join(', ') });
    else if (r.status === 'dead') st.note = t('pgl.nb.dead');
    setSts((s) => ({ ...s, [id]: st }));
    setBusy('');
    return r.status;
  };

  const runAll = async () => {
    for (const c of cellsRef.current) {
      if (c.type !== 'code') continue;
      const s = await runCell(c.id);
      if (s !== 'ok') break;
    }
  };
  const stop = () => { kernel.current?.stop(); setBusy(''); setKstate('dead'); };
  const restart = () => { kernel.current?.stop(); kernel.current = null; setKstate('off'); setOuts({}); setSts({}); };

  const act = (i, what) => edit((cs) => {
    const n = [...cs];
    if (what === 'delete') { if (!window.confirm(t('pgl.nb.deleteConfirm'))) return cs; n.splice(i, 1); return n.length ? n : [newCell()]; }
    const j = what === 'up' ? i - 1 : i + 1;
    if (j < 0 || j >= n.length) return cs;
    [n[i], n[j]] = [n[j], n[i]];
    return n;
  });
  const addCell = (type) => { if (cells.length < MAX_CELLS) edit((cs) => [...cs, newCell(type)]); };

  const save = async () => {
    if (!canSave) return;
    if (!proj && !consent?.keep?.granted && !ticked) { setSaveState('consent'); return; }
    setSaveState('saving');
    try {
      if (proj) setProj(await api.saveProject(proj.id, body()));
      else {
        const p = await api.createProject({ ...body(), language: 'python', kind: 'notebook', consent: ticked });
        setProj(p); setTitle(p.title); setSearch({ id: p.id }, { replace: true });
      }
      dirty.current = false;
      setSaveState('saved');
      refreshMine();
    } catch { setSaveState('failed'); }
  };

  const openFile = async (e) => {
    const f = e.target.files?.[0];
    e.target.value = '';
    if (!f) return;
    const cs = fromIpynb(await f.text());
    if (!cs.length) { setSaveState(''); setMissing(t('pgl.nb.badFile')); return; }
    if (!window.confirm(t('pgl.nb.replace'))) return;
    setMissing('');
    edit(() => cs);
    setOuts({}); setSts({});
  };
  const fileBase = (title || 'notebook').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'notebook';

  const kText = { off: t('pgl.nb.k.off'), starting: t('pg.starting', { name: 'Python' }), ready: t('pgl.nb.k.ready'), dead: t('pgl.nb.k.dead'), failed: t('pg.engineFailed', { name: 'Python' }) }[kstate];
  const saveMsg = { saving: t('pg.saving'), saved: t('pg.saved'), autosaved: t('pg.autosaved'), failed: t('pg.saveFailed'), consent: t('pg.consentNeeded') }[saveState] || '';
  const fmtWhen = (ms) => new Date(ms).toLocaleString(lang === 'en' ? 'en-IN' : `${lang}-IN`, { dateStyle: 'medium', timeStyle: 'short' });

  return (
    <>
      <PgHeader t0={t0} lang={lang} />
      <PgMain id="main" className="pg-page" data-testid="playground-notebook">
        <div className="pg-shell">
          <div className="pg-top row g12">
            <div className="stack g4 pg-head">
              <h1 className="pg-title">{t('pgl.nb.title')}</h1>
              <p className="muted xs pg-intro">{t('pgl.nb.intro')}</p>
              <ModeNav lang={lang} />
            </div>
            <div className="row g8 pg-actions">
              <button type="button" className="btn btn-ink" onClick={runAll} disabled={!!busy} data-testid="pgl-run-all">{t('pgl.nb.runAll')}</button>
              {busy ? <button type="button" className="btn btn-outline" onClick={stop}>{t('pg.stop')}</button>
                : <button type="button" className="btn btn-outline" onClick={restart} data-testid="pgl-restart">{t('pgl.nb.restart')}</button>}
            </div>
          </div>
          <p className="xs muted" role="status" data-testid="pgl-kernel">{kText} · {t('pgl.nb.datasets', { names: DATASETS.map((d) => d.name).join(', ') })}</p>
          {missing && <p className="error" role="alert">{missing}</p>}

          <div className="stack g8 pgl-cells">
            {cells.map((c, i) => (
              <Cell key={c.id} cell={c} n={i + 1} out={outs[c.id] || []} st={sts[c.id]} running={!!busy}
                onChange={(src) => edit((cs) => cs.map((x) => (x.id === c.id ? { ...x, src } : x)))}
                onRun={() => runCell(c.id)} onAct={(w) => act(i, w)} t={t} />
            ))}
          </div>
          <div className="row g8">
            <button type="button" className="btn btn-outline pg-small" onClick={() => addCell('code')} data-testid="pgl-add-code">{t('pgl.nb.addCode')}</button>
            <button type="button" className="btn btn-outline pg-small" onClick={() => addCell('text')}>{t('pgl.nb.addText')}</button>
            <span className="xs muted">{t('pgl.nb.keys')}</span>
          </div>
          <p className="xs muted">{t('pgl.nb.limits', { s: CELL_TIMEOUT_MS / 1000 })}</p>

          <div className="pg-save row g8">
            <button type="button" className="btn btn-outline" onClick={() => saveText(toIpynb(cells), `${fileBase}.ipynb`, 'application/x-ipynb+json')} data-testid="pgl-ipynb">{t('pgl.nb.download')}</button>
            <button type="button" className="btn btn-outline" onClick={() => opener.current?.click()}>{t('pgl.nb.open')}</button>
            <input ref={opener} type="file" accept=".ipynb,application/json" hidden onChange={openFile} />
            {canSave && (
              <>
                <label className="pg-field">
                  <span className="xs muted">{t('pg.titleLabel')}</span>
                  <input className="input" value={title} maxLength={80} onChange={(e) => { dirty.current = true; setTitle(e.target.value); }} />
                </label>
                {!proj && consent && !consent.keep.granted && (
                  <label className="row g4 xs pg-consent">
                    <input type="checkbox" checked={ticked} onChange={(e) => setTicked(e.target.checked)} />
                    <span><strong>{t('pg.consent')}</strong>. {consent.keep.text}</span>
                  </label>
                )}
                <button type="button" className="btn btn-ink" onClick={save} data-testid="pg-save">{t('pg.save')}</button>
                <button type="button" className="btn btn-outline" onClick={() => setPanel(panel ? '' : 'mine')}>{t('pgl.nb.mine')}</button>
              </>
            )}
            {!user && LIVE && <Link className="btn btn-outline" to={`/login?next=${encodeURIComponent('/playground/notebook')}`}>{t('pg.signIn')}</Link>}
            {saveMsg && <span className={`xs ${saveState === 'failed' || saveState === 'consent' ? 'error' : 'muted'}`} role="status">{saveMsg}</span>}
          </div>
          {panel === 'mine' && (
            <section className="card-sm stack g8 pg-panel" aria-label={t('pgl.nb.mine')}>
              {mine?.length ? mine.map((p) => (
                <div key={p.id} className="row g8">
                  <Link to={pg(`/notebook?id=${encodeURIComponent(p.id)}`)} onClick={() => setPanel('')}>{p.title}</Link>
                  <span className="xs muted">{fmtWhen(p.updatedAt)}</span>
                </div>
              )) : <p className="xs muted">{t('pgl.nb.none')}</p>}
            </section>
          )}
          <p className="xs muted pg-foot">{t('pg.privacy')} <Link to="/privacy#playground">{t('pg.privacyLink')}</Link></p>
        </div>
      </PgMain>
    </>
  );
}
