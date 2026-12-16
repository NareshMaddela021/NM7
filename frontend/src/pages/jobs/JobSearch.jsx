// PR C: /jobs, the job search. Words with suggestions (SearchBox), filters that combine with how many jobs each value
// has (experience, city, work mode, job type, salary range, posted within, company, skills, education, support),
// relevance / newest / best match, "No exact match" with nearby jobs and what was let go, saved searches with a daily
// email (consent asked next to the switch), and every bit of it in the address so a search can be shared. Phones: the
// filters fold away under a "Filters" button. The job's own page (/jobs/<slug>) stays in Jobs.jsx.
import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import Header from '../../components/Header';
import LangSwitch from '../../components/LangSwitch';
import SiteFooter from '../../components/SiteFooter';
import PageMain from '../../components/PageMain';
import { useBuilderPath, useInDash, useJobsBase } from '../../lib/dashPaths';
import { PageArt } from '../../components/PageHero';
import { useAuth } from '../../lib/auth';
import { headerLabels, useLang } from '../../lib/i18n';
import { listSaved, loadSaved, useSaved } from '../../lib/jobBoard';
import {
  EDUCATION, EXPERIENCE, JOB_TYPES, POSTED, QUICK_EXPERIENCE, SALARIES, SALARY_MAX, SUPPORT, WORK_TYPES,
  changeSearch, clearExcludeDefault, counts, deleteSearch, excludeState, filterCount, fromQuery, getExcludeDefault, listSearches, relaxedParts,
  sameExclusions, saveExcludeDefault, saveSearch, search, toQuery, toggle,
} from '../../lib/jobSearch';
import { liveParams } from '../../lib/liveParams';
import { usePageMeta } from '../../lib/meta';
import HiringLane from './HiringLane';
import { JobCard, JobPreview } from './Jobs';
import SearchBox from './SearchBox';
import { searchStrings } from './searchStrings';
import './jobSearch.css';
import PageTabs from '../me/PageTabs';
import { useLinkOff } from '../me/menuContext';

/** PR D1: inside the dashboard, Jobs is one page with tabs All jobs, For you (?sort=match) and Saved (?saved=1); a
 * tab whose old menu item Admin switched Off is left out. */
export function jobTabs(base, params, t, linkOff = () => false) {
  const all = [
    { id: 'all', to: base, text: t('jobs.tabs.all') },
    { id: 'foryou', to: `${base}?sort=match`, text: t('jobs.tabs.foryou') },
    { id: 'saved', to: `${base}?saved=1`, text: t('jobs.tabs.saved') },
  ];
  const tabs = all.filter((x) => x.id === 'all' || !linkOff(`/me/find-jobs${x.to.slice(base.length)}`));
  const value = params.get('saved') === '1' ? 'saved' : params.get('sort') === 'match' ? 'foryou' : 'all';
  return { tabs, value: tabs.some((x) => x.id === value) ? value : 'all' };
}

/** The same job (title and company) in more places: one card, with each other place's own page. */
function Places({ job, s }) {
  const base = useJobsBase();
  const list = job.places || [];
  if (!list.length) return null;
  const n = job.placesTotal || list.length;
  return (
    <details className="xs js-places" data-testid="job-places">
      <summary>{s(n === 1 ? 'js.places.one' : 'js.places', { n })}</summary>
      <ul className="js-places-list">
        {list.map((p) => <li key={p.slug}><Link to={`${base}/${p.slug}`}>{p.city}</Link></li>)}
      </ul>
    </details>
  );
}

const lakh = (n) => `₹${n / 100000} L`;
const PREVIEW_MQ = '(min-width: 1600px)';
const SIDE_MQ = '(min-width: 1024px)';
const SHOW = { city: 8, company: 8, skills: 10 };

function useMedia(query) {
  const get = () => typeof window !== 'undefined' && !!window.matchMedia?.(query).matches;
  const [on, setOn] = useState(get);
  useEffect(() => {
    const mq = window.matchMedia?.(query);
    if (!mq) return undefined;
    const fn = () => setOn(mq.matches);
    fn();
    mq.addEventListener?.('change', fn);
    return () => mq.removeEventListener?.('change', fn);
  }, [query]);
  return on;
}

