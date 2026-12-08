// The /me menu's links with Admin's names and shortcuts laid on top (Admin > Setup > Dashboard menu): one place that
// turns a menu key into what the side menu, the phone bottom bar, the More sheet, the editor and the preview show.
// Names are plain text and are only ever rendered as text.
import { IcBook, IcBolt, IcBriefcase, IcBuilding, IcCalendar, IcCap, IcChart, IcClock, IcEdit, IcFile, IcFlag, IcGlobe, IcGrid, IcHeart, IcHelp, IcInfo, IcLink, IcMail, IcMessage, IcPlay, IcSearch, IcSpark, IcStar, IcTarget, IcTrend, IcUsers, IcWallet } from '../../components/icons';
import { itemLabel, itemOf } from '../../lib/meMenu';
import { tabLabel } from '../../lib/meTabs';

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
 */
export function navEntry(menu, nav, k) {
  const item = itemOf(menu, k);
  if (item) {
    return { key: k, to: item.to, label: item.name, original: '', Icon: MENU_ICON[item.icon] || IcLink, external: item.external, custom: true, tab: item.name };
  }
  const n = nav.find((x) => x[0] === k);
  if (!n) return null;
  const label = itemLabel(menu, k, n[2]);
  return { key: k, to: n[1], label, original: n[2], Icon: n[3], external: false, custom: false, tab: menu.names?.[k] || tabLabel(k, n[2]) };
}

/** ME_NAV with Admin's names (for the browser tab title, navMeta) and the keys Admin renamed. */
export const namedNav = (menu, nav) => nav.map(([k, to, l, Ic]) => [k, to, itemLabel(menu, k, l), Ic]);
