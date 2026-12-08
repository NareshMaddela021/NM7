// /playground/* (one lazy chunk from App.jsx, so the main bundle and the Easy dashboard do not grow): the playground
// itself and its shared links (STEP A), and the timed coding rounds (STEP D): the mock interview, one round and My coding tests.
// The same chunk serves /me/playground/* inside the customer dashboard (App.jsx, under MeLayout; pgBase.js).
// A signed-in customer who opens the public /playground/... (the header's "For students" menu, an old or shared link)
// is sent to /me/playground/... with the same sub-path, query and #part, replacing the history entry so Back does
// not loop. Visitors who are not signed in, other account types (expert, admin, company: they have no /me dashboard),
// search bots and the build-time prerender (no session) keep the public page.
import { Suspense, lazy } from 'react';
import { Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { tabRole, useAuth } from '../../lib/auth';
import { inMePath } from './pgBase';

const Playground = lazy(() => import('./Playground'));
const MockInterview = lazy(() => import('./interview/MockInterview'));
const TimedRound = lazy(() => import('./interview/TimedRound'));
const MyTests = lazy(() => import('./interview/MyTests'));

/** '/playground/sql', '?id=1', '#x' -> '/me/playground/sql?id=1#x'. */
export const meTarget = (pathname, search = '', hash = '') => `/me${pathname}${search}${hash}`;

/** Where a visitor of the public playground goes: null (stay), 'wait' (don't know yet) or the /me address. */
export function publicRedirect({ pathname, search, hash }, { user, ready }, lastTabRole = '') {
  if (inMePath(pathname)) return null;
  if (!ready) return lastTabRole === 'customer' ? 'wait' : null; // this tab was signed in: no flash of the public page
  return user?.role === 'customer' ? meTarget(pathname, search, hash) : null;
}

export default function Entry() {
  const loc = useLocation();
  const auth = useAuth();
  const to = publicRedirect(loc, auth, tabRole());
  if (to === 'wait') return null;
  if (to) return <Navigate to={to} replace />;
  return (
    <Suspense fallback={null}>
      <Routes>
        <Route index element={<Playground />} />
        <Route path="s/:token" element={<Playground />} />
        <Route path="interview" element={<MockInterview />} />
        <Route path="round/:id" element={<TimedRound />} />
        <Route path="tests" element={<MyTests />} />
        <Route path="*" element={<Playground />} />
      </Routes>
    </Suspense>
  );
}