function Select({ id, label, value, onChange, options }) {
  return (
    <div className="field">
      <label className="label" htmlFor={id}>{label}</label>
      <select id={id} className="input" value={value || ''} onChange={(e) => onChange(e.target.value)}>
        {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
    </div>
  );
}

/** A group of checkboxes with each value's count; values with no jobs are left out unless picked. */
export function CheckGroup({ id, legend, values, picked, count, label, onToggle, s, limit = 0 }) {
  const [all, setAll] = useState(false);
  // the box shows the tap at once; the address (and so `picked`) follows a moment later (React Router transition)
  const [over, setOver] = useState({});
  const pickedKey = picked.join('\u0001');
  useEffect(() => { setOver({}); }, [pickedKey]);
  const on = (v) => (v in over ? over[v] : picked.includes(v));
  const rows = values.filter((v) => picked.includes(v) || (count[v] || 0) > 0);
  if (!rows.length) return null;
  const shown = limit && !all ? rows.filter((v, i) => i < limit || picked.includes(v)) : rows;
  return (
    <fieldset className="js-group" data-testid={`facet-${id}`}>
      <legend className="label">{legend}</legend>
      {shown.map((v) => (
        <label key={v} className="check js-check">
          <input type="checkbox" checked={on(v)} onChange={() => { setOver((o) => ({ ...o, [v]: !on(v) })); onToggle(v); }} />
          <span>{label(v)}</span>
          <span className="xs muted js-n">{(count[v] || 0).toLocaleString('en-IN')}</span>
        </label>
      ))}
      {limit > 0 && rows.length > limit && (
        <button type="button" className="link-btn js-more" aria-expanded={all} onClick={() => setAll((x) => !x)}>
          {all ? s('js.fewerValues') : s('js.moreValues', { n: rows.length - shown.length })}
        </button>
      )}
    </fieldset>
  );
}

/** The person's saved default exclusions: shown, saved from the current ones, cleared (signed-in job seekers). */
function ExcludeDefault({ st, s, mine }) {
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');
  const { d, setD } = mine;
  const now = { excludeStaffing: st.excludeStaffing, excludeCompany: st.excludeCompany };
  const saved = excludeState(d);
  const has = !!d?.at;
  const any = st.excludeStaffing === 'true' || (st.excludeCompany || []).length > 0;
  const run = async (fn, done) => {
    setBusy(true); setErr(''); setMsg('');
    try { setD(await fn()); setMsg(done); } catch (x) { setErr(x?.message || ''); } finally { setBusy(false); }
  };
  const list = [saved.excludeStaffing && s('js.exclude.staffing'), ...(saved.excludeCompany || [])].filter(Boolean).join(', ');
  return (
    <div className="stack g8" data-testid="exclude-default">
      {has && <span className="xs" data-testid="exclude-default-on">{s('js.exclude.defaultOn', { list })}</span>}
      <div className="row g8" style={{ flexWrap: 'wrap' }}>
        {any && !(has && sameExclusions(now, saved)) && (
          <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => run(() => saveExcludeDefault(st), s('js.exclude.saved'))} data-testid="exclude-save-default">{s('js.exclude.saveDefault')}</button>
        )}
        {has && <button type="button" className="link-btn" disabled={busy} onClick={() => run(clearExcludeDefault, s('js.exclude.cleared'))} data-testid="exclude-clear-default">{s('js.exclude.clearDefault')}</button>}
      </div>
      {msg && <span className="xs" role="status" data-testid="exclude-default-msg">{msg}</span>}
      {err && <span className="xs error" role="alert">{err}</span>}
    </div>
  );
}

/** p2d: "Exclude": staffing agencies (where the company's type is known) and companies the person picks; a signed-in
 * job seeker can save them as their default (used each time they open Jobs) and clear it. */
