// @vitest-environment happy-dom
// nm7 Courses, How the web works and APIs: the course page (chapters from 0) and a real web lesson on the same lesson
// page: New words at the top, Step through on the network scene (address bar with the lock, boxes, the step's
// messages, On the wire with the method, status and header names marked, the timing bar), the Guess and Common mistake steps,
// Try it on the request tester (the practice API is stubbed: fake answers only) with the nudge, the 404 hint and the
// right answer, Practise with 3 API tasks and the linked Networking and security questions, and the lesson completing
// once a task is solved. Reduced motion is on, so every step shows its end state and no timers run.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => ({ solved: [] }) }));
vi.mock('../MeLayout', () => ({ MeHead: ({ title, sub }) => <header><h1>{title}</h1><p>{sub}</p></header> }));
const api = { solved: [], sent: [] };
// the practice API, stubbed with a tiny fake: job 2 exists, job 9 does not
vi.mock('../../../services/http', () => ({
  LIVE: true,
  http: vi.fn(async (path, { body } = {}) => {
    if (path === '/api/practice-api/progress') return { solved: api.solved };
    if (path === '/api/practice-api/reset') return { ok: true };
    if (path.startsWith('/api/me/')) throw Object.assign(new Error('not here'), { status: 404 }); // the account's records: none here
    api.sent.push(body);
    const u = new URL(body.url.startsWith('/') ? `https://practice.nm7.si${body.url}` : body.url);
    if (u.hostname !== 'practice.nm7.si') return { ok: false, error: 'unknown_host' };
    const m = u.pathname.match(/^\/api\/jobs(?:\/(\d+))?$/);
    const status = !m ? 404 : m[1] && m[1] !== '2' ? 404 : 200;
    const json = status === 404 ? { error: 'not found' } : m[1] ? { id: 2, title: 'Frontend developer' } : [{ id: 1 }, { id: 2 }];
    const text = JSON.stringify(json, null, 2);
    return {
      ok: true,
      request: { method: body.method, path: u.pathname, query: Object.fromEntries(u.searchParams), headers: {}, raw: `${body.method} ${u.pathname} HTTP/1.1\nHost: practice.nm7.si` },
      response: { status, reason: status === 200 ? 'OK' : 'Not Found', headers: { 'Content-Type': 'application/json' }, body: text, json, raw: `HTTP/1.1 ${status} ${status === 200 ? 'OK' : 'Not Found'}\nContent-Type: application/json\n\n${text}` },
    };
  }),
}));

const { default: LessonPage } = await import('./LessonPage');
const { default: CoursePage } = await import('./CoursePage');
const { default: CoursesHome } = await import('./CoursesHome');
const store = await import('../../../lib/lessons/store');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
/** Waits until the course's own pieces (scene, Try it, Practise: loaded per course) have arrived. */
const settle = async () => {
  for (let i = 0; i < 2000 && host.querySelector('.cx-wait-part'); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
};
const click = async (id) => { await act(async () => { q(id).click(); }); await settle(); };
const ready = async (sel) => {
  for (let i = 0; i < 2000 && !host.querySelector(sel); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
  if (!host.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
  await settle();
};
const show = async (path, sel = '[data-testid="cx-label"], [role="alert"]') => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/me/courses" element={<CoursesHome />} />
          <Route path="/me/courses/:course" element={<CoursePage />} />
          <Route path="/me/courses/:course/:lesson" element={<LessonPage />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
};
const type = async (el, value) => {
  await act(async () => {
    const set = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set;
    set.call(el, value);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  });
};
const send = async () => { const n = api.sent.length; await click('wx-send'); for (let i = 0; i < 400 && api.sent.length === n; i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 5)); }); await act(async () => { await new Promise((r) => setTimeout(r, 5)); }); };
const marks = (id, m) => localStorage.setItem('nm7-lesson-steps-v1', JSON.stringify({ [id]: m }));
const answer = async (k) => click(`cx-opt-${k}`);

