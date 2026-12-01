// Search landing pages (P5): nm7.si/jobs/in/<city>, /jobs/<role>-in-<city>, /jobs/<level>-in-<city>, /jobs/<role>.
// The API (GET /api/public/landing) says whether the page exists (5+ real live jobs) and sends its numbers; the words
// come from src/lib/seo/landing.js, the same as the first HTML the Vercel function sends. English only.
import { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import Header from '../../components/Header';
import SiteFooter from '../../components/SiteFooter';
import { headerLabels, useLang } from '../../lib/i18n';
import { usePageMeta } from '../../lib/meta';
import { landingDescription, landingIntro, landingTitle } from '../../lib/seo/landing';
import { http } from '../../services/http';
import { JobCard } from './Jobs';
import { Empty, Skel } from '../me/kit';
import '../../styles/me-kit.css';

export default function LandingPage() {
  const [t, lang] = useLang();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const slug = pathname.replace(/^\/jobs\//, '').replace(/\/+$/, '');
  const [st, setSt] = useState({ loading: true });
  useEffect(() => {
    let live = true;
    setSt({ loading: true });
    http(`/api/public/landing?slug=${encodeURIComponent(slug)}`).then(
      (d) => { if (!live) return; if (d?.redirect) navigate(d.redirect, { replace: true }); else setSt({ d }); },
      (e) => live && setSt({ gone: e?.status === 404, error: e }),
    );
    return () => { live = false; };
  }, [slug, navigate]);
  const d = st.d;
  usePageMeta({ title: d ? landingTitle(d) : 'Not enough jobs for this page right now · Nm7', description: d ? landingDescription(d) : 'See the newest real jobs on Nm7.', noindex: !d, path: d?.path || `/jobs/${slug}` });
  return (
    <>
      <Header labels={headerLabels(t)} lang={lang} />
      <main id="main" className="container stack g20 jobs-page" lang="en" data-testid="landing-page">
        <nav aria-label="Breadcrumb" className="xs">
          {d ? d.breadcrumbs.slice(0, -1).map((c) => <span key={c.path}><Link to={c.path}>{c.name}</Link> / </span>) : <Link to="/jobs">Jobs</Link>}
          {d && <span>{d.title}</span>}
        </nav>
        {st.loading && <Skel cards={3} lines={3} label="Loading jobs" />}
        {st.gone && (
          <Empty shape="briefcase" title="Not enough jobs for this page right now" action={<Link to="/jobs" className="btn btn-signal">See all jobs</Link>} />
        )}
        {st.error && !st.gone && <p role="alert" className="mcard mcard-bad">Could not load the jobs. Please try again.</p>}
        {d && (
          <>
            <section className="mstack">
              <h1 className="display jobs-h1">{d.title}</h1>
              {landingIntro(d).map((s) => <p key={s} style={{ margin: 0 }}>{s}</p>)}
            </section>
            <section className="mstack" aria-labelledby="lp-jobs">
              <h2 id="lp-jobs" className="job-h2">Newest jobs</h2>
              <div className="cpub-jobs">{d.jobs.map((j) => <JobCard key={j.id} job={j} t={t} />)}</div>
              {d.count > d.jobs.length && <Link to={d.searchUrl} className="btn btn-outline">See all {d.count.toLocaleString('en-IN')} on the job search</Link>}
            </section>
            {d.related.length > 0 && (
              <section className="mstack" aria-labelledby="lp-related">
                <h2 id="lp-related" className="job-h2">Related searches</h2>
                <ul className="mstack" style={{ margin: 0, paddingLeft: 18 }}>
                  {d.related.map((x) => <li key={x.path}><Link to={x.path}>{x.title}</Link> <span className="muted">({x.count})</span></li>)}
                </ul>
              </section>
            )}
          </>
        )}
      </main>
      <SiteFooter />
    </>
  );
}
