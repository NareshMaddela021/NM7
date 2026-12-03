// The first Auto Apply (Phase 3, A1), now inside the one Auto Apply page (/me/auto-apply/v2). Its parts:
// - ResumeFix: the gate (the resume's ATS score must be 60+, else what to fix, with links to the exact section);
// - ClassicRules: the rules form with the consent tick and "what will happen" in plain words;
// - ClassicStatus: the big Pause / Resume button with the summary emails switch;
// - ClassicLists: what waits for the person and what was applied (AutoItems) with this week's card.
// The default export is the page for people the Auto Apply 2.0 launch switch doesn't let in yet: the same parts as
// tabs (Applied, Rules, Resume score), so nobody lands on a dead end. 2.0 users see these parts in its "Resume score"
// and "Earlier" tabs. English, Telugu and Hindi (pages.json, aa.*). No pop-up dialogs.
import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import LangSwitch from '../../components/LangSwitch';
import { useToast } from '../../components/ui';
import { useLang } from '../../lib/i18n';
import { EXPERIENCE, JOB_TYPES } from '../../lib/jobBoard';
import { http } from '../../services/http';
import AutoItems from './AutoItems';
import AutoSummaryCard, { SummaryEmails } from './AutoSummaryCard';
import { MeHead } from './MeLayout';
import { FieldGroup, ScoreRing, Skel, StickyBar } from './kit';
import { AutoBonus } from './AutoBonus';
import '../../styles/me-jobs.css';
import '../../styles/me-aa2.css';
import { IcSettings } from '../../components/icons';

export const V1 = '/api/me/auto-apply';
// new words for the merged page: English only (Telugu and Hindi are hidden on the site; t() keeps the rest)
export const EN = {
  okTitle: 'Your resume is ready', ok: (score, need) => `ATS score ${score} of 100. Auto Apply needs ${need}.`, more: 'See your full resume check',
  tabs: { applied: 'Applied', rules: 'Rules', fix: 'Resume score' },
  earlier: 'Jobs from the first Auto Apply: questions to answer, jobs to approve and what was applied.', earlierRules: 'Rules for the first Auto Apply',
};
const list = (s) => String(s || '').split(',').map((x) => x.trim()).filter(Boolean);
const toForm = (s) => ({ ...s, roles: s.roles.join(', '), cities: s.cities.join(', '), avoid: s.avoid.join(', '), minSalary: s.minSalary ? String(s.minSalary / 100000) : '' });
const rupees = (lakh) => (String(lakh).trim() ? Math.round(Number(String(lakh).replace(/[^\d.]/g, '')) * 100000) : null);

/** The plain-words summary of what Auto Apply will do with these settings. */
export function willHappen(f, limits, t) {
  const roles = list(f.roles);
  const cities = list(f.cities);
  const where = cities.length ? (f.remote ? t('aa.will.whereRemote', { cities: cities.join(', ') }) : t('aa.will.where', { cities: cities.join(', ') })) : (f.remote ? t('aa.will.anywhereRemote') : t('aa.will.anywhere'));
  const out = [
    roles.length ? t('aa.will.find', { roles: roles.join(', '), where }) : t('aa.will.noRole', { where }), // item 32: no "—"
    t('aa.will.score', { n: f.minScore }),
    t('aa.will.limit', { n: f.dailyLimit, cap: limits.companyCap }),
    t('aa.will.channels'),
    t('aa.will.stuck'),
  ];
  if (f.experience.length) out.splice(1, 0, t('aa.will.exp', { list: f.experience.map((x) => t(`jobs.exp.${x}`)).join(', ') }));
  if (rupees(f.minSalary)) out.splice(2, 0, t('aa.will.salary', { lakh: f.minSalary }));
  if (list(f.avoid).length) out.push(t('aa.will.avoid', { list: list(f.avoid).join(', ') }));
  return out;
}

/** The tabs of the page for people without 2.0: Applied (once set up), Rules, Resume score. */
export function classicTabs(setUp) { return setUp ? ['applied', 'rules', 'fix'] : ['rules', 'fix']; }
// a 2.0 tab asked for (a link from an email, the pill) shows the closest list here
const TO_APPLIED = ['tracker', 'replies', 'week', 'ready', 'approve', 'waiting', 'suggested', 'email', 'prep'];
export function classicTab(asked, setUp) {
  const tabs = classicTabs(setUp);
  if (tabs.includes(asked)) return asked;
  if (setUp && TO_APPLIED.includes(asked)) return 'applied';
  return tabs[0];
}