export function ExcludeGroup({ st, set, s, options, mine = null }) {
  const [name, setName] = useState('');
  const picked = st.excludeCompany || [];
  const add = () => {
    const v = name.replace(/\s+/g, ' ').trim();
    if (v && !picked.some((x) => x.toLowerCase() === v.toLowerCase())) set({ excludeCompany: [...picked, v].slice(0, 10) });
    setName('');
  };
  return (
    <fieldset className="js-group stack g8" data-testid="facet-exclude">
      <legend className="label">{s('js.exclude')}</legend>
      <label className="check js-check">
        <input type="checkbox" checked={st.excludeStaffing === 'true'} onChange={() => set({ excludeStaffing: st.excludeStaffing === 'true' ? '' : 'true' })} data-testid="exclude-staffing" />
        <span>{s('js.exclude.staffing')}</span>
      </label>
      {picked.length > 0 && (
        <div className="row g8" style={{ flexWrap: 'wrap' }} role="group" aria-label={s('js.exclude.companies')}>
          {picked.map((c) => (
            <button key={c} type="button" className="chip" aria-pressed="true" aria-label={s('js.exclude.remove', { name: c })} style={{ minHeight: 36, fontSize: 13 }}
              onClick={() => set({ excludeCompany: picked.filter((x) => x !== c) })}>{c} ×</button>
          ))}
        </div>
      )}
      <div className="row g8" style={{ flexWrap: 'nowrap', alignItems: 'flex-end' }}>
        <div className="field" style={{ flex: 1, minWidth: 0 }}>
          <label className="label xs" htmlFor="js-exclude-co">{s('js.exclude.add')}</label>
          <input id="js-exclude-co" className="input" list="js-exclude-list" maxLength={60} value={name} onChange={(e) => setName(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); add(); } }} />
          <datalist id="js-exclude-list">{options.filter((o) => !picked.includes(o)).slice(0, 30).map((o) => <option key={o} value={o} />)}</datalist>
        </div>
        <button type="button" className="btn btn-outline" onClick={add} data-testid="exclude-add">{s('js.exclude.addBtn')}</button>
      </div>
      <span className="xs muted">{s('js.exclude.note')}</span>
      {mine && <ExcludeDefault st={st} s={s} mine={mine} />}
    </fieldset>
  );
}

/** What the search box's words were taken to mean: a typo fixed, a city or "work from home", similar roles. */
function Understood({ u, t, s }) {
  if (!u) return null;
  const notes = [];
  for (const c of u.corrected || []) notes.push(s('js.corrected', c));
  const bits = [...(u.cities || []), ...(u.work || []).map((w) => s(`js.understood.${w}`)), ...(u.experience || []).map((e) => t(`jobs.exp.${e}`)), ...(u.jobType || []).map((x) => s(`js.understood.${x}`))];
  if (bits.length) notes.push(s('js.understood', { list: bits.join(', ') }));
  if (u.families?.length) notes.push(s('js.families', { list: u.families.join(', ') }));
  if (!notes.length) return null;
  return <p className="xs muted" style={{ margin: 0 }} data-testid="search-understood">{notes.join(' ')}</p>;
}

/** Save this search: a name, and the daily email (its consent text is shown with an "I agree" box until given). */
function SaveSearch({ st, s, onDone }) {
  const [name, setName] = useState('');
  const [alert, setAlert] = useState(false);
  const [agree, setAgree] = useState(false);
  const [consent, setConsent] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  useEffect(() => { listSearches().then((r) => setConsent(r.consent), () => {}); }, []);
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setErr('');
    try {
      await saveSearch({ query: toQuery({ ...st, sort: '' }), name, alert, consent: agree });
      onDone(true);
    } catch (x) { setErr(x.message); } finally { setBusy(false); }
  };
  const needConsent = alert && consent && !consent.granted;
  return (
    <form className="card-sm stack g12 js-save" onSubmit={submit} data-testid="save-search">
      <div className="field">
        <label className="label" htmlFor="js-name">{s('js.name')}</label>
        <input id="js-name" className="input" maxLength={80} value={name} onChange={(e) => setName(e.target.value)} />
      </div>
      <label className="check"><input type="checkbox" checked={alert} onChange={(e) => setAlert(e.target.checked)} /> {s('js.alert')}</label>
      {needConsent && (
        <div className="stack g8 js-consent" data-testid="search-consent">
          <p className="xs" style={{ margin: 0 }}>{consent.text}</p>
          <label className="check"><input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} required /> {s('js.agree')}</label>
        </div>
      )}
      {err && <p role="alert" className="error" style={{ margin: 0 }}>{err}</p>}
      <div className="row g8">
        <button type="submit" className="btn btn-ink" disabled={busy}>{s('js.saveBtn')}</button>
        <button type="button" className="btn btn-outline" onClick={() => onDone(false)}>{s('js.cancel')}</button>
      </div>
    </form>
  );
}

