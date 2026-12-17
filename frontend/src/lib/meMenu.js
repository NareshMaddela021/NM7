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
// - a group with nothing to show is left out of the menu (visibleGroups);
// - PR MS: what Admin switched Off (items, whole sections) is left out for everyone, also over a person's own menu, and
//   hidden items are not listed anywhere in the menu (no "Hidden" group; Edit menu still shows them, to bring back).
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

/* ---------- PR J: the Jobs section split into Manual apply and Jobs automation ----------
 * A menu saved before the split (a person's own or Admin's default) still names "Jobs". upgradeSaved lays it over the
 * two new sections: in the old Jobs place, Manual apply keeps the saved order of everything there (also items the
 * person moved into Jobs from another section), and Jobs automation gets the items whose new home it is, in their saved
 * order, right after it. Items moved out of Jobs stay where they were saved, and the hidden list is kept as it is. The
 * items new with the split follow the item they grew out of: hidden when that one is hidden (SPLIT_PARENT), so nothing
 * a person hid comes back under a new name. A menu saved after the split never names "Jobs" and is left alone. */
export const LEGACY_SPLIT = { Jobs: ['Manual apply', 'Jobs automation'] };
export const SPLIT_PARENT = { matches: 'findjobs', savedjobs: 'findjobs', alerts: 'findjobs', autoresults: 'auto' };

/* ---------- PR D1: one menu item per page ----------
 * Items that became a tab or a part of another page (Saved jobs and Jobs for you are tabs of Jobs; Auto Apply results a
 * filter of My applications; Payments & refunds and Upgrade tabs of Payments & orders; Certificates a tab of My
 * progress) and pages that left the menu (Contests and Prompt challenges stay Practice cards; Skill checks, Internships
 * & projects, Career Launch, Guidance, Offer checker and Interview feedback open from My progress) are no longer menu
 * items. Their pages still open from a direct link. A saved menu (a person's own or Admin's default) from before D1
 * still lists them; upgradeSaved reads it as the new layout: nm7's items go to their new places in the new order,
 * the person's hidden items stay hidden (an item keeps its key, so nothing they hid comes back), their bottom bar keeps
 * its buttons (a button for an item that became a tab is now the page that holds it), and Admin's own sections and
 * shortcuts keep their place. Nothing is rewritten on the server: the menu is read this way until it is saved again. */
export const D1_GONE = ['matches', 'savedjobs', 'autoresults', 'payments', 'upgrade', 'certificates', 'contests', 'promptchallenges', 'programs', 'skills', 'launch', 'guidance', 'offercheck', 'feedback'];
/** The page that now holds a former item (its tab or card): Admin switching that page Off hides the tab too. */
export const PAGE_OF = { matches: 'findjobs', savedjobs: 'findjobs', autoresults: 'jobs', payments: 'orders', upgrade: 'orders', certificates: 'progress', contests: 'practice', promptchallenges: 'practice', skills: 'progress', programs: 'progress', launch: 'progress', guidance: 'progress', offercheck: 'progress', feedback: 'progress' };
/** Saved from before D1? Every saved menu lists all its items, so one that names a former item is. */
export const savedBeforeD1 = (saved) => isObj(saved) && arr(saved.groups).some((g) => Array.isArray(g) && arr(g[1]).some((k) => D1_GONE.includes(k)));

function upgradeD1(defaults, saved) {
  const all = new Set(defaults.flatMap(([, keys]) => keys));
  const tabs = arr(saved.tabs).map((k) => (Object.prototype.hasOwnProperty.call(PAGE_OF, k) ? PAGE_OF[k] : k)).filter((k) => typeof k === 'string' && all.has(k));
  // Admin's sections and shortcuts keep the place they were saved in; nm7's own items take their new places
  const groups = arr(saved.groups).filter((g) => Array.isArray(g) && typeof g[0] === 'string')
    .map(([g, keys]) => [g, arr(keys).filter((k) => typeof k === 'string' && ITEM_ID.test(k))])
    .filter(([g, keys]) => SECTION_ID.test(g) || keys.length);
  return { ...saved, groups, hidden: arr(saved.hidden).filter((k) => typeof k === 'string' && !D1_GONE.includes(k)), tabs: uniq(tabs) };
}

/** A saved menu from before the split or before D1, read as the current sections (see above); any other as it is. */
export function upgradeSaved(defaults, saved) {
  if (!isObj(saved)) return saved;
  const split = upgradeSplit(defaults, saved);
  return savedBeforeD1(saved) ? upgradeD1(defaults, split) : split;
}

