import { describe, expect, it } from 'vitest';
import { phoneTabs } from './meTabs';
import { ME_GROUPS } from '../pages/me/MeLayout';

const inMore = (tabs) => ME_GROUPS.flatMap(([, keys]) => keys).filter((k) => !tabs.includes(k));

describe('phone bottom bar', () => {
  it('shows Auto Apply in the second slot and moves My orders into More when Auto Apply is on', () => {
    const tabs = phoneTabs(true);
    expect(tabs).toEqual(['home', 'auto', 'resumes', 'jobs']);
    expect(inMore(tabs)).toContain('orders');
    expect(inMore(tabs)).not.toContain('auto');
  });
  it('keeps My orders in the bar (and not twice) when Auto Apply is off', () => {
    const tabs = phoneTabs(false);
    expect(tabs).toEqual(['home', 'orders', 'resumes', 'jobs']);
    expect(inMore(tabs)).not.toContain('orders');
    expect(inMore(tabs)).toContain('auto');
  });
});

describe('side menu groups (Batch C items 23, 24)', async () => {
  const { ME_NAV, MORE_GROUP, OFF_MENU, meGroups } = await import('../pages/me/MeLayout');
  for (const student of [false, true]) {
    it(`${student ? 'students' : 'job seekers'}: every link exactly once, a few groups, More last`, () => {
      const g = meGroups(student);
      const keys = g.flatMap(([, k]) => k);
      expect(keys.slice().sort()).toEqual(ME_NAV.map(([k]) => k).filter((k) => !OFF_MENU.includes(k)).sort());
      expect(g.length).toBeLessThanOrEqual(6); // PR J: jobs are two sections (Manual apply, Jobs automation)
      expect(g.at(-1)[0]).toBe(MORE_GROUP);
      expect(keys.length - g.at(-1)[1].length).toBeLessThanOrEqual(25); // shown before More (22: 18 with Templates, Find jobs and Courses; PR J added Jobs for you, Saved jobs, Auto Apply results, Job alerts; PR K: Company prep in Learning; PR MS: Contests and Prompt challenges in Learning)
      expect(g.find(([name]) => name === 'Learning')[1]).toContain('playground'); // the code playground, in Learning
    });
  }
  it('the code playground link opens /me/playground, inside the dashboard', () => {
    expect(ME_NAV.find(([k]) => k === 'playground')[1]).toBe('/me/playground');
  });
  it('PR D1: students and job seekers share one order, Overview, Jobs, Jobs automation, Resume tools, Learning, More', () => {
    for (const student of [true, false]) {
      expect(meGroups(student).map(([g]) => g)).toEqual(['Overview', 'Manual apply', 'Jobs automation', 'Resume tools', 'Learning', 'More']);
      const keys = meGroups(student).flatMap(([, k]) => k);
      const at = (k) => keys.indexOf(k);
      expect(at('findjobs')).toBeLessThan(at('jobs'));
      expect(at('jobs')).toBeLessThan(at('resumes'));
      expect(at('resumes')).toBeLessThan(at('learn'));
    }
  });
});
