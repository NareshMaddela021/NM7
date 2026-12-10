// Org > Test hall (PR T): a college's own timed placement tests. The Owner and coordinators set one up (name, the
// students by group / batch / department, the date with open and close times, the time allowed, and sections from
// nm7's banks with a question count and a level each, live totals, safeguards), preview it as a student, publish it
// (the server emails each student once, email only, and shows it on their Home a day before), watch it live
// (refreshes every 30 seconds; extra time for one student) and read the results (ranked, section scores, flags for a
// person to review, an Excel file made in the browser, scores shared so each student sees only their own).
// The server (backend/app/college/testhall.py) decides who may act and which students show: only those who joined
// the college on nm7 and agreed to share. No mockup was available for this page; it uses nm7's own design.
import { useCallback, useEffect, useState } from 'react';
import { Dialog, Spinner, useToast } from '../../components/ui';
import { IcAlert, IcClock, IcDownload, IcEye, IcFlag, IcPlus, IcRefresh, IcShare, IcTrash, IcUsers } from '../../components/icons';
import { http, Loading, useAction, useApi } from '../admin/live/common';
import { Empty } from '../me/kit';
import { emptyForm, formBody, formFrom, saveResults, shortOf, timeUsed, totals as sumUp } from '../../lib/testHall';
import { PaperPreview } from '../me/TestHallTake';
import { tt } from './testHallStrings';
import '../../styles/test-hall.css';

const t = tt();
const PHASE_TONE = { draft: 'neutral', scheduled: 'accent', open: 'success', closed: 'neutral' };
const base = (orgId) => `/api/org/${encodeURIComponent(orgId)}/test-hall`;

export function PhaseChip({ phase }) {
  return <span className={`mchip mchip-${PHASE_TONE[phase] || 'neutral'}`} data-testid="th-phase">{t(`th.phase.${phase}`)}</span>;
}

/** The tests: one row each, a button to open it. */
export function TestList({ tests, onOpen }) {
  return (
    <div className="th-wrap" role="region" aria-label={t('th.title')} tabIndex={0}>
      <table className="table mtable th-table" data-testid="th-list">
        <thead><tr><th>{t('th.col.test')}</th><th>{t('th.col.when')}</th><th>{t('th.col.status')}</th><th>{t('th.col.students')}</th><th><span className="sr-only">{t('th.open')}</span></th></tr></thead>
        <tbody>{tests.map((x) => (
          <tr key={x.id} data-testid="th-row">
            <td className="small" data-label={t('th.col.test')}><span className="stack g2"><strong>{x.name}</strong><span className="xs muted">{x.totals.sections} sections · {x.totals.questions} questions · {x.minutes} min</span></span></td>
            <td className="small" data-label={t('th.col.when')}>{x.when}</td>
            <td className="small" data-label={t('th.col.status')}><PhaseChip phase={x.phase} /></td>
            <td className="small" data-label={t('th.col.students')}>{x.phase === 'draft' ? '' : x.invited}</td>
            <td className="small"><button type="button" className="btn btn-outline og-btn-sm" onClick={() => onOpen(x.id)}>{t('th.open')}</button></td>
          </tr>
        ))}</tbody>
      </table>
    </div>
  );
}

/** The live totals under the sections. */
export function Totals({ tot }) {
  const items = [['th.tot.sections', tot.sections], ['th.tot.questions', tot.questions], ['th.tot.time', t('th.min', { n: tot.minutes })], ['th.tot.marks', tot.marks]];
  return (
    <dl className="th-totals" data-testid="th-totals" aria-live="polite">
      {items.map(([k, v]) => <div key={k} className="th-total"><dt className="xs muted">{t(k)}</dt><dd className="th-total-n" data-testid={`th-tot-${k.split('.').pop()}`}>{v}</dd></div>)}
    </dl>
  );
}

