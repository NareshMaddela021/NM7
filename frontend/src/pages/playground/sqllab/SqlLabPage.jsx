// Code playground STEP C: the SQL lab, /playground/sql. SQLite or real PostgreSQL (PGlite) in the browser, on a fresh
// copy of the sample database each run: a schema explorer (tables, columns, types, keys; it shows tables you create
// too), the results as tables, EXPLAIN (PostgreSQL: the plan, or EXPLAIN ANALYZE which also runs the query; SQLite:
// the query plan) and example queries. It runs in the playground's existing SQL engines (no new engine). Saving uses
// the snippet playground's saved code (same consent). Its own lazy chunk.
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useLang } from '../../../lib/i18n';
import { LIVE, useAuth } from '../../../lib/auth';
import { runWorker } from '../../../lib/playground/run';
import { ENGINES } from '../../../lib/playground/engines';
import { EXAMPLES, SCHEMA_SQL, explainSql, previewSql, splitSchema } from '../../../lib/playground/sqllab/sqllab';
import * as snippets from '../../../lib/playground/api';
import PG from '../../../i18n/playground.json';
import CodeEditor from '../CodeEditor';
import ModeNav, { learnT } from '../ModeNav';
import { OutItem } from '../Playground';
import '../../../styles/playground.css';
import '../../../styles/playground-learn.css';
import { PgHeader, PgMain } from '../PgChrome';
import { usePgPath } from '../pgBase';

const FILE = 'query.sql';

function Schema({ schema, onPreview, t }) {
  if (!schema) return <p className="xs muted">{t('pgl.sql.schemaFirst')}</p>;
  return (
    <ul className="pgl-tree pgl-schema" data-testid="pgl-schema">
      {schema.map((tb) => (
        <li key={tb.name} className="stack g4">
          <div className="row between g4">
            <strong className="xs">{tb.name}</strong>
            <button type="button" className="pgl-icon" onClick={() => onPreview(tb.name)} aria-label={t('pgl.sql.previewName', { name: tb.name })}>{t('pgl.sql.preview')}</button>
          </div>
          <ul className="pgl-tree">
            {tb.columns.map((c) => (
              <li key={c.name} className="row between g4 xs pgl-col">
                <span>{c.name}{c.pk ? <span className="muted"> {t('pgl.sql.key')}</span> : null}</span>
                <span className="muted">{c.type}</span>
              </li>
            ))}
          </ul>
        </li>
      ))}
    </ul>
  );
}

