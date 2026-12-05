import { describe, expect, it } from 'vitest';
import { chooseSaved, groupOf, mergeOrder, moveGroup, moveItem, moveTo, placeItem, pushHistory, resolveMenu, sameMenu, setHidden, setTab, startHistory, toSaved, undoHistory, visibleGroups } from './meMenu';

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
  });
});

describe('Templates in the real menu', () => {
  it('sits right after My resumes, and appears there for people who saved an order before it existed', async () => {
    const { meGroups } = await import('../pages/me/MeLayout.jsx');
    for (const student of [false, true]) {
      const def = meGroups(student);
      expect(keysOf(resolveMenu(def, null), 'Resume tools')).toEqual(['resumes', 'templates', 'profile', 'ats']);
      const old = { groups: [['Resume tools', ['ats', 'resumes', 'profile']]], hidden: ['covers'] };
      const m = resolveMenu(def, old);
      expect(keysOf(m, 'Resume tools')).toEqual(['ats', 'resumes', 'templates', 'profile']);
      expect(setHidden(m, 'templates', true).hidden).toEqual(['covers', 'templates']); // can be hidden
      expect(keysOf(moveItem(m, 'templates', -1), 'Resume tools')).toEqual(['ats', 'templates', 'resumes', 'profile']); // and moved
    }
  });
});

describe('Find jobs in the real menu', () => {
  it('is first in Jobs, also for people who saved an order before it existed, and can be moved or hidden', async () => {
    const { meGroups } = await import('../pages/me/MeLayout.jsx');
    for (const student of [false, true]) {
      const def = meGroups(student);
      expect(keysOf(resolveMenu(def, null), 'Jobs')[0]).toBe('findjobs');
      const m = resolveMenu(def, { groups: [['Jobs', ['hire', 'jobs']]] });
      const jobs = keysOf(m, 'Jobs');
      expect(jobs[0]).toBe('findjobs');
      expect(jobs.indexOf('hire')).toBeLessThan(jobs.indexOf('jobs')); // the saved order is kept
      expect(keysOf(moveItem(m, 'findjobs', 1), 'Jobs')[1]).toBe('findjobs');
      expect(setHidden(m, 'findjobs', true).hidden).toEqual(['findjobs']);
    }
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
