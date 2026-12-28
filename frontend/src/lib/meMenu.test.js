import { describe, expect, it } from 'vitest';
import { chooseSaved, groupOf, mergeOrder, moveGroup, moveItem, moveTo, placeItem, pushHistory, resolveMenu, sameMenu, setHidden, setTab, startHistory, toSaved, undoHistory, upgradeSaved, visibleGroups } from './meMenu';

const DEF = [
  ['Overview', ['home', 'orders', 'messages']],
  ['Jobs', ['jobs', 'auto', 'hire']],
  ['Resume tools', ['resumes', 'profile']],
  ['More', ['covers', 'settings', 'help']],
];
const TABS = ['home', 'orders', 'resumes', 'jobs'];
const keysOf = (m, g) => m.groups.find(([n]) => n === g)[1];
const names = (m) => m.groups.map(([g]) => g);

describe('the /me menu order', () => {
  it('no saved menu (or a broken one): the defaults', () => {
    for (const saved of [null, undefined, 'x', 42, {}, { groups: 'no', hidden: {}, tabs: 'x' }]) {
      const m = resolveMenu(DEF, saved, { defaultTabs: TABS });
      expect(m.groups).toEqual(DEF);
      expect(m.hidden).toEqual([]);
      expect(m.tabs).toEqual(TABS);
    }
  });

  it('a saved order is kept; unknown, stale and duplicate keys are ignored; an item saved in another group stays there', () => {
    const m = resolveMenu(DEF, { groups: [['Jobs', ['hire', 'gone', 'hire', 'covers', 'jobs', 42]], ['Nope', ['x']]] });
    expect(keysOf(m, 'Jobs')).toEqual(['hire', 'covers', 'jobs', 'auto']);
    expect(keysOf(m, 'More')).toEqual(['settings', 'help']);
    expect(names(m)).toEqual(['Overview', 'Jobs', 'Resume tools', 'More']);
  });

  it('items and groups Nm7 adds later appear in their default place', () => {
    const saved = { groups: [['Overview', ['messages', 'home']], ['Resume tools', ['profile', 'resumes']], ['Jobs', ['hire', 'jobs']]] };
    const next = [['Overview', ['home', 'orders', 'messages']], ['Jobs', ['jobs', 'auto', 'hire']], ['New', ['n1']], ['Resume tools', ['resumes', 'ats', 'profile']], ['More', ['settings']]];
    const m = resolveMenu(next, saved);
    expect(names(m)).toEqual(['Overview', 'Resume tools', 'Jobs', 'New', 'More']);
    expect(keysOf(m, 'Jobs')).toEqual(['hire', 'jobs', 'auto']); // auto follows jobs, as in the defaults
    expect(keysOf(m, 'Resume tools')).toEqual(['profile', 'resumes', 'ats']);
    expect(keysOf(m, 'Overview')).toEqual(['home', 'messages', 'orders']); // Home first whatever was saved
  });

  it('Home, Profile & settings and Help & referral cannot be hidden; site-off items are left out', () => {
    const m = resolveMenu(DEF, { hidden: ['home', 'settings', 'help', 'covers', 'auto', 'zzz'], tabs: ['home', 'auto', 'jobs'] }, { off: ['auto'] });
    expect(m.hidden).toEqual(['covers']);
    expect(keysOf(m, 'Jobs')).toEqual(['jobs', 'hire']);
    expect(m.tabs).toEqual(['home', 'jobs']);
    expect(visibleGroups(m).find(([g]) => g === 'More')[1]).toEqual(['settings', 'help']);
  });

  it('the bottom bar: Home first, at most 3 more, never a hidden item or one whose switch is off', () => {
    const m = resolveMenu(DEF, { tabs: ['jobs', 'home', 'covers', 'resumes', 'hire', 'messages'], hidden: ['covers'] }, { noTab: ['hire'] });
    expect(m.tabs).toEqual(['home', 'jobs', 'resumes', 'messages']);
    expect(setTab(m, 'orders', true)).toBe(m); // full
    const less = setTab(m, 'jobs', false);
    expect(less.tabs).toEqual(['home', 'resumes', 'messages']);
    expect(setTab(less, 'orders', true).tabs).toEqual(['home', 'resumes', 'messages', 'orders']);
    expect(setTab(less, 'home', false)).toBe(less);
    expect(setTab(less, 'covers', true)).toBe(less); // hidden
  });

  it('moves stay inside the group; Home never moves; Overview first and More last', () => {
    let m = resolveMenu(DEF, null);
    expect(moveItem(m, 'home', 1)).toBe(m);
    expect(keysOf(moveItem(m, 'orders', -1), 'Overview')).toEqual(['home', 'orders', 'messages']); // not above Home
    m = moveItem(m, 'auto', -1);
    expect(keysOf(m, 'Jobs')).toEqual(['auto', 'jobs', 'hire']);
    expect(keysOf(moveItem(m, 'hire', 1), 'Jobs')).toEqual(['auto', 'jobs', 'hire']); // already last
    expect(keysOf(placeItem(m, 'messages', 0), 'Overview')).toEqual(['home', 'messages', 'orders']);
    expect(keysOf(placeItem(m, 'auto', 99), 'Jobs')).toEqual(['jobs', 'hire', 'auto']);
    expect(names(moveGroup(m, 'Resume tools', -1))).toEqual(['Overview', 'Resume tools', 'Jobs', 'More']);
    expect(moveGroup(m, 'Jobs', -1)).toBe(m); // Overview stays first
    expect(moveGroup(m, 'Resume tools', 1)).toBe(m); // More stays last
    expect(moveGroup(m, 'More', -1)).toBe(m);
  });

  it('hiding takes an item out of the bottom bar; showing it again keeps everything else', () => {
    const m = resolveMenu(DEF, null, { defaultTabs: TABS });
    expect(setHidden(m, 'settings', true)).toBe(m);
    const h = setHidden(m, 'jobs', true);
    expect(h.hidden).toEqual(['jobs']);
    expect(h.tabs).toEqual(['home', 'orders', 'resumes']);
    expect(setHidden(h, 'jobs', false).hidden).toEqual([]);
  });

  it('what is saved reads back as the same menu', () => {
    let m = resolveMenu(DEF, null, { defaultTabs: TABS });
    m = setHidden(moveGroup(moveItem(m, 'hire', -1), 'Resume tools', -1), 'covers', true);
    const again = resolveMenu(DEF, JSON.parse(JSON.stringify(toSaved(m))), { defaultTabs: TABS });
    expect(again).toEqual(m);
  });

  it('mergeOrder puts a new key after the key it follows', () => {
    expect(mergeOrder(['a', 'b', 'c', 'd'], ['c', 'a'])).toEqual(['c', 'd', 'a', 'b']);
    expect(mergeOrder(['a', 'b'], [])).toEqual(['a', 'b']);
  });
});

