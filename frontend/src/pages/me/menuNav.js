// The /me menu's links with Admin's names and shortcuts laid on top (Admin > Setup > Dashboard menu): one place that
// turns a menu key into what the side menu, the phone bottom bar, the More sheet, the editor and the preview show.
// Names are plain text and are only ever rendered as text.
import { IcBook, IcBolt, IcBriefcase, IcBuilding, IcCalendar, IcCap, IcChart, IcClock, IcEdit, IcFile, IcFlag, IcGlobe, IcGrid, IcHeart, IcHelp, IcInfo, IcLink, IcMail, IcMessage, IcPlay, IcSearch, IcSpark, IcStar, IcTarget, IcTrend, IcUsers, IcWallet } from '../../components/icons';
import { itemLabel, itemOf } from '../../lib/meMenu';
import { tabLabel } from '../../lib/meTabs';
import { dashLink } from '../../lib/dashPaths';

/** The icons a shortcut may use (lib/meMenu.js MENU_ICONS: the same names). */
export const MENU_ICON = {
  link: IcLink, book: IcBook, edit: IcEdit, play: IcPlay, search: IcSearch, briefcase: IcBriefcase, cap: IcCap, chart: IcChart,
  target: IcTarget, star: IcStar, bolt: IcBolt, file: IcFile, grid: IcGrid, flag: IcFlag, trend: IcTrend, users: IcUsers,
  mail: IcMail, message: IcMessage, help: IcHelp, info: IcInfo, calendar: IcCalendar, clock: IcClock, globe: IcGlobe,
  spark: IcSpark, heart: IcHeart, building: IcBuilding, wallet: IcWallet,
};

/**
 * What key `k` shows: { key, to, label, original, Icon, external, custom, tab } (null for an unknown key).
 * nav: ME_NAV ([key, path, label, Icon][]); menu: mergeMenu's result (names, items).
 * An Admin shortcut to a public jobs page (stored as /jobs?..., the TARGETS list) opens its copy inside the dashboard
 * (/me/find-jobs?..., lib/dashPaths.js dashLink), so the menu never leaves the dashboard (PR G).
 */
export function navEntry(menu, nav, k) {
  const item = itemOf(menu, k);
  if (item) {
    return { key: k, to: item.external ? item.to : dashLink(item.to), label: item.name, original: '', Icon: MENU_ICON[item.icon] || IcLink, external: item.external, custom: true, tab: item.name };
  }
  const n = nav.find((x) => x[0] === k);
  if (!n) return null;
  const label = itemLabel(menu, k, n[2]);
  return { key: k, to: n[1], label, original: n[2], Icon: n[3], external: false, custom: false, tab: menu.names?.[k] || tabLabel(k, n[2]) };
}

/** ME_NAV with Admin's names (for the browser tab title, navMeta) and the keys Admin renamed. */
export const namedNav = (menu, nav) => nav.map(([k, to, l, Ic]) => [k, to, itemLabel(menu, k, l), Ic]);

/** Which menu links are "here" (the current page): a link's path matches the page (or a page under it) and, when the
 * link has a ?query or #part (Saved jobs, Auto Apply results, Job alerts), those match too. A plain link shares its
 * page with such a link only when that one is not here: My applications (/me/jobs) is not lit on Auto Apply results
 * (/me/jobs?by=auto). entries: [{ key, to, external }]; returns a Set of keys. */
export function activeKeys(entries, pathname, search = '', hash = '') {
  const params = new URLSearchParams(search);
  const parse = (to) => {
    const [beforeHash, h = ''] = String(to).split('#');
    const [path, q = ''] = beforeHash.split('?');
    return { path, q, h };
  };
  const onPath = (path) => pathname === path || (path !== '/me' && pathname.startsWith(`${path}/`));
  const list = entries.filter((e) => e && !e.external).map((e) => ({ key: e.key, ...parse(e.to) }));
  const extraHere = (e) => [...new URLSearchParams(e.q)].every(([k, v]) => params.get(k) === v) && (!e.h || hash === `#${e.h}`);
  const fancy = list.filter((e) => (e.q || e.h) && onPath(e.path) && extraHere(e));
  const out = new Set(fancy.map((e) => e.key));
  // a plain link gives way to a longer plain link under it that is also here (Contests, not Practice, on a contest)
  const plain = list.filter((e) => !e.q && !e.h && onPath(e.path));
  plain.forEach((e) => {
    if (plain.some((f) => f.path.startsWith(`${e.path}/`))) return;
    if (!fancy.some((f) => f.path === e.path)) out.add(e.key);
  });
  return out;
}
