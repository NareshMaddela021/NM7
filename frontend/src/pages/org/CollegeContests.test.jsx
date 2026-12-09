// @vitest-environment happy-dom
// Org > Student practice > College contests (C4): the section on the Student practice page (flag gating: Campus
// feature, colleges, not viewers; the page shows it next to or instead of Student practice), the contest list, a new
// draft with format, date, time and length, writing a problem (the body sent), reusing a past nm7 problem from the
// pool, the publish gate's refusal in words, the results table with honesty counters and the CSV. Fake data only.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
const saved = [];
let publishFails = true;
vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return {
    ...real,
    API_BASE: '',
    http: (path, opts = {}) => {
      calls.push([opts.method || 'GET', path, opts.body]);
      if (path.endsWith('/publish') && publishFails) {
        const e = new real.ApiError(422, 'reference_failed', 'A reference solution didn’t pass all of its tests, so the contest can’t be published yet.');
        e.details = { failed: ['p2'] };
        return Promise.reject(e);
      }
      return Promise.resolve(answer(path, opts));
    },
  };
});
vi.mock('../builder/resumePdf', () => ({ savePdf: (blob, name) => { saved.push(name); return Promise.resolve('saved'); } }));

const { default: CollegeContests, ResultsTable, ContestList } = await import('./CollegeContests');
const { default: StudentPractice, showsPractice } = await import('./StudentPractice');
const { showsContests, STAFF_PRIVACY } = await import('../../lib/collegeContests');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const LIST = {
  formats: [{ key: 'coding', label: 'Coding', source: 'coding', minutes: 90, writable: true }],
  limits: { minMinutes: 30, maxMinutes: 180, maxProblems: 8, leadMinutes: 30 },
  points: false,
  contests: [
    { id: 'c-ended', title: 'Mid-sem contest', formatLabel: 'Coding', phase: 'ended', when: 'Sun 6 Dec, 6:00 pm IST', minutes: 90, problems: 3, registered: 41, took: 37 },
    { id: 'c-draft', title: 'Weekend warm-up', formatLabel: 'Coding', phase: 'draft', when: 'Sat 19 Dec, 6:00 pm IST', minutes: 60, problems: 2, registered: 0, took: 0 },
  ],
};
const DRAFT = {
  id: 'c-draft', title: 'Weekend warm-up', formatLabel: 'Coding', format: 'coding', phase: 'draft', status: 'draft', when: 'Sat 19 Dec, 6:00 pm IST', minutes: 60, registered: 0, took: 0, writable: true,
  problemList: [
    { id: 'p1', letter: 'A', title: 'Sum of two', level: 'easy', points: 3, hiddenCount: 3, copied: false },
    { id: 'p2', letter: 'B', title: 'Longest run', level: 'medium', points: 4, hiddenCount: 5, copied: true, from: 'Weekly Coding Contest, 6 Dec 2026' },
  ],
};
const RESULTS = {
  ...LIST.contests[0],
  rows: [
    { rank: 1, name: 'Asha Rao', roll: '21A01', branch: 'CSE', group: 'B.Tech 2026', score: 10, solved: 3, time: 3900, tabSwitches: 0, fullscreenExits: 1 },
    { rank: 2, name: 'Ravi Kumar', roll: '21A02', branch: 'ECE', group: 'B.Tech 2026', score: 3, solved: 1, time: 600, tabSwitches: 4, fullscreenExits: 0 },
  ],
};
const POOL = { items: [{ id: 'w-a', title: 'Pairs with sum K', level: 'medium', points: 4, contest: 'Weekly Coding Contest, 29 Nov 2026', contestId: 'w1' }] };

function answer(path, opts) {
  if (path.endsWith('/results')) return RESULTS;
  if (path.includes('/pool')) return POOL;
  if (opts.method === 'POST' && path.endsWith('/college-contests')) return { ...DRAFT, id: 'c-new', title: opts.body.title, problemList: [] };
  if (path.includes('/c-draft') || path.includes('/c-new')) return DRAFT;
  return LIST;
}

let root; let host;
beforeEach(() => { calls.length = 0; saved.length = 0; publishFails = true; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });
const flush = async () => { for (let i = 0; i < 6; i += 1) await act(async () => { await Promise.resolve(); }); };
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const $$ = (id) => [...host.querySelectorAll(`[data-testid="${id}"]`)];
const click = async (el) => { await act(async () => { el.click(); }); await flush(); };
const type = async (el, value) => {
  const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : el.tagName === 'SELECT' ? HTMLSelectElement.prototype : HTMLInputElement.prototype;
  await act(async () => { Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, value); el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); });
};
const render = async (el) => { await act(async () => root.render(el)); await flush(); };
const toast = vi.fn();

