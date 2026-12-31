// @vitest-environment happy-dom
// Role programs pages: the list's cards, the program page (hero, buy card states, path with its pills, certificate,
// other programs) and Admin's save body. Fake data only.
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it } from 'vitest';
import { courseById } from '../../../lib/lessons';
import { localView } from '../../../lib/rolePrograms';
import ProgramPage, { BuyCard, Path, buyState } from './ProgramPage';
import ProgramsHome, { ProgramCard } from './ProgramsHome';
import { priceProblem, programBody } from '../../admin/live/RoleProgramsAdmin';

const wrap = (el, at = '/') => {
  const div = document.createElement('div');
  div.innerHTML = renderToStaticMarkup(createElement(MemoryRouter, { initialEntries: [at] }, el));
  return div;
};
const pyDone = () => Object.fromEntries(courseById('py').lessons.map((l) => [l.id, 1]));
const view = (id, extra = {}) => ({ ...localView(pyDone()).programs.find((p) => p.id === id), ...extra });

beforeEach(() => { localStorage.clear(); });

describe('the program page', () => {
  it('no price: Price coming soon, a disabled Get the full program, Try lesson 1 free, the 3 promises', () => {
    const p = view('data-scientist');
    expect(buyState(p)).toBe('soon');
    const d = wrap(createElement(BuyCard, { p }));
    expect(d.querySelector('[data-testid="rp-price-soon"]').textContent).toContain('Price coming soon');
    expect(d.querySelector('[data-testid="rp-save"]')).toBeNull();
    expect(d.querySelector('[data-testid="rp-get"]').disabled).toBe(true);
    expect(d.querySelector('[data-testid="rp-try"]').getAttribute('href')).toMatch(/^\/me\/courses\/py\//);
    expect([...d.querySelectorAll('.rp-bullets li')].map((li) => li.textContent)).toEqual(['All 8 courses unlocked with one purchase', 'One progress bar across the whole path', 'Data Scientist certificate at the end']);
  });

  it('a price with payments on: the price, cheaper line and an active button; owned: no buy button', () => {
    const p = view('data-scientist', { price: 4999, buyable: true });
    const d = wrap(createElement(BuyCard, { p }));
    expect(buyState(p)).toBe('buy');
    expect(d.querySelector('[data-testid="rp-price"]').textContent).toBe('₹4,999 one price for all 8 courses');
    expect(d.querySelector('[data-testid="rp-save"]').textContent).toBe('Cheaper than buying the courses one by one');
    expect(d.querySelector('[data-testid="rp-get"]').disabled).toBe(false);
    // a price but payments off: still "coming soon"
    expect(buyState({ ...p, buyable: false })).toBe('soon');
    const own = wrap(createElement(BuyCard, { p: { ...p, owned: true } }));
    expect(own.querySelector('[data-testid="rp-owned"]').textContent).toBe('You own this program');
    expect(own.querySelector('[data-testid="rp-get"]')).toBeNull();
    expect(own.querySelector('[data-testid="rp-continue"]').textContent).toContain('SQL');
  });

  it('the path: numbered steps with their pills, the overall bar and the certificate box', () => {
    const d = wrap(createElement(Path, { p: view('data-scientist') }));
    const pills = [...d.querySelectorAll('[data-testid="rp-pill"]')].map((x) => x.textContent);
    expect(pills).toEqual(['Completed', `Continue · 0 of ${courseById('sql').total}`, 'Opens after SQL', 'Locked', 'Locked', 'Locked', 'Locked', 'Coming soon']);
    expect(d.querySelector('[data-testid="rp-finished"]').textContent).toBe('1 of 8 courses finished');
    expect(d.querySelector('[data-testid="rp-percent"]').textContent).toMatch(/^\d+% of the program done$/);
    expect(d.querySelector('[data-testid="rp-step-py"] .rp-meta').textContent).toBe(`${courseById('py').total} lessons · basics to files, functions and classes`);
    expect(d.querySelector('[data-testid="rp-step-dl"] .rp-mini')).not.toBeNull(); // Deep learning is built: Locked, with a bar
    expect(d.querySelector('[data-testid="rp-step-capstone"] .rp-mini')).toBeNull(); // not built: no bar
    const cert = d.querySelector('[data-testid="rp-cert"]').textContent;
    expect(cert).toContain('Data Scientist certificate');
    expect(cert).toContain('Pass each course exam (85%) and the final project. Your certificate goes on your nm7 resume.');
    expect(cert).toContain('0 of 7 course certificates');
  });

  it('the optional course says so', () => {
    const d = wrap(createElement(Path, { p: view('agentic-ai-engineer') }));
    expect(d.querySelector('[data-testid="rp-step-js"] [data-testid="rp-optional"]').textContent).toBe('Optional');
    expect(d.querySelectorAll('[data-testid="rp-optional"]').length).toBe(1);
  });

  it('the whole page in the preview: hero facts, what the role does, other programs', () => {
    localStorage.setItem('nm7-lessons-v1', JSON.stringify({ done: pyDone() }));
    const d = wrap(createElement(Routes, null, createElement(Route, { path: '/me/role-programs/:id', element: createElement(ProgramPage) })), '/me/role-programs/data-scientist');
    expect(d.querySelector('h1').textContent).toBe('Data Scientist program');
    expect(d.querySelector('[data-testid="rp-tag"]').textContent).toBe('Role program · 8 courses in one');
    expect(d.textContent).toContain('Telugu');
    expect(d.textContent).toContain('videos, from zero');
    expect(d.querySelector('[data-testid="rp-pay"]').textContent).toBe('5 to 9 LPAtypical fresher pay');
    expect(d.querySelector('[data-testid="rp-does"]').textContent).toContain('What a Data Scientist does');
    expect(d.querySelectorAll('.rp-skills span').length).toBe(7);
    expect(d.querySelectorAll('[data-testid^="rp-other-"]').length).toBe(11);
    expect(d.querySelector('[data-testid="rp-other-data-analyst"]').textContent).toBe('Data Analyst8 coursesYou own 1 of 8');
    expect(d.textContent).not.toMatch(/Auto Apply/);
    const missing = wrap(createElement(Routes, null, createElement(Route, { path: '/me/role-programs/:id', element: createElement(ProgramPage) })), '/me/role-programs/nope');
    expect(missing.querySelector('[data-testid="rp-missing"]')).not.toBeNull();
  });
});

describe('the list', () => {
  it('a card per program with courses, lessons, fresher pay and what I already own', () => {
    localStorage.setItem('nm7-lessons-v1', JSON.stringify({ done: pyDone() }));
    const d = wrap(createElement(ProgramsHome), '/me/role-programs');
    expect(d.querySelectorAll('.rp-card').length).toBe(12);
    const ds = d.querySelector('[data-testid="rp-card-data-scientist"]');
    expect(ds.getAttribute('href')).toBe('/me/role-programs/data-scientist');
    expect(ds.textContent).toContain('8 courses');
    expect(ds.textContent).toContain('Typical fresher pay 5 to 9 LPA');
    expect(ds.querySelector('[data-testid="rp-card-own"]').textContent).toBe('You own 1 of 8 courses');
    expect(ds.querySelector('[data-testid="rp-card-progress"]')).not.toBeNull(); // started
    const fresh = wrap(createElement(ProgramCard, { p: view('ai-product-manager') }));
    expect(fresh.querySelector('[data-testid="rp-card-progress"]')).toBeNull(); // nothing started there
    expect(fresh.querySelector('[data-testid="rp-card-own"]').textContent).toBe('You own 0 of 5 courses');
  });
});

describe('Admin > Programs', () => {
  it('sends whole rupees or null, and the default pay as null', () => {
    expect(programBody({ price: ' 2999 ', pay: '5 to 9 LPA', payDefault: '5 to 9 LPA', visible: true })).toEqual({ price: 2999, pay: null, visible: true });
    expect(programBody({ price: '', pay: '6 to 9 LPA', payDefault: '5 to 9 LPA', visible: false })).toEqual({ price: null, pay: '6 to 9 LPA', visible: false });
    expect(priceProblem('')).toBe('');
    expect(priceProblem('0')).not.toBe('');
    expect(priceProblem('12.5')).not.toBe('');
    expect(priceProblem('4999')).toBe('');
  });
});
