// Admin -> SEO (owner only): the AI visibility log (each month a person asks ChatGPT, Perplexity and Google the key
// questions by hand, 3 tries each, and writes down who was cited), the share cited per engine with the trend, the
// key question list, and AI referral visits from Nm7's own counters. Nothing here asks those engines anything.
// Backend: app/seo/router.py. Every save is audit-logged.
import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useToast } from '../../../components/ui';
import { Hero } from './SetupKit';
import { Loading, http, useAction, useApi } from './common';
import { cellKey, cellMap, changeText, changedCells, monthLabel, questionsFromText, shareText, sourcesSeen, weekLabel } from './seoText';

const TABS = [['log', 'AI answers log'], ['visits', 'AI referral visits'], ['questions', 'Questions']];

/** Share cited per engine for the month, and each engine's last 6 months. */
export function Shares({ d }) {
  return (
    <section className="card stack g12" aria-labelledby="seo-share-h" data-testid="seo-shares">
      <h2 id="seo-share-h" className="h3" style={{ margin: 0 }}>Share cited in {monthLabel(d.month)}</h2>
      <div style={{ overflowX: 'auto' }}>
        <table className="table small">
          <thead><tr><th scope="col">Engine</th>{d.trend.map((t) => <th key={t.month} scope="col">{monthLabel(t.month)}</th>)}</tr></thead>
          <tbody>
            {d.engines.map((e) => (
              <tr key={e.key}>
                <th scope="row">{e.label}</th>
                {d.trend.map((t) => {
                  const s = t.engines[e.key];
                  const ch = changeText(s.change);
                  return <td key={t.month}>{shareText(s)}{ch && <span className="xs muted"> · {ch}</span>}</td>;
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <span className="xs muted">A try counts when Cited is Yes or No. pts = percentage points against the month before.</span>
    </section>
  );
}

function LogTab({ toast }) {
  const [month, setMonth] = useState('');
  const st = useApi(`/api/admin/seo/ai-log${month ? `?month=${month}` : ''}`);
  const [engine, setEngine] = useState('perplexity');
  const [saved, setSaved] = useState({});
  const [draft, setDraft] = useState({});
  const [view, setView] = useState(null);
  const [busy, run] = useAction(toast);
  useEffect(() => { if (st.data) { const m = cellMap(st.data.cells); setSaved(m); setDraft(m); setView(st.data); } }, [st.data]);
  const changes = useMemo(() => changedCells(saved, draft), [saved, draft]);
  const d = view && st.data && view.month === st.data.month ? view : st.data;
  const set = (k, patch) => setDraft((o) => ({ ...o, [k]: { ...(o[k] || { cited: null, who: '', note: '' }), ...patch } }));
  const save = () => run(async () => {
    const out = await http(`/api/admin/seo/ai-log/${d.month}`, { method: 'PUT', body: { cells: changes } });
    const m = cellMap(out.cells);
    setSaved(m); setDraft(m); setView(out);
  }, `Saved ${changes.length} ${changes.length === 1 ? 'answer' : 'answers'}`);
  return (
    <Loading st={st}>{() => (
      <div className="stack g16">
        <Shares d={d} />
        <section className="card stack g12" aria-labelledby="seo-log-h">
          <div className="row between g8" style={{ flexWrap: 'wrap', alignItems: 'flex-end' }}>
            <h2 id="seo-log-h" className="h3" style={{ margin: 0 }}>Log the answers</h2>
            <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'flex-end' }}>
              <label className="small">Month <input type="month" className="input" style={{ height: 40 }} max={d.thisMonth} value={d.month} onChange={(e) => e.target.value && setMonth(e.target.value)} data-testid="seo-month" /></label>
              <label className="small">Engine
                <select className="input" style={{ height: 40 }} value={engine} onChange={(e) => setEngine(e.target.value)} data-testid="seo-engine">
                  {d.engines.map((e) => <option key={e.key} value={e.key}>{e.label}</option>)}
                </select>
              </label>
            </div>
          </div>
          <span className="small muted">Ask each question yourself in a fresh chat (signed out where you can), 3 times. Mark Yes when nm7.si is named or linked. Nm7 never asks these engines anything for you.</span>
          <div style={{ overflowX: 'auto' }}>
            <table className="table small" data-testid="seo-grid">
              <thead><tr><th scope="col">Question</th><th scope="col">Try</th><th scope="col">Cited</th><th scope="col">Who was cited</th><th scope="col">Note</th></tr></thead>
              <tbody>
                {d.questions.flatMap((q) => Array.from({ length: d.tries }, (_, i) => {
                  const t = i + 1;
                  const k = cellKey(q.id, engine, t);
                  const c = draft[k] || { cited: null, who: '', note: '' };
                  const label = `${q.text}, try ${t}`;
                  return (
                    <tr key={k}>
                      {t === 1 && <th scope="row" rowSpan={d.tries} style={{ maxWidth: 260, fontWeight: 500 }}>{q.text}</th>}
                      <td>{t}</td>
                      <td>
                        <select className="input" style={{ height: 36, minWidth: 72 }} aria-label={`Cited: ${label}`} value={c.cited == null ? '' : c.cited ? 'yes' : 'no'}
                          onChange={(e) => set(k, { cited: e.target.value === '' ? null : e.target.value === 'yes' })}>
                          <option value="">-</option><option value="yes">Yes</option><option value="no">No</option>
                        </select>
                      </td>
                      <td><input className="input" style={{ height: 36, minWidth: 160 }} maxLength={200} aria-label={`Who was cited: ${label}`} value={c.who} onChange={(e) => set(k, { who: e.target.value })} /></td>
                      <td><input className="input" style={{ height: 36, minWidth: 160 }} maxLength={500} aria-label={`Note: ${label}`} value={c.note} onChange={(e) => set(k, { note: e.target.value })} /></td>
                    </tr>
                  );
                }))}
              </tbody>
            </table>
          </div>
          <div className="row g8" style={{ position: 'sticky', bottom: 0, background: 'var(--surface, #fff)', padding: '8px 0' }}>
            <button type="button" className="btn btn-primary" disabled={busy || !changes.length} onClick={save} data-testid="seo-save">Save {changes.length ? `${changes.length} ${changes.length === 1 ? 'change' : 'changes'}` : ''}</button>
            {changes.length > 0 && <button type="button" className="btn btn-outline" disabled={busy} onClick={() => setDraft(saved)}>Undo changes</button>}
          </div>
        </section>
      </div>
    )}</Loading>
  );
}

/** Visits from AI assistants per week, per source, with the top landing pages. */
export function VisitsTable({ d }) {
  const cols = sourcesSeen(d.sources, d.weeks);
  if (!d.weeks.length) return <div className="well small muted" style={{ textAlign: 'center', padding: 24 }}>{d.on ? 'No visits from AI assistants yet.' : 'Counting is off. Turn it on to start counting.'}</div>;
  return (
    <div className="stack g12">
      <div style={{ overflowX: 'auto' }}>
        <table className="table small" data-testid="seo-visits">
          <thead><tr><th scope="col">Week</th><th scope="col">Visits</th>{cols.map((s) => <th key={s.key} scope="col">{s.label}</th>)}<th scope="col">From utm_source</th></tr></thead>
          <tbody>{d.weeks.map((w) => <tr key={w.week}><th scope="row">{weekLabel(w.week)}</th><td>{w.total}</td>{cols.map((s) => <td key={s.key}>{w.bySource[s.key] || 0}</td>)}<td>{w.byVia.utm || 0}</td></tr>)}</tbody>
        </table>
      </div>
      {d.weeks.map((w) => (
        <details key={w.week} className="small">
          <summary>{weekLabel(w.week)}: landing pages</summary>
          <ol style={{ margin: '8px 0 0', paddingLeft: 20 }}>{w.pages.map((p) => <li key={p.path}><span className="mono">{p.path}</span>: {p.n}</li>)}</ol>
        </details>
      ))}
    </div>
  );
}

function VisitsTab({ toast }) {
  const st = useApi('/api/admin/seo/referrals?weeks=12');
  const [busy, run] = useAction(toast);
  const [d, setD] = useState(null);
  useEffect(() => { if (st.data) setD(st.data); }, [st.data]);
  const flip = () => run(async () => setD(await http('/api/admin/seo/referrals', { method: 'PUT', body: { on: !d.on } })), d?.on ? 'Counting is off' : 'Counting is on');
  return (
    <Loading st={st}>{() => d && (
      <section className="card stack g12" aria-labelledby="seo-visits-h">
        <div className="row between g8" style={{ flexWrap: 'wrap' }}>
          <h2 id="seo-visits-h" className="h3" style={{ margin: 0 }}>Visits from AI assistants, last 12 weeks</h2>
          <button type="button" className={d.on ? 'btn btn-outline' : 'btn btn-primary'} disabled={busy} onClick={flip} data-testid="seo-switch">{d.on ? 'Turn counting off' : 'Turn counting on'}</button>
        </div>
        <span className="small muted">Counting is {d.on ? 'on' : 'off'}. Only the assistant’s site name (like chatgpt.com or perplexity.ai) and the public page someone lands on are counted, per day. No cookies, no IDs, no full links, and nothing from signed-in browsers. Daily totals are deleted after {Math.round(d.retentionDays / 30.4)} months.</span>
        <VisitsTable d={d} />
      </section>
    )}</Loading>
  );
}

function QuestionsTab({ toast }) {
  const st = useApi('/api/admin/seo/questions');
  const [busy, run] = useAction(toast);
  const [saved, setSaved] = useState(null);
  const [text, setText] = useState('');
  useEffect(() => { if (st.data) { setSaved(st.data); setText(st.data.questions.map((q) => q.text).join('\n')); } }, [st.data]);
  const lines = text.split('\n').filter((l) => l.trim()).length;
  const save = (e) => {
    e.preventDefault();
    run(async () => {
      const out = await http('/api/admin/seo/questions', { method: 'PUT', body: { questions: questionsFromText(text, saved.questions) } });
      setSaved(out); setText(out.questions.map((q) => q.text).join('\n'));
    }, 'Questions saved');
  };
  return (
    <Loading st={st}>{() => saved && (
      <form className="card stack g12" aria-labelledby="seo-q-h" onSubmit={save}>
        <h2 id="seo-q-h" className="h3" style={{ margin: 0 }}>Key questions</h2>
        <label className="small stack g4" htmlFor="seo-q-text">One question per line, the way people ask (up to {saved.max}). Past months keep their answers when you edit a line.</label>
        <textarea id="seo-q-text" className="input" rows={Math.min(24, Math.max(8, lines + 2))} value={text} onChange={(e) => setText(e.target.value)} data-testid="seo-questions" />
        <div className="row g8">
          <button type="submit" className="btn btn-primary" disabled={busy || !lines || lines > saved.max}>Save questions</button>
          <span className="xs muted">{lines} of {saved.max}</span>
        </div>
      </form>
    )}</Loading>
  );
}

export function LiveSeo() {
  const toast = useToast();
  const [tab, setTab] = useState('log');
  return (
    <div className="stack g16">
      <Hero icon="AI" title="SEO" sub="Is Nm7 named when people ask AI assistants? A monthly log typed by hand, and visits that AI assistants send us." />
      <div role="tablist" aria-label="SEO sections" className="row g8" style={{ flexWrap: 'wrap' }}>
        {TABS.map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={tab === k} className={tab === k ? 'btn btn-primary' : 'btn btn-outline'} onClick={() => setTab(k)}>{l}</button>)}
      </div>
      {tab === 'log' && <LogTab toast={toast} />}
      {tab === 'visits' && <VisitsTab toast={toast} />}
      {tab === 'questions' && <QuestionsTab toast={toast} />}
      <p className="small muted" style={{ margin: 0 }}>Page speed and Search Console checks are in the <Link to="/admin/daily-report">Daily report</Link>.</p>
    </div>
  );
}
