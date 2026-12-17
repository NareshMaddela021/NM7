// @vitest-environment happy-dom
// nm7 Courses, the side playground's rules (PR L2, lib/lessons/playground.js): which lessons get which playground
// (none for Aptitude and AI basics), the width limits, and what this browser remembers (junk or blocked storage reads as
// the defaults).
import { afterEach, describe, expect, it, vi } from 'vitest';
import { PG_KEY, PG_WIDTH, clampWidth, playgroundKind, readPg, savePg, widthAt } from './playground';

afterEach(() => { vi.restoreAllMocks(); try { localStorage.clear(); } catch { /* none */ } });

describe('side playground rules', () => {
  it('each course gets its own playground; Aptitude and AI basics none', () => {
    expect(['sql', 'dsa', 'excel', 'web', 'git', 'aptitude', 'ai'].map((course) => playgroundKind({ course })))
      .toEqual(['sql', 'code', 'excel', 'web', 'git', null, null]);
    expect(playgroundKind(null)).toBeNull();
  });
  it('the width stays between 30% and 65%', () => {
    expect(clampWidth(10)).toBe(PG_WIDTH.min);
    expect(clampWidth(90)).toBe(PG_WIDTH.max);
    expect(clampWidth(NaN)).toBe(PG_WIDTH.start);
    expect(widthAt(600, { right: 1000, width: 1000 })).toBe(40);
    expect(widthAt(0, { right: 1000, width: 1000 })).toBe(65);
  });
  it('remembers hidden and width in this browser', () => {
    expect(readPg()).toEqual({ hidden: false, width: 45 });
    savePg({ hidden: true, width: 52 });
    expect(JSON.parse(localStorage.getItem(PG_KEY))).toEqual({ hidden: true, width: 52 });
    expect(readPg()).toEqual({ hidden: true, width: 52 });
    localStorage.setItem(PG_KEY, '{not json');
    expect(readPg()).toEqual({ hidden: false, width: 45 });
  });
  it('blocked storage: the defaults, and saving does not throw', () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => { throw new Error('blocked'); });
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('blocked'); });
    expect(readPg()).toEqual({ hidden: false, width: 45 });
    expect(() => savePg({ hidden: true, width: 50 })).not.toThrow();
  });
});