describe('the server knows every menu item', () => {
  it('backend/app/simple/me_menu.py KEYS and GROUPS match ME_NAV and meGroups', async () => {
    const { readFileSync } = await import('node:fs');
    const read = (p) => readFileSync(new URL(p, import.meta.url), 'utf8');
    const py = read('../../../backend/app/simple/me_menu.py');
    const jsx = read('../pages/me/MeLayout.jsx');
    const pyKeys = [...py.match(/KEYS = frozenset\(([\s\S]*?)\)/)[1].matchAll(/"([a-z]+)"/g)].map((m) => m[1]).sort();
    const nav = jsx.slice(jsx.indexOf('export const ME_NAV'), jsx.indexOf('];', jsx.indexOf('export const ME_NAV')));
    const navKeys = [...nav.matchAll(/^\s*\['([a-z]+)',/gm)].map((m) => m[1]).sort();
    expect(navKeys.length).toBeGreaterThan(20);
    expect(pyKeys).toEqual(navKeys);
    const pyGroups = [...py.match(/GROUPS = frozenset\(\{([^}]*)\}/)[1].matchAll(/"([^"]+)"/g)].map((m) => m[1]).sort();
    const { meGroups } = await import('../pages/me/MeLayout.jsx');
    expect(pyGroups).toEqual([...new Set([...meGroups(false), ...meGroups(true)].map(([g]) => g))].sort());
    // DEFAULT_GROUPS (the audit's "before" for a first "Move to section"): the same sections as meGroups
    const block = py.slice(py.indexOf('DEFAULT_GROUPS'), py.indexOf('}  # every other item'));
    for (const [role, student] of [['seeker', false], ['student', true]]) {
      const part = block.slice(block.indexOf(`"${role}": [`)).split('],')[0];
      const pairs = [...part.matchAll(/\("([^"]+)", \(([^)]*)\)\)/g)].map((x) => [x[1], [...x[2].matchAll(/"([a-z]+)"/g)].map((y) => y[1])]);
      expect(pairs, role).toEqual(meGroups(student).filter(([g]) => g !== 'More'));
    }
  });
});

describe('Templates in the real menu', () => {
  it('sits right after My resumes, and appears there for people who saved an order before it existed', async () => {
    const { meGroups } = await import('../pages/me/MeLayout.jsx');
    for (const student of [false, true]) {
      const def = meGroups(student);
      expect(keysOf(resolveMenu(def, null), 'Resume tools')).toEqual(['templates', 'resumes', 'ats', 'covers', 'share']);
      const old = { groups: [['Resume tools', ['ats', 'resumes', 'profile']]], hidden: ['covers'] };
      const m = resolveMenu(def, old);
      expect(keysOf(m, 'Resume tools').slice(0, 4)).toEqual(['templates', 'ats', 'resumes', 'profile']);
      expect(setHidden(m, 'templates', true).hidden).toEqual(['covers', 'templates']); // can be hidden
      expect(keysOf(moveItem(m, 'templates', 1), 'Resume tools').slice(0, 2)).toEqual(['ats', 'templates']); // and moved
    }
  });
});

describe('Find jobs in the real menu', () => {
  it('is first in Manual apply, also for people who saved an order before it existed, and can be moved or hidden', async () => {
    const { meGroups } = await import('../pages/me/MeLayout.jsx');
    for (const student of [false, true]) {
      const def = meGroups(student);
      expect(keysOf(resolveMenu(def, null), 'Manual apply')[0]).toBe('findjobs');
      const m = resolveMenu(def, { groups: [['Manual apply', ['hire', 'jobs']]] });
      const jobs = keysOf(m, 'Manual apply');
      expect(jobs[0]).toBe('findjobs');
      expect(jobs.indexOf('hire')).toBeLessThan(jobs.indexOf('jobs')); // the saved order is kept
      expect(keysOf(moveItem(m, 'findjobs', 1), 'Manual apply')[1]).toBe('findjobs');
      expect(setHidden(m, 'findjobs', true).hidden).toEqual(['findjobs']);
    }
  });
});

describe('PR D1: one menu item per page', () => {
  const OLD_SEEKER = [['Overview', ['home', 'orders', 'messages']], ['Manual apply', ['findjobs', 'matches', 'savedjobs', 'jobs', 'hire']], ['Jobs automation', ['auto', 'autoresults', 'integrations', 'alerts']], ['Resume tools', ['resumes', 'templates', 'profile', 'ats']], ['Learning', ['skills', 'practice', 'contests', 'promptchallenges', 'playground', 'learn', 'programs']], ['More', ['certificates', 'payments', 'upgrade', 'covers', 'settings', 'help']]];
  const PRE_SPLIT = [['Overview', ['home', 'orders', 'messages']], ['Jobs', ['findjobs', 'jobs', 'auto', 'integrations', 'hire']], ['Resume tools', ['resumes', 'templates', 'profile', 'ats']], ['Learning', ['skills', 'practice', 'playground', 'learn', 'programs']], ['More', ['covers', 'settings', 'help']]];
  const D1 = [
    ['Overview', ['home', 'profile', 'messages']],
    ['Manual apply', ['findjobs', 'jobs', 'hire']],
    ['Jobs automation', ['auto', 'integrations', 'alerts']],
    ['Resume tools', ['templates', 'resumes', 'ats', 'covers', 'share']],
    ['Learning', ['courses', 'roleprograms', 'learn', 'practice', 'prep', 'playground']],
    ['More', ['progress', 'orders', 'settings', 'help', 'groups']],
  ];
  it('the menu: one item per page, the same for students and job seekers', async () => {
    const { meGroups } = await import('../pages/me/MeLayout.jsx');
    for (const student of [false, true]) {
      expect(resolveMenu(meGroups(student), null).groups).toEqual(D1);
      const m = mergeMenu(meGroups(student), null, null);
      expect(groupLabel(m, 'Manual apply')).toBe('Jobs'); // the id stays, so saved menus and Admin switches keep working
    }
  });
  it('a menu saved before D1 takes the new layout and keeps its hiding and bottom bar; nothing hidden comes back', async () => {
    const { meGroups } = await import('../pages/me/MeLayout.jsx');
    const def = meGroups(false);
    const saved = { groups: OLD_SEEKER, hidden: ['integrations', 'covers', 'matches', 'contests'], tabs: ['home', 'certificates', 'jobs'] };
    const m = resolveMenu(def, saved, { defaultTabs: ['home', 'orders', 'resumes', 'jobs'] });
    expect(m.groups).toEqual(D1);
    expect(m.hidden).toEqual(['integrations', 'covers']); // the merged ones are gone from the menu anyway
    expect(m.tabs).toEqual(['home', 'progress', 'jobs']); // Certificates is a tab of My progress now
    const shown = visibleGroups(m).flatMap(([, keys]) => keys);
    for (const k of saved.hidden) expect(shown).not.toContain(k);
    // a merged item keeps its main page: Jobs stays hidden when it was hidden
    expect(resolveMenu(def, { groups: OLD_SEEKER, hidden: ['findjobs', 'savedjobs'] }).hidden).toEqual(['findjobs']);
    // bar entries that moved twice map once
    expect(resolveMenu(def, { groups: OLD_SEEKER, tabs: ['home', 'payments', 'upgrade', 'orders'] }).tabs).toEqual(['home', 'orders']);
  });
  it('a menu saved before the PR J split goes through both steps; items new with the split stay hidden', async () => {
    const { meGroups } = await import('../pages/me/MeLayout.jsx');
    for (const student of [false, true]) {
      const def = meGroups(student);
      const m = resolveMenu(def, { groups: PRE_SPLIT, hidden: ['findjobs', 'auto'] });
      expect(m.groups).toEqual(D1);
      expect(m.hidden).toEqual(['findjobs', 'auto', 'alerts']);
      const all = resolveMenu(def, { groups: PRE_SPLIT, hidden: ['findjobs', 'jobs', 'auto', 'integrations', 'hire'] });
      expect(visibleGroups(all).map(([g]) => g)).not.toContain('Manual apply'); // a section with nothing shown is left out
      expect(visibleGroups(all).map(([g]) => g)).not.toContain('Jobs automation');
      expect(resolveMenu(def, { groups: PRE_SPLIT, hidden: [] }).hidden).toEqual([]);
    }
  });
  it('a menu saved after D1 keeps its own order; a stale Jobs section is ignored', async () => {
    const { meGroups } = await import('../pages/me/MeLayout.jsx');
    const def = meGroups(false);
    const m = resolveMenu(def, { groups: [['Manual apply', ['hire', 'findjobs']], ['Jobs', ['auto']]] });
    expect(keysOf(m, 'Manual apply')).toEqual(['hire', 'findjobs', 'jobs']);
    expect(keysOf(m, 'Jobs automation')).toEqual(['auto', 'integrations', 'alerts']);
    expect(upgradeSaved(def, null)).toBe(null);
    const plain = { groups: [['Resume tools', ['ats']]], hidden: [] };
    expect(upgradeSaved(def, plain)).toBe(plain);
    const after = toSaved(resolveMenu(def, null));
    expect(resolveMenu(def, { ...after, hidden: ['share'] }).hidden).toEqual(['share']);
  });
  it('Admin’s default saved before D1: its shortcuts and names stay, its Off on a merged page still hides that tab', async () => {
    const { meGroups } = await import('../pages/me/MeLayout.jsx');
    const def = meGroups(false);
    const admin = {
      groups: [OLD_SEEKER[0], ['Manual apply', ['findjobs', 'x_gov001', 'matches', 'savedjobs', 'jobs', 'hire']], ...OLD_SEEKER.slice(2)],
      hidden: ['certificates', 'contests'],
      groupNames: { Learning: 'Grow' },
      items: [{ key: 'x_gov001', name: 'Govt jobs', icon: 'globe', to: '/me/find-jobs?experience=fresher', section: 'Manual apply' }],
    };
    const m = mergeMenu(def, null, admin);
    expect(m.groupNames).toEqual({ Learning: 'Grow' });
    expect(keysOf(m, 'Manual apply')).toContain('x_gov001');
    expect(keysOf(m, 'More')).toContain('progress');
    expect(menuIssues(m)).toEqual([]);
    expect(pageOff(m, 'certificates')).toBe(true); // the Certificates tab and links stay off
    expect(pageOff(m, 'contests')).toBe(true);
    expect(pageOff(m, 'progress')).toBe(false);
    expect(pageOff(m, 'promptchallenges')).toBe(false);
    expect(toAdminSaved(m).hidden).toEqual(expect.arrayContaining(['certificates', 'contests']));
    // switching My progress Off switches its Certificates tab off too; On again clears the old Off on Certificates
    const off = setHidden(m, 'progress', true);
    expect(pageOff(mergeMenu(def, null, toAdminSaved(off)), 'certificates')).toBe(true);
    const on = setHidden(off, 'progress', false);
    expect(pageOff(mergeMenu(def, null, toAdminSaved(on)), 'certificates')).toBe(false);
    // a person's own pre-D1 menu over it: Admin's Off still wins
    const own = mergeMenu(def, { groups: OLD_SEEKER, hidden: ['x_gov001'] }, admin);
    expect(own.hidden).toEqual(['x_gov001']);
    expect(pageOff(own, 'certificates')).toBe(true);
    expect(pageOff(null, 'certificates')).toBe(false);
  });
  it('Admin’s “Move to section” moves an nm7 item between the two sections, and renames work like the others', async () => {
    const { meGroups } = await import('../pages/me/MeLayout.jsx');
    let m = mergeMenu(meGroups(false), null, null);
    m = moveTo(m, 'hire', 'Jobs automation');
    expect(keysOf(m, 'Jobs automation').at(-1)).toBe('hire');
    expect(keysOf(m, 'Manual apply')).not.toContain('hire');
    m = renameGroup(renameGroup(m, 'Manual apply', 'I apply'), 'Jobs automation', 'nm7 applies');
    expect(toAdminSaved(m).groupNames).toEqual({ 'Manual apply': 'I apply', 'Jobs automation': 'nm7 applies' });
    expect(menuIssues(renameGroup(m, 'Manual apply', 'nm7 applies')).join()).toContain('Two sections');
    expect(toAdminSaved(renameGroup(m, 'Manual apply', 'Jobs')).groupNames).toEqual({ 'Jobs automation': 'nm7 applies' }); // its own name is no rename
  });
});

describe('Edit menu 2.0: items in another group', () => {
  it('an item saved in another group shows there, once (the first group that lists it wins)', () => {
    const saved = { groups: [['Resume tools', ['resumes', 'jobs', 'profile']], ['More', ['jobs', 'covers', 'settings', 'help']]] };
    const m = resolveMenu(DEF, saved);
    expect(keysOf(m, 'Resume tools')).toEqual(['resumes', 'jobs', 'profile']);
    expect(keysOf(m, 'Jobs')).toEqual(['auto', 'hire']);
    expect(keysOf(m, 'More')).toEqual(['covers', 'settings', 'help']);
    expect(m.groups.flatMap(([, k]) => k).filter((k) => k === 'jobs')).toHaveLength(1);
  });

  it('new Nm7 items appear in their default group (at the end when they are last there), whatever was moved', () => {
    const saved = { groups: [['Jobs', ['hire', 'jobs', 'auto', 'covers']], ['Resume tools', ['profile', 'resumes']]] };
    const next = [['Overview', ['home', 'orders', 'messages']], ['Jobs', ['jobs', 'auto', 'hire', 'newjob']], ['Resume tools', ['resumes', 'profile']], ['More', ['covers', 'settings', 'help', 'newmore']]];
    const m = resolveMenu(next, saved);
    expect(keysOf(m, 'Jobs')).toEqual(['hire', 'jobs', 'auto', 'covers', 'newjob']);
    expect(keysOf(m, 'More')).toEqual(['settings', 'help', 'newmore']);
  });

  it('stale keys and groups are ignored; Home always stays first in Overview', () => {
    const saved = { groups: [['Jobs', ['home', 'old', 'jobs']], ['Overview', ['messages', 'orders', 'home']], ['Gone', ['auto']]], hidden: ['old', 'home'] };
    const m = resolveMenu(DEF, saved);
    expect(keysOf(m, 'Overview')).toEqual(['home', 'messages', 'orders']);
    expect(keysOf(m, 'Jobs')).toEqual(['jobs', 'auto', 'hire']);
    expect(m.hidden).toEqual([]);
    let n = resolveMenu(DEF, null);
    expect(moveTo(n, 'home', 'Jobs')).toBe(n);
    expect(placeItem(n, 'home', 1, 'Overview')).toBe(n);
    n = placeItem(n, 'jobs', 0, 'Overview');
    expect(keysOf(n, 'Overview')).toEqual(['home', 'jobs', 'orders', 'messages']); // never above Home
  });

  it('"Move to" puts the item at the end of that group; dragging can drop it anywhere in another group', () => {
    let m = resolveMenu(DEF, null, { defaultTabs: TABS });
    m = moveTo(m, 'auto', 'Resume tools');
    expect(groupOf(m, 'auto')).toBe('Resume tools');
    expect(keysOf(m, 'Resume tools')).toEqual(['resumes', 'profile', 'auto']);
    expect(keysOf(m, 'Jobs')).toEqual(['jobs', 'hire']);
    expect(moveTo(m, 'auto', 'Resume tools')).toBe(m); // already there
    m = placeItem(m, 'covers', 1, 'Jobs');
    expect(keysOf(m, 'Jobs')).toEqual(['jobs', 'covers', 'hire']);
    expect(placeItem(m, 'covers', 0, 'Nope')).toBe(m);
    // and it reads back the same after saving
    expect(resolveMenu(DEF, JSON.parse(JSON.stringify(toSaved(m))), { defaultTabs: TABS })).toEqual(m);
  });

  it('Profile & settings can be moved but not hidden; hidden items can be shown again', () => {
    let m = resolveMenu(DEF, null);
    expect(setHidden(m, 'settings', true)).toBe(m);
    m = moveTo(m, 'settings', 'Jobs');
    expect(keysOf(m, 'Jobs').at(-1)).toBe('settings');
    m = setHidden(m, 'covers', true);
    expect(m.hidden).toEqual(['covers']);
    expect(setHidden(m, 'covers', false).hidden).toEqual([]);
  });

  it('a group left empty is not shown in the menu (but stays in the editor)', () => {
    let m = resolveMenu(DEF, null);
    m = moveTo(moveTo(m, 'resumes', 'Jobs'), 'profile', 'Jobs');
    expect(keysOf(m, 'Resume tools')).toEqual([]);
    expect(visibleGroups(m).map(([g]) => g)).toEqual(['Overview', 'Jobs', 'More']);
    expect(names(m)).toContain('Resume tools');
    const hiddenAll = setHidden(setHidden(resolveMenu(DEF, null), 'resumes', true), 'profile', true);
    expect(visibleGroups(hiddenAll).map(([g]) => g)).not.toContain('Resume tools');
    // and an empty saved group reads back empty
    expect(keysOf(resolveMenu(DEF, toSaved(m)), 'Resume tools')).toEqual([]);
  });

  it('up / down skip hidden items, and say nothing changed at the ends', () => {
    let m = setHidden(resolveMenu(DEF, null), 'auto', true);
    m = moveItem(m, 'hire', -1);
    expect(keysOf(m, 'Jobs')).toEqual(['hire', 'auto', 'jobs']);
    expect(moveItem(m, 'hire', -1)).toBe(m);
  });
});

describe('which saved menu counts: own > Admin default > built-in', () => {
  const ADMIN = { groups: [['Jobs', ['hire', 'jobs', 'auto']]], hidden: ['covers'] };
  const OWN = { groups: [['Jobs', ['auto', 'jobs', 'hire']]] };
  it('picks the person’s own menu, else Admin’s default, else none', () => {
    expect(chooseSaved(OWN, ADMIN)).toBe(OWN);
    expect(chooseSaved(undefined, ADMIN)).toBe(ADMIN);
    expect(chooseSaved(null, ADMIN)).toBe(ADMIN);
    expect(chooseSaved('broken', ADMIN)).toBe(ADMIN);
    expect(chooseSaved(undefined, null)).toBe(null);
    expect(chooseSaved([], undefined)).toBe(null);
  });
  it('people who never customised get the admin default; Reset to default gives it to everyone else', () => {
    const fresh = resolveMenu(DEF, chooseSaved(undefined, ADMIN));
    expect(keysOf(fresh, 'Jobs')).toEqual(['hire', 'jobs', 'auto']);
    expect(fresh.hidden).toEqual(['covers']);
    const own = resolveMenu(DEF, chooseSaved(OWN, ADMIN));
    expect(keysOf(own, 'Jobs')).toEqual(['auto', 'jobs', 'hire']);
    expect(own.hidden).toEqual([]);
    expect(sameMenu(resolveMenu(DEF, ADMIN), fresh)).toBe(true);
    expect(sameMenu(resolveMenu(DEF, null), fresh)).toBe(false);
  });
});

describe('the editor history', () => {
  it('Undo steps back one change at a time; a change that changes nothing is not one', () => {
    const a = resolveMenu(DEF, null);
    let h = startHistory(a);
    const b = moveTo(a, 'auto', 'More');
    h = pushHistory(h, b);
    const c = setHidden(b, 'covers', true);
    h = pushHistory(h, c);
    expect(pushHistory(h, c)).toBe(h);
    expect(pushHistory(h, { ...c })).toBe(h); // the same menu
    expect(h.past).toHaveLength(2);
    h = undoHistory(h);
    expect(h.now).toBe(b);
    h = undoHistory(h);
    expect(h.now).toBe(a);
    expect(undoHistory(h)).toBe(h); // nothing left to undo
  });
});

/* ---------- Dashboard menu upgrade: Admin's names, sections and shortcuts ---------- */
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import {
  ITEM_NAME, MAX_ITEMS, MAX_SECTIONS, SECTION_NAME, TARGETS, addItem, addSection, cleanName, decodeName, extrasOf, groupLabel, isNew, isTarget,
  itemLabel, linkIssue, mergeMenu, menuIssues, nameIssue, newId, pageHeading, removeItem, removeSection, renameGroup, renameItem, sameAdminMenu,
  pageOff, setHeading, setNewUntil, targetIssue, toAdminSaved, undoOpen, withCustom,
} from './meMenu';
import { fromQuery } from './jobSearch';
import { ROADMAPS, roleById } from './learnPaths';
import { DROPPED, ME_NAV } from '../pages/me/MeLayout';

const OPTS = { defaultTabs: TABS };
const SHORT = { key: 'x_mock01', name: 'Mock tests', icon: 'book', to: '/me/practice/mock', external: false, section: 's_tests1' };
const ADMIN = {
  groups: [['Overview', ['home', 'orders', 'messages']], ['s_tests1', ['x_mock01']], ['Jobs', ['jobs', 'auto', 'hire']], ['Resume tools', ['resumes', 'profile']], ['More', ['covers', 'settings', 'help']]],
  hidden: ['covers'],
  tabs: ['home', 'resumes'],
  names: { resumes: 'CV studio' },
  groupNames: { Jobs: 'Work &amp; offers' },
  sections: [{ id: 's_tests1', name: 'Tests' }],
  items: [SHORT],
};

describe('names: plain text, lengths, no links', () => {
  it('items 2-28 characters, sections 2-24', () => {
    expect(nameIssue('A', ITEM_NAME)).toContain('at least 2');
    expect(nameIssue('ab', ITEM_NAME)).toBe('');
    expect(nameIssue('x'.repeat(28), ITEM_NAME)).toBe('');
    expect(nameIssue('x'.repeat(29), ITEM_NAME)).toContain('at most 28');
    expect(nameIssue('x'.repeat(24), SECTION_NAME)).toBe('');
    expect(nameIssue('x'.repeat(25), SECTION_NAME)).toContain('at most 24');
    expect(nameIssue('   spaced    out  ', ITEM_NAME)).toBe('');
    expect(cleanName('   spaced    out  ')).toBe('spaced out');
  });
  it('rejects < >, links and bare domains; keeps ordinary words and &', () => {
    for (const bad of ['<b>Jobs</b>', 'a > b', 'https://x.com', 'Visit www.site', 'nm7.si jobs', 'go to example.co.in', 'javascript:alert', 'data:x', 'mailto:me']) expect(nameIssue(bad, ITEM_NAME), bad).not.toBe('');
    for (const ok of ['Jobs & offers', 'My CV, my way', 'Practice (new)', 'ఉద్యోగాలు', 'Step 1: start']) expect(nameIssue(ok, ITEM_NAME), ok).toBe('');
  });
  it('names stored escaped by the server come back as plain text', () => {
    expect(decodeName('Work &amp; offers')).toBe('Work & offers');
    expect(decodeName('Tom&#x27;s &quot;tips&quot;')).toBe('Tom\'s "tips"');
    expect(decodeName('&amp;lt;')).toBe('&lt;'); // one step only
  });
});

describe('outside links and the allow-list', () => {
  it('https links only, and only with the tick', () => {
    expect(linkIssue('https://example.org/jobs?x=1#top')).toBe('');
    for (const bad of ['javascript:alert(1)', 'JavaScript:alert(1)', 'data:text/html,hi', 'http://example.org', '//example.org', 'https://', 'https://example', 'https://user@example.org', 'https://example.org:8443/', 'https://exa mple.org', 'https://example.org/"onmouseover', 'ftp://example.org', ' ', `https://example.org/${'a'.repeat(300)}`]) {
      expect(linkIssue(bad), bad).not.toBe('');
    }
    expect(targetIssue('https://example.org', false)).not.toBe(''); // no tick: an nm7 page only
    expect(targetIssue('https://example.org', true)).toBe('');
    expect(targetIssue('/me/practice/mock', false)).toBe('');
    expect(targetIssue('/me/practice/mock', true)).not.toBe(''); // the tick needs an https link
    expect(targetIssue('/admin', false)).not.toBe('');
    expect(targetIssue('/me/practice/../../admin', false)).not.toBe('');
  });
  it('the allow-list holds every menu page and the deep pages, all real routes', () => {
    const app = readFileSync(fileURLToPath(new URL('../App.jsx', import.meta.url)), 'utf8');
    const meStart = app.indexOf('<Route path="/me" element={C(<MeLayout />)}>');
    const meBlock = app.slice(meStart, app.indexOf('\n        </Route>', meStart)); // the /me routes, however many
    const meRoutes = [...meBlock.matchAll(/<Route path="([^"/][^"]*)"/g)].map((m) => m[1]);
    const routeOk = (path) => {
      if (path === '/me') return true;
      const rest = path.replace(/^\/me\//, '');
      return meRoutes.some((r) => new RegExp(`^${r.replace(/:[a-zA-Z]+/g, '[^/]+').replace(/\/\*$/, '(/.*)?')}$`).test(rest));
    };
    for (const { to } of TARGETS) expect(routeOk(to.split(/[?#]/)[0]), to).toBe(true);
    for (const [k, to] of ME_NAV) if (!DROPPED.includes(k)) expect(isTarget(to), to).toBe(true);
    for (const k of DROPPED) expect(isTarget(ME_NAV.find(([x]) => x === k)[1]), k).toBe(false); // dropped pages: no shortcuts to them
    for (const deep of ['/me/prep#mock-tests', '/me/practice/prompts?tab=challenges', '/me/interviews', '/me/practice/daily', '/me/practice/aptitude/essay', '/me/practice/aptitude']) expect(isTarget(deep)).toBe(true);
    // learning paths: real, ready roadmaps
    const paths = TARGETS.filter((t) => t.to.startsWith('/me/learn/'));
    expect(paths.length).toBeGreaterThan(0);
    for (const { to } of paths) { const slug = to.split('/').pop(); expect(ROADMAPS[slug], slug).toBeTruthy(); expect(roleById(slug)?.ready, slug).toBe(true); }
    // Find jobs with filters: the job search reads these query params
    expect(fromQuery('experience=fresher').experience).toEqual(['fresher']);
    expect(fromQuery('jobType=internship').jobType).toEqual(['internship']);
    expect(fromQuery('workType=remote').workType).toEqual(['remote']);
    expect(fromQuery('sort=match').sort).toBe('match'); // Jobs for you: best match first
    for (const t of TARGETS.filter((x) => x.to.startsWith('/me/find-jobs?') && !['/me/find-jobs?sort=match', '/me/find-jobs?saved=1'].includes(x.to))) {
      const s = fromQuery(t.to.split('?')[1]);
      expect(s.experience.length + s.jobType.length + s.workType.length, t.to).toBeGreaterThan(0);
    }
  });
  it('PR G: a shortcut saved with an old public jobs address is kept and opens inside the dashboard', () => {
    expect(TARGETS.some((t) => t.to.startsWith('/jobs'))).toBe(false); // the list offers only the dashboard copies
    const ex = extrasOf({ items: [{ key: 'x_fresh1', name: 'Fresher jobs', icon: 'search', to: '/jobs?experience=fresher', section: 'More' }] });
    expect(ex.items[0].to).toBe('/me/find-jobs?experience=fresher');
    expect(extrasOf({ items: [{ key: 'x_bad001', name: 'Odd jobs', icon: 'search', to: '/jobs?odd=1', section: 'More' }] }).items).toEqual([]);
  });
  it('a stored link that breaks the rules is dropped, never shown', () => {
    const ex = extrasOf({ items: [{ ...SHORT, key: 'x_bad001', to: 'javascript:alert(1)', external: true }, { ...SHORT, key: 'x_bad002', to: '/admin' }, SHORT] });
    expect(ex.items.map((i) => i.key)).toEqual(['x_mock01']);
  });
});

describe('Admin’s menu: names, sections and items laid over the defaults', () => {
  it('Admin’s default as is for people without a menu of their own', () => {
    const m = mergeMenu(DEF, null, ADMIN, OPTS);
    expect(names(m)).toEqual(['Overview', 's_tests1', 'Jobs', 'Resume tools', 'More']);
    expect(groupLabel(m, 'Jobs')).toBe('Work & offers');
    expect(groupLabel(m, 's_tests1')).toBe('Tests');
    expect(itemLabel(m, 'resumes', 'My resumes')).toBe('CV studio');
    expect(itemLabel(m, 'x_mock01')).toBe('Mock tests');
    expect(keysOf(m, 's_tests1')).toEqual(['x_mock01']);
    expect(m.hidden).toEqual([]); // PR MS: Admin's hidden items are Off: left out, not in a Hidden list
    expect(m.groups.flatMap(([, k]) => k)).not.toContain('covers');
    expect(m.tabs).toEqual(['home', 'resumes']);
  });
  it('a person’s own menu keeps its order, hiding and bar, and gets Admin’s names, sections and items', () => {
    const own = { groups: [['Resume tools', ['profile', 'resumes']], ['Jobs', ['hire', 'jobs', 'auto']]], hidden: ['auto'], tabs: ['home', 'jobs'] };
    const m = mergeMenu(DEF, own, ADMIN, OPTS);
    expect(keysOf(m, 'Resume tools')).toEqual(['profile', 'resumes']);
    expect(keysOf(m, 'Jobs')).toEqual(['hire', 'jobs', 'auto']);
    // their order; the new section next to the section it follows in the defaults (Resume tools)
    expect(names(m)).toEqual(['Overview', 'Resume tools', 's_tests1', 'Jobs', 'More']);
    expect(m.hidden).toEqual(['auto']); // theirs, not Admin's
    expect(m.tabs).toEqual(['home', 'jobs']);
    expect(itemLabel(m, 'resumes', 'My resumes')).toBe('CV studio');
    expect(groupLabel(m, 'Jobs')).toBe('Work & offers');
    expect(keysOf(m, 's_tests1')).toEqual(['x_mock01']); // the new item, in its default section
  });
  it('a new item goes to its default section, also an nm7 one, at the end', () => {
    const admin = { items: [{ ...SHORT, key: 'x_fresh1', to: '/jobs?experience=fresher', section: 'Jobs' }] };
    const own = { groups: [['Jobs', ['hire', 'jobs']]], hidden: [], tabs: [] };
    expect(keysOf(mergeMenu(DEF, own, admin, OPTS), 'Jobs')).toEqual(['hire', 'jobs', 'auto', 'x_fresh1']);
    // a person who already moved it keeps it where they put it
    const moved = { groups: [['Resume tools', ['x_fresh1', 'resumes', 'profile']]], hidden: [], tabs: [] };
    const m = mergeMenu(DEF, moved, admin, OPTS);
    expect(keysOf(m, 'Resume tools')[0]).toBe('x_fresh1');
    expect(keysOf(m, 'Jobs')).not.toContain('x_fresh1');
  });
  it('an item whose section is gone goes to More; removed items and sections drop out of personal menus', () => {
    expect(withCustom(DEF, extrasOf({ items: [{ ...SHORT, section: 's_gone99' }] }))[3][1].at(-1)).toBe('x_mock01');
    const own = { groups: [['s_old001', ['x_old001']], ['Jobs', ['x_old001', 'jobs']]], hidden: ['x_old001'], tabs: ['home', 'x_old001'] };
    const m = mergeMenu(DEF, own, null, OPTS);
    expect(names(m)).toEqual(['Overview', 'Jobs', 'Resume tools', 'More']);
    expect(m.groups.flatMap(([, k]) => k)).not.toContain('x_old001');
    expect(m.hidden).toEqual([]);
    expect(m.tabs).toEqual(['home']);
  });
  it('the page heading tick: that item’s own page only, and only when renamed', () => {
    const nav = [['practice', '/me/practice'], ['resumes', '/me/resumes']];
    const m = setHeading(renameItem(mergeMenu(DEF, null, null), 'practice', 'Practice zone', 'Practice'), 'practice', true);
    expect(pageHeading(m, nav, '/me/practice')).toBe('Practice zone');
    expect(pageHeading(m, nav, '/me/practice/')).toBe('Practice zone');
    expect(pageHeading(m, nav, '/me/practice/mock')).toBe('');
    expect(pageHeading(m, nav, '/me/resumes')).toBe('');
    expect(pageHeading(setHeading(m, 'practice', false), nav, '/me/practice')).toBe('');
  });
});

describe('the New tag', () => {
  const m = setNewUntil(mergeMenu(DEF, null, null), 'jobs', '2026-12-10');
  it('shows up to and including its end date, then goes by itself', () => {
    expect(isNew(m, 'jobs', '2026-12-08')).toBe(true);
    expect(isNew(m, 'jobs', '2026-12-10')).toBe(true);
    expect(isNew(m, 'jobs', '2026-12-11')).toBe(false);
    expect(isNew(m, 'jobs', '2027-01-01')).toBe(false);
    expect(isNew(m, 'auto', '2026-12-08')).toBe(false);
    expect(isNew(m, 'jobs', undefined)).toBe(false);
    expect(isNew(setNewUntil(m, 'jobs', ''), 'jobs', '2026-12-08')).toBe(false);
  });
  it('a malformed date is dropped', () => {
    expect(extrasOf({ newUntil: { jobs: '2026-13-01', auto: 'soon', hire: '2026-12-31' } }).newUntil).toEqual({ hire: '2026-12-31' });
  });
});

describe('Admin’s edits and the checks before Save', () => {
  const base = () => mergeMenu(DEF, null, null, OPTS);
  it('rename and reset; nm7’s own name counts as no rename', () => {
    let m = renameItem(base(), 'jobs', '  Applied   jobs ', 'Applications');
    expect(m.names).toEqual({ jobs: 'Applied jobs' });
    m = renameItem(m, 'jobs', 'Applications', 'Applications');
    expect(m.names).toEqual({});
    m = renameGroup(base(), 'Jobs', 'Work');
    expect(m.groupNames).toEqual({ Jobs: 'Work' });
    expect(renameGroup(m, 'Jobs', '').groupNames).toEqual({});
  });
  it('sections: added before More, removed only when empty; at most MAX_SECTIONS', () => {
    let m = addSection(base(), 's_abcd01', 'Tests');
    expect(names(m)).toEqual(['Overview', 'Jobs', 'Resume tools', 's_abcd01', 'More']);
    m = addItem(m, { ...SHORT, section: 's_abcd01' });
    expect(removeSection(m, 's_abcd01')).toBe(m); // not empty
    expect(removeSection(m, 'Jobs')).toBe(m); // nm7's sections stay
    m = removeItem(m, 'x_mock01');
    expect(names(removeSection(m, 's_abcd01'))).not.toContain('s_abcd01');
    let full = base();
    for (let i = 0; i < MAX_SECTIONS + 2; i += 1) full = addSection(full, `s_full0${i}`, `Section ${i}`);
    expect(full.sections).toHaveLength(MAX_SECTIONS);
  });
  it('items: only Admin’s can be removed; at most MAX_ITEMS', () => {
    const m = base();
    expect(removeItem(m, 'jobs')).toBe(m);
    let full = m;
    for (let i = 0; i < MAX_ITEMS + 2; i += 1) full = addItem(full, { ...SHORT, key: `x_item${String(i).padStart(2, '0')}`, section: 'Jobs' });
    expect(full.items).toHaveLength(MAX_ITEMS);
  });
  it('menuIssues: lengths, < >, links, duplicate section names (any case), Overview first and More last', () => {
    expect(menuIssues(base())).toEqual([]);
    expect(menuIssues(renameGroup(base(), 'Jobs', 'resume tools')).join()).toContain('Two sections are called');
    expect(menuIssues(addSection(base(), 's_abcd01', 'OVERVIEW')).join()).toContain('Two sections are called');
    expect(menuIssues({ ...base(), names: { jobs: '<i>x</i>' } }).join()).toContain('no < or >');
    expect(menuIssues({ ...base(), names: { jobs: 'x' } }).join()).toContain('at least 2');
    expect(menuIssues({ ...base(), groupNames: { Jobs: 'see nm7.si' } }).join()).toContain('No links');
    expect(menuIssues(addItem(base(), { ...SHORT, to: 'http://x.com', external: true, section: 'Jobs' })).join()).toContain('https://');
    const swapped = { ...base(), groups: [base().groups[1], base().groups[0], ...base().groups.slice(2)] };
    expect(menuIssues(swapped).join()).toContain('Overview stays first');
    const moreFirst = { ...base(), groups: [...base().groups.slice(0, 1), base().groups.at(-1), ...base().groups.slice(1, -1)] };
    expect(menuIssues(moreFirst).join()).toContain('More stays last');
  });
  it('toAdminSaved: only the extras in use; an item’s section follows where it was moved', () => {
    expect(toAdminSaved(base())).toEqual(toSaved(base()));
    let m = addItem(base(), { ...SHORT, section: 'Jobs' });
    m = moveTo(m, 'x_mock01', 'Resume tools');
    expect(toAdminSaved(m).items[0].section).toBe('Resume tools');
    expect(toAdminSaved(setHeading(base(), 'jobs', true)).heading).toBeUndefined(); // the tick counts only for a renamed item
    expect(sameAdminMenu(base(), renameItem(base(), 'jobs', 'Applied', 'Applications'))).toBe(false);
    expect(sameMenu(base(), renameItem(base(), 'jobs', 'Applied', 'Applications'))).toBe(true); // the layout is the same
  });
  it('the editor’s Undo counts a rename as a change', () => {
    const h = startHistory(base());
    expect(pushHistory(h, renameItem(base(), 'jobs', 'Applied', 'Applications')).past).toHaveLength(1);
  });
  it('fresh ids match the patterns', () => {
    expect(newId('s')).toMatch(/^s_[a-z0-9]{8}$/);
    expect(newId('x')).toMatch(/^x_[a-z0-9]{8}$/);
  });
});

describe('Undo last save: 7 days', () => {
  it('open within 7 days of the save, closed after', () => {
    const at = '2026-12-01T10:00:00Z';
    expect(undoOpen(at, '2026-12-01T10:00:00Z')).toBe(true);
    expect(undoOpen(at, '2026-12-08T10:00:00Z')).toBe(true);
    expect(undoOpen(at, '2026-12-08T10:00:01Z')).toBe(false);
    expect(undoOpen(at, '2026-11-30T10:00:00Z')).toBe(false);
    expect(undoOpen(undefined, '2026-12-02T10:00:00Z')).toBe(false);
  });
});
