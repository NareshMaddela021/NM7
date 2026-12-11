// @vitest-environment happy-dom
// Company prep packs (Learning > Company prep): the cards (letter badge only, sections, "pattern last checked", my
// progress, the not-affiliated note), the pack page's tabs (pattern with Practise links and the checked line, the
// 4-week plan with done states, mocks with the full mock and section tests started on the mock engine, interview
// questions, the checklist with my own ticks and nm7's worked-out items), Admin's pattern form, the menu item, and
// that every link a pack page shows is an nm7 page (backend/tests/test_prep_rules.py checks the pack data itself). Fake data only.
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import PrepHome, { PackCards } from './PrepHome';
import PrepPack, { PackView } from './PrepPack';
import { PREP_STRINGS, pt } from './prepStrings';
import { _setPrepApiForTests, minutesText, tabOf } from '../../../lib/prep';
import { _setApiForTests } from '../../../lib/mock/api';
import { PackForm, packBody, sectionOut } from '../../admin/live/PrepPacksAdmin';
import { ME_NAV, meGroups } from '../MeLayout';
import { TARGETS } from '../../../lib/meMenu';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const t = pt();
const CARD = { id: 'tcs-nqt', name: 'TCS NQT', company: 'TCS', letter: 'T', role: 'Fresher software roles', sections: 5, questions: 83, totalMinutes: 190, lastChecked: '2026-12-01', checkedMonth: 'December 2026', progress: { pct: 25, done: 6, total: 24 }, mocksDone: 1 };
const task = (id, kind, title, link, done = false) => ({ id, kind, title, link, minutes: 20, done });
const PACK = {
  ...CARD,
  note: 'Not affiliated with these companies. Company names are used only to say which test a pack prepares for.',
  checkedLine: 'Pattern checked by the nm7 team in December 2026. Companies change their tests; always confirm with your placement office.',
  pattern: [
    { id: 'numerical', name: 'Numerical ability', kind: 'mcq', questions: 20, minutes: 25, topics: [{ id: 'percentages', name: 'Percentages', link: '/me/practice/aptitude/percentages' }], practice: '/me/practice/aptitude', inMock: true, hardOnly: false, sql: 0, sqlTopics: [] },
    { id: 'coding', name: 'Coding and SQL', kind: 'coding', questions: 2, minutes: 60, topics: [{ id: 'arrays', name: 'Arrays', link: null }], practice: '/me/practice/coding', sqlPractice: '/me/practice/sql', inMock: true, hardOnly: false, sql: 1, sqlTopics: ['joins'] },
  ],
  rounds: ['Technical interview', 'HR interview'], notInMock: ['Communication round'], notes: [],
  plan: [
    { key: 'basics', title: 'Basics', tasks: [task('basics-1', 'course', 'Aptitude course: the next lesson', '/me/courses/aptitude', true), task('basics-2', 'aptitude', 'Percentages: 10 practice questions', '/me/practice/aptitude/percentages')] },
    { key: 'speed', title: 'Speed', tasks: [task('speed-1', 'mock', 'Section test: Numerical ability (20 questions in 25 minutes)', '/me/prep/tcs-nqt?tab=mocks')] },
    { key: 'full', title: 'Full practice', tasks: [task('full-1', 'mock', 'Full mock 1: TCS NQT (190 minutes)', '/me/prep/tcs-nqt?tab=mocks', true)] },
    { key: 'final', title: 'Final', tasks: [task('final-1', 'resume', 'Resume: run the ATS check and reach 70 or more', '/me/ats')] },
  ],
  mocks: { testId: 'pack:tcs-nqt', minutes: 85, notIncluded: ['Communication round'], running: null,
    full: [{ n: 1, done: true, attempt: { id: 'a1', testId: 'pack:tcs-nqt', pct: 64 } }, { n: 2, done: false, attempt: null }],
    sections: [{ id: 'numerical', testId: 'pack:tcs-nqt~numerical', name: 'Numerical ability', questions: 20, minutes: 25, done: true, best: 70 }] },
  interview: { technical: [{ id: 't-oop', q: 'What are the four ideas of object-oriented programming?', a: 'Encapsulation keeps data and code together.' }], sql: [{ id: 's-join', q: 'INNER JOIN or LEFT JOIN?', a: 'LEFT JOIN keeps every row of the left table.' }], hr: [] },
  checklist: [
    { key: 'ats', text: 'Resume ATS score 70 or more', auto: true, done: false, note: 'Best score: 62' },
    { key: 'portal', text: 'Registered on the company’s careers portal', auto: false, done: false, note: '' },
    { key: 'mocks', text: '2 full mocks done', auto: true, done: false, note: '1 of 2 done' },
  ],
};

