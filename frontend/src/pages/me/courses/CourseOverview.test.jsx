// @vitest-environment happy-dom
// nm7 Courses, the course page's overview (PR L2), rendered on the real SQL course with fake progress: About this
// course and What you'll learn from course.json, total hours with how they are worked out, This course includes with
// the real counts (only what exists), % complete and x of y lesson steps, the 6 step dots of each lesson from the
// saved steps, and Download all cheat sheets: one PDF per chapter (the PDF maker is a stand-in that records the
// chapter), Coming soon for chapters without cheat sheets yet, and a message when the PDF fails.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { existsSync } from 'node:fs';
import { join } from 'node:path';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, quizzes: {}, certificates: {}, steps: {}, loading: false, reload: vi.fn() };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, loadOverrides: async () => null }));
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => ({ solved: [] }) }));
vi.mock('../MeLayout', () => ({ MeHead: ({ title, sub }) => <header><h1>{title}</h1><p>{sub}</p></header> }));
const pdf = { chapterCheatSheets: vi.fn(), saveFile: vi.fn() };
vi.mock('../../../lib/lessons/cheatPdf', () => pdf);

const { default: CoursePage } = await import('./CoursePage');
const { courseById } = await import('../../../lib/lessons');
const { courseHours, courseIncludes, loadCourseWords } = await import('../../../lib/lessons/overview');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const show = async (course = 'sql') => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[`/me/courses/${course}`]}>
        <Routes><Route path="/me/courses/:course" element={<CoursePage />} /></Routes>
      </MemoryRouter>,
    );
  });
  for (let i = 0; i < 400 && q('co-about-loading'); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
};
const sql = courseById('sql');

