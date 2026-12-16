// PR D1 (one menu item per page): old dashboard addresses open the page and tab that hold them now. The address's own
// query and #part are kept (the new tab's query wins over an old one of the same name), so bookmarks, emails and
// links saved before keep working. App.jsx routes each old address through <Moved>; MeHome sends /me?pass=1 on.
export const MOVED = {
  '/me/certificates': '/me/progress?tab=certificates',
  '/me/payments': '/me/orders?tab=payments',
  '/me/upgrade': '/me/orders?tab=upgrade',
  '/me/practice/mock': '/me/prep#mock-tests',
  '/me/practice/prompt-challenges': '/me/practice/prompts?tab=challenges',
};

/** Where an old address goes: `to` with the old query laid under its own and the old #part (else `to`'s). */
export function movedTo(to, search = '', hash = '') {
  const [beforeHash, ownHash = ''] = String(to).split('#');
  const [path, q = ''] = beforeHash.split('?');
  const params = new URLSearchParams(search);
  new URLSearchParams(q).forEach((v, k) => params.set(k, v));
  const qs = params.toString();
  const h = hash && hash !== '#' ? hash : ownHash ? `#${ownHash}` : '';
  return `${path}${qs ? `?${qs}` : ''}${h}`;
}
