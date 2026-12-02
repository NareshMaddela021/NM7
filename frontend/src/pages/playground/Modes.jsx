// The playground's STEP C modes. App.jsx has one route, /playground/* (Playground.jsx sends anything below
// /playground here), so the main bundle (and the Easy dashboard) does not grow: every mode is its own lazy chunk.
//   /playground/project        project mode          /playground/p/<pub>   a published project (read only)
// (/playground and /playground/s/<token> are the snippet playground, App.jsx's own routes.)
import { Suspense, lazy } from 'react';
import { Navigate, useParams } from 'react-router-dom';

/** "/project" or "/p/<pub>" (the part below /playground) -> { mode, rest }. */
export const modeOf = (sub) => { const [mode, ...rest] = String(sub || '').split('/'); return { mode, rest: rest.join('/') }; };

const ProjectPage = lazy(() => import('./project/ProjectPage'));

export const PAGES = { project: ProjectPage, p: ProjectPage };

export default function Modes() {
  const { mode } = modeOf(useParams()['*']);
  const Page = PAGES[mode];
  if (!Page) return <Navigate to="/playground" replace />;
  return <Suspense fallback={null}><Page /></Suspense>;
}