function upgradeSplit(defaults, saved) {
  const names = defaults.map(([g]) => g);
  const homeOf = (k) => defaults.find(([, keys]) => keys.includes(k))?.[0];
  let groups = arr(saved.groups);
  Object.entries(LEGACY_SPLIT).forEach(([old, [first, second]]) => {
    if (names.includes(old) || !names.includes(first) || !names.includes(second)) return;
    const named = (g) => groups.some((x) => Array.isArray(x) && x[0] === g);
    if (!named(old)) return;
    if (named(first) || named(second)) { groups = groups.filter((x) => !(Array.isArray(x) && x[0] === old)); return; }
    groups = groups.flatMap((x) => {
      if (!Array.isArray(x) || x[0] !== old) return [x];
      const keys = arr(x[1]);
      return [[first, keys.filter((k) => homeOf(k) !== second)], [second, keys.filter((k) => homeOf(k) === second)]];
    });
  });
  const listed = new Set([...groups.flatMap((x) => (Array.isArray(x) ? arr(x[1]) : [])), ...arr(saved.hidden)]);
  const hidden = arr(saved.hidden);
  const inherit = Object.entries(SPLIT_PARENT).filter(([k, parent]) => !listed.has(k) && hidden.includes(parent)).map(([k]) => k);
  if (groups === saved.groups && !inherit.length) return saved;
  return { ...saved, groups, hidden: inherit.length ? [...hidden, ...inherit] : saved.hidden };
}

/** The menu to show: groups (in order, each with its keys), the hidden keys (left out of the menu; Edit menu lists them) and the phone
 * bottom bar. `defaults` is meGroups(student); `defaultTabs` is phoneTabs(flags); `off` are keys the site switched off
 * (left out everywhere); `noTab` are keys that may not sit in the bottom bar now (a site switch is off). */
export function resolveMenu(defaults, saved, { defaultTabs = [], off = [], noTab = [] } = {}) {
  const s = isObj(saved) ? upgradeSaved(defaults, saved) : {};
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
  const next = { ...menu, hidden, tabs: hide ? menu.tabs.filter((x) => x !== k) : menu.tabs };
  // PR D1 (Admin): switching a page On also brings back the tabs and cards Admin had Off as separate items before
  if (!hide && Array.isArray(menu.keepOff)) next.keepOff = menu.keepOff.filter((x) => PAGE_OF[x] !== k);
  return next;
}