beforeEach(() => {
  progress.done = {};
  api.solved = [];
  api.sent = [];
  store.finishLesson.mockClear();
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the web course on the Courses pages', () => {
  it('has a How the web works and APIs card with Start', async () => {
    await show('/me/courses', '[data-testid="cx-card-web"]');
    const card = q('cx-card-web');
    expect(card.textContent).toContain('How the web works and APIs');
    const start = card.querySelector('[data-testid="cx-continue"]');
    expect(start.textContent).toMatch(/^Start: What the internet is/);
    expect(start.getAttribute('href')).toBe('/me/courses/web/web-0-1');
  });
  it('lists the chapters from 0: all 10 chapters open', async () => {
    await show('/me/courses/web', '[data-testid="cx-ch-0"]');
    expect(host.querySelectorAll('.cx-chapter')).toHaveLength(10);
    expect(q('cx-ch-0').textContent).toContain('Starting from zero');
    expect(q('cx-ch-0-count').textContent).toBe('0 of 4');
    expect(q('cx-lesson-web-3-1').getAttribute('href')).toBe('/me/courses/web/web-3-1');
    expect(q('cx-lesson-web-6-5').getAttribute('href')).toBe('/me/courses/web/web-6-5'); // chapters 4 to 6 came in W2
    expect(q('cx-lesson-web-9-5').getAttribute('href')).toBe('/me/courses/web/web-9-5'); // chapters 7 to 9 came in W3
  });
});

