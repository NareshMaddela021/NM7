// The one Auto Apply page: /me/auto-apply/v2. The first page (/me/auto-apply) was merged into it; its old links
// (sidebar, emails, dashboard cards, bookmarks, deep links with ?tab= or a sub path or #needs / #ready) all land
// here on the matching tab. Kept tiny.
export const AA_PATH = '/me/auto-apply/v2';

/** The page on one tab, e.g. aaTab('fix') or aaTab('applied', '#needs'). */
export const aaTab = (tab, hash = '') => `${AA_PATH}?tab=${tab}${hash}`;

// the tabs the merged page knows (2.0's own and the first page's)
export const AA_TABS = ['tracker', 'replies', 'week', 'ready', 'approve', 'waiting', 'suggested', 'email', 'rules', 'fix', 'applied', 'prep'];
// old names (sub paths, old ?tab= values, the first page's anchors) map to the tab
const ALIAS = {
  settings: 'rules', setup: 'rules', form: 'rules',
  resume: 'fix', gate: 'fix', score: 'fix', ats: 'fix',
  items: 'applied', needs: 'applied', list: 'applied', earlier: 'applied', history: 'applied',
  inbox: 'replies', approvals: 'approve', onetap: 'ready',
};
const tabOf = (x) => {
  const k = String(x || '').toLowerCase();
  if (AA_TABS.includes(k)) return k;
  return ALIAS[k] || '';
};

/** Where an old Auto Apply URL goes now: always the merged page, with the matching tab (else no tab). */
export function autoApplyRedirect(pathname = '', search = '', hash = '') {
  const params = new URLSearchParams(search);
  const rest = String(pathname).replace(/^\/me\/auto-apply\/?/, '').replace(/^v2\/?/, '');
  const sub = rest.split('/').filter(Boolean)[0] || '';
  const asked = params.get('tab');
  let tab = tabOf(asked) || tabOf(sub);
  if (!tab && (hash === '#needs' || hash === '#ready')) tab = 'applied'; // the first page's anchors
  if (tab) params.set('tab', tab); else params.delete('tab');
  const q = params.toString();
  return `${AA_PATH}${q ? `?${q}` : ''}${hash || ''}`;
}

/** Is this the merged page itself (and not an old URL to send on)? */
export const isAaPage = (pathname) => /^\/me\/auto-apply\/v2\/?$/.test(pathname || '');
