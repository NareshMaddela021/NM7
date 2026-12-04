// Learning paths 2.0 home (/me/learn): "By job role" (search, level, industry chips, Continue learning, Recommended,
// one row of role cards per industry) and "By your degree / branch" (core jobs and roles to switch to).
// Roles are data (content/learnPaths.json); only roles with a roadmap file are ready, the rest say "Coming soon".
import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useToast } from '../../../components/ui';
import { IcArrowRight, IcBell, IcCheck, IcSearch } from '../../../components/icons';
import { useMe } from '../../../lib/customerStore';
import { useJobProfile } from '../../../lib/profileStore';
import {
  DEGREES, INDUSTRIES, ROADMAPS, ROLES, SEARCH_HINT, degreeFrom, isReady, jobsFor, metaLine, profileEducation, recommend,
  TRENDING_NOW, roadState, roleById, searchRoles,
} from '../../../lib/learnPaths';
import { requestRole, useRoadmaps } from '../../../lib/roadmapStore';
import Ring from './Ring';
import '../../../styles/learn2.css';

const LEVELS = [['all', 'All'], ['fresher', 'Fresher'], ['experienced', 'Experienced']];

function useProgressMap(progress) {
  return useMemo(() => Object.fromEntries(progress.filter((p) => ROADMAPS[p.slug]).map((p) => [p.slug, roadState(ROADMAPS[p.slug], p)])), [progress]);
}

