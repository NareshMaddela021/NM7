// The public job board (J3). /jobs is the search page (PR C: JobSearch.jsx, with the cards and the preview pane from
// here). /jobs/<slug>: the whole job with "posted 2 days ago", apply, Save, Share (any app),
// Google JobPosting data while it is open; a closed job says so, drops the markup, isn't indexed, and shows similar
// jobs. The job page is full width: the job beside a sidebar that stays in view, related jobs below (JobLayout.jsx).
// English, Telugu and Hindi (pages.json, jobs.*). Company logos: a careers-page company's own logo, kept and served
// by our own site (/co-logo/<company>.webp, about 2-8 KB, loaded only as the card scrolls into view); the letter tile
// when there is none or it doesn't load. The job's "About the company" (2-3 lines and facts, written by Nm7 from the
// company's own website) sits under "About the job", with a link to all its jobs.
import { useEffect, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import Header from '../../components/Header';
import SiteFooter from '../../components/SiteFooter';
import PageMain from '../../components/PageMain';
import { useBuilderPath, useInDash, useJobsBase } from '../../lib/dashPaths';
import { JobPay } from '../salaries/Salaries';
import { useAuth } from '../../lib/auth';
import { headerLabels, useLang } from '../../lib/i18n';
import { jobBreadcrumbJsonLd } from '../../lib/pageJsonLd';
import { useStructuredData } from '../../lib/useStructuredData';
import { ORIGIN, getJob, jobPostingJsonLd, loadSaved, matchReasons, placeText, postedAgo, salaryText, useJsonLd } from '../../lib/jobBoard';
import { usePageMeta } from '../../lib/meta';
import { ReportJob, TrustLine, TrustWhy } from './Trust';
import { EmployerBadge, FraudReport, NeverPay } from './EmployerTrust'; // Vetting Trust T4 (only when the API sends it)
import JobActions, { SaveButton } from '../../components/JobActions';
import ShareButton from '../../components/ShareButton';
import ApplyKit from '../../components/ApplyKit';
import { ApplyBox } from './ApplyFlow';
import { JobLayout, JobsBelow } from './JobLayout';
import { jobTitle } from '../../lib/jobTitle';
import { searchStrings } from './searchStrings';
import { companyTags, matchBand, whyLine } from './cardMatch';

/** The facts line: "Acme · Hyderabad, Pune · Fresher · Full-time · ₹3,00,000 – ₹4,50,000 a year". */
function facts(j, t) {
  return [placeText(j, t), t(`jobs.exp.${j.experience}`), t(`jobs.type.${j.jobType}`), j.workType !== 'onsite' && !j.remote ? t(`jobs.work.${j.workType}`) : '', salaryText(j.salary, t)].filter((x, i, all) => x && all.indexOf(x) === i).join(' · '); // no "Internship · Internship" (item 33)
}

/** The company's logo (only from our own site: a careers-page company's kept logo), else its first letter. */
export function Logo({ name, src }) {
  const [broken, setBroken] = useState(false);
  const ok = src && !broken && /^\/co-logo\/[a-z0-9-]+\.webp(\?v=\d+)?$/.test(src);
  if (ok) {
    return <span className="job-logo job-logo-img" aria-hidden="true"><img src={src} alt="" width="44" height="44" loading="lazy" decoding="async" onError={() => setBroken(true)} /></span>;
  }
  return <span className="job-logo" aria-hidden="true">{(name || '?').trim().charAt(0).toUpperCase()}</span>;
}

/** p2d: this chunk's own words (searchStrings.js) in the page's language. */
function useS(t) {
  const [, lang] = useLang();
  return searchStrings(t, lang);
}

/** p2d: the match band ("Strong fit") and the one line of why, from the score's own parts. */
const BAND_LOOK = { best: 'b-success', strong: 'b-signal', good: 'b-neutral', look: 'b-neutral' };

function Band({ m, s }) {
  const b = matchBand(m.score);
  return <span className={`badge ${BAND_LOOK[b]}`} data-testid="match-band" data-band={b}>{s(`js.band.${b}`)}</span>;
}

function WhyLine({ m, s, t, className = 'xs' }) {
  const why = whyLine(m, s, t);
  return why ? <span className={className} data-testid="match-why"><span className="sr-only">{s('js.why.label')}: </span>{why}</span> : null;
}

/** p2d: the company's type where it is known (MNC, startup, staffing agency, listed); nothing when not known. */
function CompanyTags({ types, s }) {
  const tags = companyTags(types);
  if (!tags.length) return null;
  return (
    <ul className="job-skills job-ctypes" aria-label={s('js.ctype.label')} data-testid="company-type">
      {tags.map((k) => <li key={k} className="badge b-neutral">{s(`js.ctype.${k}`)}</li>)}
    </ul>
  );
}

function MatchLine({ m, t }) {
  const s = useS(t);
  if (!m) return null;
  const { good, gaps } = matchReasons(m, t);
  return (
    <div className="job-match" data-testid="match">
      <Band m={m} s={s} />
      <span className="badge b-signal">{t('jobs.match.pct', { n: m.score })}</span>
      <WhyLine m={m} s={s} t={t} />
      <span className="xs">{good.join(' · ')}</span>
      {gaps.length > 0 && <span className="xs muted">{gaps.join(' · ')}</span>}
      {m.missing?.length > 0 && <span className="xs muted">{t('jobs.match.missing', { list: m.missing.join(', ') })}</span>}
    </div>
  );
}

/** onOpen (the board on a very wide screen): a click on the title shows the job in the preview pane instead of opening
 *  its page; a click with Ctrl / Cmd / Shift or the middle button still opens the page. picked: shown in the pane now. */
export function JobCard({ job, t, extra, onOpen, picked, testId = 'job-card' }) {
  const s = useS(t);
  const base = useJobsBase(); // /me/find-jobs/<slug> inside the dashboard (PR G)
  const open = onOpen && ((e) => {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if (onOpen(job)) e.preventDefault();
  });
  return (
    <article className={`card-sm job-card${picked ? ' is-picked' : ''}`} data-testid={testId}>
      <div className="row g12" style={{ alignItems: 'flex-start', flexWrap: 'nowrap' }}>
        <Logo name={job.company?.name} src={job.company?.logo} />
        <div className="stack g4" style={{ minWidth: 0, flex: 1 }}>
          <h2 className="job-card-title" id={`jt-${job.id}`}><Link to={`${base}/${job.slug}`} onClick={open} aria-current={picked ? 'true' : undefined}>{jobTitle(job)}</Link></h2>
          <span className="job-company">{job.company?.name}</span>
          <CompanyTags types={job.companyType} s={s} />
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

/** The preview pane beside the list on a very wide screen: the picked job in full, with a link to its own page. */
export function JobPreview({ slug, t, focusRef }) {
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

/* ---------------------------------------- /jobs/<slug> ---------------------------------------- */

const dateText = (v) => new Date(v).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });

/** Logo, title, company, trust, open or closed, posted, where it was found. preview: a level-2 title that takes focus. */
function JobHead({ job, t, preview, headRef }) {
  const s = useS(t);
  const closed = job.status !== 'active';
  return (
    <div className="stack g12">
      <div className="row g12" style={{ alignItems: 'flex-start', flexWrap: 'nowrap' }}>
        <Logo name={job.company.name} src={job.company.logo} />
        <div className="stack g4" style={{ minWidth: 0 }}>
          {preview
              ? <h2 className="display jobs-h1" ref={headRef} tabIndex={-1}>{jobTitle(job)}</h2>
              : <h1 className="display jobs-h1">{jobTitle(job)}</h1>}
          <span className="job-company">
            {job.company.website ? <a href={job.company.website} target="_blank" rel="noopener noreferrer nofollow">{job.company.name}</a> : job.company.name}
          </span>
          <CompanyTags types={job.companyType} s={s} />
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
          <span data-testid="job-source-text">{job.careersSource ? t('jobs.src.board', { company: job.careersSource.company, system: job.careersSource.system }) : t('jobs.src.careers')}</span>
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
  const s = useS(t);
  const builder = useBuilderPath();
  if (!job.match) {
    if (!prompt || job.matchState !== 'no_resume') return null;
    return <p className="card-sm xs" style={{ margin: 0 }} data-testid="match-prompt">{t('jobs.match.noResume')} <Link to={builder}>{t('jobs.match.noResumeLink')}</Link></p>;
  }
  const { good, gaps } = matchReasons(job.match, t);
  return (
    <section className="card-sm stack g8" aria-labelledby="job-match-h" data-testid="job-match">
      <h2 id="job-match-h" className="job-h2">{t('jobs.match.title')}: {t('jobs.match.pct', { n: job.match.score })}</h2>
      <span className="row g8" style={{ alignItems: 'center', flexWrap: 'wrap' }}><Band m={job.match} s={s} /><WhyLine m={job.match} s={s} t={t} className="small" /></span>
      <span>{good.join(' · ')}</span>
      {gaps.length > 0 && <span className="xs muted">{gaps.join(' · ')}</span>}
      {job.match.found.length > 0 && <span className="xs">{t('jobs.match.found', { list: job.match.found.join(', ') })}</span>}
      {job.match.missing.length > 0 && <span className="xs">{t('jobs.match.missing', { list: job.match.missing.join(', ') })}</span>}
      <span className="xs muted">{t('jobs.match.how')}</span>
    </section>
  );
}

/** Apply (on Nm7, the company's site or by email), Save, Share and, on a company-site job, "Make an apply kit for this
 *  job" (ApplyKit.jsx); a closed job says so instead. */
function JobApply({ job, t, setJob, autoStart, side }) {
  if (job.status !== 'active') return <p className="card-sm" role="status" style={{ margin: 0 }} data-testid="job-closed-note">{t('jobs.closedNote')}</p>;
  return (
    <div className={`row g8 job-apply${side ? ' job-apply-side card-sm' : ''}`}>
      <ApplyBox job={job} t={t} autoStart={autoStart} onApplied={(a) => setJob((x) => ({ ...x, application: a }))} />
      <SaveButton job={job} />
      <ShareButton url={`${ORIGIN}/jobs/${job.slug}`} title={`${jobTitle(job)} · ${job.company.name}`} text={t('jobs.share.text', { title: jobTitle(job), company: job.company.name, link: '' }).trim()} label={t('jobs.share')} testid="share-job" />
      <ApplyKit job={job} />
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

/** Step 4: "About the company" for a job from a company's careers page: logo, name, 2-3 lines and facts (written by
 *  Nm7 from the company's own website; nothing when there is nothing to say), its website, and all its jobs. */
export function AboutCompany({ job, t }) {
  const c = job.aboutCompany;
  if (!c || !(c.about || c.website || Object.keys(c.facts || {}).length)) return null;
  const f = c.facts || {};
  const chips = [f.industry, f.size && t('jobs.co.size', { size: f.size }), f.hq && t('jobs.co.hq', { city: f.hq }), f.founded && t('jobs.co.founded', { year: f.founded })].filter(Boolean);
  const site = c.website ? c.website.replace(/^https?:\/\//, '').replace(/\/$/, '') : '';
  return (
    <section className="stack g8 job-about-company" aria-labelledby="job-co-h" data-testid="about-company">
      <h2 id="job-co-h" className="job-h2">{t('jobs.co.title')}</h2>
      <div className="row g12" style={{ alignItems: 'center', flexWrap: 'nowrap' }}>
        <Logo name={c.name} src={c.logo} />
        <div className="stack g4" style={{ minWidth: 0 }}>
          <strong className="job-company-name">{c.name}</strong>
          {site && <a className="xs job-company-site" href={c.website} target="_blank" rel="noopener noreferrer nofollow" aria-label={`${t('jobs.co.website')}: ${site}`}>{site}</a>}
        </div>
      </div>
      {c.about && <p className="small" style={{ margin: 0 }} lang="en">{c.about}</p>}
      {chips.length > 0 && <ul className="job-skills" aria-label={t('jobs.co.title')}>{chips.map((x) => <li key={x} className="badge b-neutral">{x}</li>)}</ul>}
      {c.about && <span className="xs muted">{t('jobs.co.from')}</span>}
      {c.jobs > 0 && <Link className="small" to={`/companies/${c.slug}`} data-testid="about-company-all">{c.jobs > 1 ? t('jobs.co.seeAll', { n: c.jobs, name: c.name }) : t('jobs.trust.page', { name: c.name })}</Link>}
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
          <Logo name={job.company.name} src={job.company.logo} />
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
  const base = useJobsBase();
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
      <AboutCompany job={job} t={t} />
      <JobCompany job={job} t={t} />
      <JobReport job={job} t={t} />
      <Link to={`${base}/${job.slug}`} className="btn btn-outline" style={{ alignSelf: 'flex-start' }}>{t('jobs.preview.open')}</Link>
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
        {!job.aboutCompany && <JobCompany job={job} t={t} page />}
        <JobSalary job={job} t={t} />
      </>}
      body={<div className="card stack g20">
        <JobFacts job={job} t={t} />
        <JobPolicies job={job} t={t} />
        <JobSkills job={job} t={t} />
        <JobAbout job={job} t={t} />
        <AboutCompany job={job} t={t} />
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
  const title = state === 'ok' ? `${closed ? `${t('jobs.closed')}: ` : ''}${jobTitle(job)} · ${job.company.name}` : state === 'gone' ? t('jobs.gone.title') : t('jobs.meta.title');
  const desc = state === 'ok' ? `${jobTitle(job)} at ${job.company.name}${job.locations.length ? `, ${job.locations.join(', ')}` : ''}. ${job.description.replace(/\s+/g, ' ').slice(0, 120)}` : t('jobs.meta.desc');
  // noindex only when we KNOW the job is not for search (missing or closed). While the job is still loading, or the API
  // is slow or down, the page keeps "index, follow": Googlebot renders this page, and a slow API (cold start) used to
  // leave it reading "noindex" on open jobs (Search Console: thousands of jobs "Excluded by 'noindex' tag").
  usePageMeta({ title, description: desc, noindex: state === 'gone' || (state === 'ok' && closed), path: `/jobs/${slug}` });
  useJsonLd(state === 'ok' ? jobPostingJsonLd(job) : null);
  useStructuredData('crumbs', state === 'ok' ? jobBreadcrumbJsonLd(job) : null); // P4 (AEO); the JobPosting stays above
  const dash = useInDash(); // /me/find-jobs/<slug>: inside the dashboard, MeLayout shows the top bar and the menu
  const base = useJobsBase();


  return (
    <>
      {!dash && <Header labels={headerLabels(t)} lang={lang} />}
      <PageMain className={`${dash ? '' : 'app-wide '}stack g20 jobs-page job-page`} lang={lang}>
        <nav aria-label={t('jobs.crumbs')} className="xs"><Link to={base}>{t('jobs.crumb')}</Link>{job && state === 'ok' ? <> / <span>{jobTitle(job)}</span></> : null}</nav>
        {state === 'loading' && <p className="muted" aria-live="polite">{t('jobs.loading')}</p>}
        {state === 'error' && <p role="alert" className="card-sm">{t('jobs.error')}</p>}
        {state === 'gone' && (
          <div className="card-sm stack g12" data-testid="job-gone">
            <h1 className="display jobs-h1">{t('jobs.gone.title')}</h1>
            <p style={{ margin: 0 }}>{t('jobs.gone.sub')}</p>
            <Link className="btn btn-ink" to={base} style={{ alignSelf: 'flex-start' }}>{t('jobs.allJobs')}</Link>
          </div>
        )}
        {state === 'ok' && <JobView job={job} t={t} setJob={setJob} autoStart={user ? autoStart : ''} />}
      </PageMain>
      {!dash && <SiteFooter />}
    </>
  );
}
