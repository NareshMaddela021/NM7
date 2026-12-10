// PR G: signed-in customers stay inside the /me dashboard (MeLayout: the left menu and the dashboard top bar).
// The job search and the job page (/jobs, /jobs/<slug>) and the resume builder (/builder) are the same components in
// two places: the public pages for visitors, and /me/find-jobs, /me/find-jobs/<slug> and /me/builder inside the
// dashboard. Links inside those components go through useJobsBase() / useBuilderPath() so the dashboard copy stays
// under /me. A signed-in customer who opens the public /jobs or /builder (an old link, a bookmark, the header) is sent
// to the dashboard copy with the same query, #part and history state (App.jsx DashRedirect). Visitors who are not
// signed in, other account types (no /me dashboard), search bots and the build-time prerender keep the public pages.
import { useLocation } from 'react-router-dom';

export const PUBLIC_JOBS = '/jobs';
export const ME_JOBS = '/me/find-jobs';
export const PUBLIC_BUILDER = '/builder';
export const ME_BUILDER = '/me/builder';

/** True for /me and anything below it (the dashboard frame). */
export const inDash = (pathname) => pathname === '/me' || String(pathname || '').startsWith('/me/');

/** True while this page is shown inside the dashboard frame. */
export const useInDash = () => inDash(useLocation().pathname);

/** '/me/find-jobs' inside the dashboard, else '/jobs'. */
export const useJobsBase = () => (useInDash() ? ME_JOBS : PUBLIC_JOBS);

/** '/me/builder' inside the dashboard, else '/builder'. */
export const useBuilderPath = () => (useInDash() ? ME_BUILDER : PUBLIC_BUILDER);

/** A public jobs or builder address as its dashboard copy: '/jobs?sort=match' -> '/me/find-jobs?sort=match',
 * '/jobs/acme-analyst' -> '/me/find-jobs/acme-analyst', '/builder?start=photos' -> '/me/builder?start=photos'.
 * Search landing pages (/jobs/in/<city>) and anything else are returned as they are. */
export function dashLink(to) {
  const s = String(to || '');
  const m = /^(\/jobs|\/builder)((?:\/[^/?#]+)?)([?#].*)?$/.exec(s);
  if (!m) return s;
  const [, base, sub, rest = ''] = m;
  if (base === PUBLIC_BUILDER) return sub ? s : `${ME_BUILDER}${rest}`;
  if (sub === '/in') return s;
  return `${ME_JOBS}${sub}${rest}`;
}

/** Where a visitor of the public /jobs or /builder goes: null (stay), 'wait' (not known yet) or the /me address. */
export function dashRedirect({ pathname, search = '', hash = '' }, { user, ready }, lastTabRole = '') {
  if (inDash(pathname)) return null;
  if (!ready) return lastTabRole === 'customer' ? 'wait' : null; // this tab was signed in: no flash of the public page
  if (user?.role !== 'customer') return null;
  const to = dashLink(`${pathname}${search}${hash}`);
  return to === `${pathname}${search}${hash}` ? null : to;
}
