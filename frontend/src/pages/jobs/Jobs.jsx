// The public job board (J3). /jobs is the search page (PR C: JobSearch.jsx, with the cards and the preview pane from
// here). /jobs/<slug>: the whole job with "posted 2 days ago", apply, Save, Share (any app),
// Google JobPosting data while it is open; a closed job says so, drops the markup, isn't indexed, and shows similar
// jobs. English, Telugu and Hindi (pages.json, jobs.*). Company logos aren't loaded (the page only loads images from
// our own site); a letter stands in.
import { useEffect, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import Header from '../../components/Header';
import SiteFooter from '../../components/SiteFooter';
import { JobPay } from '../salaries/Salaries';
import { useAuth } from '../../lib/auth';
import { headerLabels, useLang } from '../../lib/i18n';
import { ORIGIN, getJob, jobPostingJsonLd, loadSaved, matchReasons, placeText, postedAgo, salaryText, useJsonLd } from '../../lib/jobBoard';
import { usePageMeta } from '../../lib/meta';
import { ReportJob, TrustLine, TrustWhy } from './Trust';
import { EmployerBadge, FraudReport, NeverPay } from './EmployerTrust'; // Vetting Trust T4 (only when the API sends it)
import JobActions, { SaveButton } from '../../components/JobActions';
import ShareButton from '../../components/ShareButton';
import { ApplyBox } from './ApplyFlow';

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
export function JobCard({ job, t, extra, onOpen, picked, testId = 'job-card' }) {
  const open = onOpen && ((e) => {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if (onOpen(job)) e.preventDefault();
  });
  return (
    <article className={`card-sm job-card${picked ? ' is-picked' : ''}`} data-testid={testId}>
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
          : ready ? <JobDetail job={st.job} t={t} setJob={(f) => setSt((x) => ({ ...x, job: typeof f === 'function' ? f(x.job) : f }))} preview headRef={focusRef} />
            : <p className="muted" aria-live="polite" style={{ margin: 0 }}>{t('jobs.loading')}</p>}
    </aside>
  );
}

/* ---------------------------------------- /jobs/<slug> ---------------------------------------- */

/** The whole job (its page, and the preview pane on a very wide screen: preview = a level-2 title that takes focus when
 *  a job is picked, and a link to the job's own page). */