describe('college contests section', () => {
  it('lists the contests with status, registered and took part, and the privacy line', async () => {
    await render(createElement(CollegeContests, { orgId: 'org1', toast }));
    expect(calls[0]).toEqual(['GET', '/api/org/org1/college-contests', undefined]);
    expect($$('cc-row').length).toBe(2);
    expect($('cc-list').textContent).toContain('Mid-sem contest');
    expect($('cc-list').textContent).toContain('Ended');
    expect($('cc-list').textContent).toContain('41');
    expect($('cc-list').textContent).toContain('Draft');
    expect($('cc-privacy').textContent).toContain(STAFF_PRIVACY);
    expect(STAFF_PRIVACY).toMatch(/no activity points/);
  });

  it('creates a draft with format, date, start time and length', async () => {
    await render(createElement(CollegeContests, { orgId: 'org1', toast }));
    await click($('cc-new'));
    expect([...$('cc-format').options].map((o) => o.textContent)).toEqual(['Coding']);
    expect($('cc-minutes').getAttribute('min')).toBe('30');
    expect($('cc-minutes').getAttribute('max')).toBe('180');
    await type($('cc-title'), 'Coding sprint');
    await type($('cc-day'), '2026-12-20');
    await type($('cc-time'), '17:30');
    await type($('cc-minutes'), '60');
    await act(async () => { $('cc-settings').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
    await flush();
    const post = calls.find(([m, p]) => m === 'POST' && p === '/api/org/org1/college-contests');
    expect(post[2]).toEqual({ title: 'Coding sprint', format: 'coding', day: '2026-12-20', time: '17:30', minutes: 60 });
    expect($('cc-editor')).toBeTruthy();
  });

  it('writes a problem, reuses a past nm7 problem and shows the publish gate refusal', async () => {
    await render(createElement(CollegeContests, { orgId: 'org1', toast }));
    await click($$('cc-row')[1].querySelector('button'));
    expect($$('cc-prob').length).toBe(2);
    expect($('cc-problems').textContent).toContain('from Weekly Coding Contest, 6 Dec 2026');
    // write a problem
    await click($('cc-write'));
    await type($('cc-p-title'), 'Count vowels');
    await type($('cc-p-statement'), 'Print how many vowels the line has.');
    const [sIn, sOut] = $('cc-p-samples').querySelectorAll('textarea');
    await type(sIn, 'banana');
    await type(sOut, '3');
    const hidden = $('cc-p-hidden').querySelectorAll('textarea');
    for (let i = 0; i < 3; i += 1) { await type(hidden[2 * i], `a${i}`); await type(hidden[2 * i + 1], '1'); }
    await type($('cc-p-ref'), 'print(sum(c in "aeiou" for c in input()))');
    await type($('cc-p-explanation'), 'Count each vowel.');
    await act(async () => { $('cc-problem-form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
    await flush();
    const add = calls.find(([m, p]) => m === 'POST' && p.endsWith('/c-draft/problems'));
    expect(add[2].title).toBe('Count vowels');
    expect(add[2].samples).toEqual([{ stdin: 'banana', expected: '3' }]);
    expect(add[2].hidden.length).toBe(3);
    expect(add[2].reference).toEqual({ python: 'print(sum(c in "aeiou" for c in input()))' });
    // reuse from the pool
    await click($('cc-reuse'));
    expect(calls.some(([, p]) => p === '/api/org/org1/college-contests/pool?format=coding')).toBe(true);
    expect($('cc-pool').textContent).toContain('Problems of upcoming contests are never listed');
    await click($('cc-pool-item').querySelector('button'));
    const copy = calls.find(([m, p]) => m === 'POST' && p.endsWith('/problems/copy'));
    expect(copy[2]).toEqual({ pid: 'w-a' });
    // publish: the gate refuses and says which problem
    await click($('cc-publish'));
    expect($('cc-publish-error').textContent).toContain('Problem B.');
    expect($('cc-publish-error').textContent).toContain('reference solution');
  });

  it('shows the results with honesty counters and downloads the CSV', async () => {
    globalThis.fetch = vi.fn(() => Promise.resolve({ ok: true, blob: () => Promise.resolve(new Blob(['Rank\n'])) }));
    await render(createElement(CollegeContests, { orgId: 'org1', toast }));
    await click($$('cc-row')[0].querySelector('button'));
    const head = [...$('cc-results').querySelectorAll('th')].map((th) => th.textContent);
    expect(head).toEqual(['Rank', 'Name', 'Score', 'Solved', 'Time', 'Tab switches', 'Full-screen exits']);
    expect($$('cc-result').length).toBe(2);
    expect($('cc-results').textContent).toContain('1 h 05 min');
    expect(host.textContent).not.toMatch(/@/);
    await click($('cc-csv'));
    expect(globalThis.fetch).toHaveBeenCalledWith('/api/org/org1/college-contests/c-ended/results.csv', { credentials: 'include' });
    expect(saved[0]).toBe('college_contest_c-ended.csv');
  });
});

describe('the Student practice page and the flag', () => {
  it('shows the section only with the feature on, and the page even without Student practice', async () => {
    await render(createElement(StudentPractice, { orgId: 'org1', features: { practiceInsights: false, collegeContests: true }, toast }));
    expect($('cc-section')).toBeTruthy();
    expect(calls.some(([, p]) => p.includes('practice-insights'))).toBe(false);
    const home = { type: 'college', role: 'coordinator', features: { collegeContests: true } };
    expect(showsContests(home)).toBe(true);
    expect(showsPractice(home)).toBe(true);
    expect(showsContests({ ...home, role: 'viewer' })).toBe(false);
    expect(showsContests({ ...home, type: 'company' })).toBe(false);
    expect(showsContests({ ...home, features: { practiceInsights: true } })).toBe(false);
    expect(showsPractice({ ...home, features: {} })).toBe(false);
  });

  it('no section when the feature is off', () => {
    const html = renderToStaticMarkup(createElement(StudentPractice, { orgId: 'org1', features: { practiceInsights: true, collegeContests: false } }));
    expect(html).not.toContain('College contests');
  });

  it('pieces render empty states', () => {
    expect(renderToStaticMarkup(createElement(ResultsTable, { rows: [] }))).toContain('No results yet.');
    expect(renderToStaticMarkup(createElement(ContestList, { contests: [], onOpen: () => {} }))).toContain('No college contests yet.');
  });
});
