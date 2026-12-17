// @vitest-environment happy-dom
// nm7 Courses, PR L6-SQL: the lesson intro card above the step bar (Intro, counted toward completion), the topic intro
// as the first step of a chapter's first lesson and as its own page (I've read this records the Topic step), the note
// on a lesson that moved (8.3 Foreign keys is now 8.4), a lesson complete before the reading steps staying complete,
// and the topic PDF (every SQL topic, drawn with jsPDF in Node). Fake data only; reduced motion on.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { jsPDF } from 'jspdf';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, reload: vi.fn() };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
const steps = { saved: [], calls: [] };
vi.mock('../../../lib/lessons/stepStore', () => ({
  loadLessonState: vi.fn(async () => ({ steps: [...steps.saved], quiz: null, assignment: null, note: null })),
  saveStep: vi.fn(async (id, step, body) => {
    steps.calls.push([id, step, body]);
    if (!steps.saved.includes(step)) steps.saved.push(step);
    return { steps: [...steps.saved], quiz: null, assignment: null };
  }),
  saveNote: vi.fn(async (id, text) => ({ note: { text, updatedAt: 1 } })),
}));
const coding = { solved: [] };
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => coding }));
vi.mock('./TryIt', () => ({ default: () => <div data-testid="tryit-mock" /> }));
vi.mock('./practise/InCoursePractise', () => ({ default: () => <div data-testid="practise-mock" /> }));
vi.mock('../../../lib/lessons/extras/topicPdf', () => ({ downloadTopicPdf: vi.fn(async () => {}) }));