beforeEach(() => {
  progress.done = {}; progress.steps = {}; progress.loading = false;
  pdf.chapterCheatSheets.mockReset(); pdf.saveFile.mockReset();
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('About this course', () => {
  it('shows the intro and the What you\'ll learn points', async () => {
    const w = await loadCourseWords('sql');
    await show();
    expect(q('co-intro').textContent).toBe(w.intro);
    expect(q('co-learn').querySelectorAll('li')).toHaveLength(w.learn.length);
    expect(q('co-learn').textContent).toContain(w.learn[0]);
  });

  it('total hours, with how they are worked out', async () => {
    await show();
    const h = courseHours(sql);
    expect(q('co-hours').textContent).toBe(`About ${Number.isInteger(h.hours) ? h.hours : h.hours.toFixed(1)} hours in total`);
    expect(q('co-hours-lessons').textContent).toContain(`${sql.live} lessons`);
    expect(q('co-hours-how').textContent).toContain(`${h.minutes} minutes in all`);
  });

  it('This course includes: the real counts, only what exists', async () => {
    await show();
    const inc = courseIncludes(sql);
    for (const { key } of inc) expect(q(`co-inc-${key}`), key).not.toBeNull();
    expect(q('co-inc-lessons').textContent).toBe(`${sql.live} lessons`);
    const sheets = inc.find((r) => r.key === 'cheatSheets').n;
    expect(q('co-inc-cheatSheets').textContent).toBe(sheets === 1 ? '1 cheat sheet' : `${sheets} cheat sheets`);
    expect(q('co-inc-certificate').textContent).toBe('A certificate when you finish');
    expect(q('co-inc-videos')).toBeNull(); // no lesson video yet
    expect(q('co-inc-exam')).toBeNull(); // no course exam yet
  });

  it('every live course shows its overview', async () => {
    for (const id of ['dsa', 'excel', 'web', 'aptitude', 'ai', 'git']) {
      act(() => root.unmount());
      root = createRoot(host);
      await show(id);
      const c = courseById(id);
      expect(q('co-intro').textContent, id).toBe((await loadCourseWords(id)).intro);
      expect(q('co-learn').querySelectorAll('li').length, id).toBeGreaterThanOrEqual(5);
      expect(q('co-inc-lessons').textContent, id).toBe(`${c.live} lessons`);
    }
  });
});

describe('progress and step dots', () => {
  it('% complete, x of y lesson steps, and each lesson\'s dots from the saved steps', async () => {
    progress.done = { 'sql-1-2': 1 };
    progress.steps = { 'sql-1-1': ['understand', 'cheatsheet', 'quiz'] };
    await show();
    expect(host.textContent).toContain(`1 of ${sql.live} done`);
    expect(host.textContent).toMatch(/2%/);
    expect(q('co-steps').textContent).toMatch(/^5 of \d+ lesson steps done$/);
    const dots = [...q('co-dots-sql-1-1').querySelectorAll('.co-dot')].map((d) => d.dataset.state);
    expect(dots).toEqual(['none', 'done', 'done', 'done', 'todo', 'todo']); // no video: Watch is not there
    expect(q('co-dots-sql-1-1').getAttribute('aria-label')).toBe('Steps: 3 of 5 done');
    // finished before the 6 steps: Understand and Practise done
    expect([...q('co-dots-sql-1-2').querySelectorAll('.co-dot')].map((d) => d.dataset.state)).toEqual(['none', 'done', 'todo', 'todo', 'done', 'todo']);
    expect(q('co-dots-key').textContent).toContain('1 Watch');
  });

  it('no dots or step count while progress loads', async () => {
    progress.loading = true;
    await show();
    expect(q('co-steps')).toBeNull();
    expect(q('co-dots-sql-1-1')).toBeNull();
  });
});

describe('Download all cheat sheets', () => {
  it('one PDF per chapter; chapters without cheat sheets say Coming soon', async () => {
    pdf.chapterCheatSheets.mockImplementation(async (course, ch) => ({ blob: new Blob(['%PDF'], { type: 'application/pdf' }), file: `nm7-sql-chapter-${ch.n}-cheat-sheets.pdf`, count: 1 }));
    await show();
    expect(q('co-sheet-1').textContent).toMatch(/cheat sheet/);
    expect(q('co-pdf-1')).not.toBeNull();
    expect(q('co-pdf-2')).not.toBeNull(); // every SQL lesson has its cheat sheet
    expect(host.querySelectorAll('[data-testid^="co-sheet-"]')).toHaveLength(sql.chapters.length);
    await click('co-pdf-1');
    await act(async () => { await Promise.resolve(); });
    expect(pdf.chapterCheatSheets).toHaveBeenCalledTimes(1);
    expect(pdf.chapterCheatSheets.mock.calls[0][1].id).toBe('sql-ch1');
    expect(pdf.saveFile).toHaveBeenCalledWith(expect.any(Blob), 'nm7-sql-chapter-1-cheat-sheets.pdf');
    await click('co-pdf-3');
    await act(async () => { await Promise.resolve(); });
    expect(pdf.saveFile.mock.calls[1][1]).toBe('nm7-sql-chapter-3-cheat-sheets.pdf');
  });

  it('a chapter without cheat sheets yet says Coming soon (a DSA chapter not written yet); a written one has its PDF', async () => {
    const hasSheet = (id) => existsSync(join(process.cwd(), `src/content/courses/dsa/extras/${id}.json`));
    const chapters = courseById('dsa').chapters.filter((ch) => /^dsa-ch\d+$/.test(ch.id));
    const bare = chapters.find((ch) => ch.lessons.every((l) => !hasSheet(l.id)));
    await show('dsa');
    for (const ch of chapters.filter((c) => c.lessons.every((l) => hasSheet(l.id)))) {
      const k = Number(ch.id.slice('dsa-ch'.length));
      expect(q(`co-pdf-${k}`), ch.id).not.toBeNull();
      expect(q(`co-sheet-${k}`).dataset.soon, ch.id).not.toBe('yes');
    }
    if (!bare) return; // every chapter is written
    const n = Number(bare.id.slice('dsa-ch'.length));
    expect(q(`co-sheet-${n}`).textContent).toContain('Coming soon');
    expect(q(`co-pdf-${n}`)).toBeNull();
    expect(q(`co-sheet-${n}`).dataset.soon).toBe('yes');
  });

  it('says so when the PDF cannot be made', async () => {
    pdf.chapterCheatSheets.mockRejectedValue(new Error('no'));
    await show();
    await click('co-pdf-1');
    await act(async () => { await Promise.resolve(); });
    expect(q('co-pdf-failed-1').textContent).toBe('The PDF could not be made. Try again.');
    expect(pdf.saveFile).not.toHaveBeenCalled();
  });
});
