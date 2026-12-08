// Where the playground lives: the public /playground/..., or /me/playground/... inside the customer dashboard
// (MeLayout: the side menu stays, "Code playground" highlighted). The same pages serve both; links and navigation
// inside them go through usePgPath() so the dashboard copy stays under /me/playground. Links people copy and share
// (lib/playground/api.js shareLink, project/api.js publishedLink) keep the public /playground/... form, so they work
// for visitors who are not signed in; a signed-in customer who opens one is sent to /me/playground (Entry.jsx).
import { useLocation } from 'react-router-dom';

export const PUBLIC_PG = '/playground';
export const ME_PG = '/me/playground';

/** True for /me/playground and anything below it. */
export const inMePath = (pathname) => pathname === ME_PG || String(pathname || '').startsWith(`${ME_PG}/`);

/** The playground's base path for this page: '/me/playground' inside the dashboard, else '/playground'. */
export function usePgBase() {
  return inMePath(useLocation().pathname) ? ME_PG : PUBLIC_PG;
}

/** pgPath('/project?id=1') -> '/playground/project?id=1' or '/me/playground/project?id=1'; pgPath('') -> the base. */
export function usePgPath() {
  const base = usePgBase();
  return (sub = '') => `${base}${sub}`;
}