function JobDetail({ job, t, setJob, preview, headRef, autoStart }) {
  const closed = job.status !== 'active';
  return (
    <article className={`card stack g16 job-detail${preview ? ' job-detail-preview' : ''}`} data-testid={preview ? 'job-preview-detail' : 'job-detail'}>
      <div className="row g12" style={{ alignItems: 'flex-start', flexWrap: 'nowrap' }}>
        <Logo name={job.company.name} />
        <div className="stack g4" style={{ minWidth: 0 }}>
          {preview
              ? <h2 className="display jobs-h1" ref={headRef} tabIndex={-1}>{job.title}</h2>
              : <h1 className="display jobs-h1">{job.title}</h1>}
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
        {job.closesAt && !closed && <span className="xs muted">· {t('jobs.closesOn', { date: new Date(job.closesAt).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) })}</span>}
      </div>
      {job.fromCareersPage && ( /* round J: found on the company's own careers page by the job collector */
        <div className="row g8 xs muted" style={{ flexWrap: 'wrap' }} data-testid="job-source">
          <span>{t('jobs.src.careers')}</span>
          <span aria-hidden="true">·</span>
          <Link to={`/contact?topic=job-removal&job=${encodeURIComponent(`https://nm7.si/jobs/${job.slug}`)}`} data-testid="job-removal">{t('jobs.src.removal')}</Link>
        </div>
      )}
      <dl className="job-facts-grid">
        <div><dt>{t('jobs.f.city')}</dt><dd>{placeText(job, t) || '—'}</dd></div>
        <div><dt>{t('jobs.f.experience')}</dt><dd>{t(`jobs.exp.${job.experience}`)}</dd></div>
        <div><dt>{t('jobs.f.jobType')}</dt><dd>{t(`jobs.type.${job.jobType}`)}</dd></div>
        <div><dt>{t('jobs.f.workType')}</dt><dd>{t(`jobs.work.${job.workType}`)}</dd></div>
        <div><dt>{t('jobs.salary')}</dt><dd>{salaryText(job.salary, t) || t('jobs.salaryNone')}</dd></div>
      </dl>
      <JobPay job={job} t={t} />
      {Object.keys(job.policies || {}).length > 0 && (
        <section className="card-sm stack g4" aria-label={t('jobs.pol.title')} data-testid="job-policies">
          <strong className="small">{t('jobs.pol.title')}</strong>
          {Object.entries(job.policies).map(([k, v]) => <span key={k} className="small"><strong>{t(`jobs.support.${k}`)}:</strong> {v}</span>)}
          <span className="xs muted">{t('jobs.pol.note')}</span>
        </section>
      )}
      {job.match && (
        <section className="card-sm stack g8" aria-labelledby="job-match-h" data-testid="job-match">
          <h2 id="job-match-h" className="job-h2">{t('jobs.match.title')}: {t('jobs.match.pct', { n: job.match.score })}</h2>
          {(() => { const { good, gaps } = matchReasons(job.match, t); return <><span>{good.join(' · ')}</span>{gaps.length > 0 && <span className="xs muted">{gaps.join(' · ')}</span>}</>; })()}
          {job.match.found.length > 0 && <span className="xs">{t('jobs.match.found', { list: job.match.found.join(', ') })}</span>}
          {job.match.missing.length > 0 && <span className="xs">{t('jobs.match.missing', { list: job.match.missing.join(', ') })}</span>}
          <span className="xs muted">{t('jobs.match.how')}</span>
        </section>
      )}
      {job.employerTrust && !closed && <NeverPay safety={job.employerTrust} />}
      {closed ? (
        <p className="card-sm" role="status" style={{ margin: 0 }} data-testid="job-closed-note">{t('jobs.closedNote')}</p>
      ) : (
        <div className="row g8">
          <ApplyBox job={job} t={t} autoStart={autoStart} onApplied={(a) => setJob((x) => ({ ...x, application: a }))} />
          <SaveButton job={job} />
          <ShareButton url={`${ORIGIN}/jobs/${job.slug}`} title={`${job.title} · ${job.company.name}`} text={t('jobs.share.text', { title: job.title, company: job.company.name, link: '' }).trim()} label={t('jobs.share')} testid="share-job" />
        </div>
      )}
      {job.skills.length > 0 && (
        <section className="stack g8" aria-labelledby="job-skills-h">
          <h2 id="job-skills-h" className="job-h2">{t('jobs.skills')}</h2>
          <ul className="job-skills">{job.skills.map((s) => <li key={s} className="badge b-neutral">{s}</li>)}</ul>
        </section>
      )}
      <section className="stack g8" aria-labelledby="job-desc-h">
        <h2 id="job-desc-h" className="job-h2">{t('jobs.about')}</h2>
        <div className="job-description" lang="en">{job.description}</div>
      </section>
      {job.companyTrust && (
        <section className="card-sm stack g8" aria-labelledby="job-trust-h" data-testid="job-trust">
          <h2 id="job-trust-h" className="job-h2">{t('jobs.trust.title')}</h2>
          <TrustLine trust={job.companyTrust} t={t} />
          <TrustWhy parts={job.companyTrust.parts} t={t} />
          {['verified', 'basic'].includes(job.companyTrust.level) && <Link className="xs" to={`/companies/${job.companyTrust.slug}`}>{t('jobs.trust.page', { name: job.company.name })}</Link>}
        </section>
      )}
      {job.employerTrust ? <FraudReport safety={job.employerTrust} context="job" id={job.id} /> : !closed && <ReportJob job={job} t={t} />}
      {preview && <Link to={`/jobs/${job.slug}`} className="btn btn-outline" style={{ alignSelf: 'flex-start' }}>{t('jobs.preview.open')}</Link>}
    </article>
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
      <main id="main" className="container stack g20 jobs-page" lang={lang}>
        <nav aria-label={t('jobs.crumbs')} className="xs"><Link to="/jobs">{t('jobs.crumb')}</Link>{job && state === 'ok' ? <> / <span>{job.title}</span></> : null}</nav>
        {state === 'loading' && <p className="muted" aria-live="polite">{t('jobs.loading')}</p>}
        {state === 'error' && <p role="alert" className="card-sm">{t('jobs.error')}</p>}
        {state === 'gone' && (
          <div className="card-sm stack g12" data-testid="job-gone">
            <h1 className="display jobs-h1">{t('jobs.gone.title')}</h1>
            <p style={{ margin: 0 }}>{t('jobs.gone.sub')}</p>
            <Link className="btn btn-ink" to="/jobs" style={{ alignSelf: 'flex-start' }}>{t('jobs.allJobs')}</Link>
          </div>
        )}
        {state === 'ok' && (
          <>
            <JobDetail job={job} t={t} setJob={setJob} autoStart={user ? autoStart : ''} />
            {job.similar?.length > 0 && (
              <section className="stack g12" aria-labelledby="job-similar-h" data-testid="similar-jobs">
                <h2 id="job-similar-h" className="job-h2">{t('jobs.similar')}</h2>
                {job.similar.map((j) => <JobCard key={j.id} job={j} t={t} />)}
              </section>
            )}
          </>
        )}
      </main>
      <SiteFooter />
    </>
  );
}