/** Sections: pick, count, level, remove; add one that isn't in the test yet. */
export function SectionRows({ sections, catalog, levels, onChange }) {
  const by = Object.fromEntries(catalog.map((c) => [c.key, c]));
  const unused = catalog.filter((c) => !sections.some((s) => s.key === c.key));
  const set = (i, patch) => onChange(sections.map((s, k) => (k === i ? { ...s, ...patch } : s)));
  return (
    <div className="stack g8" data-testid="th-sections">
      {sections.map((s, i) => {
        const c = by[s.key];
        const short = shortOf(s, catalog);
        return (
          <div key={s.key} className="th-sec" data-testid={`th-sec-${s.key}`}>
            <label className="field th-sec-name"><span className="label">{t('th.section')}</span>
              <select className="input" value={s.key} onChange={(e) => set(i, { key: e.target.value })} data-testid={`th-sec-key-${i}`}>
                {[c, ...unused].filter(Boolean).map((x) => <option key={x.key} value={x.key}>{x.name}</option>)}
              </select>
            </label>
            <label className="field th-sec-n"><span className="label">{t('th.count')}</span>
              <input className="input" type="number" min={1} max={c?.max || 50} value={s.count} onChange={(e) => set(i, { count: e.target.value })} data-testid={`th-sec-count-${i}`} />
            </label>
            <label className="field th-sec-lv"><span className="label">{t('th.level')}</span>
              <select className="input" value={s.level} onChange={(e) => set(i, { level: e.target.value })} data-testid={`th-sec-level-${i}`}>
                {levels.map((l) => <option key={l.key} value={l.key}>{l.name}</option>)}
              </select>
            </label>
            <span className="xs muted th-sec-marks">{t('th.marks', { n: (Number(s.count) || 0) * (c?.marks || 0) })}</span>
            <button type="button" className="btn btn-ghost og-btn-sm th-sec-x" aria-label={t('th.remove', { name: c?.name || s.key })} onClick={() => onChange(sections.filter((_, k) => k !== i))} disabled={sections.length < 2} data-testid={`th-sec-remove-${i}`}><IcTrash size={16} /></button>
            {short && <span className="xs th-short" role="note" data-testid={`th-short-${s.key}`}><IcAlert size={14} /> {t('th.bankShort', { n: short.have, level: short.level })}</span>}
          </div>
        );
      })}
      {unused.length > 0 && <div><button type="button" className="btn btn-outline og-btn-sm" onClick={() => onChange([...sections, { key: unused[0].key, count: Math.min(10, unused[0].max), level: 'mixed' }])} data-testid="th-add-section"><IcPlus size={16} /> {t('th.addSection')}</button></div>}
    </div>
  );
}

