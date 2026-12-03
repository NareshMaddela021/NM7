import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter, HashRouter } from 'react-router-dom';
import App from './App';
import { LIVE, http, wakeApi } from './services/http';
import { syncPrices } from './lib/pricing';
import { ThemeProvider } from './lib/theme';
import { FlowProvider } from './lib/flow';
import { ToastProvider } from './components/ui';
import { installChunkRecovery } from './lib/chunks';
import { setLangsShown } from './lib/i18n';
import { NO_FLAGS, loadSiteFlags } from './lib/siteFlags';
import { stylesReady } from './lib/asyncCss';
import { whenIdle } from './lib/idle';
import { primeJob } from './lib/jobPrefetch';

import { startMonitoring } from './lib/monitoring';
import './styles/tokens.css';
import './styles/base.css';
import './styles/design.css';

// Live: start waking the API (the free server sleeps when idle), before most screens need it (re-test N6); P2 speed:
// once the first screen has drawn (the screen's own requests wake it too).
whenIdle(wakeApi);
// P2 speed: a job page asks for its job now, while the page's code is still loading (lib/jobPrefetch.js).
primeJob(window.location.pathname);

// Referral links (nm7.si/?ref=CODE): remember the code for sign-up in this tab.
try { const ref = new URLSearchParams(window.location.search).get('ref'); if (ref && /^[A-Za-z0-9]{4,12}$/.test(ref)) sessionStorage.setItem('nm7-ref', ref.toUpperCase()); } catch { /* ignore */ }

// Visits from AI assistants: the assistant's host name and the landing page only (lib/aiVisit.js)
// Loaded after the first paint; the landing is read now, before the app changes the address.
if (LIVE && ((document.referrer && !document.referrer.startsWith(window.location.origin)) || window.location.search.includes('utm_source='))) {
  const landing = { referrer: document.referrer, search: window.location.search, path: window.location.pathname };
  setTimeout(() => { import('./lib/aiVisit').then((m) => m.sendAiVisit(landing), () => {}); }, 2500);
}

// A tab open across a deploy: a missing file of the old build reloads onto the new one (see lib/chunks.js)
installChunkRecovery();
// Error reporting (only with VITE_SENTRY_DSN; loaded after the first paint)
setTimeout(() => { startMonitoring(); }, 2000);

// Preview builds (no server rewrites) use hash URLs: /#/builder
const Router = import.meta.env.VITE_HASH_ROUTER === '1' ? HashRouter : BrowserRouter;

const tree = () => (
  <React.StrictMode>
    <Router>
      <ThemeProvider>
        <FlowProvider>
          <ToastProvider>
            <App />
          </ToastProvider>
        </FlowProvider>
      </ThemeProvider>
    </Router>
  </React.StrictMode>
);
const root = ReactDOM.createRoot(document.getElementById('root'));
const styled = stylesReady().then(() => root.render(tree()));
// Live: prices come from the server (the owner can change them); show them once loaded (P2 speed: asked for once the
// first screen has drawn).
if (LIVE) whenIdle(() => Promise.all([syncPrices(http), styled]).then(() => root.render(tree()), () => {}));
// Live: Telugu and Hindi are shown only when Admin turned them on (item 41); kept in this browser for next time.
if (LIVE) whenIdle(() => loadSiteFlags().then((f) => { if (f !== NO_FLAGS) setLangsShown(f.langs); })); // a failed request keeps the saved choice
// Once per browser: older versions saved the example person (Sai Varsha) into the builder's browser draft.
try {
  if (!localStorage.getItem('nm7-sample-drafts-cleared') && Array.from({ length: localStorage.length }, (_, i) => localStorage.key(i)).some((k) => k?.startsWith('asuraa-builder-draft-v6'))) {
    import('./lib/sampleData').then((m) => m.scrubSampleDrafts(), () => {});
  }
} catch { /* storage blocked: nothing saved there either */ }
