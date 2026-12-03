// /about, "What is Nm7?" (round G1): the answer first, the live numbers (read from GET /api/public/about when the page
// opens), every feature that is open to everyone right now (each launch switch is read live), how it works, safety,
// the company facts and questions. Words in src/content/featurePages.js, shared with /llms-full.txt.
import { Link } from 'react-router-dom';
import Header from '../../components/Header';
import SiteFooter from '../../components/SiteFooter';
import { PageArt } from '../../components/PageHero';
import { ALWAYS_ON, FEATURES, PAGES, isLive } from '../../content/featurePages';
import { companyFacts, statsLine } from '../../lib/featurePages';
import { usePageMeta } from '../../lib/meta';
import FeatureSections, { Answer, LastUpdated } from './FeatureSections';
import { useLiveAbout } from './featureHooks';

const page = PAGES.about;
const H2 = { fontSize: 20 };

function LiveNumbers({ data, failed }) {
  const line = statsLine(data);
  if (line) {
    const when = new Date(data.updatedAt || Date.now()).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Kolkata' });
    return <p className="well small" data-testid="about-stats" style={{ margin: 0 }}><strong>Right now on Nm7:</strong> {line}. <span className="muted">Live from the job board, {when} IST.</span></p>;
  }
  if (failed) return <p className="small muted" style={{ margin: 0 }}>Live numbers can’t be loaded right now. See open jobs on the <Link to="/jobs">job board</Link>.</p>;
  return <p className="well small muted" aria-busy="true" style={{ margin: 0, minHeight: 46 }}>Loading the live numbers…</p>;
}

export default function About() {
  usePageMeta({ title: page.metaTitle, description: page.description, path: page.path });
  const { data, failed } = useLiveAbout();
  const live = data?.live || null;
  // while the switches load, show the always-on features only (never a feature that may still be off)
  const shown = FEATURES.filter((f) => (live ? isLive(f.key, live) : ALWAYS_ON.has(f.key)));
  return (
    <>
      <Header />
      <main id="main" className="container stack g24" style={{ maxWidth: 760, padding: '32px 16px 64px' }} data-testid="about">
        <div className="ph-row"><div className="stack g12">
          <LastUpdated />
          <h1 className="display" style={{ fontSize: 34 }}>{page.h1}</h1>
          <Answer page={page} />
        </div><PageArt shape="sphere" /></div>
        <LiveNumbers data={data} failed={failed} />
        <section className="stack g8" aria-labelledby="about-features">
          <h2 id="about-features" style={H2}>What you can do on Nm7 today</h2>
          <ul className="stack g8" style={{ margin: 0 }} data-testid="about-features-list">
            {shown.map((f) => (
              <li key={f.key} data-feature={f.key}>
                <strong>{f.href ? <Link to={f.href}>{f.name}</Link> : f.name}</strong>: {f.text}
              </li>
            ))}
          </ul>
          {!live && <p className="small muted" style={{ margin: 0 }}>{failed ? 'Some features open only when their testing is done.' : 'Checking which other features are open…'}</p>}
        </section>
        <FeatureSections page={page} live={live}>
          <section className="stack g8" aria-labelledby="about-company">
            <h2 id="about-company" style={H2}>The company</h2>
            <ul className="stack g4" style={{ margin: 0 }}>{companyFacts().map((x) => <li key={x}>{x}</li>)}</ul>
            <p className="small muted" style={{ margin: 0 }}>More: <Link to="/contact">Contact</Link> · <Link to="/privacy">Privacy policy</Link></p>
          </section>
        </FeatureSections>
      </main>
      <SiteFooter />
    </>
  );
}
