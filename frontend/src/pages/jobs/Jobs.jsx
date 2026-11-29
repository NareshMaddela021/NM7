// The public job board (J3). /jobs: search by role, skill or company, filters (experience, city or remote, job type,
// work type, salary, posted within), newest first, "Show more" for the next 20; the filters live in the URL so a
// filtered list can be shared. /jobs/<slug>: the whole job with "posted 2 days ago", apply, Save, Share (any app),
// Google JobPosting data while it is open; a closed job says so, drops the markup, isn't indexed, and shows similar
// jobs. The job page is full width: the job beside a sidebar that stays in view, related jobs below (JobLayout.jsx).
// English, Telugu and Hindi (pages.json, jobs.*). Company logos aren't loaded (the page only loads images from our
// own site); a letter stands in.
import { PageArt } from '../../components/PageHero';
import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { liveParams } from '../../lib/liveParams';
import Header from '../../components/Header';
import LangSwitch from '../../components/LangSwitch';
import SiteFooter from '../../components/SiteFooter';
import { JobPay } from '../salaries/Salaries';
import { useAuth } from '../../lib/auth';
import { headerLabels, useLang } from '../../lib/i18n';
import {
  EXPERIENCE, JOB_TYPES, ORIGIN, QUICK_EXPERIENCE, POSTED, SALARIES, SUPPORT, WORK_TYPES, fromQuery, getJob, jobPostingJsonLd, listSaved, loadSaved,
  matchReasons, pageQuery, placeText, postedAgo, salaryText, searchJobs, useJsonLd, useSaved,
} from '../../lib/jobBoard';
import { usePageMeta } from '../../lib/meta';
import { ReportJob, TrustLine, TrustWhy } from './Trust';
import { EmployerBadge, FraudReport, NeverPay } from './EmployerTrust'; // Vetting Trust T4 (only when the API sends it)
import JobActions, { SaveButton } from '../../components/JobActions';
import ShareButton from '../../components/ShareButton';
import { ApplyBox } from './ApplyFlow';
import { JobLayout, JobsBelow } from './JobLayout';

const lakh = (n) => `₹${n / 100000} L`;

/** The facts line: "Acme · Hyderabad, Pune · Fresher · Full-time · ₹3,00,000 – ₹4,50,000 a year". */
function facts(j, t) {
  return [placeText(j, t), t(`jobs.exp.${j.experience}`), t(`jobs.type.${j.jobType}`), j.workType !== 'onsite' && !j.remote ? t(`jobs.work.${j.workType}`) : '', salaryText(j.salary, t)].filter((x, i, all) => x && all.indexOf(x) === i).join(' · '); // no "Internship · Internship" (item 33)
}

function Logo({ name }) {
  return <span className="job-logo" aria-hidden="true">{(name || '?').trim().charAt(0).toUpperCase()}</span>;
}

function MatchLine({ m, t }) {
  if (!m) return null;
  const { good, gaps } = matchReasons(m, t);
  return (
    <div className="job-match" data-testid="match">
      <span className="badge b-signal">{t('jobs.match.pct', { n: m.score })}</span>
      <span className="xs">{good.join(' · ')}</span>
      {gaps.length > 0 && <span className="xs muted">{gaps.join(' · ')}</span>}
      {m.missing?.length > 0 && <span className="xs muted">{t('jobs.match.missing', { list: m.missing.join(', ') })}</span>}
    </div>
  );
}

/** onOpen (the board on a very wide screen): a click on the title shows the job in the preview pane instead of opening
 *  its page; a click with Ctrl / Cmd / Shift or the middle button still opens the page. picked: shown in the pane now. */
