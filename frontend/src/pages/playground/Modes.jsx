// The playground's STEP C modes. App.jsx has one route, /playground/* (Playground.jsx sends anything below
// /playground here), so the main bundle (and the Easy dashboard) does not grow: every mode is its own lazy chunk.
//   /playground/project        project mode          /playground/p/<pub>   a published project (read only)
//   /playground/notebook       the Python notebook   /playground/sql       the SQL lab
// (/playground and /playground/s/<token> are the snippet playground, App.jsx's own routes.)
import { Suspense, lazy } from 'react';
import { Navigate, useParams } from 'react-router-dom';

/** "/project" or "/p/<pub>" (the part below /playground) -> { mode, rest }. */
export const modeOf = (sub) => { const [mode, ...rest] = String(sub || '').split('/'); return { mode, rest: rest.join('/') }; };

const ProjectPage = lazy(() => import('./project/ProjectPage'));
const NotebookPage = lazy(() => import('./notebook/NotebookPage'));
const SqlLabPage = lazy(() => import('./sqllab/SqlLabPage'));

export const PAGES = { project: ProjectPage, p: ProjectPage, notebook: NotebookPage, sql: SqlLabPage };

export default function Modes() {
  const { mode } = modeOf(useParams()['*']);
  const Page = PAGES[mode];
  if (!Page) return <Navigate to="/playground" replace />;
  return <Suspense fallback={null}><Page /></Suspense>;
}
