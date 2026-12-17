// @vitest-environment happy-dom
// nm7 Courses, Excel for data analysts: the reference lesson (chapter 2 lesson 3, Absolute references) on the same
// lesson page as SQL. The header, the step bar (Step through, Try it with "1 live sheet", Practise) and the right column
// with "x of 49 lessons"; Step through shows the recorded snapshots on nm7's own sheet: the formula bar with coloured
// references, outlines and arrows, the "How Excel works it out" tracker, the Guess step that blocks Next, the fill down
// that gives zeros, the padlock after F4, the right answers 324, 243, 216, 540 and the Where it's used box. Try it is the
// real live sheet: the starter's classic mistake gets its hint, $H$1 filled down is right and opens Practise, which
// lists the 3 Excel tasks; the lesson completes once one of them is solved. Reduced motion is on, so every step shows
// its end state at once and no timers run.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
const coding = { solved: [] };
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => coding }));
const excel = { solved: [], tasks: {}, reload: vi.fn() };
vi.mock('../../../lib/excel/store', () => ({ useExcel: () => excel, saveTask: vi.fn(async () => ({ solved: true, first: true })) }));
vi.mock('../MeLayout', () => ({ MeHead: ({ title, sub }) => <header><h1>{title}</h1><p>{sub}</p></header> }));

