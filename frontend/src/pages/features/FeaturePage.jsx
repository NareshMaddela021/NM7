// /auto-apply, /chrome-helper and /skill-checks (round G2): the official page for one feature, in the plain layout
// of the legal and accessibility pages. The words are in src/content/featurePages.js; a feature behind a launch
// switch says so while the live switch (GET /api/public/about) is off.
import { Link } from 'react-router-dom';
import Header from '../../components/Header';
import SiteFooter from '../../components/SiteFooter';
import { PageArt } from '../../components/PageHero';
import { PAGES } from '../../content/featurePages';
import { usePageMeta } from '../../lib/meta';
import FeatureSections, { Answer, LastUpdated, StatusNote } from './FeatureSections';
import { useLiveAbout } from './featureHooks';

const SHAPE = { autoApply: 'badge', chromeHelper: 'sphere', skillChecks: 'handshake' };

export default function FeaturePage({ pageKey }) {
  const page = PAGES[pageKey];
  usePageMeta({ title: page.metaTitle, description: page.description, path: page.path });
  const { data } = useLiveAbout();
  const live = data?.live || null;
  const store = pageKey === 'chromeHelper' && data?.helperStoreUrl;
  return (
    <>
      <Header />
      <main id="main" className="container stack g24" style={{ maxWidth: 760, padding: '32px 16px 64px' }} data-testid={`feature-${pageKey}`}>
        <div className="ph-row"><div className="stack g12">
          <LastUpdated />
          <h1 className="display" style={{ fontSize: 34 }}>{page.h1}</h1>
          <Answer page={page} />
        </div><PageArt shape={SHAPE[pageKey] || 'sphere'} /></div>
        <StatusNote page={page} live={live} />
        <FeatureSections page={page} live={live}>
          {store && <p><a className="btn btn-ink" href={store} target="_blank" rel="noopener noreferrer">Get the Nm7 Apply helper</a></p>}
        </FeatureSections>
        <p className="small muted">More about Nm7: <Link to="/about">What is Nm7?</Link> · <Link to="/pricing">Pricing</Link></p>
      </main>
      <SiteFooter />
    </>
  );
}
