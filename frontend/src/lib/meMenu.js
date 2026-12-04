// The /me dashboard menu, in the person's own order (job seekers and students): pure functions, no React.
// A saved menu is { groups: [[group, [keys]], ...], hidden: [keys], tabs: [keys] } (Account > prefs, the same on
// every device). It is laid over the current defaults (meGroups), so:
// - items move only inside their own group, and whole groups move; Overview stays first and More stays last;
// - Home is always first and can't be hidden; Profile & settings and Help & referral can't be hidden either;
// - an item Nm7 adds later appears in its default place; a group Nm7 adds later appears in its default place;
// - unknown or stale keys (and duplicates) in a saved menu are ignored;
// - items switched off by the site (`off`) are left out whatever the saved menu says.
// Phones: the bottom bar is Home + up to 3 more (More is always the last button).

export const FIRST_GROUP = 'Overview';
export const LAST_GROUP = 'More';
export const FIXED = ['home']; // never moves, never hidden
export const KEEP = ['home', 'settings', 'help']; // can't be hidden
export const MAX_TABS = 4; // Home + 3

const uniq = (xs) => [...new Set(xs)];
const arr = (x) => (Array.isArray(x) ? x : []);

/** Default keys first, merged with a saved order: saved keys that belong here keep their saved order; a key the saved
 * order doesn't know goes back next to the key it follows in the defaults. */
export function mergeOrder(defaults, saved) {
  const known = new Set(defaults);
  const out = uniq(arr(saved).filter((k) => typeof k === 'string' && known.has(k)));
  defaults.forEach((k, i) => {
    if (out.includes(k)) return;
    const before = defaults.slice(0, i).reverse().find((b) => out.includes(b));
    out.splice(before === undefined ? 0 : out.indexOf(before) + 1, 0, k);
  });
  return out;
}

/** The menu to show: groups (in order, each with its keys), the hidden keys (for the "Hidden" list) and the phone
 * bottom bar. `defaults` is meGroups(student); `defaultTabs` is phoneTabs(flags); `off` are keys the site switched off
 * (left out everywhere); `noTab` are keys that may not sit in the bottom bar now (a site switch is off). */
export function resolveMenu(defaults, saved, { defaultTabs = [], off = [], noTab = [] } = {}) {
  const s = saved && typeof saved === 'object' ? saved : {};
  const offSet = new Set(off);
  const names = defaults.map(([g]) => g);
  const savedGroups = new Map(arr(s.groups).filter((g) => Array.isArray(g) && typeof g[0] === 'string').map(([g, keys]) => [g, keys]));
  // group order: Overview first, More last, the rest as saved (new groups in their default place)
  const middle = mergeOrder(names.filter((g) => g !== FIRST_GROUP && g !== LAST_GROUP), [...savedGroups.keys()]);
  const order = [...(names.includes(FIRST_GROUP) ? [FIRST_GROUP] : []), ...middle, ...(names.includes(LAST_GROUP) ? [LAST_GROUP] : [])];
  const all = new Set(defaults.flatMap(([, keys]) => keys));
  const hidden = uniq(arr(s.hidden).filter((k) => all.has(k) && !KEEP.includes(k) && !offSet.has(k)));
  const groups = order.map((g) => {
    const def = defaults.find(([n]) => n === g)[1];
    let keys = mergeOrder(def, savedGroups.get(g));
    if (keys.includes('home')) keys = ['home', ...keys.filter((k) => k !== 'home')];
    return [g, keys.filter((k) => !offSet.has(k))];
  });
  const shown = new Set(groups.flatMap(([, keys]) => keys).filter((k) => !hidden.includes(k)));
  noTab.forEach((k) => shown.delete(k)); // e.g. Auto Apply while Admin's switch is off: never in the bottom bar
  const tabs = resolveTabs(Array.isArray(s.tabs) ? s.tabs : defaultTabs, shown);
  return { groups, hidden, tabs };
}

/** Home first, then up to 3 shown keys, no duplicates. */
export function resolveTabs(tabs, shown) {
  const rest = uniq(arr(tabs).filter((k) => k !== 'home' && shown.has(k)));
  return ['home', ...rest].slice(0, MAX_TABS);
}

/** The groups without the hidden keys (what the side menu and the More sheet list). */
export const visibleGroups = (menu) => menu.groups.map(([g, keys]) => [g, keys.filter((k) => !menu.hidden.includes(k))]);

/* ---------- edits (each returns a new menu, or the same one when the move isn't allowed) ---------- */

/** Move key `k` by `d` (-1 up, +1 down) inside its group. Home never moves and nothing moves above it. */
export function moveItem(menu, k, d) {
  if (FIXED.includes(k)) return menu;
  const groups = menu.groups.map(([g, keys]) => {
    const i = keys.indexOf(k);
    if (i < 0) return [g, keys];
    const j = i + d;
    if (j < 0 || j >= keys.length || FIXED.includes(keys[j])) return [g, keys];
    const next = [...keys];
    [next[i], next[j]] = [next[j], next[i]];
    return [g, next];
  });
  return { ...menu, groups };
}

/** Put key `k` at index `to` of its group (drag and drop). */
export function placeItem(menu, k, to) {
  if (FIXED.includes(k)) return menu;
  const groups = menu.groups.map(([g, keys]) => {
    if (!keys.includes(k)) return [g, keys];
    const rest = keys.filter((x) => x !== k);
    const min = FIXED.includes(rest[0]) ? 1 : 0;
    const at = Math.max(min, Math.min(to, rest.length));
    return [g, [...rest.slice(0, at), k, ...rest.slice(at)]];
  });
  return { ...menu, groups };
}

/** Move a whole group by `d`. Overview stays first and More stays last. */
export function moveGroup(menu, g, d) {
  const i = menu.groups.findIndex(([n]) => n === g);
  const j = i + d;
  const pinned = (n) => n === FIRST_GROUP || n === LAST_GROUP;
  if (i < 0 || pinned(g) || j < 0 || j >= menu.groups.length || pinned(menu.groups[j][0])) return menu;
  const groups = [...menu.groups];
  [groups[i], groups[j]] = [groups[j], groups[i]];
  return { ...menu, groups };
}

/** Hide or show key `k` (Home, Profile & settings and Help & referral stay). A hidden key leaves the bottom bar. */
export function setHidden(menu, k, hide) {
  if (hide && KEEP.includes(k)) return menu;
  const hidden = hide ? uniq([...menu.hidden, k]) : menu.hidden.filter((x) => x !== k);
  return { ...menu, hidden, tabs: hide ? menu.tabs.filter((x) => x !== k) : menu.tabs };
}

/** Phones: show `k` in the bottom bar or not (Home always; at most 3 more). */
export function setTab(menu, k, on) {
  if (k === 'home') return menu;
  if (!on) return { ...menu, tabs: menu.tabs.filter((x) => x !== k) };
  if (menu.tabs.includes(k) || menu.tabs.length >= MAX_TABS || menu.hidden.includes(k)) return menu;
  return { ...menu, tabs: [...menu.tabs, k] };
}

/** What is saved: plain lists only. */
export const toSaved = (menu) => ({ groups: menu.groups.map(([g, keys]) => [g, [...keys]]), hidden: [...menu.hidden], tabs: [...menu.tabs] });