const { default: LessonPage } = await import('./LessonPage');
const { default: CoursePage } = await import('./CoursePage');
const { default: lesson } = await import('../../../content/courses/excel/lessons/excel-2-3.json');
const store = await import('../../../lib/lessons/store');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const ready = async (sel) => {
  for (let i = 0; i < 2000 && !host.querySelector(sel); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
  if (!host.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
};
const show = async (path, sel = '[data-testid="cx-label"], [role="alert"]') => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/me/courses/:course" element={<CoursePage />} />
          <Route path="/me/courses/:course/:lesson" element={<LessonPage />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
};
const cell = (a) => host.querySelector(`[data-testid="cx-scene"] [data-cell="${a}"]`);
const type = async (el, value) => {
  await act(async () => {
    Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set.call(el, value);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  });
};
const next = () => click('cx-next');

beforeEach(() => {
  progress.done = {};
  excel.solved = [];
  store.finishLesson.mockClear();
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the Excel course page', () => {
  it('lists the 11 chapters with 49 lessons; the reference lesson is open', async () => {
    await show('/me/courses/excel', '[data-testid="cx-ch-1"]');
    expect(host.querySelectorAll('.cx-chapter')).toHaveLength(11);
    expect(q('cx-lesson-excel-2-3').getAttribute('href')).toBe('/me/courses/excel/excel-2-3');
    expect(q('cx-lesson-excel-9-1').getAttribute('href')).toBe('/me/courses/excel/excel-9-1'); // chapter 9 is live (E3)
  });
});

describe('the sheet placeholder (while the sheet drawing loads)', () => {
  it('is as tall as the formula bar and the grid of the first snapshot, so nothing moves when the sheet appears', async () => {
    const { sheetHeight } = await import('./LessonPage');
    const { HEAD_H, ROW_H } = await import('./ExcelGrid');
    expect(sheetHeight(lesson.start.g.length)).toBe(44 + 12 + HEAD_H + lesson.start.g.length * ROW_H);
    expect(sheetHeight(0)).toBe(44 + 12 + HEAD_H + ROW_H);
  });
});

describe('the reference lesson: Absolute references', () => {
  it('the same layout: crumbs, the playlist, x of 49 lessons, key points', async () => {
    await show('/me/courses/excel/excel-2-3', '[data-testid="cx-scene"]'); // the sheet drawing is a file of its own
    expect(host.querySelector('h1').textContent).toBe('Absolute references: lock a cell with $');
    expect([...q('cx-crumbs').querySelectorAll('li')].map((li) => li.textContent)).toEqual(['Courses', 'Excel for data analysts', 'Chapter 2', 'Lesson 3 of 5']);
    await ready('[data-testid="ls-playlist"] [aria-current="step"]');
    expect(q('cx-part-understand').textContent).toBe('Step-through5 min');
    expect(q('cx-part-practise').textContent).toBe('Practice15 min'); // no code in Excel: Practice
    expect(q('cx-course-done').textContent).toBe('0 of 49 lessons');
    expect([...q('cx-keypoints').querySelectorAll('li')].map((li) => li.textContent)).toEqual(lesson.keyPoints);
    expect(q('cx-scene').dataset.scene).toBe('excel');
  });

  it('steps through: formula, guess, zeros, padlock, the right answers and where it is used', async () => {
    await show('/me/courses/excel/excel-2-3', '[data-testid="cx-scene"]');
    // 1: the rate in F1
    expect(cell('F1').textContent).toBe('18%');
    expect(cell('F1').dataset.mark).toBe('lit');
    await next();
    // 2: =B2*C2*F1 gives 324, coloured references, arrows and the tracker
    expect(cell('D2').textContent).toBe('324');
    expect(q('xl-namebox').textContent).toBe('D2');
    expect([...q('xl-bartext').querySelectorAll('.xl-tok')].map((s) => s.textContent)).toEqual(['B2', 'C2', 'F1']);
    expect([...host.querySelectorAll('.xl-ref')].map((r) => r.dataset.ref)).toEqual(['B2', 'C2', 'F1']);
    expect(q('xl-arrows').querySelectorAll('line')).toHaveLength(3);
    expect([...q('xl-tracker').querySelectorAll('li code')].map((c) => c.textContent)).toEqual(['=B2*C2*F1', '=900*2*0.18', '=1800*0.18', '=324']);
    await next();
    // 3: the Guess blocks Next until answered
    expect(q('cx-label').textContent).toBe('Your guess');
    expect(q('cx-next').disabled).toBe(true);
    await click('cx-opt-1');
    expect(q('cx-feedback').textContent).toContain('Right');
    expect(q('xl-bartext').textContent).toBe('=B3*C3*F2');
    expect(cell('D3').textContent).toBe('0');
    await next();
    // 4: the common mistake: zeros all the way down
    expect(q('cx-label').textContent).toBe('Common mistake');
    expect(['D3', 'D4', 'D5'].map((a) => cell(a).textContent)).toEqual(['0', '0', '0']);
    expect(cell('F3').dataset.mark).toBe('bad');
    await next();
    // 5: F4 locks it: $F$1 with a padlock
    expect(q('xl-key').textContent).toBe('F4');
    expect(q('xl-bartext').textContent).toBe('=B2*C2*$F$1');
    expect(q('xl-lock-F1')).not.toBeNull();
    await next();
    // 6: fill down again
    expect(['D2', 'D3', 'D4', 'D5'].map((a) => cell(a).textContent)).toEqual(['324', '243', '216', '540']);
    await next();
    // 7: change the rate once
    expect(cell('F1').textContent).toBe('12%');
    expect(['D2', 'D3', 'D4', 'D5'].map((a) => cell(a).textContent)).toEqual(['216', '162', '144', '360']);
    expect(q('dx-where').textContent).toContain('Exchange rate');
    await next();
    // 8: where students slip
    expect(q('cx-label').textContent).toBe('Common mistake');
    expect(q('cx-recap')).not.toBeNull();
    expect(cell('D4').dataset.mark).toBe('bad');
  });

  it('Practise starts with Try it on the live sheet: the classic mistake gets its hint; $H$1 filled down is right', async () => {
    localStorage.setItem('nm7-lesson-steps-v1', JSON.stringify({ 'excel-2-3': { watched: true } }));
    await show('/me/courses/excel/excel-2-3', '[data-testid="xl-input"]'); // it opens on Practise, the first step not done
    expect(q('ls-practise-sub').textContent).toBe('Try it: 1 live sheet. Practise: 3 nm7 problems.');
    expect(q('xl-input').value).toBe('=B2*C2*(1-H1)');
    await click('xl-check');
    expect(q('xl-result').textContent).toContain('Fill it to E6 first');
    await click('xl-fill');
    await click('xl-check');
    expect(q('xl-result').dataset.ok).toBe('no');
    expect(q('xl-mistake').textContent).toContain('$H$1');
    expect(q('xl-livegrid').querySelector('[data-cell="E3"]').dataset.mark).toBe('bad');
    await type(q('xl-input'), '1620');
    await click('xl-check');
    expect(q('xl-result').textContent).toContain('A typed number is not a formula');
    await type(q('xl-input'), '=B2*C2*(1-$H$1)');
    await click('xl-check');
    expect(q('xl-result').textContent).toContain('Fill it again');
    await click('xl-fill');
    await click('xl-check');
    expect(q('xl-result').dataset.ok).toBe('yes');
    expect(['E2', 'E3', 'E4', 'E5', 'E6'].map((a) => q('xl-livegrid').querySelector(`[data-cell="${a}"]`).textContent)).toEqual(['1,620', '1,215', '1,080', '2,700', '1,800']);
    // PR L7: the 3 tasks sit under Try it as tabs, each solved here on the live sheet (never a link to Practice)
    await ready('[data-testid="ip-solve-1"] [data-testid="xl-input"]');
    expect([1, 2, 3].map((n) => q(`ip-tab-${n}`).textContent)).toEqual(['Problem 1', 'Problem 2', 'Problem 3']);
    expect(q('ip-solve-1').querySelector('[data-testid="ip-title"]').textContent.length).toBeGreaterThan(0);
    expect(host.querySelector('a[href^="/me/practice"]')).toBeNull();
    expect(store.finishLesson).not.toHaveBeenCalled();
  });

  it('completes once every one of the 3 Excel tasks is solved', async () => {
    localStorage.setItem('nm7-lesson-steps-v1', JSON.stringify({ 'excel-2-3': { watched: true, tried: true, tries: 1 } }));
    excel.solved = [...lesson.practice];
    await show('/me/courses/excel/excel-2-3', '[data-testid="cx-complete"]');
    expect(store.finishLesson).toHaveBeenCalledWith('excel-2-3', 1);
  });
});
