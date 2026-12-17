// Department coordinators (PR D): the Team page's access fields (departments and the five permission switches), the
// access chips on each person, the read-only plan and seats card for a coordinator whose "billing" switch is on, and
// which portal pages a department-limited coordinator gets. The server decides everything (app/orgs/coord.py): these
// only arrange it. Built in nm7's own Team page style (me-kit cards and chips).
import { useState } from 'react';
import { LIMITS, limitText, usagePct } from '../../lib/orgBilling';
import { Loading, useApi } from '../admin/live/common';
import { Chip, MeCard } from '../me/kit';
import { IcPlus, IcWallet, IcX } from '../../components/icons';
import { PERM_DEFAULTS, PERM_KEYS, cs } from './coordStrings';
import '../../styles/org-signup.css';

const sameDept = (a, b) => a.trim().toLowerCase() === b.trim().toLowerCase();

/** Departments (all, or some from the college's list plus any typed) and, for a coordinator, the switches. */
export function AccessFields({ value, onChange, options = [], role = 'coordinator', idPrefix = 'ca' }) {
  const t = cs();
  const [typed, setTyped] = useState('');
  const depts = value.departments;
  const perms = value.perms || PERM_DEFAULTS;
  const set = (patch) => onChange({ ...value, ...patch });
  const toggle = (d, on) => set({ departments: on ? [...(depts || []), d] : (depts || []).filter((x) => !sameDept(x, d)) });
  const addTyped = () => {
    const d = typed.split(/\s+/).join(' ').trim();
    if (d && !(depts || []).some((x) => sameDept(x, d))) toggle(d, true);
    setTyped('');
  };
  const choices = [...options, ...(depts || []).filter((d) => !options.some((o) => sameDept(o, d)))];
  return (
    <div className="stack g12" data-testid={`${idPrefix}-access`}>
      <fieldset className="ot-groups">
        <legend className="label">{t('co.departments')}</legend>
        <label className="ot-choice"><input type="radio" checked={depts === null} onChange={() => set({ departments: null })} /> {t('co.allDepts')}</label>
        <label className="ot-choice"><input type="radio" checked={depts !== null} onChange={() => set({ departments: [] })} data-testid={`${idPrefix}-some`} /> {t('co.someDepts')}</label>
        {depts !== null && (
          <div className="stack g8">
            <div className="ot-group-picks">
              {choices.map((d) => <label key={d} className="ot-choice ot-pick"><input type="checkbox" checked={depts.some((x) => sameDept(x, d))} onChange={(e) => toggle(d, e.target.checked)} /> {d}</label>)}
            </div>
            <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'flex-end' }}>
              <div className="field" style={{ minWidth: 0, flex: '1 1 180px' }}>
                <label className="label" htmlFor={`${idPrefix}-dept`}>{t('co.addDept')}</label>
                <input id={`${idPrefix}-dept`} className="input" maxLength={80} value={typed} onChange={(e) => setTyped(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addTyped(); } }} />
              </div>
              <button type="button" className="btn btn-outline" onClick={addTyped} disabled={!typed.trim()}><IcPlus size={16} /> {t('co.add')}</button>
            </div>
            <span className="xs muted">{t('co.addDeptHint')}</span>
            {depts.length === 0 && <span className="xs" role="status" style={{ color: 'var(--warning)' }}>{t('co.noDepts')}</span>}
          </div>
        )}
      </fieldset>
      {role === 'coordinator' && (
        <fieldset className="ot-groups">
          <legend className="label">{t('co.perms')}</legend>
          {PERM_KEYS.map((k) => (
            <label key={k} className="ot-choice"><input type="checkbox" checked={!!perms[k]} onChange={(e) => set({ perms: { ...perms, [k]: e.target.checked } })} data-testid={`${idPrefix}-p-${k}`} /> {t(`co.p.${k}`)}</label>
          ))}
          <span className="xs muted">{t('co.permsHelp')}</span>
        </fieldset>
      )}
    </div>
  );
}

/** A person's departments and switches as chips (nothing extra for every department with every switch on). */
export function AccessChips({ s }) {
  const t = cs();
  const on = s.perms ? PERM_KEYS.filter((k) => s.perms[k]) : null;
  return (
    <>
      {s.departments ? s.departments.map((d) => <Chip key={d} tone="neutral">{d}</Chip>) : null}
      {on && on.length < PERM_KEYS.length ? <Chip tone="neutral" title={on.map((k) => t(`co.p.${k}`)).join(', ')}>{t('co.offCount', { n: on.length })}</Chip> : null}
    </>
  );
}

/** Whether the access form can be sent: some departments means at least one. */
export const accessReady = (v) => v.departments === null || v.departments.length > 0;

/** The edit form under a person on the Team page. */
export function AccessEditor({ s, options, onSave, onCancel, busy }) {
  const t = cs();
  const [v, setV] = useState({ departments: s.departments ?? null, perms: s.perms || PERM_DEFAULTS });
  return (
    <form className="stack g12" aria-label={t('co.edit')} onSubmit={(e) => { e.preventDefault(); onSave(s.role === 'coordinator' ? v : { departments: v.departments }); }} data-testid="co-editor">
      <AccessFields value={v} onChange={setV} options={options} role={s.role} idPrefix={`ce-${s.id}`} />
      <div className="row g8">
        <button type="submit" className="btn btn-signal" disabled={busy || !accessReady(v)}>{t('co.save')}</button>
        <button type="button" className="btn btn-outline" onClick={onCancel}><IcX size={16} /> {t('co.cancel')}</button>
      </div>
    </form>
  );
}

/** Plan and seats, read only (a coordinator whose "see billing and seats" switch is on). */
export function PlanSeatsView({ d }) {
  const t = cs();
  const s = d.summary;
  return (
    <MeCard label={t('co.planTitle')} title={t('co.planTitle')} sub={t('co.planSub')} icon={<IcWallet />} testid="co-plan">
      <p className="small"><strong>{t('co.plan')}: {s.planName}</strong>{s.endsOn ? ` · ${t('co.ends', { d: s.endsOn })}` : ''}</p>
      <div className="ob-usage">
        {LIMITS.map(([k, label]) => {
          const pct = usagePct(s.usage[k], s.limits[k]);
          return (
            <div key={k} className="ob-use">
              <span className="ob-use-l">{label}</span>
              <span className="ob-use-n"><strong>{Number(s.usage[k] || 0).toLocaleString('en-IN')}</strong> <span className="muted">/ {limitText(s.limits[k])}</span></span>
              {pct !== null && <div role="meter" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct} className="ob-meter"><div style={{ width: `${pct}%` }} /></div>}
            </div>
          );
        })}
      </div>
    </MeCard>
  );
}

export function PlanSeats({ orgId }) {
  const st = useApi(`/api/org/${encodeURIComponent(orgId)}/coordinators/billing`);
  return <Loading st={st}>{(d) => <PlanSeatsView d={d} />}</Loading>;
}

/** The portal pages a department-limited coordinator may open (the server answers 404 for the rest). Reports and
 * Company prep packs (D2) are the Dashboard's reports and sprints on their own pages, scoped like the Dashboard. */
export const DEPT_PAGES = ['/dashboard', '/test-hall', '/prep-packs', '/drives', '/reports', '/billing'];

/** Which side-menu entries to show: everything as before, or (some departments) only the department-aware pages. */
export function allowedPage(home, to) {
  const p = home?.perms || {};
  if (to === '/billing') return !!(home?.isOwner || p.billing);
  if (to === '/drives' && p.drives === false) return false;
  if (!home?.departments) return true;
  return DEPT_PAGES.includes(to);
}