const { default: LessonPage } = await import('./LessonPage');
const { default: TopicIntroPage } = await import('./TopicIntroPage');
const store = await import('../../../lib/lessons/store');
const pdf = await import('../../../lib/lessons/extras/topicPdf');
const { topicBlocks, drawTopic, topicFileName } = await vi.importActual('../../../lib/lessons/extras/topicPdf');
const { courseById } = await import('../../../lib/lessons');
const { default: intro33 } = await import('../../../content/courses/sql/intros/sql-3-3.json');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const ready = async (sel) => {
  for (let i = 0; i < 2000 && !host.querySelector(sel); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
  if (!host.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
};
const show = async (path, sel = '[data-testid="cx-label"]') => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/me/courses/:course/topic/:chapter" element={<TopicIntroPage />} />
          <Route path="/me/courses/:course/:lesson" element={<LessonPage />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
  // PR L7: the lesson parts live in the left playlist (its own chunk); wait until it shows the open part.
  if (!path.includes('/topic/') && host.querySelector('[data-testid="cx-label"]')) await ready('[data-testid="ls-playlist"] [aria-current="step"]');
};

beforeEach(() => {
  localStorage.clear();
  progress.done = {};
  steps.saved = []; steps.calls = [];
  coding.solved = [];
  vi.clearAllMocks();
  window.matchMedia = (query) => ({ matches: query.includes('reduce'), addEventListener() {}, removeEventListener() {} });
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the lesson intro card', () => {
  it('sits above the lesson part, open until read; Got it records Intro, folds it and ticks the playlist row', async () => {
    await show('/me/courses/sql/sql-3-3', '[data-testid="ix-card"]');
    await ready('[data-testid="cx-stepnav"]');
    const card = q('ix-card');
    expect(card.compareDocumentPosition(q('cx-stepnav')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy(); // above the bottom bar
    expect(q('ix-def').textContent).toBe(intro33.definition);
    expect(card.textContent).toContain('What is LEFT JOIN?');
    expect(q('ix-needs').textContent).toContain('3.2 INNER JOIN');
    expect(q('ix-used').textContent).toContain(intro33.usedIn);
    expect(card.querySelector('[data-testid="ix-pic"]')).toBeTruthy(); // drawn by the scene engine
    expect(q('cx-part-intro').hasAttribute('data-done')).toBe(false);
    await click('ix-got-it');
    expect(steps.calls).toContainEqual(['sql-3-3', 'intro', undefined]);
    expect(q('ix-card-show')).toBeTruthy(); // folded to one line
    expect(q('cx-part-intro').hasAttribute('data-done')).toBe(true);
    expect(JSON.parse(localStorage.getItem('nm7-lesson-steps-v1'))['sql-3-3']).toMatchObject({ intro: true });
    await click('ix-card-show');
    expect(q('ix-def')).toBeTruthy();
    expect(q('ix-got-it')).toBeNull(); // read: no second Got it
  });

  it('Intro in the playlist opens the card again', async () => {
    steps.saved = ['intro'];
    await show('/me/courses/sql/sql-3-3');
    await ready('[data-testid="ix-card-show"]');
    await click('cx-part-intro');
    expect(q('ix-def')).toBeTruthy();
    expect(q('cx-part-intro').getAttribute('aria-current')).toBe('step');
    expect(q('ix-above')).toBeTruthy();
  });

  it('a lesson complete before the reading steps stays complete: no new points', async () => {
    progress.done = { 'sql-3-3': { at: 'x' } };
    await show('/me/courses/sql/sql-3-3', '[data-testid="ix-card"]');
    expect(store.finishLesson).not.toHaveBeenCalled();
    expect(q('ls-count')).toBeNull(); // complete: no "x of y steps done"
  });
});

describe('the topic intro', () => {
  it('is the first step of the chapter first lesson; I have read this records Topic and goes on', async () => {
    await show('/me/courses/sql/sql-1-1', '[data-testid="cx-part-topic"]');
    const rows = [...q('ls-playlist').querySelectorAll('[data-testid^="cx-part-"]')].map((b) => b.dataset.testid);
    expect(rows.slice(0, 2)).toEqual(['cx-part-topic', 'cx-part-intro']); // the topic intro is the chapter's first row
    await click('cx-part-topic');
    await ready('[data-testid="ix-topic-part"]');
    for (const id of ['ix-what', 'ix-see', 'ix-types', 'ix-keywords', 'ix-chapter', 'ix-grand']) expect(q(id)).toBeTruthy();
    expect(q('ix-start').textContent).toContain("I've read this, start lesson 1.1");
    await click('ix-start');
    expect(steps.calls).toContainEqual(['sql-1-1', 'topic', undefined]);
    expect(q('cx-part-topic').hasAttribute('data-done')).toBe(true);
    expect(q('cx-part-intro').getAttribute('aria-current')).toBe('step');
  });

  it('has its own page: the chapter lessons, Download as PDF, and the start button records Topic on lesson N.1', async () => {
    await show('/me/courses/sql/topic/sql-ch3', '[data-testid="ix-topic-page"]');
    const lessons = courseById('sql').chapters[2].lessons;
    expect(q('ix-chapter').textContent).toContain(`3.1 ${lessons[0].title}`);
    expect(q('ix-chapter').textContent).toContain('Chapter quiz');
    await click('ix-pdf');
    expect(pdf.downloadTopicPdf).toHaveBeenCalledTimes(1);
    await click('ix-start');
    await ready('[data-testid="ls-playlist"]');
    expect(steps.calls).toContainEqual(['sql-3-1', 'topic', undefined]);
    expect(JSON.parse(localStorage.getItem('nm7-lesson-steps-v1'))['sql-3-1']).toMatchObject({ topic: true });
  });

  it('a chapter with no topic intro says so', async () => {
    await show('/me/courses/sql/topic/sql-ch99', '[role="alert"]');
    expect(host.textContent).toContain("This topic intro isn't here.");
  });
});

describe('lessons that moved (PR L6-SQL renumber)', () => {
  it('the old address of 8.3 Foreign keys opens the new 8.3 with a note and a link to Foreign keys (8.5 since PR CM3)', async () => {
    await show('/me/courses/sql/sql-8-3', '[data-testid="ix-moved"]');
    expect(host.querySelector('h1').textContent).toBe('All types of keys');
    expect(q('ix-moved').textContent).toContain('Looking for Foreign keys? It is now lesson 8.5.');
    expect(q('ix-moved').querySelector('a').getAttribute('href')).toBe('/me/courses/sql/sql-8-4');
  });
  it('8.6 Transactions has no note', async () => {
    await show('/me/courses/sql/sql-8-6');
    expect(host.querySelector('h1').textContent).toBe('Transactions');
    expect(q('ix-moved')).toBeNull();
  });
});

describe('the topic PDF', () => {
  const course = courseById('sql');
  const INTROS = import.meta.glob('../../../content/courses/sql/intros/sql-ch*.json', { eager: true, import: 'default' });
  it.each(Object.values(INTROS).map((x) => [x.chapter, x]))('%s: every part, on A4 pages', (id, intro) => {
    const chapter = course.chapters.find((c) => c.id === id);
    const blocks = topicBlocks({ intro, course, chapter });
    const heads = blocks.filter((b) => b.kind === 'h').map((b) => b.text);
    expect(heads).toEqual(['What is it?', 'Why do we need it?', 'A real-life example', 'See it', 'The types', 'Key words', 'In this chapter']);
    expect(blocks.some((b) => b.kind === 'code')).toBe(true);
    const doc = new jsPDF({ unit: 'pt', format: 'a4' });
    const pages = drawTopic(doc, blocks);
    expect(pages).toBeGreaterThanOrEqual(1);
    expect(pages).toBeLessThanOrEqual(4);
    expect(doc.output().startsWith('%PDF-')).toBe(true);
    expect(topicFileName(course, chapter)).toBe(`nm7-sql-chapter-${chapter.n}-topic-intro.pdf`);
  });
});