export function RoleCard({ role, state, notified, onNotify }) {
  const ready = isReady(role);
  return (
    <article className="lp-card" data-testid={`lp-role-${role.id}`}>
      <div className="lp-card-top">
        <div className="stack g4" style={{ minWidth: 0 }}>
          <strong className="lp-card-title">{role.name}</strong>
          <span className="small muted">{role.line}</span>
        </div>
        {state && <Ring pct={state.pct} label={`${state.pct}% done`} />}
      </div>
      <span className="xs muted">{metaLine(role)}</span>
      <span className="lp-tags">
        {role.fresher && <span className="lp-tag">Fresher friendly</span>}
        {role.popular && <span className="lp-tag lp-tag-hot">Popular</span>}
        {role.trending && <span className="lp-tag lp-tag-trend">Trending</span>}
        {!ready && <span className="lp-tag lp-tag-soon">Coming soon</span>}
      </span>
      {ready
        ? <Link className="btn btn-signal lp-card-go" to={`/me/learn/${role.id}`}>{state ? 'Continue' : 'Start'}<IcArrowRight size={16} /></Link>
        : <button type="button" className="btn btn-outline lp-card-go" aria-pressed={notified} onClick={() => onNotify(role.id, !notified)} data-testid={`lp-notify-${role.id}`}>{notified ? <><IcCheck size={16} />We'll tell you</> : <><IcBell size={16} />Notify me</>}</button>}
    </article>
  );
}

function Row({ roles, map, notify, onNotify, scroll = true }) {
  return (
    <ul className={`lp-row${scroll ? ' lp-scroll' : ''}`}>
      {roles.map((r) => <li key={r.id}><RoleCard role={r} state={map[r.id]} notified={notify.includes(r.id)} onNotify={onNotify} /></li>)}
    </ul>
  );
}

function AskRole() {
  const toast = useToast();
  const [v, setV] = useState('');
  const [busy, setBusy] = useState(false);
  const send = async (e) => {
    e.preventDefault(); if (!v.trim()) return;
    setBusy(true);
    try { await requestRole(v.trim()); setV(''); toast('Thanks. We add the most asked roles first.'); } catch (x) { toast(x.message); } finally { setBusy(false); }
  };
  return (
    <form className="mcard stack g8 lp-ask" onSubmit={send} data-testid="lp-ask">
      <strong>Don’t see your role?</strong>
      <span className="small muted">Tell us the job role and we’ll write a roadmap for it.</span>
      <div className="row g8">
        <input className="input" value={v} maxLength={60} onChange={(e) => setV(e.target.value)} placeholder="For example: Pharmacist" aria-label="Job role you want a roadmap for" />
        <button type="submit" className="btn btn-ink" disabled={busy || !v.trim()}>Send</button>
      </div>
    </form>
  );
}

function ByRole({ map, notify, onNotify, started, rec }) {
  const [q, setQ] = useState('');
  const [level, setLevel] = useState('all');
  const [industry, setIndustry] = useState('all');
  const filtering = !!q.trim() || level !== 'all' || industry !== 'all';
  const found = useMemo(() => (filtering ? searchRoles(q, { level, industry }) : []), [q, level, industry, filtering]);
  return (
    <div className="stack g20">
      <div className="lp-filters stack g12">
        <label className="lp-search"><IcSearch size={18} /><input className="input" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={SEARCH_HINT} aria-label="Search learning paths" data-testid="lp-search" /></label>
        <div className="row g8 lp-levels" role="group" aria-label="Level">
          {LEVELS.map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={level === k} onClick={() => setLevel(k)}>{l}</button>)}
        </div>
        <div className="lp-chips" role="group" aria-label="Industry">
          <button type="button" className="chip" aria-pressed={industry === 'all'} onClick={() => setIndustry('all')}>All</button>
          {INDUSTRIES.map((i) => <button key={i.id} type="button" className="chip" aria-pressed={industry === i.id} onClick={() => setIndustry(i.id)}>{i.name}</button>)}
        </div>
      </div>
      {filtering ? (
        <section className="stack g12" aria-live="polite" data-testid="lp-results">
          <h2 className="mcard-title">{found.length ? `${found.length} role${found.length === 1 ? '' : 's'}` : 'No role found'}</h2>
          {found.length ? <Row roles={found} map={map} notify={notify} onNotify={onNotify} scroll={false} /> : <span className="small muted">Try a shorter word, or tell us the role below.</span>}
        </section>
      ) : (
        <>
          {started.length > 0 && (
            <section className="stack g12" data-testid="lp-continue">
              <h2 className="mcard-title">Continue learning</h2>
              <ul className="lp-row lp-scroll">
                {started.map((s) => (
                  <li key={s.key}>
                    <Link className="lp-card lp-cont" to={s.to}>
                      <Ring pct={s.pct} size={56} stroke={6} />
                      <span className="stack g4" style={{ minWidth: 0 }}>
                        <strong className="lp-card-title">{s.title}</strong>
                        {s.next && <span className="xs muted">Next: {s.next}</span>}
                        <span className="lp-go">Continue <IcArrowRight size={16} /></span>
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          )}
          {TRENDING_NOW.length > 0 && (
            <section className="stack g12" data-testid="lp-trending">
              <div className="stack g4"><h2 className="mcard-title">Trending now</h2><span className="small muted">Roles companies are hiring for more and more</span></div>
              <Row roles={TRENDING_NOW} map={map} notify={notify} onNotify={onNotify} />
            </section>
          )}
          {rec.roles.length > 0 && (
            <section className="stack g12" data-testid="lp-recommended">
              <div className="stack g4"><h2 className="mcard-title">Recommended for you</h2>{rec.degreeLabel && <span className="small muted">Based on your {rec.degreeLabel} in your Job Profile</span>}</div>
              <Row roles={rec.roles} map={map} notify={notify} onNotify={onNotify} />
            </section>
          )}
          {INDUSTRIES.map((i) => (
            <section key={i.id} className="stack g12" aria-labelledby={`lp-h-${i.id}`}>
              <div className="stack g4"><h2 className="mcard-title" id={`lp-h-${i.id}`}>{i.name}</h2><span className="small muted">{i.line}</span></div>
              <Row roles={ROLES.filter((r) => r.industry === i.id)} map={map} notify={notify} onNotify={onNotify} />
            </section>
          ))}
        </>
      )}
      <AskRole />
    </div>
  );
}

function ByDegree({ map, notify, onNotify, profile }) {
  const e = profileEducation(profile);
  const picked = e ? degreeFrom(e.degree, e.field) : { degree: null, branch: null };
  const [degree, setDegree] = useState(picked.degree || '');
  const [branch, setBranch] = useState(picked.branch || '');
  const deg = DEGREES.find((d) => d.id === degree);
  const jobs = degree && branch ? jobsFor(degree, branch) : null;
  const fromProfile = picked.degree && degree === picked.degree && branch === picked.branch;
  return (
    <div className="stack g20" data-testid="lp-degree">
      <div className="lp-two">
        <label className="field"><span className="label">Degree</span>
          <select className="input" value={degree} onChange={(x) => { const d = DEGREES.find((y) => y.id === x.target.value); setDegree(x.target.value); setBranch(d?.branches.length === 1 ? d.branches[0].id : ''); }} data-testid="lp-degree-pick">
            <option value="">Pick your degree</option>
            {DEGREES.map((d) => <option key={d.id} value={d.id}>{d.label}</option>)}
          </select>
        </label>
        <label className="field"><span className="label">Branch</span>
          <select className="input" value={branch} onChange={(x) => setBranch(x.target.value)} disabled={!deg} data-testid="lp-branch-pick">
            <option value="">Pick your branch</option>
            {(deg?.branches || []).map((b) => <option key={b.id} value={b.id}>{b.label}</option>)}
          </select>
        </label>
      </div>
      {fromProfile && <span className="small muted" data-testid="lp-picked">Picked from your Job Profile: {[e.degree, e.field].filter(Boolean).join(' ')}</span>}
      {jobs ? (
        <>
          <section className="stack g12"><h2 className="mcard-title">Core jobs for {jobs.branch.id === 'any' ? 'any degree' : jobs.branch.label}</h2><Row roles={jobs.core} map={map} notify={notify} onNotify={onNotify} /></section>
          <section className="stack g12"><h2 className="mcard-title">{jobs.tech ? 'IT jobs open to every branch' : 'Other roles you can switch to'}</h2><Row roles={jobs.switch} map={map} notify={notify} onNotify={onNotify} /></section>
        </>
      ) : <span className="small muted">Pick your degree and branch to see the jobs it leads to.</span>}
    </div>
  );
}

export default function LearnHome({ oldStarted = [] }) {
  const toast = useToast();
  const [tab, setTab] = useState('role');
  const rm = useRoadmaps();
  const jp = useJobProfile();
  const me = useMe();
  const map = useProgressMap(rm.progress);
  const rec = useMemo(() => recommend(jp.data, me?.account?.targetRole || ''), [jp.data, me?.account?.targetRole]);
  const onNotify = async (slug, on) => {
    try { await rm.setNotify(slug, on); toast(on ? `We’ll tell you when the ${roleById(slug)?.name} roadmap is ready` : 'Okay, no message for this one'); } catch (x) { toast(x.message); }
  };
  const started = [
    ...rm.progress.filter((p) => ROADMAPS[p.slug]).map((p) => ({ key: p.slug, to: `/me/learn/${p.slug}`, title: roleById(p.slug)?.name || ROADMAPS[p.slug].title, pct: map[p.slug].pct, next: map[p.slug].next?.topic })),
    ...oldStarted.map((p) => ({ key: `old-${p.role}`, to: `/me/learn?role=${p.role}`, title: p.title, pct: p.progress, next: '' })),
  ];
  return (
    <div className="stack g20">
      <div className="lp-tabs" role="tablist" aria-label="Find a learning path">
        <button type="button" role="tab" aria-selected={tab === 'role'} onClick={() => setTab('role')} data-testid="lp-tab-role">By job role</button>
        <button type="button" role="tab" aria-selected={tab === 'degree'} onClick={() => setTab('degree')} data-testid="lp-tab-degree">By your degree / branch</button>
      </div>
      {rm.error && <p className="error" role="alert">{rm.error}</p>}
      <div role="tabpanel">
        {tab === 'role'
          ? <ByRole map={map} notify={rm.notify} onNotify={onNotify} started={started} rec={rec} />
          : <ByDegree map={map} notify={rm.notify} onNotify={onNotify} profile={jp.data} />}
      </div>
    </div>
  );
}
