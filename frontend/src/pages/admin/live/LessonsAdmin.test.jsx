// @vitest-environment happy-dom
// Admin -> Practice -> Courses (nm7 Courses K3): the menu entry in the Practice group, completion and drop-off per
// lesson, a lesson's preview with its edited words laid over the file, Hide (sent as hidden), and Save words (only the
// changed word fields are sent; the SQL is never one of them). DSA, visually lessons too (D3), and web lessons (W3). Fake numbers only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const calls = [];
let overrides = {};

vi.mock('../../../components/ui', async (real) => ({ ...(await real()), useToast: () => () => {} }));
vi.mock('../../../services/http', async (real) => {
  const mod = await real();
  return {
    ...mod,
    http: vi.fn(async (url, opts = {}) => {
      calls.push({ url, method: opts.method || 'GET', body: opts.body });
      if (url === '/api/admin/lessons') {
        return { courses: [{ id: 'sql', planned: 60, students: 12, lessons: [
          { id: 'sql-1-1', done: 10, avgTries: 1.2, dropOff: null, hidden: false, edited: 0 },
          { id: 'sql-3-3', done: 6, avgTries: 3, dropOff: 40, hidden: false, edited: 1 },
        ] }, { id: 'dsa', planned: 83, students: 4, lessons: [
          { id: 'dsa-13-6', done: 3, avgTries: 2, dropOff: 25, hidden: false, edited: 0 },
        ] }, { id: 'web', planned: 44, students: 2, lessons: [
          { id: 'web-8-2', done: 2, avgTries: 1.5, dropOff: null, hidden: false, edited: 0 },
        ] }], overrides };
      }
      return {};
    }),
  };
});

const { LiveLessons, changedText, tryItText } = await import('./LessonsAdmin');
const { NAV, NAV_GROUPS } = await import('./common');

let host; let root;
const $ = (id) => document.querySelector(`[data-testid="${id}"]`);
const flush = async () => { for (let i = 0; i < 4; i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const click = async (el) => { await act(async () => { el.click(); }); await flush(); };
const type = async (el, value) => {
  await act(async () => {
    Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(el, value);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  });
};
const show = async () => { await act(async () => { root.render(<MemoryRouter><LiveLessons /></MemoryRouter>); }); await flush(); };

beforeEach(() => {
  calls.length = 0;
  overrides = { 'sql-3-3': { hidden: false, text: { goal: 'An edited goal.' } } };
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('Admin courses', () => {
  it('sits in the Practice group', () => {
    expect(NAV.find((n) => n[1] === '/admin/practice-courses').slice(0, 3)).toEqual(['jobs', '/admin/practice-courses', 'Courses']);
    expect(NAV_GROUPS.find(([g]) => g === 'Practice')[1]).toContain('/admin/practice-courses');
  });

  it('lists completion and drop-off per lesson', async () => {
    await show();
    expect($('ad-ls-course-sql').textContent).toContain('SQL, step by step');
    expect($('ad-ls-row-sql-1-1').textContent).toContain('1.1 How websites and apps talk to a database');
    expect($('ad-ls-row-sql-3-3').textContent).toContain('40%');
    expect($('ad-ls-row-sql-3-3').textContent).toContain('1 edited');
  });

  it('previews a lesson with its edited words, hides it, and saves only changed words', async () => {
    await show();
    await click($('ad-ls-open-sql-3-3'));
    for (let i = 0; i < 50 && !$('ad-ls-preview'); i += 1) await flush(); // the lesson file loads on its own (a lazy chunk)
    expect($('ad-ls-preview').textContent).toContain('An edited goal.');
    expect($('ad-ls-preview').textContent).toContain('LEFT JOIN');
    expect(document.querySelector('[data-testid="ad-ls-field-steps.0.sql"]')).toBeNull();
    expect(document.querySelector('[data-testid="ad-ls-field-tryIt.solution"]')).toBeNull();
    await click($('ad-ls-hide'));
    for (let i = 0; i < 50 && !$('ad-ls-save'); i += 1) await flush(); // the list reloads, then the lesson again
    expect(calls.at(-2)).toEqual({ url: '/api/admin/lessons/sql-3-3', method: 'PUT', body: { hidden: true } });
    expect($('ad-ls-save').disabled).toBe(true); // nothing changed yet
    await type(document.querySelector('[data-testid="ad-ls-field-steps.0.text"]'), 'New narration.');
    await type(document.querySelector('[data-testid="ad-ls-field-goal"]'), '');
    await act(async () => { $('ad-ls-form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
    await flush();
    const put = calls.filter((c) => c.method === 'PUT').at(-1);
    expect(put.body).toEqual({ text: { 'steps.0.text': 'New narration.', goal: '' } });
  });

  it('DSA, visually is listed too, and its preview shows the Try it solution in Python', async () => {
    await show();
    expect($('ad-ls-course-dsa').textContent).toContain('DSA, visually');
    expect($('ad-ls-row-dsa-13-6').textContent).toContain('16.7 Dijkstra'); // PLAN DSA-BEGINNER order
    await click($('ad-ls-open-dsa-13-6'));
    for (let i = 0; i < 50 && !$('ad-ls-preview'); i += 1) await flush();
    expect($('ad-ls-solution').textContent).toContain('def shortest');
    expect(document.querySelector('[data-testid="ad-ls-field-tryIt.solution"]')).toBeNull();
  });

  it('How the web works and APIs is listed too, and its preview shows the Try it request (W3)', async () => {
    await show();
    expect($('ad-ls-course-web').textContent).toContain('How the web works and APIs');
    expect($('ad-ls-row-web-8-2').textContent).toContain('8.2 CORS');
    await click($('ad-ls-open-web-8-2'));
    for (let i = 0; i < 50 && !$('ad-ls-preview'); i += 1) await flush();
    expect($('ad-ls-solution').textContent).toContain('GET https://practice.nm7.si/api/jobs');
    expect($('ad-ls-solution').textContent).toContain('Origin: https://nm7.si');
  });

  it('changedText: only fields that differ from what is saved; the file\'s own words remove an override', () => {
    const fields = [{ path: 'goal', value: 'File goal.' }, { path: 'title', value: 'File title' }, { path: 'recap.0', value: 'Line.' }];
    expect(changedText(fields, {}, {})).toEqual({});
    expect(changedText(fields, { goal: 'Saved.' }, {})).toEqual({});
    expect(changedText(fields, { goal: 'Saved.' }, { goal: 'File goal.' })).toEqual({ goal: '' });
    expect(changedText(fields, {}, { title: ' New ', 'recap.0': 'Line.' })).toEqual({ title: 'New' });
  });
});

describe('Admin courses: Excel lessons (E3)', () => {
  it('previews an Excel Try it as its cell and right formula, and SQL as the query', () => {
    expect(tryItText({ cell: 'H2', fill: 'H4', solution: '=SUMIF($B$2:$B$10,G2,$E$2:$E$10)' })).toBe('H2 to H4: =SUMIF($B$2:$B$10,G2,$E$2:$E$10)');
    expect(tryItText({ cell: 'B5', solution: '=-PMT(B1/12,B2*12,B3)' })).toBe('B5: =-PMT(B1/12,B2*12,B3)');
    expect(tryItText({ solution: 'SELECT 1' })).toBe('SELECT 1');
  });
});