export default function SqlLabPage() {
  const pg = usePgPath();
  const [t0, lang] = useLang();
  const t = useMemo(() => learnT(lang, PG), [lang]);
  const { user } = useAuth();
  const canSave = LIVE && !!user;
  const [engine, setEngine] = useState('postgres');
  const [sql, setSql] = useState(EXAMPLES[0].sql);
  const [docKey, setDocKey] = useState(0);
  const [items, setItems] = useState([]);
  const [schema, setSchema] = useState(null);
  const [result, setResult] = useState(null);
  const [running, setRunning] = useState(false);
  const [phase, setPhase] = useState('');
  const [analyze, setAnalyze] = useState(false);
  const [snip, setSnip] = useState(null);
  const [consent, setConsent] = useState(null);
  const [ticked, setTicked] = useState(false);
  const [saveState, setSaveState] = useState('');
  const stopRef = useRef(null);
  const files = useMemo(() => [{ name: FILE, text: sql }], [docKey]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (canSave) snippets.listSnippets().then((r) => setConsent(r.consent), () => {});
  }, [canSave]);

  /** Runs `code` and then the schema query, in one fresh database. */
  const go = useCallback(async (code) => {
    if (running) return;
    setRunning(true); setItems([]); setResult(null);
    const eng = ENGINES[engine];
    setPhase('starting');
    const got = [];
    const r = runWorker(eng.make, { code: `${code}\n;\n${SCHEMA_SQL[engine]}` },
      { timeoutMs: eng.timeoutMs, loadTimeoutMs: eng.loadTimeoutMs, onOut: (m) => got.push(m), onReady: () => setPhase('') });
    stopRef.current = r.stop;
    const done = await r.done;
    const { results, schema: s } = splitSchema(got);
    // "Rows changed" from the schema query alone is not the visitor's: drop it when they got tables
    setItems(results);
    if (s) setSchema(s);
    setResult(done);
    setRunning(false); setPhase(''); stopRef.current = null;
  }, [engine, running]);

  const run = () => go(sql);
  const explain = () => { const x = explainSql(engine, sql, analyze); if (x) go(x); };
  const pickEngine = (e) => { setEngine(e); setSchema(null); setItems([]); setResult(null); };
  const pickExample = (key) => {
    const ex = EXAMPLES.find((x) => x.key === key);
    if (!ex) return;
    setSql(ex.sql); setDocKey((k) => k + 1);
  };

  const save = async () => {
    if (!canSave) return;
    if (!snip && !consent?.granted && !ticked) { setSaveState('consent'); return; }
    setSaveState('saving');
    try {
      const body = { title: t('pgl.sql.title'), files: [{ name: FILE, text: sql }] };
      setSnip(snip ? await snippets.saveSnippet(snip.id, { ...body, snapshot: true }) : await snippets.createSnippet({ ...body, language: engine === 'postgres' ? 'postgres' : 'sqlite', consent: ticked }));
      setSaveState('saved');
    } catch { setSaveState('failed'); }
  };

  const tables = items.filter((i) => i.kind);
  const lines = items.filter((i) => !i.kind && i.stream === 'stdout' && !(tables.length && /^Done\. Rows changed/.test(i.text)));
  const status = result && (result.status === 'timeout' ? t('pg.timeout', { s: ENGINES[engine].timeoutMs / 1000 })
    : result.status === 'loadfail' ? t('pg.engineFailed', { name: ENGINES[engine].name })
    : result.status === 'stopped' ? t('pg.stopped') : t('pg.time', { ms: result.ms }));
  const saveMsg = { saving: t('pg.saving'), saved: t('pg.saved'), failed: t('pg.saveFailed'), consent: t('pg.consentNeeded') }[saveState] || '';

  return (
    <>
      <PgHeader t0={t0} lang={lang} />
      <PgMain id="main" className="pg-page" data-testid="playground-sql">
        <div className="pg-shell">
          <div className="pg-top row g12">
            <div className="stack g4 pg-head">
              <h1 className="pg-title">{t('pgl.sql.title')}</h1>
              <p className="muted xs pg-intro">{t('pgl.sql.intro')}</p>
              <ModeNav lang={lang} />
            </div>
            <label className="pg-field">
              <span className="xs muted">{t('pgl.sql.engine')}</span>
              <select className="input pg-select" value={engine} onChange={(e) => pickEngine(e.target.value)} data-testid="pgl-sql-engine">
                <option value="postgres">PostgreSQL</option>
                <option value="sqlite">SQLite</option>
              </select>
            </label>
            <label className="pg-field">
              <span className="xs muted">{t('pgl.sql.examples')}</span>
              <select className="input pg-select" value="" onChange={(e) => pickExample(e.target.value)}>
                <option value="">{t('pgl.sql.pick')}</option>
                {EXAMPLES.map((x) => <option key={x.key} value={x.key}>{t(`pgl.sql.ex.${x.key}`)}</option>)}
              </select>
            </label>
            <div className="row g8 pg-actions">
              {running ? <button type="button" className="btn btn-outline" onClick={() => stopRef.current?.()}>{t('pg.stop')}</button>
                : <button type="button" className="btn btn-ink" onClick={run} data-testid="pg-run">{t('pg.run')}</button>}
              <button type="button" className="btn btn-outline" onClick={explain} disabled={running} data-testid="pgl-explain">{t('pgl.sql.explain')}</button>
              {engine === 'postgres' && <label className="row g4 xs"><input type="checkbox" checked={analyze} onChange={(e) => setAnalyze(e.target.checked)} />{t('pgl.sql.analyze')}</label>}
            </div>
          </div>

          <div className="pgl-body">
            <section className="pgl-files stack g4" aria-label={t('pgl.sql.schema')}>
              <h2 className="pg-pane-title">{t('pgl.sql.schema')}</h2>
              <Schema schema={schema} onPreview={(n) => go(previewSql(n))} t={t} />
              {!schema && <button type="button" className="btn btn-ghost pg-small" onClick={() => go('')} disabled={running} data-testid="pgl-load-schema">{t('pgl.sql.loadSchema')}</button>}
            </section>
            <CodeEditor files={files} active={FILE} onChange={(_, text) => setSql(text)} dark={false} fontSize={14} readOnly={false}
              docKey={docKey} label={t('pgl.sql.title')} loadingText={t('pg.loadingEditor')} failedText={t('pg.editorFailed')} />
            <div className="pg-side stack g8">
              <section className="pg-pane" aria-label={t('pgl.sql.results')}>
                <h2 className="pg-pane-title">{t('pgl.sql.results')}</h2>
                <div className="pg-out" data-testid="pg-out" aria-live="polite">
                  {tables.length || lines.length ? [...tables, ...lines].map((l, i) => <OutItem key={i} item={l} n={i + 1} t={t} />)
                    : phase === 'starting' ? t('pg.starting', { name: ENGINES[engine].name }) : running ? t('pg.running') : result ? t('pg.nothing') : t('pg.noOutput')}
                </div>
              </section>
              {result?.error && (
                <section className="pg-pane" aria-label={t('pg.errors')}>
                  <h2 className="pg-pane-title">{t('pg.errors')}</h2>
                  <pre className="pg-out pg-err" data-testid="pg-err">{result.error}</pre>
                </section>
              )}
              {status && <p className="xs muted" role="status">{status}</p>}
              <p className="xs muted">{t('pgl.sql.fresh')}</p>
            </div>
          </div>

          <div className="pg-save row g8">
            {canSave && (
              <>
                {!snip && consent && !consent.granted && (
                  <label className="row g4 xs pg-consent">
                    <input type="checkbox" checked={ticked} onChange={(e) => setTicked(e.target.checked)} />
                    <span><strong>{t('pg.consent')}</strong>. {consent.text}</span>
                  </label>
                )}
                <button type="button" className="btn btn-ink" onClick={save} data-testid="pg-save">{t('pg.save')}</button>
                {snip && <Link className="btn btn-outline" to={pg(`?id=${encodeURIComponent(snip.id)}`)}>{t('pgl.sql.openSaved')}</Link>}
              </>
            )}
            {!user && LIVE && <Link className="btn btn-outline" to={`/login?next=${encodeURIComponent('/playground/sql')}`}>{t('pg.signIn')}</Link>}
            {saveMsg && <span className={`xs ${saveState === 'failed' || saveState === 'consent' ? 'error' : 'muted'}`} role="status">{saveMsg}</span>}
          </div>
          <p className="xs muted pg-foot">{t('pg.privacy')} <Link to="/privacy#playground">{t('pg.privacyLink')}</Link></p>
        </div>
      </PgMain>
    </>
  );
}
