// PR MS: Admin's On/Off switches for sections and items, "Starts open / Starts closed", Off over a person's own saved
// menu, the bottom bar without Off items, the drop-down open / closed rules, and the new Learning items. Fake data.
import { describe, expect, it } from 'vitest';
import {
  adminMenu, applyOff, groupLocked, isOpen, itemOff, menuIssues, mergeMenu, openHere, sameAdminMenu, setGroupOff, setHidden,
  setStartClosed, setTab, toAdminSaved, toggleOpen,
} from './meMenu';
import { ME_NAV, meGroups } from '../pages/me/MeLayout';

const DEF = [
  ['Overview', ['home', 'orders', 'messages']],
  ['Manual apply', ['findjobs', 'jobs', 'hire']],
  ['Resume tools', ['resumes', 'profile']],
  ['Learning', ['courses', 'practice']],
  ['More', ['covers', 'settings', 'help']],
];
const OPTS = { defaultTabs: ['home', 'orders', 'resumes', 'jobs'] };
const keys = (m) => m.groups.flatMap(([, k]) => k);
const names = (m) => m.groups.map(([g]) => g);

describe('Admin’s switches', () => {
  it('a section switched Off leaves the menu with its items and their bottom-bar places; On brings it back', () => {
    const m = setGroupOff(adminMenu(DEF, null, OPTS), 'Resume tools', true);
    expect(m.offGroups).toEqual(['Resume tools']);
    expect(itemOff(m, 'resumes')).toBe(true);
    expect(m.tabs).toEqual(['home', 'orders', 'jobs']);
    const seen = applyOff(m);
    expect(names(seen)).not.toContain('Resume tools');
    expect(keys(seen)).not.toContain('profile');
    expect(seen.hidden).toEqual([]);
    expect(setGroupOff(m, 'Resume tools', false).offGroups).toEqual([]);
  });

  it('Overview and a section holding Profile & settings or Help stay on', () => {
    const m = adminMenu(DEF, null, OPTS);
    expect(groupLocked(m, 'Overview')).toBe(true);
    expect(groupLocked(m, 'More')).toBe(true);
    expect(setGroupOff(m, 'Overview', true)).toBe(m);
    expect(setGroupOff(m, 'More', true)).toBe(m);
    expect(groupLocked(m, 'Learning')).toBe(false);
    // a locked section stored Off (by hand) is read as On, and the editor names the problem
    expect(adminMenu(DEF, { offGroups: ['More', 'Overview'] }, OPTS).offGroups).toEqual([]);
    expect(menuIssues({ ...m, offGroups: ['More'] }).join()).toContain('stays on');
  });

  it('an item switched Off is left out (not in a Hidden list) and can’t sit in the bottom bar', () => {
    const m = setHidden(adminMenu(DEF, null, OPTS), 'resumes', true);
    expect(applyOff(m).tabs).toEqual(['home', 'orders', 'jobs']); // Home stays first; the bar closes up
    expect(setTab(m, 'resumes', true)).toBe(m);
    const off = setGroupOff(m, 'Learning', true);
    expect(setTab(off, 'practice', true)).toBe(off);
  });

  it('starts open / starts closed: More closed by default; the choice is saved only when it differs', () => {
    const m = adminMenu(DEF, null, OPTS);
    expect(m.closed).toEqual(['More']);
    expect(toAdminSaved(m).closed).toBeUndefined();
    const c = setStartClosed(m, 'Learning', true);
    expect(c.closed).toEqual(['Learning', 'More']);
    expect(toAdminSaved(c).closed).toEqual(['Learning', 'More']);
    expect(sameAdminMenu(c, m)).toBe(false);
    const open = setStartClosed(m, 'More', false);
    expect(toAdminSaved(open).closed).toEqual([]);
    expect(adminMenu(DEF, toAdminSaved(open), OPTS).closed).toEqual([]); // [] is kept apart from "not saved"
    expect(setStartClosed(m, 'Overview', true)).toBe(m);
  });

  it('saves Off sections and reads them back', () => {
    const m = setGroupOff(setHidden(adminMenu(DEF, null, OPTS), 'covers', true), 'Learning', true);
    const saved = toAdminSaved(m);
    expect(saved.offGroups).toEqual(['Learning']);
    expect(saved.hidden).toEqual(['covers']);
    const back = adminMenu(DEF, saved, OPTS);
    expect(back.offGroups).toEqual(['Learning']);
    expect(sameAdminMenu(back, m)).toBe(true);
  });
});