/** The set-up form (a new test, or a draft). */
export function SetupForm({ data, initial, busy, onSave, onCancel, saveText }) {
  const [f, setF] = useState(initial || emptyForm());
  const set = (patch) => setF((x) => ({ ...x, ...patch }));
  const tot = sumUp(f.sections, data.catalog);
  const groups = data.options.groups || [];
  const toggleGroup = (id) => set({ groupIds: f.groupIds.includes(id) ? f.groupIds.filter((g) => g !== id) : [...f.groupIds, id] });
  return (
    <form className="stack g16" data-testid="th-form" onSubmit={(e) => { e.preventDefault(); onSave(formBody(f)); }}>
      <label className="field"><span className="label">{t('th.name')}</span><input className="input" value={f.name} maxLength={80} required onChange={(e) => set({ name: e.target.value })} placeholder={t('th.namePh')} data-testid="th-name" /></label>
      <fieldset className="th-fs stack g8"><legend className="label">{t('th.students')}</legend>
        {groups.length > 1 && (
          <div className="row g8 th-wrap-row" role="group" aria-label={t('th.groups')}>
            <span className="xs muted">{f.groupIds.length ? '' : t('th.allGroups')}</span>
            {groups.map((g) => <label key={g.id} className="row g4 small"><input type="checkbox" checked={f.groupIds.includes(g.id)} onChange={() => toggleGroup(g.id)} data-testid={`th-group-${g.id}`} /> {g.name}</label>)}
          </div>
        )}
        <div className="row g12 th-wrap-row">
          <label className="field"><span className="label">{t('th.batch')}</span><select className="input" value={f.batch} onChange={(e) => set({ batch: e.target.value })} data-testid="th-batch"><option value="">{t('th.allBatches')}</option>{(data.options.batches || []).map((b) => <option key={b} value={b}>{b}</option>)}</select></label>
          <label className="field"><span className="label">{t('th.dept')}</span><select className="input" value={f.dept} onChange={(e) => set({ dept: e.target.value })} data-testid="th-dept"><option value="">{t('th.allDepts')}</option>{(data.options.departments || []).map((d) => <option key={d} value={d}>{d}</option>)}</select></label>
        </div>
        <p className="xs muted">{t('th.shareNote')}</p>
      </fieldset>
      <div className="row g12 th-wrap-row">
        <label className="field"><span className="label">{t('th.day')}</span><input className="input" type="date" value={f.day} required onChange={(e) => set({ day: e.target.value })} data-testid="th-day" /></label>
        <label className="field"><span className="label">{t('th.openTime')}</span><input className="input" type="time" value={f.openTime} required onChange={(e) => set({ openTime: e.target.value })} data-testid="th-open" /></label>
        <label className="field"><span className="label">{t('th.closeTime')}</span><input className="input" type="time" value={f.closeTime} required onChange={(e) => set({ closeTime: e.target.value })} data-testid="th-close" /></label>
        <label className="field"><span className="label">{t('th.minutes')}</span><input className="input" type="number" min={data.rules.minMinutes} max={data.rules.maxMinutes} value={f.minutes} required onChange={(e) => set({ minutes: e.target.value })} data-testid="th-minutes" /></label>
      </div>
      <p className="xs muted">{t('th.minutesHelp')}</p>
      <fieldset className="th-fs stack g8"><legend className="label">{t('th.sections')}</legend>
        <p className="xs muted">{t('th.sectionsHelp')}</p>
        <SectionRows sections={f.sections} catalog={data.catalog} levels={data.levels} onChange={(sections) => set({ sections })} />
        <Totals tot={tot} />
      </fieldset>
      <fieldset className="th-fs stack g8"><legend className="label">{t('th.safeguards')}</legend>
        <p className="xs muted">{t('th.safeHelp')}</p>
        <label className="row g8 small"><input type="checkbox" checked disabled /> {t('th.fullscreen')}</label>
        <label className="row g8 small"><input type="checkbox" checked disabled /> {t('th.oneAttempt')}</label>
        <label className="field th-narrow"><span className="label">{t('th.tabLimit')}</span><select className="input" value={f.tabLimit} onChange={(e) => set({ tabLimit: Number(e.target.value) })} data-testid="th-tabs">{data.rules.tabLimits.map((n) => <option key={n} value={n}>{n}</option>)}</select></label>
        <label className="row g8 small"><input type="checkbox" checked={f.shuffle} onChange={(e) => set({ shuffle: e.target.checked })} data-testid="th-shuffle" /> {t('th.shuffle')}</label>
        <label className="row g8 small"><input type="checkbox" checked={f.blockCopy} onChange={(e) => set({ blockCopy: e.target.checked })} data-testid="th-copy" /> {t('th.blockCopy')}</label>
        <label className="row g8 small"><input type="checkbox" checked={f.showScore} onChange={(e) => set({ showScore: e.target.checked })} data-testid="th-show" /> {t('th.showScore')}</label>
        <label className="field th-narrow"><span className="label">{t('th.cutoff')}</span><input className="input" type="number" min={0} max={100} value={f.cutoff} onChange={(e) => set({ cutoff: e.target.value })} data-testid="th-cutoff" /></label>
        <p className="xs muted">{t('th.cutoffHelp')}</p>
      </fieldset>
      <div className="row g8">
        <button type="submit" className="btn btn-primary og-btn-sm" disabled={busy || !f.sections.length} data-testid="th-save">{saveText || t('th.saveDraft')}</button>
        {onCancel && <button type="button" className="btn btn-ghost og-btn-sm" onClick={onCancel}>{t('th.cancel')}</button>}
      </div>
    </form>
  );
}

