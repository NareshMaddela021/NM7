// The /me dashboard menu, in the person's own order (job seekers and students): pure functions, no React.
// A saved menu is { groups: [[group, [keys]], ...], hidden: [keys], tabs: [keys] } (Account > prefs, the same on
// every device). It is laid over the current defaults (meGroups), so:
// - items move inside their group and to another group (Edit menu 2.0); whole groups move; Overview stays first and
//   More stays last;
// - Home is always first (in Overview) and can't be hidden; Profile & settings and Help & referral can't be hidden;
// - an item Nm7 adds later appears in its default group: next to the item it follows in the defaults, or at the end of
//   the group when it is the last default item there; a group Nm7 adds later appears in its default place;
// - unknown or stale keys (and duplicates) in a saved menu are ignored;
// - items switched off by the site (`off`) are left out whatever the saved menu says;
// - a group with nothing to show is left out of the menu (visibleGroups).
// Which saved menu counts (chooseSaved): the person's own > Admin's default for their role (Admin > Setup >
// Dashboard menu) > none (Nm7's built-in order).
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

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);

/** The saved menu to lay over the defaults: the person's own, else Admin's default for the role, else none. */
export const chooseSaved = (own, adminDefault) => (isObj(own) ? own : isObj(adminDefault) ? adminDefault : null);

/** One group's keys: the saved keys for it (which may come from other groups) first, then each default key of the
 * group that no saved group claims: after the default key it follows, or at the end when nothing after it in the
 * defaults is here (so a new last item lands at the end of its group). */
function mergeGroup(defaults, saved, claimed) {
  const out = [...saved];
  defaults.forEach((k, i) => {
    if (out.includes(k) || claimed.has(k)) return;
    if (!defaults.slice(i + 1).some((a) => out.includes(a))) { out.push(k); return; }
    const before = defaults.slice(0, i).reverse().find((b) => out.includes(b));
    out.splice(before === undefined ? 0 : out.indexOf(before) + 1, 0, k);
  });
  return out;
}

/** The menu to show: groups (in order, each with its keys), the hidden keys (for the "Hidden" list) and the phone
 * bottom bar. `defaults` is meGroups(student); `defaultTabs` is phoneTabs(flags); `off` are keys the site switched off
 * (left out everywhere); `noTab` are keys that may not sit in the bottom bar now (a site switch is off). */
export function resolveMenu(defaults, saved, { defaultTabs = [], off = [], noTab = [] } = {}) {
  const s = isObj(saved) ? saved : {};
  const offSet = new Set(off);
  const names = defaults.map(([g]) => g);
  const all = new Set(defaults.flatMap(([, keys]) => keys));
  // saved groups: known names only, first time each; a key counts in the first group that lists it; Home is never
  // taken out of its own place
  const savedGroups = new Map();
  const claimed = new Set();
  const homeOf = (k) => defaults.find(([, keys]) => keys.includes(k))?.[0];
  arr(s.groups).forEach((g) => {
    if (!Array.isArray(g) || typeof g[0] !== 'string' || !names.includes(g[0]) || savedGroups.has(g[0])) return;
    const keys = [];
    arr(g[1]).forEach((k) => {
      if (typeof k !== 'string' || !all.has(k) || claimed.has(k) || (FIXED.includes(k) && homeOf(k) !== g[0])) return;
      claimed.add(k);
      keys.push(k);
    });
    savedGroups.set(g[0], keys);
  });
  // group order: Overview first, More last, the rest as saved (new groups in their default place)
  const middle = mergeOrder(names.filter((g) => g !== FIRST_GROUP && g !== LAST_GROUP), [...savedGroups.keys()]);
  const order = [...(names.includes(FIRST_GROUP) ? [FIRST_GROUP] : []), ...middle, ...(names.includes(LAST_GROUP) ? [LAST_GROUP] : [])];
  const hidden = uniq(arr(s.hidden).filter((k) => typeof k === 'string' && all.has(k) && !KEEP.includes(k) && !offSet.has(k)));
  const groups = order.map((g) => {
    const def = defaults.find(([n]) => n === g)[1];
    let keys = mergeGroup(def, savedGroups.get(g) || [], claimed);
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

/** The groups without the hidden keys (what the side menu and the More sheet list); a group left empty is left out. */
export const visibleGroups = (menu) => menu.groups
  .map(([g, keys]) => [g, keys.filter((k) => !menu.hidden.includes(k))])
  .filter(([, keys]) => keys.length > 0);

/** The group key `k` sits in (undefined when it is in none). */
export const groupOf = (menu, k) => menu.groups.find(([, keys]) => keys.includes(k))?.[0];

/* ---------- edits (each returns a new menu, or the same one when the move isn't allowed) ---------- */

/** Move key `k` by `d` (-1 up, +1 down) inside its group, past hidden keys (they keep their place). Home never moves
 * and nothing moves above it. */
export function moveItem(menu, k, d) {
  if (FIXED.includes(k)) return menu;
  let changed = false;
  const groups = menu.groups.map(([g, keys]) => {
    const i = keys.indexOf(k);
    if (i < 0) return [g, keys];
    let j = i + d;
    while (j >= 0 && j < keys.length && menu.hidden.includes(keys[j])) j += d;
    if (j < 0 || j >= keys.length || FIXED.includes(keys[j])) return [g, keys];
    const next = [...keys];
    [next[i], next[j]] = [next[j], next[i]];
    changed = true;
    return [g, next];
  });
  return changed ? { ...menu, groups } : menu;
}

/** Put key `k` at index `to` of group `group` (its own group when left out): drag and drop, also into another group.
 * Home never moves, and nothing goes above Home. */
export function placeItem(menu, k, to, group = groupOf(menu, k)) {
  const from = groupOf(menu, k);
  if (FIXED.includes(k) || !from || !menu.groups.some(([g]) => g === group)) return menu;
  const groups = menu.groups.map(([g, keys]) => {
    const rest = keys.filter((x) => x !== k);
    if (g !== group) return [g, rest];
    const min = FIXED.includes(rest[0]) ? 1 : 0;
    const at = Math.max(min, Math.min(to, rest.length));
    return [g, [...rest.slice(0, at), k, ...rest.slice(at)]];
  });
  const same = groups.every(([g, keys], i) => g === menu.groups[i][0] && keys.join() === menu.groups[i][1].join());
  return same ? menu : { ...menu, groups };
}

/** "Move to": key `k` to the end of group `group`. */
export const moveTo = (menu, k, group) => (groupOf(menu, k) === group ? menu : placeItem(menu, k, Infinity, group));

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

/** Same menu (what would be saved)? */
export const sameMenu = (a, b) => JSON.stringify(toSaved(a)) === JSON.stringify(toSaved(b));

/* ---------- the editor's history: Undo steps back one change at a time; nothing is saved until Done ---------- */

const MAX_UNDO = 100;
export const startHistory = (menu) => ({ past: [], now: menu });
/** A change: the menu before it goes on the Undo stack (a change that changes nothing is not one). */
export const pushHistory = (h, next) => (next === h.now || sameMenu(next, h.now) ? h : { past: [...h.past, h.now].slice(-MAX_UNDO), now: next });
/** One step back. */
export const undoHistory = (h) => (h.past.length ? { past: h.past.slice(0, -1), now: h.past[h.past.length - 1] } : h);