/** The resume check: what to fix, with the ATS score; or, when it passes, that it is ready. */
export function ResumeFix({ g, t, always = false }) {
  if (g.ok) {
    if (!always) return null;
    return (
      <section className="mcard stack g12" aria-labelledby="aa-fixok-h" data-testid="aa-fix-ok" lang="en">
        <header className="mcard-h">
          <span className="mcard-ht"><h2 id="aa-fixok-h" className="mcard-title">{EN.okTitle}</h2><span className="mcard-sub">{EN.ok(g.score, g.need)}</span></span>
          {g.score != null && <ScoreRing value={g.score} size={84} good={g.need} fair={Math.max(0, g.need - 15)} label={EN.okTitle} />}
        </header>
        {g.resume && <span className="xs muted">{t('aa.gate.resume', { name: g.resume.name })}</span>}
        <Link to="/me/ats" className="small" style={{ fontWeight: 700 }}>{EN.more}</Link>
      </section>
    );
  }
  return (
    <section className="mcard mcard-warn stack g12" aria-labelledby="aa-gate-h" data-testid="aa-gate">
      <header className="mcard-h">
        <span className="mcard-ic" aria-hidden="true">!</span>
        <span className="mcard-ht"><h2 id="aa-gate-h" className="mcard-title">{t('aa.gate.title')}</h2><span className="mcard-sub">{g.score == null ? t('aa.gate.noResume') : t('aa.gate.score', { score: g.score, need: g.need })}</span></span>
        {g.score != null && <ScoreRing value={g.score} size={84} good={g.need} fair={Math.max(0, g.need - 15)} label={t('aa.gate.title')} />}
      </header>
      <ol className="msteps" data-testid="aa-fixes">
        {g.fixes.map((x, i) => <li key={x.key}><span className="msteps-dot" aria-hidden="true">{i + 1}</span><Link to={x.path} className="small" style={{ alignSelf: 'center', fontWeight: 700 }}>{t(`aa.fix.${x.key}`)}</Link></li>)}
      </ol>
      {g.resume && <span className="xs muted">{t('aa.gate.resume', { name: g.resume.name })}</span>}
    </section>
  );
}

