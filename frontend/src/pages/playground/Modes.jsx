// The playground's STEP C modes. App.jsx has one route, /playground/* (Playground.jsx sends anything below
// /playground here), so the main bundle (and the Easy dashboard) does not grow: every mode is its own lazy chunk.
//   /playground/project        project mode          /playground/p/<pub>   a published project (read only)
//   /playground/notebook       the Python notebook   /playground/sql       the SQL lab
//   /playground/debug          the debugger          /playground/challenges the daily challenge (and practice)
// (/playground and /playground/s/<token> are the snippet playground; Entry.jsx also routes the timed rounds.)
import { Suspense, lazy } from 'react';
import { Navigate, useParams } from 'react-router-dom';
import { usePgPath } from './pgBase';

/** "/project" or "/p/<pub>" (the part below /playground) -> { mode, rest }. */
export const modeOf = (sub) => { const [mode, ...rest] = String(sub || '').split('/'); return { mode, rest: rest.join('/') }; };

const ProjectPage = lazy(() => import('./project/ProjectPage'));
const NotebookPage = lazy(() => import('./notebook/NotebookPage'));
const SqlLabPage = lazy(() => import('./sqllab/SqlLabPage'));
const DebugPage = lazy(() => import('./debug/DebugPage'));
const ChallengesPage = lazy(() => import('./challenges/ChallengesPage'));

export const PAGES = { project: ProjectPage, p: ProjectPage, notebook: NotebookPage, sql: SqlLabPage, debug: DebugPage, challenges: ChallengesPage };

export default function Modes() {
  const pg = usePgPath();
  const { mode } = modeOf(useParams()['*']);
  const Page = PAGES[mode];
  if (!Page) return <Navigate to={pg('')} replace />;
  return <Suspense fallback={null}><Page /></Suspense>;
}