let root; let host; let calls;
beforeEach(() => { calls = []; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); _setPrepApiForTests(null); _setApiForTests(null); });
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const flush = async () => { for (let i = 0; i < 6; i += 1) await act(async () => { await Promise.resolve(); }); };
const ready = async (sel) => { for (let i = 0; i < 40 && !host.querySelector(sel); i += 1) await flush(); return host.querySelector(sel); };
const click = async (el) => { await act(async () => { el.click(); }); await flush(); };
const at = (path, el, route) => createElement(MemoryRouter, { initialEntries: [path] }, createElement(Routes, null,
  createElement(Route, { path: route, element: el }), createElement(Route, { path: '/me/practice/mock/attempt/:id', element: createElement('p', { 'data-testid': 'attempt-page' }) })));

describe('Company prep list', () => {
  it('cards: letter badge (no logo), role, sections, last checked month, progress and the note', async () => {
    _setPrepApiForTests(async (path) => { calls.push(path); return { packs: [CARD], note: PACK.note }; });
    await act(async () => root.render(at('/me/prep', createElement(PrepHome), '/me/prep')));
    const card = await ready('[data-testid="pp-card-tcs-nqt"]');
    expect(calls).toEqual(['/api/me/prep']);
    expect(card.querySelector('.pp-letter').textContent).toBe('T');
    expect(card.querySelector('img')).toBeNull();
    expect($('pp-sections-tcs-nqt').textContent).toBe('5 sections');
    expect($('pp-checked-tcs-nqt').textContent).toBe('Pattern last checked December 2026');
    expect($('pp-progress-tcs-nqt').textContent).toContain('25%');
    expect($('pp-note').textContent).toContain('Not affiliated with these companies');
    expect($('pp-open-tcs-nqt').getAttribute('href')).toBe('/me/prep/tcs-nqt');
  });

  it('the preview build says packs open on the live site', async () => {
    await act(async () => root.render(at('/me/prep', createElement(PrepHome), '/me/prep')));
    expect($('pp-preview')).not.toBeNull();
    expect($('pp-note').textContent).toContain('Not affiliated');
  });

  it('PackCards is pure', async () => {
    await act(async () => root.render(createElement(MemoryRouter, null, createElement(PackCards, { packs: [CARD, { ...CARD, id: 'wipro', name: 'Wipro', letter: 'W', sections: 1 }], t }))));
    expect(host.querySelectorAll('.pp-card').length).toBe(2);
    expect($('pp-sections-wipro').textContent).toBe('1 section');
  });
});