/** ?searches=1: the person's saved searches, each opens the same search; its daily email can be turned on or off. */
function SavedSearches({ s }) {
  const base = useJobsBase();
  const [data, setData] = useState(null);
  const [err, setErr] = useState('');
  const [asking, setAsking] = useState('');
  const load = () => listSearches().then(setData, (x) => setErr(x.message));
  useEffect(() => { load(); }, []);
  const flip = async (it, consent = false) => {
    setErr('');
    if (!it.alert && !consent && !data.consent.granted) { setAsking(it.id); return; }
    try { await changeSearch(it.id, { alert: !it.alert, consent }); setAsking(''); load(); } catch (x) { setErr(x.message); }
  };
  const remove = async (it) => { try { await deleteSearch(it.id); load(); } catch (x) { setErr(x.message); } };
  if (!data) return err ? <p role="alert" className="card-sm">{err}</p> : <p className="muted">…</p>;
  return (
    <div className="stack g12" data-testid="saved-searches">
      {err && <p role="alert" className="card-sm" style={{ margin: 0 }}>{err}</p>}
      {!data.items.length && <p className="card-sm" style={{ margin: 0 }}>{s('js.savedEmpty')}</p>}
      {data.items.map((it) => (
        <div key={it.id} className="card-sm stack g8 js-saved-row">
          <Link to={`${base}?${it.query}`} className="job-card-title">{it.name}</Link>
          <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
            <button type="button" className="chip" aria-pressed={it.alert} aria-label={s('js.alertFor', { name: it.name })} onClick={() => flip(it)}>
              {it.alert ? s('js.alertOn') : s('js.alertOff')}
            </button>
            <button type="button" className="link-btn" aria-label={s('js.deleteName', { name: it.name })} onClick={() => remove(it)}>{s('js.delete')}</button>
          </div>
          {asking === it.id && (
            <div className="stack g8 js-consent" data-testid="search-consent">
              <p className="xs" style={{ margin: 0 }}>{data.consent.text}</p>
              <div className="row g8">
                <button type="button" className="btn btn-ink" onClick={() => flip(it, true)}>{s('js.agree')}</button>
                <button type="button" className="btn btn-outline" onClick={() => setAsking('')}>{s('js.cancel')}</button>
              </div>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

export function JobsList() {
  const [t, lang] = useLang();
  const s = useMemo(() => searchStrings(t, lang), [t, lang]);
  const { user } = useAuth();
  const [params, setParams] = useSearchParams();
  const st = useMemo(() => fromQuery(params.toString()), [params]);
  const showSaved = params.get('saved') === '1' && !!user;
  const showSearches = params.get('searches') === '1' && !!user;
  const [q, setQ] = useState(st.q || '');
  const [data, setData] = useState(null);
  const [more, setMore] = useState(false);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const [note, setNote] = useState('');
  const savedState = useSaved();
  const key = toQuery(st);
  const seq = useRef(0);
  const side = useMedia(SIDE_MQ);
  const [filtersOpen, setFiltersOpen] = useState(false);
  const dash = useInDash(); // inside the dashboard (/me/find-jobs): MeLayout shows the top bar, the menu and no footer
  const linkOff = useLinkOff();
  const base = useJobsBase();
  const builder = useBuilderPath();
  usePageMeta({ title: t('jobs.meta.title'), description: t('jobs.meta.desc'), path: '/jobs' });

  // the box follows the address only when it changed from outside (Back, a shared link), never while typing
  const ownQ = useRef(st.q || '');
  useEffect(() => { const v = st.q || ''; if (v !== ownQ.current) { ownQ.current = v; setQ(v); } }, [st.q]);
  useEffect(() => { if (user) loadSaved(); }, [user]);
  // the person's default exclusions: put on the search once, when the address has no Exclude of its own (taking them
  // off afterwards keeps them off until the next visit)
  const seeker = user?.role === 'customer';
  const [mineD, setMineD] = useState(null);
  const appliedDefault = useRef(false);
  useEffect(() => {
    if (!seeker) { setMineD(null); return undefined; }
    let live = true;
    getExcludeDefault().then((d) => {
      if (!live) return;
      setMineD(d);
      const ex = excludeState(d);
      const cur = liveParams();
      if (appliedDefault.current || !Object.keys(ex).length || cur.has('excludeStaffing') || cur.has('excludeCompany')) return;
      if (params.get('saved') === '1' || params.get('searches') === '1') return;
      appliedDefault.current = true;
      const qs = toQuery({ ...fromQuery(cur.toString()), ...ex });
      setParams(new URLSearchParams(qs), { replace: true });
    }, () => {});
    return () => { live = false; };
  }, [seeker, user?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (showSearches) return;
    const n = ++seq.current;
    setData(null); setError('');
    const load = showSaved ? listSaved().then((r) => ({ items: r.items, total: r.items.length, page: 1, pages: 1, facets: {}, nearby: null })) : search(st);
    load.then((r) => { if (n === seq.current) setData(r); }, () => { if (n === seq.current) setError(t('jobs.error')); });
  }, [key, showSaved, showSearches]); // eslint-disable-line react-hooks/exhaustive-deps

  const set = (patch) => {
    // on the address as it is now (React Router renders a moment after it changes: a quick second change would
    // otherwise bring back a filter just turned off)
    const next = { ...fromQuery(liveParams().toString()), ...patch };
    ownQ.current = next.q || '';
    const qs = toQuery(next);
    setParams(qs ? new URLSearchParams(qs) : {}, { replace: false });
    setNote('');
  };
  const flip = (k, v) => set(toggle(fromQuery(liveParams().toString()), k, v));
  const loadMore = async () => {
    setMore(true);
    try {
      const r = await search(st, data.page + 1);
      setData((d) => ({ ...r, items: [...d.items, ...r.items], facets: d.facets, nearby: d.nearby }));
    } catch { setError(t('jobs.error')); } finally { setMore(false); }
  };
  const onPick = (it) => {
    if (it.kind === 'city') { setQ(''); set({ q: '', city: [...new Set([...(st.city || []), it.label])] }); }
    else if (it.kind === 'company') { setQ(''); set({ q: '', company: [it.label] }); }
    else { setQ(it.label); set({ q: it.label }); }
  };
  const copy = async () => {
    try { await navigator.clipboard.writeText(window.location.href); setNote(s('js.copied')); } catch { setNote(''); }
  };

  const f = data?.facets || {};
  const nFilters = filterCount(st);
  const anyFilter = nFilters > 0 || !!st.q;
  const wide = useMedia(PREVIEW_MQ);
  const [picked, setPicked] = useState('');
  const previewHead = useRef(null);
  const pickedSlug = data?.items.some((j) => j.slug === picked) ? picked : data?.items[0]?.slug || '';
  const openPreview = (j) => { setPicked(j.slug); requestAnimationFrame(() => previewHead.current?.focus({ preventScroll: true })); return true; };
  const signinNext = `/login?next=${encodeURIComponent(`/jobs${key ? `?${key}` : ''}`)}`;
  const listView = !showSaved && !showSearches;
  const near = data?.nearby;
  const nearWhat = near ? relaxedParts(near.relaxed, s, t).join(', ') : '';

  const exp = counts(f, 'experience');
  const cityN = counts(f, 'city');
  const work = counts(f, 'work');
  const types = counts(f, 'job_type');
  const posted = counts(f, 'posted');
  const companies = counts(f, 'company');
  const skills = counts(f, 'skills');
  const edu = counts(f, 'education');
  const salary = counts(f, 'salary');
  const facetValues = (k) => (f[k] || []).map((x) => x.value);

  const filters = (
    <div id="job-filters" className="stack g16 js-filters" hidden={!side && !filtersOpen}>
      <div className="row g8" style={{ flexWrap: 'wrap' }} role="group" aria-label={t('jobs.quick')} data-testid="exp-chips">
        {QUICK_EXPERIENCE.map((e) => <button key={e} type="button" className="chip" aria-pressed={st.experience.includes(e)} style={{ minHeight: 36, fontSize: 13 }} onClick={() => flip('experience', e)}>{t(`jobs.exp.${e}`)}</button>)}
      </div>
      <CheckGroup id="experience" legend={t('jobs.f.experience')} values={[...EXPERIENCE, ...st.experience.filter((e) => !EXPERIENCE.includes(e))]} picked={st.experience} count={exp} label={(v) => t(`jobs.exp.${v}`)} onToggle={(v) => flip('experience', v)} s={s} />
      <CheckGroup id="city" legend={t('jobs.f.city')} values={[...new Set([...st.city.filter((c) => c !== 'remote'), ...facetValues('city')])]} picked={st.city} count={cityN} label={(v) => v} onToggle={(v) => flip('city', v)} s={s} limit={SHOW.city} />
      <CheckGroup id="work" legend={s('js.work')} values={WORK_TYPES} picked={st.workType} count={work} label={(v) => t(`jobs.work.${v}`)} onToggle={(v) => flip('workType', v)} s={s} />
      <CheckGroup id="jobType" legend={t('jobs.f.jobType')} values={JOB_TYPES} picked={st.jobType} count={types} label={(v) => t(`jobs.type.${v}`)} onToggle={(v) => flip('jobType', v)} s={s} />
      <div className="jobs-filters">
        <Select id="f-salary" label={s('js.salaryFrom')} value={st.salary ? String(st.salary) : ''} onChange={(v) => set({ salary: v ? Number(v) : '' })}
          options={[['', t('jobs.f.any')], ...SALARIES.map((n) => [String(n), `${t('jobs.f.salaryAtLeast', { amount: lakh(n) })}${salary[String(n)] != null ? ` (${salary[String(n)]})` : ''}`])]} />
        <Select id="f-salary-max" label={s('js.salaryTo')} value={st.salaryMax ? String(st.salaryMax) : ''} onChange={(v) => set({ salaryMax: v ? Number(v) : '' })}
          options={[['', t('jobs.f.any')], ...SALARY_MAX.map((n) => [String(n), s('js.salaryUpTo', { amount: lakh(n) })])]} />
        <Select id="f-posted" label={t('jobs.f.posted')} value={st.posted} onChange={(v) => set({ posted: v })}
          options={[['', t('jobs.f.anyTime')], ...(st.posted === '6h' ? ['6h'] : []).concat(POSTED).map((x) => [x, `${x === '3d' ? s('js.posted.3d') : t(`jobs.f.posted.${x}`)}${posted[x] != null ? ` (${posted[x]})` : ''}`])]} />
        <Select id="f-education" label={s('js.education')} value={st.education} onChange={(v) => set({ education: v })}
          options={[['', t('jobs.edu.any')], ...EDUCATION.map((x) => [x, `${t(`jobs.edu.${x}`)}${edu[x] != null ? ` (${edu[x]})` : ''}`])]} />
        <Select id="f-support" label={t('jobs.f.support')} value={st.support || ''} onChange={(v) => set({ support: v })}
          options={[['', t('jobs.f.any')], ...SUPPORT.map((x) => [x, t(`jobs.support.${x}`)])]} />
      </div>
      <CheckGroup id="company" legend={s('js.company')} values={[...new Set([...st.company, ...facetValues('company')])]} picked={st.company} count={companies} label={(v) => v} onToggle={(v) => flip('company', v)} s={s} limit={SHOW.company} />
      <CheckGroup id="skills" legend={s('js.skills')} values={[...new Set([...st.skills, ...facetValues('skills')])]} picked={st.skills} count={skills} label={(v) => v} onToggle={(v) => flip('skills', v)} s={s} limit={SHOW.skills} />
      <ExcludeGroup st={st} set={set} s={s} options={facetValues('company')} mine={seeker && mineD ? { d: mineD, setD: setMineD } : null} />
    </div>
  );

  return (
    <>
      {!dash && <Header labels={headerLabels(t)} lang={lang} />}
      <PageMain className={`${dash ? '' : 'app-wide '}stack g20 jobs-page jobs-board`} lang={lang} data-testid="jobs-page">
        <div className="row g12" style={{ justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <div className="stack g8" style={{ minWidth: 0, flex: '1 1 320px' }}>
            <h1 className="display jobs-h1">{showSaved ? t('jobs.savedTitle') : showSearches ? s('js.savedTitle') : t('jobs.title')}</h1>
            <p className="lead" style={{ margin: 0 }}>{showSaved ? t('jobs.savedSub') : showSearches ? s('js.savedSub') : t('jobs.sub')}</p>
          </div>
          <LangSwitch t={t} lang={lang} />
          <PageArt shape="briefcase" />
        </div>
        {dash && user && (() => { const jt = jobTabs(base, params, t, linkOff); return <PageTabs label={t('jobs.tabs.label')} tabs={jt.tabs} value={jt.value} testid="jobs-tabs" />; })()}
        {/* signed-in job seekers: companies hiring on Nm7 first, on the plain feed (not over a search or filters) */}
        {user?.role === 'customer' && listView && !anyFilter && <HiringLane />}

        <div className={`jobs-layout${listView ? '' : ' no-filters'}${wide && listView ? ' has-preview' : ''}`}>
        {listView && (
          <form className="stack g12 card-sm jobs-side" role="search" aria-label={t('jobs.search.form')} onSubmit={(e) => { e.preventDefault(); set({ q: q.trim() }); }}>
            <div className="row g8" style={{ alignItems: 'flex-end', flexWrap: 'nowrap' }}>
              <SearchBox id="job-q" label={t('jobs.search.label')} placeholder={t('jobs.search.placeholder')} value={q} onChange={setQ} onPick={onPick} s={s} />
              <button type="submit" className="btn btn-ink">{t('jobs.search.button')}</button>
            </div>
            {!side && (
              <button type="button" className="btn btn-outline js-filters-toggle" aria-expanded={filtersOpen} aria-controls="job-filters" onClick={() => setFiltersOpen((x) => !x)}>
                {filtersOpen ? s('js.hideFilters') : nFilters ? s('js.filtersN', { n: nFilters }) : s('js.showFilters')}
              </button>
            )}
            {filters}
          </form>
        )}
        <div className="stack g20 jobs-results" data-loading={!data && !error && !showSearches ? '1' : undefined}>
        {showSearches && <SavedSearches s={s} />}
        {listView && <Understood u={data?.understood} t={t} s={s} />}
        {listView && data?.match === 'signed_out' && (
          <p className="card-sm xs" style={{ margin: 0 }} data-testid="match-prompt">{t('jobs.match.signin')} <Link to={signinNext}>{t('jobs.match.signinLink')}</Link></p>
        )}
        {listView && data?.match === 'no_resume' && (
          <p className="card-sm xs" style={{ margin: 0 }} data-testid="match-prompt">{t('jobs.match.noResume')} <Link to={builder}>{t('jobs.match.noResumeLink')}</Link></p>
        )}

        {!showSearches && (
        <div className="row g12" style={{ justifyContent: 'space-between', alignItems: 'center' }}>
          <p className="xs muted" aria-live="polite" style={{ margin: 0 }} data-testid="jobs-count">
            {data ? t(data.total === 1 ? 'jobs.count.one' : 'jobs.count', { n: data.total.toLocaleString('en-IN') }) : error ? '' : t('jobs.loading')}
            {data?.postings > data?.total && <> <span data-testid="jobs-postings">{s('js.postings', { n: data.postings.toLocaleString('en-IN') })}</span></>}
          </p>
          <span className="row g12" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
            {listView && data && (
              <span className="js-sort">
                <label className="xs muted" htmlFor="f-sort">{s('js.sort')}</label>{' '}
                <select id="f-sort" className="input js-sort-select" value={data.sort || 'new'} onChange={(e) => set({ sort: e.target.value })}>
                  {st.q && <option value="relevance">{s('js.sort.relevance')}</option>}
                  <option value="new">{s('js.sort.new')}</option>
                  {data.match === 'on' && <option value="match">{s('js.sort.match')}</option>}
                </select>
              </span>
            )}
            {anyFilter && listView && <button type="button" className="link-btn" onClick={() => { ownQ.current = ''; setQ(''); setParams({}); }}>{t('jobs.clear')}</button>}
            {listView && <button type="button" className="link-btn" onClick={copy}>{s('js.copy')}</button>}
            {listView && anyFilter && (user ? <button type="button" className="link-btn" onClick={() => setSaving(true)} data-testid="save-search-open">{s('js.save')}</button> : <Link to={signinNext}>{s('js.saveSignin')}</Link>)}
            {user && !showSaved && !(dash && linkOff('/me/find-jobs?saved=1')) && <Link to={`${base}?saved=1`}>{t('jobs.savedLink', { n: savedState.count })}</Link>}
            {user && <Link to={`${base}?searches=1`}>{s('js.savedTitle')}</Link>}
            {user && showSaved && <Link to={base}>{t('jobs.allJobs')}</Link>}
          </span>
        </div>
        )}
        {showSearches && <Link to={base}>{t('jobs.allJobs')}</Link>}
        {note && <p role="status" className="xs" style={{ margin: 0 }}>{note}</p>}
        {saving && <SaveSearch st={st} s={s} onDone={(ok) => { setSaving(false); if (ok) setNote(s('js.savedOk')); }} />}

        {error && <p role="alert" className="card-sm" style={{ margin: 0 }}>{error}</p>}
        {data && !showSearches && data.items.length === 0 && !near && (
          <div className="card-sm stack g8" data-testid="jobs-empty">
            <strong>{showSaved ? t('jobs.savedEmpty') : anyFilter ? t('jobs.empty') : t('jobs.emptyAll')}</strong>
            {anyFilter && !showSaved && <span className="xs muted">{t('jobs.emptyHint')}</span>}
          </div>
        )}
        {data && listView && data.items.length === 0 && near && (
          <p className="card-sm" style={{ margin: 0 }} data-testid="jobs-nearby-note" role="status">
            <strong>{st.q ? s('js.noExact', { q: st.q }) : s('js.noExactFilters')}</strong> {s('js.nearby', { what: nearWhat })}
          </p>
        )}
        {data && data.items.length > 0 && !showSearches && (
          <div className="stack g12" data-testid="jobs-list">
            {data.items.map((j) => <JobCard key={j.id} job={j} t={t} extra={<Places job={j} s={s} />} onOpen={wide && listView ? openPreview : undefined} picked={wide && listView && pickedSlug === j.slug} />)}
          </div>
        )}
        {data && data.page < data.pages && listView && (
          <button type="button" className="btn btn-outline" style={{ alignSelf: 'center' }} disabled={more} onClick={loadMore}>
            {more ? t('jobs.loading') : t('jobs.more')}
          </button>
        )}
        {data && listView && near && (
          <section className="stack g12" aria-labelledby="js-nearby-h" data-testid="jobs-nearby">
            <h2 id="js-nearby-h" className="job-h2">{s('js.nearbyTitle')}</h2>
            {data.items.length > 0 && <p className="xs muted" style={{ margin: 0 }}>{s('js.nearbyAlso', { what: nearWhat })}</p>}
            {near.items.map((j) => <JobCard key={j.id} job={j} t={t} extra={<Places job={j} s={s} />} testId="job-card-nearby" />)}
          </section>
        )}
        </div>
        {wide && listView && <JobPreview slug={pickedSlug} t={t} focusRef={previewHead} />}
        </div>
      </PageMain>
      {!dash && <SiteFooter />}
    </>
  );
}