describe('the reference lesson on the lesson page', () => {
  it('shows New words, then Step through on the network scene, Guess, Common mistake and timing', async () => {
    await show('/me/courses/web/web-3-1');
    expect(q('cx-crumbs').textContent).toContain('Chapter 3');
    expect(q('cx-crumbs').textContent).toContain('Lesson 1 of 3');
    const words = q('wx-new-words');
    expect(words.textContent).toContain('New words');
    expect([...words.querySelectorAll('dt')].map((d) => d.textContent)).toEqual(['millisecond', 'connection', 'round trip']);
    await ready('[data-testid="ls-playlist"] [aria-current="step"]');
    expect(q('cx-part-practise').textContent).toBe('Practice15 min');
    // step 1: the address types, with the lock
    expect(q('wx-address').textContent).toContain('nm7.si/jobs');
    expect(q('wx-address').querySelector('.wx-lock[data-lock]')).not.toBeNull();
    // step 2: DNS lookup
    await click('cx-next');
    expect(q('wx-log').textContent).toContain('nm7.si ?');
    expect(q('wx-log').textContent).toContain('76.76.21.21');
    expect(q('wx-note-dns').textContent).toBe('nm7.si = 76.76.21.21');
    expect(q('wx-timing-total').textContent).toBe('About 60 ms so far');
    // step 3: the Guess blocks Next
    await click('cx-next');
    expect(q('cx-label').textContent).toBe('Your guess');
    expect(q('cx-next').disabled).toBe(true);
    await answer(0);
    expect(q('cx-feedback').textContent).toMatch(/^Right/);
    expect(q('wx-log').textContent).toContain('GET /jobs');
    // step 4: On the wire, method and header names marked
    await click('cx-next');
    expect(q('wx-wire-request').querySelector('.wx-method').textContent).toBe('GET');
    expect([...q('wx-wire-request').querySelectorAll('.wx-hname')].map((h) => h.textContent)).toContain('Host');
    await click('cx-next');
    expect(q('wx-log').textContent).toContain('4 rows');
    await click('cx-next');
    expect(q('wx-wire-response').querySelector('.wx-status').textContent).toBe('200');
    expect(q('wx-page').querySelectorAll('.wx-card')).toHaveLength(4);
    await click('cx-next');
    expect(q('cx-label').textContent).toBe('Common mistake');
    expect(q('wx-wire-response').querySelector('.wx-status').getAttribute('data-c')).toBe('4');
    await click('cx-next');
    expect(q('wx-timing-total').textContent).toBe('About 180 ms so far');
    expect(q('cx-recap')).not.toBeNull();
  });
  it('Practise starts with Try it: all jobs nudges, job 9 gives the 404 hint, job 2 is right', async () => {
    marks('web-3-1', { watched: true });
    await show('/me/courses/web/web-3-1', '[data-testid="wx-tester"]'); // it opens on Practise, the first step not done
    expect(q('ls-practise-sub').textContent).toContain('Try it: 1 request.');
    expect(q('wx-url').value).toBe('https://practice.nm7.si/api/jobs');
    await send();
    expect(q('wx-status').textContent).toContain('200');
    expect(q('cx-try-hint').textContent).toContain('every job');
    await type(q('wx-url'), 'https://practice.nm7.si/api/jobs/9');
    await send();
    expect(q('wx-status').textContent).toContain('404');
    expect(q('cx-try-hint').textContent).toMatch(/404: there is no job/);
    await type(q('wx-url'), 'https://practice.nm7.si/api/jobs/2');
    await send();
    expect(q('cx-try-right')).not.toBeNull();
    expect(api.sent.at(-1)).toMatchObject({ method: 'GET', url: 'https://practice.nm7.si/api/jobs/2' });
    expect(q('cx-part-practise').hasAttribute('data-done')).toBe(false); // an API task must be solved too
  });
  it('Practice: the 3 API tasks and the linked questions as tabs, solved here; every task solved completes the lesson', async () => {
    marks('web-3-1', { watched: true, tried: true });
    api.solved = ['api-e6'];
    await show('/me/courses/web/web-3-1', '[data-testid="ip-tab-1"]');
    await ready('[data-testid="ip-tab-2"][data-solved]'); // the task solved before has its tick
    expect([...host.querySelectorAll('.ip-tab')].map((b) => b.textContent.replace(/^Solved/, ''))).toEqual(['Problem 1', 'Problem 2', 'Problem 3', 'Question 1', 'Question 2', 'Question 3']);
    expect(q('ip-tab-1').hasAttribute('data-solved')).toBe(false);
    await ready('[data-testid="ip-solve-1"] [data-testid="wx-tester"]'); // the first task not solved, on the request tester here
    await click('ip-tab-4');
    await ready('[data-testid="ip-solve-4"] [data-testid="ip4-opt-0"]'); // a Networking and security question, answered here
    expect(host.querySelector('a[href^="/me/practice"]')).toBeNull(); // never a link to Practice
    expect(store.finishLesson).not.toHaveBeenCalled(); // 1 of 3 tasks solved
    api.solved = ['api-e4', 'api-e6', 'api-e7'];
    await act(async () => { root.unmount(); });
    root = createRoot(host);
    await show('/me/courses/web/web-3-1', '[data-testid="cx-complete"]');
    expect(store.finishLesson).toHaveBeenCalledWith('web-3-1', 0);
  });
});

describe('a chapter 0 lesson', () => {
  it('uses plain names on the boxes and has its own New words', async () => {
    await show('/me/courses/web/web-0-1');
    expect(q('wx-node-browser').textContent).toContain('Your laptop');
    expect([...q('wx-new-words').querySelectorAll('dt')].map((d) => d.textContent)).toEqual(['network', 'internet', 'web', 'website', 'browser']);
    expect(q('cx-crumbs').textContent).toContain('Chapter 0');
  });
  it('a wrong domain name in Try it gets its hint', async () => {
    marks('web-1-2', { watched: true });
    await show('/me/courses/web/web-1-2', '[data-testid="wx-tester"]');
    await send();
    expect(q('wx-error').textContent).toContain('practice.nm7.si');
    expect(q('cx-try-hint').textContent).toContain('exactly practice.nm7.si');
  });
});