describe('a pack page', () => {
  const view = (tab, over = {}) => createElement(MemoryRouter, null, createElement(PackView, { d: PACK, t, tab, onTab: () => {}, onStart: () => {}, onTick: () => {}, busy: false, err: '', ...over }));

  it('pattern: sections with Practise links, topics, total time, the checked line and the rounds', async () => {
    await act(async () => root.render(view('pattern')));
    expect($('pp-checked-line').textContent).toContain('Pattern checked by the nm7 team in December 2026');
    expect($('pp-checked-line').textContent).toContain('always confirm with your placement office');
    expect($('pp-practise-numerical').getAttribute('href')).toBe('/me/practice/aptitude');
    expect($('pp-sec-numerical').querySelector('a.pp-topic').getAttribute('href')).toBe('/me/practice/aptitude/percentages');
    expect($('pp-sec-coding').textContent).toContain('1 of them SQL');
    expect($('pp-total').textContent).toBe('3 h 10 min');
    expect($('pp-rounds').textContent).toContain('HR interview');
    expect($('pp-affiliation').textContent).toContain('Not affiliated');
    expect(host.querySelector('img')).toBeNull();
  });

  it('pattern on a phone: every cell names its column (data-label), the CSS stacks each row as a card under 640px', async () => {
    await act(async () => root.render(view('pattern')));
    const table = host.querySelector('table.pp-table');
    expect(table.getAttribute('role')).toBe('table');
    // the header row stays in the page for screen readers (the phone CSS only hides it visually)
    expect([...table.querySelectorAll('thead th')].map((th) => th.getAttribute('role'))).toEqual(Array(5).fill('columnheader'));
    for (const tr of table.querySelectorAll('tbody tr')) {
      expect(tr.getAttribute('role')).toBe('row');
      const cells = [...tr.children];
      expect(cells.map((c) => c.getAttribute('data-label'))).toEqual(['Section', 'Questions', 'Time', 'Topics', 'Practise']);
      expect(cells.map((c) => c.getAttribute('role'))).toEqual(['rowheader', 'cell', 'cell', 'cell', 'cell']);
    }
    for (const c of table.querySelectorAll('tfoot th, tfoot td')) if (c.textContent) expect(c.getAttribute('data-label')).toBeTruthy();

    const css = readFileSync(join(dirname(fileURLToPath(import.meta.url)), '../../../styles/prep.css'), 'utf8');
    const phone = css.slice(css.indexOf('@media (max-width: 640px) {\n  .pp-wrap'));
    expect(phone.length).toBeLessThan(css.length);
    expect(phone).toMatch(/\.pp-table tr \{ display: grid;/);
    expect(phone).toMatch(/\.pp-table, \.pp-table tbody, \.pp-table tfoot \{[^}]*min-width: 0;/);
    expect(phone).toMatch(/\.pp-table thead \{ position: absolute;/); // visually hidden, not display: none
    expect(phone).toMatch(/\.pp-act \.btn \{ width: 100%;/);
    expect(phone).toMatch(/overflow-wrap: anywhere/);
    // the only fixed minimum width is the desktop table's, which sits inside its own scrolling box
    expect(css.match(/min-width: \d+px/g)).toEqual(['min-width: 640px']);
    expect(css).toMatch(/\.pp-wrap \{ overflow-x: auto;/);
  });

  it('every link on every tab is an nm7 page', async () => {
    for (const tab of ['pattern', 'plan', 'mocks', 'interview', 'checklist']) {
      await act(async () => root.render(view(tab)));
      for (const a of host.querySelectorAll('a')) expect(a.getAttribute('href')).toMatch(/^\/me\//);
    }
  });

  it('plan: four weeks with done states', async () => {
    await act(async () => root.render(view('plan')));
    expect(host.querySelectorAll('.pp-week').length).toBe(4);
    expect($('pp-task-basics-1').hasAttribute('data-done')).toBe(true);
    expect($('pp-task-basics-2').hasAttribute('data-done')).toBe(false);
    expect($('pp-week-basics').textContent).toContain('1/2');
  });

  it('mocks: report of mock 1, Start mock 2 without its questions, section tests', async () => {
    const started = [];
    await act(async () => root.render(view('mocks', { onStart: (id, avoid) => started.push([id, avoid]) })));
    expect($('pp-mock-1').textContent).toContain('Score 64%');
    await click($('pp-mock-start-2'));
    await click($('pp-st-start-numerical'));
    expect(started).toEqual([['pack:tcs-nqt', true], ['pack:tcs-nqt~numerical', false]]);
    expect($('pp-st-numerical').textContent).toContain('Best 70%');
    expect(host.textContent).toContain('Not included: Communication round.');
  });

  it('interview questions by type with model answers', async () => {
    await act(async () => root.render(view('interview')));
    expect($('pp-iv-technical').textContent).toContain('object-oriented');
    expect($('pp-iv-sql')).not.toBeNull();
    expect($('pp-iv-hr')).toBeNull();
  });

  it('checklist: my own ticks, nm7 works out ATS and mocks', async () => {
    const ticks = [];
    await act(async () => root.render(view('checklist', { onTick: (k, v) => ticks.push([k, v]) })));
    expect($('pp-tick-ats')).toBeNull();
    expect($('pp-cl-ats').textContent).toContain('Worked out by nm7');
    expect($('pp-cl-ats').querySelector('a').getAttribute('href')).toBe('/me/ats');
    await click($('pp-tick-portal'));
    expect(ticks).toEqual([['portal', true]]);
    expect(host.textContent).toContain('nm7 never creates, signs in to or fills company accounts');
  });

  it('the page loads the pack, ticks through the API and starts the full mock on the engine', async () => {
    _setPrepApiForTests(async (path, opts = {}) => {
      calls.push([path, opts.method || 'GET', opts.body]);
      if (opts.method === 'PUT') return { checklist: PACK.checklist.map((c) => (c.key === 'portal' ? { ...c, done: true } : c)) };
      return PACK;
    });
    const mock = [];
    _setApiForTests(async (path, opts = {}) => { mock.push([path, opts.body]); return { id: 'att9' }; });
    await act(async () => root.render(at('/me/prep/tcs-nqt?tab=checklist', createElement(PrepPack), '/me/prep/:id')));
    await ready('[data-testid="pp-tick-portal"]');
    expect(calls[0][0]).toBe('/api/me/prep/tcs-nqt');
    await click($('pp-tick-portal'));
    expect(calls[1]).toEqual(['/api/me/prep/tcs-nqt/checklist', 'PUT', { key: 'portal', done: true }]);
    expect($('pp-tick-portal').checked).toBe(true);
    await click($('pp-full-mock'));
    expect(mock[0]).toEqual(['/api/me/mock/attempts', { testId: 'pack:tcs-nqt', avoidLast: true }]);
    expect(await ready('[data-testid="attempt-page"]')).not.toBeNull();
  });

  it('helpers: tab from the address and minutes', () => {
    expect(tabOf('?tab=mocks')).toBe('mocks');
    expect(tabOf('?tab=nope')).toBe('pattern');
    expect(minutesText(45)).toBe('45 min');
    expect(minutesText(120)).toBe('2 h');
  });
});

describe('Admin pattern form', () => {
  const meta = { today: '2026-12-10', topics: [{ id: 'percentages', name: 'Percentages' }], codingTopics: ['arrays'] };

  it('edits minutes and the last-checked date and sends the pack back with the total added up', async () => {
    const saved = [];
    const pack = { ...CARD, rounds: ['HR interview'], notInMock: [], notes: [], hidden: false, custom: false, edited: false, checkedMonth: 'x',
      sections: [{ id: 'numerical', name: 'Numerical ability', kind: 'mcq', questions: 20, minutes: 25, topics: ['percentages'] }] };
    await act(async () => root.render(createElement(PackForm, { pack, meta, onSave: (b) => saved.push(b), busy: false })));
    const input = $('ad-pp-sec-m-0');
    await act(async () => {
      Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set.call(input, '30');
      input.dispatchEvent(new Event('input', { bubbles: true }));
    });
    await click($('ad-pp-checked-today'));
    await act(async () => { $('ad-pp-form').requestSubmit(); });
    expect(saved[0].lastChecked).toBe('2026-12-10');
    expect(saved[0].sections[0].minutes).toBe(30);
    expect(saved[0].totalMinutes).toBe(30);
    expect(saved[0]).not.toHaveProperty('hidden');
    expect(saved[0]).not.toHaveProperty('checkedMonth');
  });

  it('section and pack bodies', () => {
    expect(sectionOut({ id: 'c', name: 'Coding', kind: 'coding', questions: '2', minutes: '45', topics: 'arrays, strings', sql: '1', sqlTopics: 'joins' }))
      .toEqual({ id: 'c', name: 'Coding', kind: 'coding', questions: 2, minutes: 45, topics: ['arrays', 'strings'], sql: 1, sqlTopics: ['joins'] });
    expect(packBody({ id: 'x', sections: [{ minutes: 10 }, { minutes: 5 }], hidden: true }).totalMinutes).toBe(15);
  });
});

describe('menu and strings', () => {
  it('Company prep sits in Learning for students and job seekers and is a shortcut target', () => {
    expect(ME_NAV.find(([k]) => k === 'prep')[1]).toBe('/me/prep');
    for (const student of [true, false]) expect(meGroups(student).find(([g]) => g === 'Learning')[1]).toContain('prep');
    expect(TARGETS.map((x) => x.to)).toContain('/me/prep');
  });

  it('English only for now: Telugu and Hindi fall back', () => {
    expect(PREP_STRINGS.te).toEqual({}); expect(PREP_STRINGS.hi).toEqual({});
    expect(pt('te')('pp.title')).toBe('Company prep');
  });
});