function Numbers({ items }) {
  return <div className="th-nums">{items.map(([label, value, id]) => <div key={id} className="th-num" data-testid={`th-n-${id}`}><span className="th-num-v">{value ?? '-'}</span><span className="xs muted">{label}</span></div>)}</div>;
}

const flagText = (r) => (r.flags || []).map((f) => f.label).join('; ');

/** Live: counts and one row per student; refreshes every 30 seconds; extra time for one student. */
export function LiveView({ orgId, testId, toast, timer = setInterval }) {
  const st = useApi(`${base(orgId)}/${testId}/live`);
  const [busy, run] = useAction(toast);
  const [extra, setExtra] = useState(null);
  const [mins, setMins] = useState(10);
  const { reload } = st;
  useEffect(() => {
    const id = timer(() => reload(), 30000);
    return () => clearInterval(id);
  }, [reload, timer]);
  return (
    <Loading st={st}>{(d) => (
      <div className="stack g12" data-testid="th-live">
        <Numbers items={[[t('th.live.started'), d.counts.started, 'started'], [t('th.live.submitted'), d.counts.submitted, 'submitted'], [t('th.live.inProgress'), d.counts.inProgress, 'progress'], [t('th.live.flagged'), d.counts.flagged, 'flagged'], [t('th.live.notStarted'), d.counts.notStarted, 'waiting']]} />
        <div className="row between g8 th-wrap-row"><span className="xs muted">{t('th.live.refresh', { n: d.refreshSeconds })}</span><button type="button" className="btn btn-ghost og-btn-sm" onClick={reload} data-testid="th-refresh"><IcRefresh size={16} /> {t('th.live.refreshNow')}</button></div>
        {d.rows.length === 0 ? <p className="small muted">{t('th.noStudents')}</p> : (
          <div className="th-wrap" role="region" aria-label={t('th.tab.live')} tabIndex={0}>
            <table className="table mtable th-table" data-testid="th-live-table">
              <thead><tr><th>{t('th.col.name')}</th><th>{t('th.col.state')}</th><th>{t('th.col.time')}</th><th>{t('th.col.tabs')}</th><th>{t('th.col.flags')}</th>{d.canManage && <th><span className="sr-only">{t('th.extra')}</span></th>}</tr></thead>
              <tbody>{d.rows.map((r) => (
                <tr key={r.id} data-testid="th-live-row">
                  <td className="small" data-label={t('th.col.name')}><span className="stack g2">{r.name}<span className="xs muted">{[r.roll, r.group].filter(Boolean).join(' · ')}</span></span></td>
                  <td className="small" data-label={t('th.col.state')}>{t(`th.state.${r.status}`)}{r.extraMinutes ? <span className="xs muted"> (+{r.extraMinutes} min)</span> : null}</td>
                  <td className="small" data-label={t('th.col.time')}>{timeUsed(r.seconds)}</td>
                  <td className="small" data-label={t('th.col.tabs')}>{r.tab}</td>
                  <td className="small" data-label={t('th.col.flags')}>{r.flagged ? <span className="th-flag"><IcFlag size={14} /> {flagText(r)}</span> : ''}</td>
                  {d.canManage && <td className="small">{r.status !== 'submitted' && <button type="button" className="btn btn-outline og-btn-sm" onClick={() => setExtra(r)} data-testid={`th-extra-${r.id}`}><IcClock size={14} /> {t('th.extra')}</button>}</td>}
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
        {extra && (
          <Dialog title={t('th.extraFor', { name: extra.name })} onClose={() => setExtra(null)}>
            <form className="stack g12" onSubmit={async (e) => {
              e.preventDefault();
              const r = await run(() => http(`${base(orgId)}/${testId}/extra-time`, { method: 'POST', body: { id: extra.id, minutes: Number(mins) } }));
              if (r) { toast(t('th.extraDone', { n: mins, name: extra.name })); setExtra(null); reload(); }
            }}>
              <label className="field"><span className="label">{t('th.extraMinutes')}</span><input className="input" type="number" min={1} max={60} value={mins} onChange={(e) => setMins(e.target.value)} data-testid="th-extra-minutes" /></label>
              <p className="xs muted">{t('th.extraNote')}</p>
              <div className="row g8"><button type="submit" className="btn btn-primary og-btn-sm" disabled={busy} data-testid="th-extra-give">{t('th.extraGive')}</button><button type="button" className="btn btn-ghost og-btn-sm" onClick={() => setExtra(null)}>{t('th.cancel')}</button></div>
            </form>
          </Dialog>
        )}
      </div>
    )}</Loading>
  );
}

/** Results: the numbers, the ranked table with section scores and flags, Export Excel, Share scores. */
export function ResultsView({ orgId, testId, toast, canExport, save = saveResults }) {
  const st = useApi(`${base(orgId)}/${testId}/results`);
  const [busy, run] = useAction(toast);
  return (
    <Loading st={st}>{(d) => {
      const s = d.stats;
      return (
        <div className="stack g12" data-testid="th-results">
          <Numbers items={[[t('th.res.average'), s.average == null ? null : `${s.average} (${s.averagePct}%)`, 'average'], [t('th.res.highest'), s.highest == null ? null : `${s.highest} (${s.highestPct}%)`, 'highest'], [t('th.res.cleared', { cut: s.cutoff }), s.clearedPct == null ? null : `${s.clearedPct}%`, 'cleared'], [t('th.res.flagged'), s.flagged, 'flagged']]} />
          <p className="xs muted">{t('th.res.submittedOf', { n: s.submitted, of: s.invited })} · {t('th.flagNote')}</p>
          {d.canManage && (
            <div className="row g8 th-wrap-row">
              {canExport && <button type="button" className="btn btn-outline og-btn-sm" disabled={busy || !d.rows.length} data-testid="th-export" onClick={() => run(async () => { await save(await http(`${base(orgId)}/${testId}/export`)); }, t('th.exported'))}><IcDownload size={16} /> {t('th.export')}</button>}
              <button type="button" className="btn btn-outline og-btn-sm" disabled={busy} data-testid="th-share" onClick={() => run(async () => { await http(`${base(orgId)}/${testId}/share`, { method: 'POST', body: { on: !d.test.shared } }); st.reload(); }, d.test.shared ? t('th.sharedOff') : t('th.sharedOn'))}><IcShare size={16} /> {d.test.shared ? t('th.unshare') : t('th.share')}</button>
              <span className="xs muted" data-testid="th-shared">{d.test.shared ? t('th.sharedOn') : t('th.sharedOff')}</span>
            </div>
          )}
          {d.rows.length === 0 ? <p className="small muted" data-testid="th-no-results">{t('th.noResults')}</p> : (
            <div className="th-wrap" role="region" aria-label={t('th.tab.results')} tabIndex={0}>
              <table className="table mtable th-table" data-testid="th-res-table">
                <thead><tr><th>{t('th.col.rank')}</th><th>{t('th.col.name')}</th><th>{t('th.col.score')}</th>{d.columns.map((c) => <th key={c.key}>{c.name}</th>)}<th>{t('th.col.time')}</th><th>{t('th.col.flags')}</th></tr></thead>
                <tbody>{d.rows.map((r) => (
                  <tr key={r.id} data-testid="th-res-row">
                    <td className="small" data-label={t('th.col.rank')}>{r.rank}</td>
                    <td className="small" data-label={t('th.col.name')}><span className="stack g2">{r.name}<span className="xs muted">{[r.roll, r.dept].filter(Boolean).join(' · ')}</span></span></td>
                    <td className="small" data-label={t('th.col.score')}><strong>{r.score}</strong>/{r.max} <span className="xs muted">({r.pct}%)</span></td>
                    {r.sections.map((x, i) => <td key={x.key} className="small" data-label={d.columns[i]?.name}>{x.score}/{x.max}</td>)}
                    <td className="small" data-label={t('th.col.time')}>{timeUsed(r.seconds)}</td>
                    <td className="small" data-label={t('th.col.flags')}>{r.flags.length ? <span className="th-flag"><IcFlag size={14} /> {flagText(r)}</span> : ''}</td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          )}
        </div>
      );
    }}</Loading>
  );
}

/** One test: the set-up (a draft can be changed, previewed, published or deleted), Live and Results. */
export function TestDetail({ orgId, testId, data, onBack, onChanged, toast }) {
  const st = useApi(`${base(orgId)}/${testId}`);
  const [busy, run] = useAction(toast);
  const [tab, setTab] = useState('setup');
  const [preview, setPreview] = useState(null);
  const canManage = data.canManage;
  const open = useCallback(async () => { const p = await run(() => http(`${base(orgId)}/${testId}/preview`)); if (p) setPreview(p); }, [orgId, testId, run]);
  return (
    <Loading st={st}>{(x) => (
      <div className="stack g16" data-testid="th-detail">
        <div className="row between g8 th-wrap-row">
          <button type="button" className="btn btn-ghost og-btn-sm" onClick={onBack} data-testid="th-back">{t('th.back')}</button>
          <span className="row g8"><PhaseChip phase={x.phase} /><span className="small muted">{x.when}</span></span>
        </div>
        <h2 className="h4">{x.name}</h2>
        {x.phase !== 'draft' && (
          <div className="th-tabs" role="tablist" aria-label={x.name}>
            {['setup', 'live', 'results'].map((k) => <button key={k} type="button" role="tab" aria-selected={tab === k} className="th-tabbtn" onClick={() => setTab(k)} data-testid={`th-tab-${k}`}>{t(`th.tab.${k}`)}</button>)}
          </div>
        )}
        {tab === 'live' && <LiveView orgId={orgId} testId={testId} toast={toast} />}
        {tab === 'results' && <ResultsView orgId={orgId} testId={testId} toast={toast} canExport={data.canExport} />}
        {tab === 'setup' && (x.phase === 'draft' && canManage ? (
          <>
            <SetupForm data={data} initial={formFrom(x)} busy={busy} saveText={t('th.saveChanges')} onSave={async (b) => { if (await run(() => http(`${base(orgId)}/${testId}`, { method: 'PUT', body: b }), t('th.saved'))) { st.reload(); onChanged(); } }} />
            <div className="well stack g8">
              <p className="small">{t('th.publishNote')}</p>
              <div className="row g8 th-wrap-row">
                <button type="button" className="btn btn-outline og-btn-sm" onClick={open} disabled={busy} data-testid="th-preview"><IcEye size={16} /> {t('th.preview')}</button>
                <button type="button" className="btn btn-primary og-btn-sm" disabled={busy} data-testid="th-publish" onClick={async () => { const r = await run(() => http(`${base(orgId)}/${testId}/publish`, { method: 'POST' })); if (r) { toast(t('th.published', { n: r.invited, sent: r.emailed?.sent ?? 0 })); st.reload(); onChanged(); } }}><IcUsers size={16} /> {t('th.publish')}</button>
                <button type="button" className="btn btn-ghost og-btn-sm" disabled={busy} data-testid="th-delete" onClick={async () => { if (await run(() => http(`${base(orgId)}/${testId}`, { method: 'DELETE' }), t('th.deleted')) !== undefined) { onChanged(); onBack(); } }}><IcTrash size={16} /> {t('th.delete')}</button>
              </div>
            </div>
          </>
        ) : (
          <div className="stack g12" data-testid="th-summary">
            <dl className="th-facts small">
              <div><dt className="muted">{t('th.students')}</dt><dd>{x.groups.length ? x.groups.join(', ') : t('th.allGroups')}{x.batch ? ` · ${t('th.batch')} ${x.batch}` : ''}{x.dept ? ` · ${x.dept}` : ''}{x.phase !== 'draft' ? ` · ${x.invited}` : ''}</dd></div>
              <div><dt className="muted">{t('th.minutes')}</dt><dd>{x.minutes}</dd></div>
              <div><dt className="muted">{t('th.sections')}</dt><dd>{x.sections.map((s) => `${s.name} (${s.count}, ${s.levelName})`).join(', ')}</dd></div>
              <div><dt className="muted">{t('th.safeguards')}</dt><dd>{[t('th.fullscreen'), `${t('th.tabLimit')}: ${x.rules.tabLimit}`, x.rules.shuffle && t('th.shuffle'), x.rules.blockCopy && t('th.blockCopy'), x.rules.showScore && t('th.showScore')].filter(Boolean).join(' · ')}</dd></div>
            </dl>
            <Totals tot={x.totals} />
            <div><button type="button" className="btn btn-outline og-btn-sm" onClick={open} disabled={busy} data-testid="th-preview"><IcEye size={16} /> {t('th.preview')}</button></div>
          </div>
        ))}
        {preview && (
          <Dialog title={t('th.preview')} wide onClose={() => setPreview(null)}>
            <div className="stack g12" data-testid="th-preview-box">
              <p className="xs muted">{t('th.previewNote')}</p>
              <PaperPreview paper={preview.paper} privacy={preview.privacy} />
            </div>
          </Dialog>
        )}
      </div>
    )}</Loading>
  );
}

export default function TestHall({ orgId }) {
  const toast = useToast();
  const st = useApi(base(orgId));
  const [busy, run] = useAction(toast);
  const [mode, setMode] = useState(null); // null | 'new' | test id
  return (
    <section className="mcard stack g16 th" aria-labelledby="th-title" data-testid="test-hall">
      <div className="row between g8 th-wrap-row">
        <span className="stack g4"><h2 className="h4" id="th-title">{t('th.title')}</h2><span className="small muted">{t('th.sub')}</span></span>
        {st.data?.canManage && !mode && <button type="button" className="btn btn-primary og-btn-sm" onClick={() => setMode('new')} data-testid="th-new"><IcPlus size={16} /> {t('th.new')}</button>}
      </div>
      <Loading st={st}>{(d) => {
        if (mode === 'new') {
          return <SetupForm data={d} busy={busy} onCancel={() => setMode(null)} onSave={async (b) => { const r = await run(() => http(base(orgId), { method: 'POST', body: b }), t('th.saved')); if (r) { st.reload(); setMode(r.id); } }} />;
        }
        if (mode) return <TestDetail orgId={orgId} testId={mode} data={d} toast={toast} onBack={() => setMode(null)} onChanged={st.reload} />;
        return (
          <>
            {!d.canManage && <p className="small muted" data-testid="th-viewonly">{t('th.viewOnly')}</p>}
            {d.tests.length ? <TestList tests={d.tests} onOpen={setMode} /> : <div data-testid="th-empty"><Empty compact shape="college" tint="college" title={t('th.none')}>{d.canManage ? t('th.noneManage') : t('th.noneView')}</Empty></div>}
          </>
        );
      }}</Loading>
      {busy && <span className="sr-only" role="status"><Spinner /></span>}
    </section>
  );
}
