import { describe, expect, it } from 'vitest';
import { mergeOrder, moveGroup, moveItem, placeItem, resolveMenu, setHidden, setTab, toSaved, visibleGroups } from './meMenu';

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

  it('a saved order is kept; unknown, stale, duplicate and moved-between-group keys are ignored', () => {
    const m = resolveMenu(DEF, { groups: [['Jobs', ['hire', 'gone', 'hire', 'covers', 'jobs', 42]], ['Nope', ['x']]] });
    expect(keysOf(m, 'Jobs')).toEqual(['hire', 'jobs', 'auto']);
    expect(keysOf(m, 'More')).toEqual(['covers', 'settings', 'help']);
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