/** The first Auto Apply's rules: roles, places, pay, score, limit, companies to avoid, and the consent tick. */
export function ClassicRules({ d, onSaved, t, toast }) {
  const [f, setF] = useState(() => toForm(d.settings));
  const [consent, setConsent] = useState(false);
  const [ideas, setIdeas] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  useEffect(() => { http(`${V1}/suggest`).then(setIdeas, () => {}); }, []);
  const s = d.settings;
  const g = d.gate;
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const toggle = (k, v) => setF({ ...f, [k]: f[k].includes(v) ? f[k].filter((x) => x !== v) : [...f[k], v] });
  const addRole = (r) => { const cur = list(f.roles); if (!cur.some((x) => x.toLowerCase() === r.toLowerCase())) setF({ ...f, roles: [...cur, r].join(', ') }); };
  const save = async (e) => {
    e.preventDefault();
    setBusy(true); setErr('');
    try {
      const body = { roles: list(f.roles), cities: list(f.cities), remote: f.remote, experience: f.experience, minSalary: rupees(f.minSalary), minScore: Number(f.minScore), dailyLimit: Number(f.dailyLimit), avoid: list(f.avoid), jobTypes: f.jobTypes, consent };
      const x = await http(V1, { method: 'PUT', body });
      setF(toForm(x.settings)); onSaved(x); toast(s.setUp ? t('aa.saved') : t('aa.started'));
    } catch (x) { setErr(x.message); } finally { setBusy(false); }
  };
  return (
    <form className="mcard stack g16" onSubmit={save} aria-labelledby="aa-form-h" data-testid="aa-form">
      <header className="mcard-h">
        <span className="mcard-ic violet" aria-hidden="true"><IcSettings /></span>
        <span className="mcard-ht"><h2 id="aa-form-h" className="mcard-title">{t('aa.formTitle')}</h2></span>
      </header>
      <FieldGroup>
        <div className="field full">
          <label className="label" htmlFor="aa-roles">{t('aa.f.roles')}</label>
          <input id="aa-roles" className="input" value={f.roles} onChange={set('roles')} placeholder={t('aa.f.rolesHint')} />
          {ideas && (ideas.roles.length > 0 || ideas.skills.length > 0) && (
            <div className="maa-ideas" aria-label={t('aa.f.ideas')}>
              {[...ideas.roles.slice(0, 8), ...ideas.skills.slice(0, 6)].map((r) => <button key={r} type="button" className="badge b-neutral aa-chip" onClick={() => addRole(r)}>+ {r}</button>)}
            </div>
          )}
        </div>
        <fieldset className="stack g8 full" style={{ border: 0, margin: 0, padding: 0 }}>
          <legend className="label">{t('aa.f.jobTypes')}</legend>
          <div className="maa-checks">{JOB_TYPES.map((x) => <label key={x}><input type="checkbox" checked={f.jobTypes.includes(x)} onChange={() => toggle('jobTypes', x)} /> {t(`jobs.type.${x}`)}</label>)}</div>
        </fieldset>
      </FieldGroup>
      <FieldGroup>
        <div className="field full"><label className="label" htmlFor="aa-cities">{t('aa.f.cities')}</label><input id="aa-cities" className="input" value={f.cities} onChange={set('cities')} placeholder="Hyderabad, Pune" /></div>
        <div className="maa-checks full"><label><input type="checkbox" checked={f.remote} onChange={(e) => setF({ ...f, remote: e.target.checked })} /> {t('aa.f.remote')}</label></div>
      </FieldGroup>
      <FieldGroup>
        <fieldset className="stack g8 full" style={{ border: 0, margin: 0, padding: 0 }}>
          <legend className="label">{t('aa.f.experience')}</legend>
          <div className="maa-checks">{EXPERIENCE.map((x) => <label key={x}><input type="checkbox" checked={f.experience.includes(x)} onChange={() => toggle('experience', x)} /> {t(`jobs.exp.${x}`)}</label>)}</div>
        </fieldset>
        <div className="field"><label className="label" htmlFor="aa-salary">{t('aa.f.salary')}</label><input id="aa-salary" className="input" inputMode="decimal" value={f.minSalary} onChange={set('minSalary')} placeholder="3" /></div>
        <div className="field"><label className="label" htmlFor="aa-score">{t('aa.f.score')}</label><input id="aa-score" className="input" type="number" min={50} max={100} step={1} value={f.minScore} onChange={set('minScore')} /></div>
        <div className="field"><label className="label" htmlFor="aa-limit">{t('aa.f.limit', { max: d.limits.maxDailyLimit })}</label><input id="aa-limit" className="input" type="number" min={1} max={d.limits.maxDailyLimit} step={1} value={f.dailyLimit} onChange={set('dailyLimit')} /></div>
        <div className="field full"><label className="label" htmlFor="aa-avoid">{t('aa.f.avoid')}</label><input id="aa-avoid" className="input" value={f.avoid} onChange={set('avoid')} /></div>
      </FieldGroup>
      <section className="maa-will stack g8" aria-labelledby="aa-will-h" data-testid="aa-will">
        <strong id="aa-will-h" className="small">{t('aa.will.title')}</strong>
        <ul className="small">{willHappen(f, d.limits, t).map((x, i) => <li key={i}>{x}</li>)}</ul>
      </section>
      {!s.setUp && (
        <label className="maa-consent">
          <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} data-testid="aa-consent" />
          <span>{t('aa.consent')}</span>
        </label>
      )}
      {err && <p className="error" role="alert" style={{ margin: 0 }}>{err}</p>}
      <StickyBar label={t('aa.formTitle')}>
        <button type="submit" className="btn btn-signal" disabled={busy || (!s.setUp && !g.ok)} data-testid="aa-save">{busy ? t('jobs.loading') : s.setUp ? t('aa.save') : t('aa.start')}</button>
        <Link to="/me/jobs" className="btn btn-outline">{t('aa.manual')}</Link>
      </StickyBar>
    </form>
  );
}

