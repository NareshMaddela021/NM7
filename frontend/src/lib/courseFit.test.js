// @vitest-environment happy-dom
// PR SCF-2: the SQL course mode at medium widths: when the menus fold by themselves, when the playground goes under the
// video, and how the poster title is fitted.
import { afterEach, describe, expect, it } from 'vitest';
import { COURSE_MENU_W, MAIN_MENU_W, NARROW_CONTENT, NARROW_QUERY, STACK_BELOW, fitFont, isNarrowCourse, isVideoStacked, menuOpen, readSessionChoice, saveSessionChoice, titleFits } from './courseFit';

describe('narrow window: the menus fold by themselves', () => {
  it('below 900 px left for the item with both menus open (248 + 300), on a computer only', () => {
    expect(MAIN_MENU_W + COURSE_MENU_W + NARROW_CONTENT).toBe(1448);
    expect(isNarrowCourse(1211)).toBe(true); // 663 px for the item
    expect(isNarrowCourse(1024)).toBe(true);
    expect(isNarrowCourse(1447)).toBe(true);
    expect(isNarrowCourse(1448)).toBe(false);
    expect(isNarrowCourse(1536)).toBe(false); // 988 px
    expect(isNarrowCourse(900)).toBe(true);
    expect(isNarrowCourse(899)).toBe(false); // a phone: drawers there
    expect(isNarrowCourse(375)).toBe(false);
    expect(NARROW_QUERY).toBe('(min-width: 900px) and (max-width: 1447px)');
  });
  it('the saved choice when wide; closed when narrow unless opened again this session', () => {
    expect(menuOpen(true, false, null)).toBe(true);
    expect(menuOpen(false, false, true)).toBe(false); // the session choice never reaches a wide window
    expect(menuOpen(true, true, null)).toBe(false);
    expect(menuOpen(true, true, true)).toBe(true);
    expect(menuOpen(false, true, true)).toBe(true);
    expect(menuOpen(true, true, false)).toBe(false);
  });
  afterEach(() => { try { sessionStorage.clear(); } catch { /* none */ } });
  it('the session choice: none, opened, closed', () => {
    expect(readSessionChoice('k')).toBe(null);
    saveSessionChoice('k', true);
    expect(readSessionChoice('k')).toBe(true);
    saveSessionChoice('k', false);
    expect(readSessionChoice('k')).toBe(false);
  });
});

describe('Video + playground stacks', () => {
  it('below 1100 px of screen (and always on a phone); not before it is measured', () => {
    expect(STACK_BELOW).toBe(1100);
    expect(isVideoStacked(1095)).toBe(true);
    expect(isVideoStacked(944)).toBe(true);
    expect(isVideoStacked(1100)).toBe(false);
    expect(isVideoStacked(1328)).toBe(false);
    expect(isVideoStacked(0)).toBe(false);
    expect(isVideoStacked(1328, true)).toBe(true);
  });
  it('side by side from 1100 px the default 60% split keeps the video at about 60% of the screen', () => {
    // 60% of the row less the panel padding (2 x 14 px): never far under 60% from 1100 px up
    for (const w of [1100, 1328, 1700]) expect((0.6 * w - 28) / w).toBeGreaterThan(0.57);
  });
});

describe('the poster title fits', () => {
  it('fitFont: the largest size that fits, the smallest when none does', () => {
    expect(fitFont((px) => px <= 21, { min: 11, max: 34 })).toBe(21);
    expect(fitFont(() => true, { min: 11, max: 34 })).toBe(34);
    expect(fitFont(() => false, { min: 11, max: 34 })).toBe(11);
    const tried = [];
    fitFont((px) => { tried.push(px); return px <= 17; }, { min: 9, max: 40 });
    expect(tried.length).toBeLessThan(8); // a binary search, not every size
  });
  it('titleFits: by width, at most 3 lines, and nothing outside the poster', () => {
    const ok = { titleW: 300, titleScrollW: 300, titleH: 105, lineH: 35, boxH: 192, boxScrollH: 192 };
    expect(titleFits(ok)).toBe(true);
    expect(titleFits({ ...ok, titleH: 140 })).toBe(false); // 4 lines
    expect(titleFits({ ...ok, titleScrollW: 340 })).toBe(false); // a word wider than the box
    expect(titleFits({ ...ok, boxScrollH: 230 })).toBe(false); // cut at the top and the bottom
  });
});