/** Phones: show `k` in the bottom bar or not (Home always; at most 3 more). */
export function setTab(menu, k, on) {
  if (k === 'home') return menu;
  if (!on) return { ...menu, tabs: menu.tabs.filter((x) => x !== k) };
  if (menu.tabs.includes(k) || menu.tabs.length >= MAX_TABS || menu.hidden.includes(k) || (menu.offGroups && itemOff(menu, k))) return menu;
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
export const pushHistory = (h, next) => (next === h.now || sameAdminMenu(next, h.now) ? h : { past: [...h.past, h.now].slice(-MAX_UNDO), now: next });
/** One step back. */
export const undoHistory = (h) => (h.past.length ? { past: h.past.slice(0, -1), now: h.past[h.past.length - 1] } : h);

/* ---------- Admin's names, sections and shortcuts (Admin > Setup > Dashboard menu, Owner only) ----------
 * Admin's default menu per role may also hold (site settings me_menu.<role>, checked again by the server in
 * backend/app/simple/me_menu.py, which mirrors these rules):
 *   names: { key: name }          nm7 items renamed (2-28 characters)
 *   groupNames: { group: name }   nm7 sections renamed (2-24 characters; Overview stays first, More stays last)
 *   sections: [{ id, name }]      sections Admin added (id s_xxxx)
 *   items: [{ key, name, icon, to, external, section }]   shortcuts Admin added (key x_xxxx)
 *   heading: [key]                "Also use as the page heading": the new name is the page's h1 too
 *   newUntil: { key: 'YYYY-MM-DD' } the "New" tag, shown up to and including that day
 * Names are plain text: no < or >, no links or website names. The server stores them HTML-escaped; decodeName undoes
 * that, and the pages render names as text only. A person with a menu of their own keeps their order and hiding but
 * gets Admin's names, new sections and new items (mergeMenu); a new item lands in its own section. */

export const SECTION_NAME = { min: 2, max: 24 };
export const ITEM_NAME = { min: 2, max: 28 };
export const MAX_SECTIONS = 5; // sections Admin may add
export const MAX_ITEMS = 12; // shortcuts Admin may add
export const MAX_URL = 300;
export const SECTION_ID = /^s_[a-z0-9]{4,12}$/;
export const ITEM_ID = /^x_[a-z0-9]{4,12}$/;
/** The icons a shortcut may use (components/icons.jsx; pages/me/menuNav.js maps the names). */
export const MENU_ICONS = ['link', 'book', 'edit', 'play', 'search', 'briefcase', 'cap', 'chart', 'target', 'star', 'bolt', 'file', 'grid', 'flag', 'trend', 'users', 'mail', 'message', 'help', 'info', 'calendar', 'clock', 'globe', 'spark', 'heart', 'building', 'wallet'];

/** Where a shortcut may open inside nm7: real routes only (App.jsx; meMenu.test.js checks each one), including deep
 * pages. The server keeps the same list (backend/app/simple/me_menu.py TARGETS; its test compares the two). */
export const TARGETS = [
  { to: '/me', label: 'Home' },
  { to: '/me/orders', label: 'Payments & orders' },
  { to: '/me/messages', label: 'Messages' },
  { to: '/me/resumes', label: 'My resumes' },
  { to: '/me/templates', label: 'Templates' },
  { to: '/me/profile', label: 'Profile' },
  { to: '/me/roles', label: 'Find my role' },
  { to: '/me/courses', label: 'Courses' },
  { to: '/me/learn', label: 'Learning paths' },
  { to: '/me/learn/data-analyst', label: 'Learning path: Data Analyst' },
  { to: '/me/learn/full-stack-developer', label: 'Learning path: Full Stack Developer' },
  { to: '/me/learn/software-tester', label: 'Learning path: Software Tester' },
  { to: '/me/learn/ai-engineer', label: 'Learning path: AI Engineer' },
  { to: '/me/learn/cloud-engineer', label: 'Learning path: Cloud Engineer' },
  { to: '/me/learn/accountant', label: 'Learning path: Accountant' },
  { to: '/me/practice', label: 'Practice' },
  { to: '/me/prep#mock-tests', label: 'Company prep: Mock company tests' },
  { to: '/me/practice/daily', label: 'Practice: Daily practice' },
  { to: '/me/practice/aptitude/essay', label: 'Practice: Essay writing' },
  { to: '/me/practice/aptitude', label: 'Practice: Placement aptitude' },
  { to: '/me/practice/tests', label: 'Practice: Practice tests' },
  { to: '/me/practice/coding', label: 'Practice: Coding practice' },
  { to: '/me/practice/basics', label: 'Practice: Programming basics' },
  { to: '/me/practice/sql', label: 'Practice: SQL & data' },
  { to: '/me/practice/leaderboard', label: 'Practice: Leaderboard' },
  { to: '/me/practice/contests', label: 'Practice: Contests' },
  { to: '/me/practice/prompts', label: 'Practice: Prompts' },
  { to: '/me/practice/prompts?tab=challenges', label: 'Practice: Prompt challenges' },
  { to: '/me/prep', label: 'Company prep' },
  { to: '/me/playground', label: 'Code playground' },
  { to: '/me/offer-check', label: 'Offer checker' },
  { to: '/me/feedback', label: 'Interview feedback' },
  { to: '/me/programs', label: 'Internships & projects' },
  { to: '/me/guidance', label: 'Guidance' },
  { to: '/me/progress', label: 'My progress' },
  { to: '/me/ats', label: 'ATS & job match' },
  { to: '/me/covers', label: 'Cover letters' },
  { to: '/me/progress?tab=certificates', label: 'My progress: Certificates' },
  { to: '/me/interviews', label: 'Interview practice' },
  { to: '/me/find-jobs', label: 'Jobs' },
  { to: '/me/find-jobs?experience=fresher', label: 'Find jobs: Fresher' },
  { to: '/me/find-jobs?jobType=internship', label: 'Find jobs: Internships' },
  { to: '/me/find-jobs?workType=remote', label: 'Find jobs: Remote' },
  { to: '/me/find-jobs?experience=fresher&workType=remote', label: 'Find jobs: Fresher, remote' },
  { to: '/me/find-jobs?sort=match', label: 'Jobs: For you' },
  { to: '/me/find-jobs?saved=1', label: 'Jobs: Saved' },
  { to: '/me/jobs', label: 'My applications' },
  { to: '/me/jobs?by=me', label: 'My applications: Applied by me' },
  { to: '/me/jobs?by=auto', label: 'My applications: Auto Apply' },
  { to: '/me/auto-apply/v2', label: 'Auto Apply' },
  { to: '/me/integrations', label: 'Integrations' },
  { to: '/me/settings#job-alerts', label: 'Job alerts' },
  { to: '/me/hire', label: 'Ready to join' },
  { to: '/me/skill-checks', label: 'Skill checks' },
  { to: '/me/share', label: 'Share link' },
  { to: '/me/groups', label: 'My groups' },
  { to: '/me/launch', label: 'Career Launch' },
  { to: '/me/orders?tab=payments', label: 'Payments & orders: Payments & refunds' },
  { to: '/me/orders?tab=upgrade', label: 'Payments & orders: Upgrade' },
  { to: '/me/settings', label: 'Settings' },
  { to: '/me/help', label: 'Help & referral' },
];
const TARGET_SET = new Set(TARGETS.map((t) => t.to));
/** PR G: the job search moved inside the dashboard (/me/find-jobs). A shortcut Admin saved with the public address
 * still counts and opens its dashboard copy (the server stores the new address on the next save; backend
 * me_menu.py LEGACY_TARGETS: the same list). */
export const LEGACY_TARGETS = {
  '/jobs': '/me/find-jobs',
  '/jobs?experience=fresher': '/me/find-jobs?experience=fresher',
  '/jobs?jobType=internship': '/me/find-jobs?jobType=internship',
  '/jobs?workType=remote': '/me/find-jobs?workType=remote',
  '/jobs?experience=fresher&workType=remote': '/me/find-jobs?experience=fresher&workType=remote',
  '/jobs?sort=match': '/me/find-jobs?sort=match',
  '/jobs?saved=1': '/me/find-jobs?saved=1',
  // PR D1: pages that became a tab of another page (lib/movedPages.js)
  '/me/certificates': '/me/progress?tab=certificates',
  '/me/payments': '/me/orders?tab=payments',
  '/me/upgrade': '/me/orders?tab=upgrade',
  '/me/practice/mock': '/me/prep#mock-tests',
  '/me/practice/prompt-challenges': '/me/practice/prompts?tab=challenges',
};
const newTarget = (to) => (Object.prototype.hasOwnProperty.call(LEGACY_TARGETS, to) ? LEGACY_TARGETS[to] : to);

const hasControl = (s) => [...s].some((c) => { const n = c.charCodeAt(0); return n < 32 || n === 127; });
const LINKISH = /(:\/\/|www\.|\b[a-z0-9-]+\.[a-z]{2,}\b|\b(?:https?|ftp|javascript|data|mailto|vbscript|file):)/i;

/** Spaces tidied: no spaces at the ends, one space between words. */
export const cleanName = (s) => (typeof s === 'string' ? s.replace(/\s+/g, ' ').trim() : '');

/** Why a name can't be used ('' when it can): plain text, `min` to `max` characters, no < >, no links or domains. */
export function nameIssue(name, { min, max } = ITEM_NAME) {
  const s = cleanName(name);
  if (s.length < min) return `Use at least ${min} characters.`;
  if (s.length > max) return `Use at most ${max} characters.`;
  if (/[<>]/.test(s) || hasControl(s)) return 'Plain text only: no < or > signs.';
  if (LINKISH.test(s)) return 'No links or website names in a name.';
  return '';
}

const ENTITIES = { '&amp;': '&', '&quot;': '"', '&#x27;': "'", '&lt;': '<', '&gt;': '>' };
/** The server stores names HTML-escaped (Python html.escape); this gives the plain text back (rendered as text). */
export const decodeName = (s) => (typeof s === 'string' ? s.replace(/&(?:amp|quot|#x27|lt|gt);/g, (m) => ENTITIES[m]) : '');

/** An outside link: https only, a plain host name (no user name, no port), no spaces or quotes. The same pattern as
 * the server's. javascript:, data:, http: and //host links never match. */
export const HTTPS_LINK = /^https:\/\/[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?:[/?#][^\s\\<>"'`]*)?$/;
export function linkIssue(url) {
  const s = typeof url === 'string' ? url.trim() : '';
  if (!s) return 'Add the website address (it starts with https://).';
  if (s.length > MAX_URL) return `Use at most ${MAX_URL} characters.`;
  if (hasControl(s) || !HTTPS_LINK.test(s)) return 'Only https:// website addresses are allowed.';
  return '';
}

/** Why a shortcut can't open `to` ('' when it can): an nm7 page from TARGETS, or (only with the tick "This opens
 * another website") an https link. */
export function targetIssue(to, external) {
  if (external) return linkIssue(to);
  return TARGET_SET.has(newTarget(to)) ? '' : 'Pick an nm7 page from the list.';
}
export const isTarget = (to) => TARGET_SET.has(to);

const DATE = /^\d{4}-\d{2}-\d{2}$/;
const validDate = (s) => typeof s === 'string' && DATE.test(s) && !Number.isNaN(Date.parse(`${s}T00:00:00Z`)) && new Date(`${s}T00:00:00Z`).toISOString().slice(0, 10) === s;
const pad = (n) => String(n).padStart(2, '0');
/** Today as YYYY-MM-DD on this device (only when the server's date is not known: display only). */
export const localToday = (d = new Date()) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

/** Admin's extras from a saved default (names decoded, anything malformed dropped). */
export function extrasOf(admin) {
  const a = isObj(admin) ? admin : {};
  const dict = (x, ok) => Object.fromEntries(Object.entries(isObj(x) ? x : {}).filter(([k, v]) => typeof v === 'string' && ok(k, v)).map(([k, v]) => [k, decodeName(v)]));
  const seen = new Set();
  const once = (id) => (seen.has(id) ? false : (seen.add(id), true));
  const sections = arr(a.sections)
    .filter((s) => isObj(s) && typeof s.id === 'string' && SECTION_ID.test(s.id) && typeof s.name === 'string' && once(s.id))
    .slice(0, MAX_SECTIONS)
    .map((s) => ({ id: s.id, name: decodeName(s.name) }));
  const items = arr(a.items)
    .filter((i) => isObj(i) && typeof i.key === 'string' && ITEM_ID.test(i.key) && typeof i.name === 'string' && typeof i.to === 'string' && once(i.key))
    .filter((i) => !targetIssue(i.to, !!i.external)) // never trust a stored link blindly
    .slice(0, MAX_ITEMS)
    .map((i) => ({ key: i.key, name: decodeName(i.name), icon: MENU_ICONS.includes(i.icon) ? i.icon : 'link', to: i.external ? i.to : newTarget(i.to), external: !!i.external, section: typeof i.section === 'string' ? i.section : LAST_GROUP }));
  return {
    names: dict(a.names, (k) => !ITEM_ID.test(k)),
    groupNames: dict(a.groupNames, (k) => !SECTION_ID.test(k)),
    sections,
    items,
    heading: uniq(arr(a.heading).filter((k) => typeof k === 'string')),
    newUntil: Object.fromEntries(Object.entries(isObj(a.newUntil) ? a.newUntil : {}).filter(([, v]) => validDate(v))),
    offGroups: uniq(arr(a.offGroups).filter((g) => typeof g === 'string')),
    closed: Array.isArray(a.closed) ? uniq(a.closed.filter((g) => typeof g === 'string')) : null, // null: nm7's default
  };
}

/** nm7's defaults with Admin's sections (before More, in Admin's order) and shortcuts (at the end of their section;
 * a shortcut whose section is gone goes to More). */
export function withCustom(defaults, ex, order = []) {
  const ids = ex.sections.map((s) => s.id);
  const sorted = [...order.filter((g) => ids.includes(g)), ...ids.filter((g) => !order.includes(g))];
  const out = defaults.map(([g, keys]) => [g, [...keys]]);
  const at = out.findIndex(([g]) => g === LAST_GROUP);
  out.splice(at < 0 ? out.length : at, 0, ...uniq(sorted).map((id) => [id, []]));
  ex.items.forEach((i) => {
    const g = out.find(([n]) => n === i.section) || out.find(([n]) => n === LAST_GROUP) || out[out.length - 1];
    if (g) g[1].push(i.key);
  });
  return out;
}

/** Admin's extras saved before the split (PR J), over defaults that no longer have that section: a name Admin gave the
 * Jobs section names neither new section, so it is dropped (Admin's next save logs it as gone), and a shortcut Admin
 * put in Jobs is in Manual apply now. */
export function upgradeExtras(defaults, ex) {
  const names = defaults.map(([g]) => g);
  const gone = Object.keys(LEGACY_SPLIT).filter((old) => !names.includes(old) && names.includes(LEGACY_SPLIT[old][0]));
  if (!gone.length) return ex;
  const groupNames = Object.fromEntries(Object.entries(ex.groupNames).filter(([g]) => !gone.includes(g)));
  const items = ex.items.map((i) => (gone.includes(i.section) ? { ...i, section: LEGACY_SPLIT[i.section][0] } : i));
  return { ...ex, groupNames, items };
}

/**
 * Admin's default as Admin edits it (Admin > Setup > Dashboard menu): the layout with Admin's Off items still in place
 * (`hidden`), the extras, `offGroups` (sections switched Off) and `closed` (sections that start closed).
 */
export function adminMenu(defaults, admin, opts = {}) {
  const a = isObj(admin) ? admin : null;
  const ex = upgradeExtras(defaults, extrasOf(a));
  const order = arr(a?.groups).map((g) => (Array.isArray(g) ? g[0] : null)).filter((g) => typeof g === 'string');
  const menu = { ...resolveMenu(withCustom(defaults, ex, order), a, opts), ...ex };
  const names = menu.groups.map(([g]) => g);
  const offGroups = ex.offGroups.filter((g) => names.includes(g) && !groupLocked(menu, g));
  const closed = (ex.closed || DEFAULT_CLOSED).filter((g) => names.includes(g) && g !== FIRST_GROUP);
  // PR D1: Admin's Off on a former item (Saved jobs, Certificates, ...) is kept: it still hides that tab or card
  const all = new Set(menu.groups.flatMap(([, keys]) => keys));
  const keepOff = uniq(arr(a?.hidden).filter((k) => typeof k === 'string' && D1_GONE.includes(k) && !all.has(k)));
  return { ...menu, offGroups, closed, keepOff };
}

/**
 * The menu a person sees. `own`: their saved menu (null: none); `admin`: Admin's default for their role (null: none).
 * With a menu of their own they keep its order, hiding and bottom bar, and get Admin's names, sections and shortcuts:
 * a section or shortcut they have not seen yet goes to its default place (a new shortcut at the end of its section).
 * Without one they get Admin's default as it is. PR MS: what Admin switched Off (items, and sections with everything
 * in them) is left out for everyone, also for people with a menu of their own; an item a person moved into a section
 * that is Off now goes back to its own section. Returns resolveMenu's { groups, hidden, tabs } (hidden: the person's
 * own hidden items only) plus Admin's extras, `offGroups` and `closed`.
 */
export function mergeMenu(defaults, own, admin, opts = {}) {
  const base = adminMenu(defaults, admin, opts);
  const offPages = uniq([...offKeysOf(base), ...base.keepOff]);
  if (!isObj(own)) return { ...applyOff(base), offPages };
  const a = isObj(admin) ? admin : null;
  const ex = upgradeExtras(defaults, extrasOf(a));
  const order = arr(a?.groups).map((g) => (Array.isArray(g) ? g[0] : null)).filter((g) => typeof g === 'string');
  const defs = withCustom(defaults, ex, order);
  const offG = new Set(base.offGroups);
  const up = upgradeSaved(defs, own);
  const mine = { ...up, groups: arr(up.groups).filter((g) => !(Array.isArray(g) && offG.has(g[0]))) };
  const menu = resolveMenu(defs, mine, { ...opts, off: [...arr(opts.off), ...offKeysOf(base)] });
  const groups = menu.groups.filter(([g]) => !offG.has(g));
  const shown = new Set(groups.flatMap(([, keys]) => keys).filter((k) => !menu.hidden.includes(k)));
  return { ...menu, ...ex, groups, tabs: resolveTabs(menu.tabs, shown), offGroups: base.offGroups, closed: base.closed, offPages };
}

/* ---------- PR MS: Admin's On/Off switches and the drop-down sections ----------
 * Admin's default per role may also hold (checked again by the server, backend/app/simple/me_menu.py AdminMenu):
 *   hidden: [key]        items Admin switched Off (left out for everyone, also people with a menu of their own)
 *   offGroups: [group]   sections Admin switched Off, with everything in them. Overview is always on, and so is a
 *                        section that holds Profile & settings or Help & referral (they can't be switched Off).
 *   closed: [group]      sections that start closed in the person's menu (their first visit). Left out when it is
 *                        nm7's default: More starts closed, the rest open. Overview is not a drop-down.
 * The person's menu: each section except Overview is a drop-down; it stays open or closed until they click it again,
 * several can be open at once, and their choice is remembered per device ('desk' or 'phone'): saved prefs
 * (users.simple.menu_open, PUT /api/me/simple/prefs {menuOpen}) with this browser's copy as the fallback. A section
 * they never clicked follows Admin's "Starts open / Starts closed"; the section of the page they are on opens. */
export const DEFAULT_CLOSED = [LAST_GROUP];
export const DEVICES = ['desk', 'phone'];

/** A section whose switch can't be turned Off: Overview, and any section holding Home, Profile & settings or Help. */
export const groupLocked = (menu, g) => g === FIRST_GROUP || !!menu.groups.find(([n]) => n === g)?.[1].some((k) => KEEP.includes(k));
/** Is section `g` switched Off? */
export const groupOff = (menu, g) => (menu.offGroups || []).includes(g);
/** Every key that is Off: Admin's Off items and everything in a section that is Off (Home, Profile & settings and
 * Help & referral never). */
export const offKeysOf = (menu) => uniq([...menu.hidden, ...menu.groups.filter(([g]) => groupOff(menu, g)).flatMap(([, keys]) => keys)]).filter((k) => !KEEP.includes(k));
/** Is item `k` Off (itself, or its section)? */
export const itemOff = (menu, k) => offKeysOf(menu).includes(k);
/** PR D1: is page `k` switched Off by Admin (itself, its section, or, for a former item, the page that holds it now)?
 * `menu`: mergeMenu's result (offPages); no menu (outside the dashboard): nothing is Off. */
export function pageOff(menu, k) {
  const off = menu?.offPages;
  if (!Array.isArray(off) || !k) return false;
  for (let x = k, n = 0; x && n < 4; x = PAGE_OF[x], n += 1) if (off.includes(x)) return true;
  return false;
}

/** Admin's menu as people see it: Off sections and items left out (no "Hidden" list), and the bottom bar without them
 * (Home stays first and fills the gap). */
export function applyOff(menu) {
  const off = new Set(offKeysOf(menu));
  const groups = menu.groups.filter(([g]) => !groupOff(menu, g)).map(([g, keys]) => [g, keys.filter((k) => !off.has(k))]);
  const shown = new Set(groups.flatMap(([, keys]) => keys));
  return { ...menu, groups, hidden: [], tabs: resolveTabs(menu.tabs, shown) };
}

/** Admin: switch section `g` On or Off (Overview and a section holding Profile & settings or Help stay On). Its items
 * leave the bottom bar while it is Off. */
export function setGroupOff(menu, g, off) {
  if (!menu.groups.some(([n]) => n === g) || (off && groupLocked(menu, g))) return menu;
  const offGroups = off ? uniq([...(menu.offGroups || []), g]) : (menu.offGroups || []).filter((x) => x !== g);
  const keys = menu.groups.find(([n]) => n === g)[1];
  return { ...menu, offGroups, tabs: off ? menu.tabs.filter((k) => !keys.includes(k)) : menu.tabs };
}

/** Admin: section `g` starts closed (true) or open (false) in the person's menu. Overview is always open. */
export function setStartClosed(menu, g, closed) {
  if (g === FIRST_GROUP || !menu.groups.some(([n]) => n === g)) return menu;
  const list = menu.closed || DEFAULT_CLOSED;
  const next = closed ? uniq([...list, g]) : list.filter((x) => x !== g);
  return { ...menu, closed: menu.groups.map(([n]) => n).filter((n) => next.includes(n)) };
}

/** A saved open / closed choice per section ({ group: true | false }); anything else is dropped. */
export const cleanOpen = (v) => Object.fromEntries(Object.entries(isObj(v) ? v : {}).filter(([g, o]) => typeof g === 'string' && g.length <= 40 && typeof o === 'boolean').slice(0, 20));
/** Is section `g` open? Overview always; else the person's own choice, else Admin's "Starts open / Starts closed". */
export function isOpen(open, menu, g) {
  if (g === FIRST_GROUP) return true;
  if (isObj(open) && typeof open[g] === 'boolean') return open[g];
  return !(menu.closed || DEFAULT_CLOSED).includes(g);
}
/** A click on section `g`'s header: open becomes closed and closed becomes open (other sections stay as they are). */
export const toggleOpen = (open, menu, g) => (g === FIRST_GROUP ? open : { ...cleanOpen(open), [g]: !isOpen(open, menu, g) });
/** The section of the page the person is on opens (the same object when it already is). */
export const openHere = (open, menu, g) => (!g || isOpen(open, menu, g) ? open : { ...cleanOpen(open), [g]: true });

/** A section's name: Admin's name, else nm7's. */
export const groupLabel = (menu, g) => menu.sections?.find((s) => s.id === g)?.name || menu.groupNames?.[g] || GROUP_TITLE[g] || g;
/** PR D1: nm7's name for a section whose stored id stays as it was (saved menus, Admin's switches and names keep
 * working): the Manual apply section is called Jobs. */
export const GROUP_TITLE = { 'Manual apply': 'Jobs' };
/** A custom shortcut ({ key, name, icon, to, external, section }) or undefined. */
export const itemOf = (menu, k) => menu.items?.find((i) => i.key === k);
/** An item's name: Admin's name (or the shortcut's), else nm7's original. */
export const itemLabel = (menu, k, original = k) => itemOf(menu, k)?.name || menu.names?.[k] || original;
/** The "New" tag: shown up to and including its end date (`today` as YYYY-MM-DD, from the server where possible). */
export const isNew = (menu, k, today) => {
  const until = menu.newUntil?.[k];
  return !!until && typeof today === 'string' && DATE.test(today) && today <= until;
};
/** The h1 for `pathname` when Admin ticked "Also use as the page heading" on that page's item ('' otherwise). The
 * item's own page only (not the pages under it). `nav`: [key, path, label][]. */
export function pageHeading(menu, nav, pathname) {
  const path = String(pathname || '').replace(/\/+$/, '') || '/';
  const hit = nav.find(([, to]) => to === path);
  if (!hit || !arr(menu.heading).includes(hit[0])) return '';
  return menu.names?.[hit[0]] || '';
}

const without = (o, k) => { const n = { ...(o || {}) }; delete n[k]; return n; };

/** Rename an item; '' (or nm7's own name) goes back to nm7's name. A shortcut always keeps a name. */
export function renameItem(menu, k, name, original) {
  const s = cleanName(name);
  if (itemOf(menu, k)) return s ? { ...menu, items: menu.items.map((i) => (i.key === k ? { ...i, name: s } : i)) } : menu;
  return { ...menu, names: !s || s === original ? without(menu.names, k) : { ...(menu.names || {}), [k]: s } };
}
/** Rename a section; '' (or nm7's own name) goes back to nm7's name. A section Admin added always keeps a name. */
export function renameGroup(menu, g, name) {
  const s = cleanName(name);
  if (menu.sections?.some((x) => x.id === g)) return s ? { ...menu, sections: menu.sections.map((x) => (x.id === g ? { ...x, name: s } : x)) } : menu;
  return { ...menu, groupNames: !s || s === g || s === GROUP_TITLE[g] ? without(menu.groupNames, g) : { ...(menu.groupNames || {}), [g]: s } };
}
/** Add a section (before More). */
export function addSection(menu, id, name) {
  if (!SECTION_ID.test(id) || menu.groups.some(([g]) => g === id) || (menu.sections || []).length >= MAX_SECTIONS) return menu;
  const groups = [...menu.groups];
  const at = groups.findIndex(([g]) => g === LAST_GROUP);
  groups.splice(at < 0 ? groups.length : at, 0, [id, []]);
  return { ...menu, groups, sections: [...(menu.sections || []), { id, name: cleanName(name) }] };
}
/** Remove a section Admin added, only while it is empty (nm7's sections stay). */
export function removeSection(menu, g) {
  const group = menu.groups.find(([n]) => n === g);
  if (!SECTION_ID.test(g) || !group || group[1].length) return menu;
  const keep = (list) => (Array.isArray(list) ? list.filter((x) => x !== g) : list);
  return { ...menu, groups: menu.groups.filter(([n]) => n !== g), sections: (menu.sections || []).filter((s) => s.id !== g), offGroups: keep(menu.offGroups), closed: keep(menu.closed) };
}
/** Add a shortcut at the end of its section. */
export function addItem(menu, item) {
  const { key } = item;
  if (!ITEM_ID.test(key) || itemOf(menu, key) || (menu.items || []).length >= MAX_ITEMS) return menu;
  const section = menu.groups.some(([g]) => g === item.section) ? item.section : LAST_GROUP;
  const clean = { key, name: cleanName(item.name), icon: MENU_ICONS.includes(item.icon) ? item.icon : 'link', to: String(item.to || '').trim(), external: !!item.external, section };
  return { ...menu, items: [...(menu.items || []), clean], groups: menu.groups.map(([g, keys]) => [g, g === section ? [...keys, key] : keys]) };
}
/** Change a shortcut's icon or where it opens. */
export function updateItem(menu, k, patch) {
  if (!itemOf(menu, k)) return menu;
  const pick = {};
  if ('icon' in patch && MENU_ICONS.includes(patch.icon)) pick.icon = patch.icon;
  if ('to' in patch) pick.to = String(patch.to || '').trim();
  if ('external' in patch) pick.external = !!patch.external;
  return { ...menu, items: menu.items.map((i) => (i.key === k ? { ...i, ...pick } : i)) };
}
/** Remove a shortcut Admin added (nm7's own items can only be hidden). */
export function removeItem(menu, k) {
  if (!ITEM_ID.test(k) || !itemOf(menu, k)) return menu;
  return {
    ...menu,
    items: menu.items.filter((i) => i.key !== k),
    groups: menu.groups.map(([g, keys]) => [g, keys.filter((x) => x !== k)]),
    hidden: menu.hidden.filter((x) => x !== k),
    tabs: menu.tabs.filter((x) => x !== k),
    newUntil: without(menu.newUntil, k),
  };
}
/** "Also use as the page heading" on or off. */
export const setHeading = (menu, k, on) => ({ ...menu, heading: on ? uniq([...(menu.heading || []), k]) : (menu.heading || []).filter((x) => x !== k) });
/** The "New" tag's end date ('' takes the tag off). */
export const setNewUntil = (menu, k, date) => ({ ...menu, newUntil: date ? { ...(menu.newUntil || {}), [k]: date } : without(menu.newUntil, k) });

/** A fresh id for a section ('s') or shortcut ('x'). */
export const newId = (kind, rand = Math.random) => `${kind}_${Array.from({ length: 8 }, () => 'abcdefghijklmnopqrstuvwxyz0123456789'[Math.floor(rand() * 36)]).join('')}`;

/** Every reason Admin's menu can't be saved yet (an empty list: it can). */
export function menuIssues(menu) {
  const out = [];
  const labels = menu.groups.map(([g]) => groupLabel(menu, g));
  menu.groups.forEach(([g]) => {
    const custom = menu.sections?.find((s) => s.id === g);
    const name = custom ? custom.name : menu.groupNames?.[g];
    if (name === undefined) return;
    const issue = nameIssue(name, SECTION_NAME);
    if (issue) out.push(`Section “${name || g}”: ${issue}`);
  });
  const lower = labels.map((l) => l.toLowerCase());
  lower.forEach((l, i) => { if (lower.indexOf(l) !== i) out.push(`Two sections are called “${labels[i]}”. Each section needs its own name.`); });
  const ids = menu.groups.map(([g]) => g);
  if (ids.includes(FIRST_GROUP) && ids[0] !== FIRST_GROUP) out.push(`${groupLabel(menu, FIRST_GROUP)} stays first.`);
  if (ids.includes(LAST_GROUP) && ids[ids.length - 1] !== LAST_GROUP) out.push(`${groupLabel(menu, LAST_GROUP)} stays last.`);
  (menu.offGroups || []).forEach((g) => { if (ids.includes(g) && groupLocked(menu, g)) out.push(`${groupLabel(menu, g)} holds an item that is always on, so it stays on. Move that item first.`); });
  if ((menu.sections || []).length > MAX_SECTIONS) out.push(`At most ${MAX_SECTIONS} new sections.`);
  if ((menu.items || []).length > MAX_ITEMS) out.push(`At most ${MAX_ITEMS} new items.`);
  Object.entries(menu.names || {}).forEach(([k, n]) => { const issue = nameIssue(n, ITEM_NAME); if (issue) out.push(`Item “${n || k}”: ${issue}`); });
  (menu.items || []).forEach((i) => {
    const issue = nameIssue(i.name, ITEM_NAME);
    if (issue) out.push(`Item “${i.name || i.key}”: ${issue}`);
    const where = targetIssue(i.to, i.external);
    if (where) out.push(`Item “${i.name || i.key}”: ${where}`);
  });
  Object.entries(menu.newUntil || {}).forEach(([k, d]) => { if (!validDate(d)) out.push(`The New tag of ${itemLabel(menu, k)} needs a date.`); });
  return uniq(out);
}

/** What Admin saves: the layout plus the extras that are in use (an unchanged menu saves the same as before). */
export function toAdminSaved(menu) {
  const out = toSaved(menu);
  if ((menu.keepOff || []).length) out.hidden = uniq([...out.hidden, ...menu.keepOff]);
  if (Object.keys(menu.names || {}).length) out.names = { ...menu.names };
  if (Object.keys(menu.groupNames || {}).length) out.groupNames = { ...menu.groupNames };
  if ((menu.sections || []).length) out.sections = menu.sections.map((s) => ({ ...s }));
  if ((menu.items || []).length) out.items = menu.items.map((i) => ({ ...i, section: groupOf(menu, i.key) || i.section }));
  const heading = (menu.heading || []).filter((k) => menu.names?.[k]);
  if (heading.length) out.heading = heading;
  const newUntil = Object.fromEntries(Object.entries(menu.newUntil || {}).filter(([, d]) => validDate(d)));
  if (Object.keys(newUntil).length) out.newUntil = newUntil;
  const names = menu.groups.map(([g]) => g);
  const offGroups = names.filter((g) => groupOff(menu, g) && !groupLocked(menu, g));
  if (offGroups.length) out.offGroups = offGroups;
  if (Array.isArray(menu.closed)) {
    const closed = names.filter((g) => g !== FIRST_GROUP && menu.closed.includes(g));
    const nm7 = names.filter((g) => DEFAULT_CLOSED.includes(g));
    if (closed.join() !== nm7.join()) out.closed = closed;
  }
  return out;
}
/** Same menu for Admin (layout and extras)? */
export const sameAdminMenu = (a, b) => JSON.stringify(toAdminSaved(a)) === JSON.stringify(toAdminSaved(b));

/** 'Undo last save' is open for 7 days after the save (`savedAt`, `now`: dates or ISO strings). */
export const UNDO_DAYS = 7;
export function undoOpen(savedAt, now = new Date()) {
  const t = new Date(savedAt).getTime();
  const n = new Date(now).getTime();
  return Number.isFinite(t) && Number.isFinite(n) && n >= t && n - t <= UNDO_DAYS * 86400000;
}