/** On / paused, the big Pause / Resume button, the summary emails switch. */
export function ClassicStatus({ d, onSaved, t, toast }) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const s = d.settings;
  const pause = async (paused) => {
    setBusy(true); setErr('');
    try { onSaved(await http(`${V1}/pause`, { method: 'POST', body: { paused } })); toast(paused ? t('aa.pausedToast') : t('aa.resumedToast')); } catch (x) { setErr(x.message); } finally { setBusy(false); }
  };
  return (
    <section className="mcard mcard-accent" aria-label={t('aa.statusTitle')} data-testid="aa-status">
      <div className="maa-hero">
        <div className="maa-state">
          <span className={`maa-dot ${s.on ? '' : 'off'}`} aria-hidden="true">{s.on ? '⟳' : 'II'}</span>
          <span className="stack g4" style={{ minWidth: 0 }}>
            <strong className={`maa-state-t ${s.on ? '' : 'muted'}`} data-testid="aa-state">{s.on ? t('aa.on') : t('aa.off')}</strong>
            {s.on && d.previewLeft > 0 && <span className="small muted" data-testid="aa-preview">{t('aa.preview', { n: d.previewLeft })}</span>}
          </span>
        </div>
        <button type="button" className={`btn ${s.on ? 'btn-outline' : 'btn-signal'} aa-big`} disabled={busy} onClick={() => pause(s.on)} data-testid="aa-pause">{s.on ? t('aa.pause') : t('aa.resume')}</button>
      </div>
      {err && <p className="error" role="alert" style={{ margin: 0 }}>{err}</p>}
      <div className="mspread">
        <SummaryEmails t={t} />
        <Link to="/me/jobs" className="small" style={{ fontWeight: 700 }}>{t('aa.seeApplications')}</Link>
      </div>
    </section>
  );
}

/** What waits for the person and what was applied, with this week's card. */
export function ClassicLists({ t, toast }) {
  return (
    <div className="maa-cols">
      <div className="maa-col"><AutoItems t={t} toast={toast} /></div>
      <div className="maa-col"><AutoSummaryCard week /></div>
    </div>
  );
}

/** Inside 2.0 ("Earlier" tab): the first Auto Apply's lists, its Pause button and its rules. */
export function ClassicEarlier({ d, onSaved, t, toast }) {
  return (
    <div className="stack g16" data-testid="aa-earlier">
      <p className="small muted" style={{ margin: 0 }} lang="en">{EN.earlier}</p>
      {d.settings.setUp && <ClassicStatus d={d} onSaved={onSaved} t={t} toast={toast} />}
      <ClassicLists t={t} toast={toast} />
      {d.settings.setUp && (
        <details className="mcard">
          <summary className="small" style={{ fontWeight: 700, minHeight: 44, display: 'flex', alignItems: 'center' }}>{EN.earlierRules}</summary>
          <ClassicRules d={d} onSaved={onSaved} t={t} toast={toast} />
        </details>
      )}
    </div>
  );
}

/** The one Auto Apply page for people the 2.0 launch switch doesn't let in yet. */
export default function AutoApplyClassic() {
  const [t, lang] = useLang();
  const toast = useToast();
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  const [sp, setSp] = useSearchParams();
  const [bonus, setBonus] = useState(null); // squad invite bonus: +5 a day until a date (AutoBonus)
  useEffect(() => {
    http(V1).then(setD, (e) => setErr(e.message));
    http('/api/me/squad/bonus').then((x) => setBonus(x.bonus), () => {});
  }, []);
  if (err && !d) return <p className="error" role="alert">{err}</p>;
  if (!d) return <Skel cards={2} label={t('jobs.loading')} />;
  const s = d.settings;
  const tab = classicTab(sp.get('tab'), s.setUp);
  const go = (k) => setSp({ tab: k }, { replace: true });
  return (
    <div className="stack g16" lang={lang} data-testid="auto-apply">
      <MeHead title={t('aa.title')} sub={t('aa.sub')} right={<LangSwitch t={t} lang={lang} />} />
      <AutoBonus bonus={bonus} />
      {!d.siteOn && <p className="mcard mcard-tight mcard-warn" role="status" style={{ margin: 0 }} data-testid="aa-site-off">{t('aa.siteOff')}</p>}
      {s.setUp && <ClassicStatus d={d} onSaved={setD} t={t} toast={toast} />}
      <nav className="aa2-tabs" aria-label={t('aa.title')} lang="en">
        {classicTabs(s.setUp).map((k) => (
          <button key={k} type="button" className={`aa2-tab ${tab === k ? 'on' : ''}`} aria-current={tab === k ? 'page' : undefined} onClick={() => go(k)} data-testid={`aa2-tab-${k}`}>
            {EN.tabs[k]}{k === 'fix' && !d.gate.ok ? <span className="aa2-badge">{d.gate.fixes.length}</span> : null}
          </button>
        ))}
      </nav>
      {tab === 'applied' && <ClassicLists t={t} toast={toast} />}
      {tab === 'rules' && <div className="mstack"><ResumeFix g={d.gate} t={t} /><ClassicRules d={d} onSaved={setD} t={t} toast={toast} /></div>}
      {tab === 'fix' && <ResumeFix g={d.gate} t={t} always />}
    </div>
  );
}