describe('Admin’s Off over a person’s own saved menu', () => {
  const admin = { groups: [], hidden: ['covers'], tabs: [], offGroups: ['Learning'] };
  it('Off items and sections are left out even when their saved menu lists them', () => {
    const own = { groups: [['Learning', ['practice', 'courses']], ['More', ['help', 'covers', 'settings']]], hidden: [], tabs: ['home', 'covers', 'practice', 'jobs'] };
    const m = mergeMenu(DEF, own, admin, OPTS);
    expect(names(m)).not.toContain('Learning');
    expect(keys(m)).not.toContain('covers');
    expect(keys(m)).not.toContain('practice');
    expect(m.tabs).toEqual(['home', 'jobs']);
    expect(m.groups.find(([g]) => g === 'More')[1]).toEqual(['help', 'settings']); // their order kept
  });
  it('an item they moved into a section that is Off now goes back to its own section', () => {
    const own = { groups: [['Learning', ['courses', 'practice', 'hire']]], hidden: [], tabs: ['home'] };
    const m = mergeMenu(DEF, own, admin, OPTS);
    expect(m.groups.find(([g]) => g === 'Manual apply')[1]).toContain('hire');
  });
  it('their own hidden items stay hidden (not listed anywhere in the menu)', () => {
    const m = mergeMenu(DEF, { groups: [], hidden: ['profile', 'covers'], tabs: ['home'] }, admin, OPTS);
    expect(m.hidden).toEqual(['profile']); // covers is Off for everyone anyway
  });
});

describe('drop-down sections: open and closed', () => {
  const m = adminMenu(DEF, { closed: ['Learning'] }, OPTS);
  it('first visit: Admin’s choice; Overview always open', () => {
    expect(isOpen(null, m, 'Overview')).toBe(true);
    expect(isOpen(null, m, 'Learning')).toBe(false);
    expect(isOpen(null, m, 'More')).toBe(true);
    expect(isOpen({ Overview: false }, m, 'Overview')).toBe(true);
  });
  it('a click flips one section and leaves the others; several can be open', () => {
    let o = toggleOpen({}, m, 'Learning');
    expect(o).toEqual({ Learning: true });
    o = toggleOpen(o, m, 'Manual apply');
    expect(isOpen(o, m, 'Learning')).toBe(true);
    expect(isOpen(o, m, 'Manual apply')).toBe(false);
    expect(isOpen(o, m, 'More')).toBe(true);
    expect(toggleOpen(o, m, 'Overview')).toBe(o);
  });
  it('the page’s section opens (only when it is closed)', () => {
    const o = { Learning: false };
    expect(openHere(o, m, 'Learning')).toEqual({ Learning: true });
    expect(openHere(o, m, 'More')).toBe(o);
    expect(openHere(o, m, undefined)).toBe(o);
  });
});

describe('PR D1: Contests and Prompt challenges are Practice cards, not menu items', () => {
  it('Learning holds Courses, Programs, Learning paths, Practice, Company prep and Code playground; the old pages still open', () => {
    expect(ME_NAV.find(([k]) => k === 'contests')[1]).toBe('/me/practice/contests');
    expect(ME_NAV.find(([k]) => k === 'promptchallenges')[1]).toBe('/me/practice/prompts?tab=challenges');
    for (const student of [false, true]) {
      expect(meGroups(student).find(([g]) => g === 'Learning')[1]).toEqual(['courses', 'roleprograms', 'learn', 'practice', 'prep', 'playground']);
      const shown = keys(mergeMenu(meGroups(student), null, null, OPTS));
      expect(shown).not.toContain('contests');
      expect(shown).not.toContain('promptchallenges');
    }
  });
});