export function JobCard({ job, t, extra, onOpen, picked }) {
  const open = onOpen && ((e) => {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if (onOpen(job)) e.preventDefault();
  });
  return (
    <article className={`card-sm job-card${picked ? ' is-picked' : ''}`} data-testid="job-card">
      <div className="row g12" style={{ alignItems: 'flex-start', flexWrap: 'nowrap' }}>
        <Logo name={job.company?.name} />
        <div className="stack g4" style={{ minWidth: 0, flex: 1 }}>
          <h2 className="job-card-title" id={`jt-${job.id}`}><Link to={`/jobs/${job.slug}`} onClick={open} aria-current={picked ? 'true' : undefined}>{job.title}</Link></h2>
          <span className="job-company">{job.company?.name}</span>
          <TrustLine trust={job.companyTrust} t={t} />
          <EmployerBadge v={job.employer} />
          <span className="xs muted job-facts">{facts(job, t)}</span>
          {job.skills?.length > 0 && (
            <ul className="job-skills" aria-label={t('jobs.skills')}>
              {job.skills.slice(0, 5).map((s) => <li key={s} className="badge b-neutral">{s}</li>)}
            </ul>
          )}
          <MatchLine m={job.match} t={t} />
          {extra}
          <span className="xs muted">{postedAgo(job.postedAt, t)}</span>
        </div>
      </div>
      <JobActions job={job} titleId={`jt-${job.id}`} />
    </article>
  );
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

/* ---------------------------------------- /jobs ---------------------------------------- */

const PREVIEW_MQ = '(min-width: 1600px)';
/** true while the media query matches (and follows it when the window is resized). */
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

/** The preview pane beside the list on a very wide screen: the picked job in full, with a link to its own page. */
function JobPreview({ slug, t, focusRef }) {
  const [st, setSt] = useState({ slug: '', job: null, error: false });
  useEffect(() => {
    if (!slug) return undefined;
    let live = true;
    getJob(slug).then((job) => { if (live) setSt({ slug, job, error: false }); }, () => { if (live) setSt({ slug, job: null, error: true }); });
    return () => { live = false; };
  }, [slug]);
  const ready = st.slug === slug && st.job;
  return (
    <aside className="jobs-preview" aria-label={t('jobs.preview.label')} data-testid="job-preview">
      {!slug ? <p className="muted small" style={{ margin: 0 }}>{t('jobs.preview.pick')}</p>
        : st.slug === slug && st.error ? <p role="alert" className="card-sm" style={{ margin: 0 }}>{t('jobs.error')}</p>
          : ready ? <JobDetail job={st.job} t={t} setJob={(f) => setSt((x) => ({ ...x, job: typeof f === 'function' ? f(x.job) : f }))} headRef={focusRef} />
            : <p className="muted" aria-live="polite" style={{ margin: 0 }}>{t('jobs.loading')}</p>}
    </aside>
  );
}

export function JobsList() {
  const [t, lang] = useLang();
  const { user } = useAuth();
  const [params, setParams] = useSearchParams();
  const filters = useMemo(() => fromQuery(params.toString()), [params]);
  const showSaved = params.get('saved') === '1' && !!user;
  const [q, setQ] = useState(filters.q || '');
  const [data, setData] = useState(null); // { items, total, page, pages, cities }
  const [more, setMore] = useState(false);
  const [error, setError] = useState('');
  const savedState = useSaved();
  const key = pageQuery(filters);
  const seq = useRef(0);
  usePageMeta({ title: t('jobs.meta.title'), description: t('jobs.meta.desc'), path: '/jobs' });

  // the search box follows the address only when it changed from outside (Back, a shared link): React Router 7 renders
  // a moment after this page's own changes, and syncing then wiped what was typed just after "Clear filters"
  const ownQ = useRef(filters.q || '');
  useEffect(() => { const v = filters.q || ''; if (v !== ownQ.current) { ownQ.current = v; setQ(v); } }, [filters.q]);
  useEffect(() => { if (user) loadSaved(); }, [user]);
  useEffect(() => {
    const n = ++seq.current;
    setData(null); setError('');
    const load = showSaved ? listSaved().then((r) => ({ items: r.items, total: r.items.length, page: 1, pages: 1, cities: [] })) : searchJobs(filters);
    load.then((r) => { if (n === seq.current) setData(r); }, () => { if (n === seq.current) setError(t('jobs.error')); });
  }, [key, showSaved]); // eslint-disable-line react-hooks/exhaustive-deps

  const set = (patch) => {
    // on the address as it is now, not this render's filters (React Router 7 renders a moment after the address
    // changes: a quick second change would otherwise bring back a filter just turned off)
    const next = { ...fromQuery(liveParams().toString()), ...patch };
    ownQ.current = next.q || '';
    const qs = pageQuery(next);
    setParams(qs ? new URLSearchParams(qs) : {}, { replace: false });
  };
  const loadMore = async () => {
    setMore(true);
    try {
      const r = await searchJobs(filters, data.page + 1);
      setData((d) => ({ ...r, items: [...d.items, ...r.items], cities: d.cities }));
    } catch { setError(t('jobs.error')); } finally { setMore(false); }
  };
  const cities = data?.cities || [];
  const anyFilter = Object.keys(filters).some((k) => k !== 'sort');
  // round W: on a very wide screen (1600 px and up) a preview pane on the right shows the picked job (the first one
  // until another is clicked); narrower screens open the job's page as before
  const wide = useMedia(PREVIEW_MQ);
  const [picked, setPicked] = useState('');
  const previewHead = useRef(null);
  const pickedSlug = data?.items.some((j) => j.slug === picked) ? picked : data?.items[0]?.slug || '';
  const openPreview = (j) => { setPicked(j.slug); requestAnimationFrame(() => previewHead.current?.focus({ preventScroll: true })); return true; };

  return (
    <>
      <Header labels={headerLabels(t)} lang={lang} />
      <main id="main" className="app-wide stack g20 jobs-page jobs-board" lang={lang}>
        <div className="row g12" style={{ justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <div className="stack g8" style={{ minWidth: 0, flex: '1 1 320px' }}>
            <h1 className="display jobs-h1">{showSaved ? t('jobs.savedTitle') : t('jobs.title')}</h1>
            <p className="lead" style={{ margin: 0 }}>{showSaved ? t('jobs.savedSub') : t('jobs.sub')}</p>
          </div>
          <LangSwitch t={t} lang={lang} />
          <PageArt shape="briefcase" />
        </div>

        <div className={`jobs-layout${showSaved ? ' no-filters' : ''}${wide ? ' has-preview' : ''}`}>
        {!showSaved && (
          <form className="stack g12 card-sm jobs-side" role="search" aria-label={t('jobs.search.form')} onSubmit={(e) => { e.preventDefault(); set({ q: q.trim() }); }}>
            <div className="row g8" style={{ alignItems: 'flex-end', flexWrap: 'nowrap' }}>
              <div className="field" style={{ flex: 1 }}>
                <label className="label" htmlFor="job-q">{t('jobs.search.label')}</label>
                <input id="job-q" className="input" type="search" value={q} maxLength={80} placeholder={t('jobs.search.placeholder')} onChange={(e) => setQ(e.target.value)} />
              </div>
              <button type="submit" className="btn btn-ink">{t('jobs.search.button')}</button>
            </div>
            <div className="jobs-filters">
              <Select id="f-exp" label={t('jobs.f.experience')} value={filters.experience} onChange={(v) => set({ experience: v })}
                options={[['', t('jobs.f.any')], ...[...EXPERIENCE, ...(filters.experience === '8_plus' ? ['8_plus'] : [])].map((e) => [e, t(`jobs.exp.${e}`)])]} />
              <Select id="f-city" label={t('jobs.f.city')} value={filters.city} onChange={(v) => set({ city: v })}
                options={[['', t('jobs.f.anywhere')], ['remote', t('jobs.remote')], ...(filters.city && filters.city !== 'remote' && !cities.includes(filters.city) ? [filters.city] : []).concat(cities).map((c) => [c, c])]} />
              <Select id="f-type" label={t('jobs.f.jobType')} value={filters.jobType} onChange={(v) => set({ jobType: v })}
                options={[['', t('jobs.f.any')], ...JOB_TYPES.map((x) => [x, t(`jobs.type.${x}`)])]} />
              <Select id="f-work" label={t('jobs.f.workType')} value={filters.workType} onChange={(v) => set({ workType: v })}
                options={[['', t('jobs.f.any')], ...WORK_TYPES.map((x) => [x, t(`jobs.work.${x}`)])]} />
              <Select id="f-salary" label={t('jobs.f.salary')} value={filters.salary ? String(filters.salary) : ''} onChange={(v) => set({ salary: v ? Number(v) : '' })}
                options={[['', t('jobs.f.any')], ...SALARIES.map((n) => [String(n), t('jobs.f.salaryAtLeast', { amount: lakh(n) })])]} />
              <Select id="f-posted" label={t('jobs.f.posted')} value={filters.posted} onChange={(v) => set({ posted: v })}
                options={[['', t('jobs.f.anyTime')], ...POSTED.map((x) => [x, t(`jobs.f.posted.${x}`)])]} />
              <Select id="f-support" label={t('jobs.f.support')} value={filters.support || ''} onChange={(v) => set({ support: v })}
                options={[['', t('jobs.f.any')], ...SUPPORT.map((x) => [x, t(`jobs.support.${x}`)])]} />
              {data?.match === 'on' && (
                <Select id="f-sort" label={t('jobs.f.sort')} value={filters.sort || 'match'} onChange={(v) => set({ sort: v === 'match' ? '' : v })}
                  options={[['match', t('jobs.f.best')], ['new', t('jobs.f.newest')]]} />
              )}
            </div>
            <div className="row g8" style={{ flexWrap: 'wrap' }} role="group" aria-label={t('jobs.quick')} data-testid="exp-chips">
              {QUICK_EXPERIENCE.map((e) => <button key={e} type="button" className="chip" aria-pressed={filters.experience === e} style={{ minHeight: 36, fontSize: 13 }} onClick={() => set({ experience: filters.experience === e ? '' : e })}>{t(`jobs.exp.${e}`)}</button>)}
            </div>
          </form>
        )}
        <div className="stack g20 jobs-results">
        {!showSaved && data?.match === 'signed_out' && (
          <p className="card-sm xs" style={{ margin: 0 }} data-testid="match-prompt">{t('jobs.match.signin')} <Link to={`/login?next=${encodeURIComponent(`/jobs${key ? `?${key}` : ''}`)}`}>{t('jobs.match.signinLink')}</Link></p>
        )}
        {!showSaved && data?.match === 'no_resume' && (
          <p className="card-sm xs" style={{ margin: 0 }} data-testid="match-prompt">{t('jobs.match.noResume')} <Link to="/builder">{t('jobs.match.noResumeLink')}</Link></p>
        )}

        <div className="row g12" style={{ justifyContent: 'space-between' }}>
          <p className="xs muted" aria-live="polite" style={{ margin: 0 }} data-testid="jobs-count">
            {data ? t(data.total === 1 ? 'jobs.count.one' : 'jobs.count', { n: data.total.toLocaleString('en-IN') }) : error ? '' : t('jobs.loading')}
          </p>
          <span className="row g12">
            {anyFilter && !showSaved && <button type="button" className="link-btn" onClick={() => { ownQ.current = ''; setQ(''); setParams({}); }}>{t('jobs.clear')}</button>}
            {user && (showSaved
              ? <Link to="/jobs">{t('jobs.allJobs')}</Link>
              : <Link to="/jobs?saved=1">{t('jobs.savedLink', { n: savedState.count })}</Link>)}
          </span>
        </div>

        {error && <p role="alert" className="card-sm" style={{ margin: 0 }}>{error}</p>}
        {data && data.items.length === 0 && (
          <div className="card-sm stack g8" data-testid="jobs-empty">
            <strong>{showSaved ? t('jobs.savedEmpty') : anyFilter ? t('jobs.empty') : t('jobs.emptyAll')}</strong>
            {anyFilter && !showSaved && <span className="xs muted">{t('jobs.emptyHint')}</span>}
          </div>
        )}
        {data && data.items.length > 0 && (
          <div className="stack g12" data-testid="jobs-list">
            {data.items.map((j) => <JobCard key={j.id} job={j} t={t} onOpen={wide ? openPreview : undefined} picked={wide && pickedSlug === j.slug} />)}
          </div>
        )}
        {data && data.page < data.pages && !showSaved && (
          <button type="button" className="btn btn-outline" style={{ alignSelf: 'center' }} disabled={more} onClick={loadMore}>
            {more ? t('jobs.loading') : t('jobs.more')}
          </button>
        )}
        </div>
        {wide && <JobPreview slug={pickedSlug} t={t} focusRef={previewHead} />}
        </div>
      </main>
      <SiteFooter />
    </>
  );
}

/* ---------------------------------------- /jobs/<slug> ---------------------------------------- */

const dateText = (v) => new Date(v).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
const titleOf = (job) => job.display_title || job.title; // the display title when the API sends one

/** Logo, title, company, trust, open or closed, posted, where it was found. preview: a level-2 title that takes focus. */
function JobHead({ job, t, preview, headRef }) {
  const closed = job.status !== 'active';
  return (
    <div className="stack g12">
      <div className="row g12" style={{ alignItems: 'flex-start', flexWrap: 'nowrap' }}>
        <Logo name={job.company.name} />
        <div className="stack g4" style={{ minWidth: 0 }}>
          {preview
              ? <h2 className="display jobs-h1" ref={headRef} tabIndex={-1}>{titleOf(job)}</h2>
              : <h1 className="display jobs-h1">{titleOf(job)}</h1>}
          <span className="job-company">
            {job.company.website ? <a href={job.company.website} target="_blank" rel="noopener noreferrer nofollow">{job.company.name}</a> : job.company.name}
          </span>
          <TrustLine trust={job.companyTrust} t={t} />
          <EmployerBadge v={job.employerTrust?.employer} full />
        </div>
      </div>
      <div className="row g8">
        <span className={`badge ${closed ? 'b-danger' : 'b-success'}`} data-testid="job-status">{closed ? t('jobs.closed') : t('jobs.open')}</span>
        <span className="xs muted">{postedAgo(job.postedAt, t)}</span>
        {job.closesAt && !closed && <span className="xs muted">· {t('jobs.closesOn', { date: dateText(job.closesAt) })}</span>}
      </div>
      {job.fromCareersPage && ( /* round J: found on the company's own careers page by the job collector */
        <div className="row g8 xs muted" style={{ flexWrap: 'wrap' }} data-testid="job-source">
          <span>{t('jobs.src.careers')}</span>
          <span aria-hidden="true">·</span>
          <Link to={`/contact?topic=job-removal&job=${encodeURIComponent(`https://nm7.si/jobs/${job.slug}`)}`} data-testid="job-removal">{t('jobs.src.removal')}</Link>
        </div>
      )}
    </div>
  );
}

function JobFacts({ job, t }) {
  return (
    <dl className="job-facts-grid">
      <div><dt>{t('jobs.f.city')}</dt><dd>{placeText(job, t) || '—'}</dd></div>
      <div><dt>{t('jobs.f.experience')}</dt><dd>{t(`jobs.exp.${job.experience}`)}</dd></div>
      <div><dt>{t('jobs.f.jobType')}</dt><dd>{t(`jobs.type.${job.jobType}`)}</dd></div>
      <div><dt>{t('jobs.f.workType')}</dt><dd>{t(`jobs.work.${job.workType}`)}</dd></div>
      <div><dt>{t('jobs.salary')}</dt><dd>{salaryText(job.salary, t) || t('jobs.salaryNone')}</dd></div>
    </dl>
  );
}

function JobPolicies({ job, t }) {
  if (!Object.keys(job.policies || {}).length) return null;
  return (
    <section className="card-sm stack g4" aria-label={t('jobs.pol.title')} data-testid="job-policies">
      <strong className="small">{t('jobs.pol.title')}</strong>
      {Object.entries(job.policies).map(([k, v]) => <span key={k} className="small"><strong>{t(`jobs.support.${k}`)}:</strong> {v}</span>)}
      <span className="xs muted">{t('jobs.pol.note')}</span>
    </section>
  );
}

/** Signed in: the match score and why (what's on the resume, what's missing); prompt: with no resume yet, how to add one. */
function JobMatch({ job, t, prompt }) {
  if (!job.match) {
    if (!prompt || job.matchState !== 'no_resume') return null;
    return <p className="card-sm xs" style={{ margin: 0 }} data-testid="match-prompt">{t('jobs.match.noResume')} <Link to="/builder">{t('jobs.match.noResumeLink')}</Link></p>;
  }
  const { good, gaps } = matchReasons(job.match, t);
  return (
    <section className="card-sm stack g8" aria-labelledby="job-match-h" data-testid="job-match">
      <h2 id="job-match-h" className="job-h2">{t('jobs.match.title')}: {t('jobs.match.pct', { n: job.match.score })}</h2>
      <span>{good.join(' · ')}</span>
      {gaps.length > 0 && <span className="xs muted">{gaps.join(' · ')}</span>}
      {job.match.found.length > 0 && <span className="xs">{t('jobs.match.found', { list: job.match.found.join(', ') })}</span>}
      {job.match.missing.length > 0 && <span className="xs">{t('jobs.match.missing', { list: job.match.missing.join(', ') })}</span>}
      <span className="xs muted">{t('jobs.match.how')}</span>
    </section>
  );
}

/** Apply (on Nm7, the company's site or by email), Save and Share; a closed job says so instead. */
function JobApply({ job, t, setJob, autoStart, side }) {
  if (job.status !== 'active') return <p className="card-sm" role="status" style={{ margin: 0 }} data-testid="job-closed-note">{t('jobs.closedNote')}</p>;
  return (
    <div className={`row g8 job-apply${side ? ' job-apply-side card-sm' : ''}`}>
      <ApplyBox job={job} t={t} autoStart={autoStart} onApplied={(a) => setJob((x) => ({ ...x, application: a }))} />
      <SaveButton job={job} />
      <ShareButton url={`${ORIGIN}/jobs/${job.slug}`} title={`${job.title} · ${job.company.name}`} text={t('jobs.share.text', { title: job.title, company: job.company.name, link: '' }).trim()} label={t('jobs.share')} testid="share-job" />
    </div>
  );
}

function JobSkills({ job, t }) {
  if (!job.skills.length) return null;
  return (
    <section className="stack g8" aria-labelledby="job-skills-h">
      <h2 id="job-skills-h" className="job-h2">{t('jobs.skills')}</h2>
      <ul className="job-skills">{job.skills.map((s) => <li key={s} className="badge b-neutral">{s}</li>)}</ul>
    </section>
  );
}

function JobAbout({ job, t }) {
  return (
    <section className="stack g8" aria-labelledby="job-desc-h">
      <h2 id="job-desc-h" className="job-h2">{t('jobs.about')}</h2>
      <div className="job-description" lang="en">{job.description}</div>
    </section>
  );
}

/** The company's trust badge, score and why (C4), with its Nm7 page. page: also its name and website (the job page's
 *  company card); only what the API sends, nothing made up. */
function JobCompany({ job, t, page }) {
  const tr = job.companyTrust;
  if (!tr && !page) return null;
  const site = job.company.website;
  return (
    <section className="card-sm stack g8" aria-labelledby="job-trust-h" data-testid={tr ? 'job-trust' : 'job-company-card'}>
      <h2 id="job-trust-h" className="job-h2">{t('jobs.trust.title')}</h2>
      {page && (
        <div className="row g12" style={{ flexWrap: 'nowrap' }}>
          <Logo name={job.company.name} />
          <div className="stack g4" style={{ minWidth: 0 }}>
            <strong className="job-company-name">{job.company.name}</strong>
            {site && <a className="xs job-company-site" href={site} target="_blank" rel="noopener noreferrer nofollow">{site.replace(/^https?:\/\//, '').replace(/\/$/, '')}</a>}
          </div>
        </div>
      )}
      <TrustLine trust={tr} t={t} />
      <TrustWhy parts={tr?.parts} t={t} />
      {tr && ['verified', 'basic'].includes(tr.level) && <Link className="xs" to={`/companies/${tr.slug}`}>{t('jobs.trust.page', { name: job.company.name })}</Link>}
    </section>
  );
}

/** What the job pays as posted, and what similar jobs on Nm7 pay (the salary guide; that line loads after the page,
 *  so its space is kept from the start and nothing below it moves). */
function JobSalary({ job, t }) {
  return (
    <section className="card-sm stack g4" aria-labelledby="job-salary-h" data-testid="job-salary">
      <h2 id="job-salary-h" className="job-h2">{t('jobs.salary')}</h2>
      <span className="small">{salaryText(job.salary, t) || t('jobs.salaryNone')}</span>
      <div className="job-pay-slot"><JobPay job={job} t={t} /></div>
    </section>
  );
}

function JobReport({ job, t }) {
  const closed = job.status !== 'active';
  return job.employerTrust ? <FraudReport safety={job.employerTrust} context="job" id={job.id} /> : !closed && <ReportJob job={job} t={t} />;
}

/** The whole job in one column: the preview pane beside the board on a very wide screen (with a link to its page). */
function JobDetail({ job, t, setJob, headRef }) {
  const closed = job.status !== 'active';
  return (
    <article className="card stack g16 job-detail job-detail-preview" data-testid="job-preview-detail">
      <JobHead job={job} t={t} preview headRef={headRef} />
      <JobFacts job={job} t={t} />
      <JobPay job={job} t={t} />
      <JobPolicies job={job} t={t} />
      <JobMatch job={job} t={t} />
      {job.employerTrust && !closed && <NeverPay safety={job.employerTrust} />}
      <JobApply job={job} t={t} setJob={setJob} />
      <JobSkills job={job} t={t} />
      <JobAbout job={job} t={t} />
      <JobCompany job={job} t={t} />
      <JobReport job={job} t={t} />
      <Link to={`/jobs/${job.slug}`} className="btn btn-outline" style={{ alignSelf: 'flex-start' }}>{t('jobs.preview.open')}</Link>
    </article>
  );
}

/** The job page: the job, a sidebar (apply, save, share, match, never pay, the company, pay) and related jobs. */
export function JobView({ job, t, setJob, autoStart }) {
  const closed = job.status !== 'active';
  const more = job.moreFromCompany || [];
  const own = new Set(more.map((j) => j.id));
  const similar = (job.similar || []).filter((j) => !own.has(j.id)); // a job is listed once: under its company
  return (
    <JobLayout
      sideLabel={t('jobs.side')}
      head={<div className="card"><JobHead job={job} t={t} /></div>}
      side={<>
        <JobApply job={job} t={t} setJob={setJob} autoStart={autoStart} side />
        <JobMatch job={job} t={t} prompt />
        {job.employerTrust && !closed && <div className="card-sm"><NeverPay safety={job.employerTrust} /></div>}
        <JobCompany job={job} t={t} page />
        <JobSalary job={job} t={t} />
      </>}
      body={<div className="card stack g20">
        <JobFacts job={job} t={t} />
        <JobPolicies job={job} t={t} />
        <JobSkills job={job} t={t} />
        <JobAbout job={job} t={t} />
        <JobReport job={job} t={t} />
      </div>}
      below={<>
        <JobsBelow id="job-similar-h" title={t('jobs.similar')} testid="similar-jobs">{similar.map((j) => <JobCard key={j.id} job={j} t={t} />)}</JobsBelow>
        <JobsBelow id="job-more-h" title={t('co.pub.metaTitle', { name: job.company.name })} testid="more-from-company">{more.map((j) => <JobCard key={j.id} job={j} t={t} />)}</JobsBelow>
      </>}
    />
  );
}

export function JobPage() {
  const [t, lang] = useLang();
  const { slug } = useParams();
  const { user } = useAuth();
  const [params, setParams] = useSearchParams();
  // ?apply=1: back from sign-up / sign-in after pressing Apply: carry on applying (once; the address loses it)
  const [autoStart] = useState(() => (params.get('apply') === '1' ? 'send' : ''));
  useEffect(() => {
    if (params.get('apply') !== '1' || !user) return;
    const next = new URLSearchParams(params); next.delete('apply');
    setParams(next, { replace: true });
  }, [user]); // eslint-disable-line react-hooks/exhaustive-deps
  const [job, setJob] = useState(null);
  const [state, setState] = useState('loading'); // loading | ok | gone | error
  useEffect(() => {
    let live = true;
    setState('loading');
    getJob(slug).then((j) => { if (live) { setJob(j); setState('ok'); } }, (e) => { if (live) setState(e?.status === 404 ? 'gone' : 'error'); });
    return () => { live = false; };
  }, [slug]);
  useEffect(() => { if (user) loadSaved(); }, [user]);
  const closed = job?.status !== 'active';
  const title = state === 'ok' ? `${closed ? `${t('jobs.closed')}: ` : ''}${job.title} · ${job.company.name}` : state === 'gone' ? t('jobs.gone.title') : t('jobs.meta.title');
  const desc = state === 'ok' ? `${job.title} at ${job.company.name}${job.locations.length ? `, ${job.locations.join(', ')}` : ''}. ${job.description.replace(/\s+/g, ' ').slice(0, 120)}` : t('jobs.meta.desc');
  usePageMeta({ title, description: desc, noindex: state !== 'ok' || closed, path: `/jobs/${slug}` });
  useJsonLd(state === 'ok' ? jobPostingJsonLd(job) : null);


  return (
    <>
      <Header labels={headerLabels(t)} lang={lang} />
      <main id="main" className="app-wide stack g20 jobs-page job-page" lang={lang}>
        <nav aria-label={t('jobs.crumbs')} className="xs"><Link to="/jobs">{t('jobs.crumb')}</Link>{job && state === 'ok' ? <> / <span>{titleOf(job)}</span></> : null}</nav>
        {state === 'loading' && <p className="muted" aria-live="polite">{t('jobs.loading')}</p>}
        {state === 'error' && <p role="alert" className="card-sm">{t('jobs.error')}</p>}
        {state === 'gone' && (
          <div className="card-sm stack g12" data-testid="job-gone">
            <h1 className="display jobs-h1">{t('jobs.gone.title')}</h1>
            <p style={{ margin: 0 }}>{t('jobs.gone.sub')}</p>
            <Link className="btn btn-ink" to="/jobs" style={{ alignSelf: 'flex-start' }}>{t('jobs.allJobs')}</Link>
          </div>
        )}
        {state === 'ok' && <JobView job={job} t={t} setJob={setJob} autoStart={user ? autoStart : ''} />}
      </main>
      <SiteFooter />
    </>
  );
}
