// @vitest-environment happy-dom
// Daily practice: the daily page (today's 5 items, "N of 5 done", links to the normal practice pages with
// ?from=daily, current and best streak, the 30-day calendar), the "Back to today's set" link on those pages, and the
// dashboard Home chip "Today's set: N/5". Fake data only.
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { DailyView, dayName, itemTitle } from './DailyHome';
import DailyBack from './DailyBack';
import { DailyChipView } from './DailyChip';
import { DAILY_PATH, itemLink } from '../../../lib/daily';

vi.mock('../../playground/CodeEditor', () => ({ default: () => <div data-testid="code-editor" /> }));
const { default: Problem } = await import('./Problem');
const { default: AptitudeTopic } = await import('./AptitudeTopic');
const { default: DailyHome } = await import('./DailyHome');

const ITEMS = [
  { id: 'apt-percentages-e3', kind: 'aptitude', topic: 'percentages', level: 'easy', done: true },
  { id: 'apt-series-m7', kind: 'aptitude', topic: 'series', level: 'medium', done: false },
  { id: 'apt-pseudocode-m12', kind: 'pseudocode', topic: 'pseudocode', level: 'medium', done: true },
  { id: 'sql-joins-e4', kind: 'sql', topic: 'joins', level: 'easy', done: false },
  { id: 'basics-e1', kind: 'coding', topic: 'basics', level: 'easy', done: false },
];
const days = (today, states = {}) => Array.from({ length: 30 }, (_, k) => {
  const d = new Date(Date.parse(`${today}T00:00:00Z`) - (29 - k) * 864e5).toISOString().slice(0, 10);
  return { day: d, state: states[d] || (k === 29 ? 'today' : 'missed') };
});
const DATA = {
  day: '2026-12-08',
  items: ITEMS,
  done: 2,
  total: 5,
  streak: { current: 3, best: 9, freezeUsedThisWeek: true },
  calendar: days('2026-12-08', { '2026-12-05': 'done', '2026-12-06': 'frozen', '2026-12-07': 'done' }),
};

const host = (html) => { const el = document.createElement('div'); el.innerHTML = html; return el; };
const draw = (d) => host(renderToStaticMarkup(<MemoryRouter><DailyView d={d} /></MemoryRouter>));

describe('daily page', () => {
  it('shows the 5 items with N of 5 done, each opening its practice page from the daily set', () => {
    const el = draw(DATA);
    expect(el.querySelector('[data-testid="dp-progress"]').textContent).toBe('2 of 5 done');
    const rows = [...el.querySelectorAll('[data-testid^="dp-item-"]')];
    expect(rows.map((r) => r.getAttribute('href'))).toEqual([
      '/me/practice/aptitude/percentages?q=apt-percentages-e3&from=daily',
      '/me/practice/aptitude/series?q=apt-series-m7&from=daily',
      '/me/practice/aptitude/pseudocode?q=apt-pseudocode-m12&from=daily',
      '/me/practice/sql/sql-joins-e4?from=daily',
      '/me/practice/coding/basics-e1?from=daily',
    ]);
    expect(rows.map((r) => r.querySelector('.px-id').textContent)).toEqual(['Aptitude', 'Aptitude', 'Pseudocode', 'SQL', 'Coding']);
    expect(rows.filter((r) => r.dataset.done).length).toBe(2);
    expect(rows[0].textContent).toContain('Done');
    expect(rows[4].textContent).toContain('Even or odd'); // the coding problem's title
    expect(rows[0].textContent).toContain(itemTitle(ITEMS[0]));
    expect(el.textContent).toContain('Tue 8 Dec');
    expect(el.querySelector('[data-testid="dp-all-done"]')).toBeNull();
  });

  it('shows the current and best streak, the freeze and a 30-day calendar', () => {
    const el = draw(DATA);
    expect(el.querySelector('[data-testid="dp-current"]').textContent).toBe('3 days');
    expect(el.querySelector('[data-testid="dp-best"]').textContent).toBe('9 days');
    const box = el.querySelector('[data-testid="dp-streak"]');
    expect(box.textContent).toContain('Daily practice streak');
    expect(box.textContent).toContain('Best daily practice streak');
    expect(box.getAttribute('title')).toBe('Days in a row with all 5 Daily practice items done.');
    expect(el.textContent).toContain('one free freeze a week');
    expect(el.textContent).toContain('This week’s freeze is used.');
    const cells = [...el.querySelectorAll('[data-testid="dp-calendar"] li')];
    expect(cells.length).toBe(30);
    expect(cells.map((c) => c.dataset.state).slice(-4)).toEqual(['done', 'frozen', 'done', 'today']);
    expect(cells[29].textContent).toBe(`${dayName('2026-12-08')}: today`);
    const one = draw({ ...DATA, streak: { current: 1, best: 1, freezeUsedThisWeek: false } });
    expect(one.querySelector('[data-testid="dp-current"]').textContent).toBe('1 day');
    expect(one.textContent).not.toContain('freeze is used');
  });

  it('says all done when the 5 are done', () => {
    const el = draw({ ...DATA, done: 5, items: ITEMS.map((x) => ({ ...x, done: true })) });
    expect(el.querySelector('[data-testid="dp-progress"]').textContent).toBe('5 of 5 done');
    expect(el.querySelector('[data-testid="dp-all-done"]').textContent).toContain('All done for today');
  });

  it('the preview build (no API) asks to sign in instead of showing a made-up set', () => {
    const el = host(renderToStaticMarkup(<MemoryRouter><DailyHome /></MemoryRouter>));
    expect(el.querySelector('[data-testid="dp-preview"]').textContent).toContain('Sign in');
    expect(el.querySelector('[data-testid="dp-items"]')).toBeNull();
  });

  it('item links never leave the site', () => {
    for (const x of ITEMS) expect(itemLink(x).startsWith('/me/practice/')).toBe(true);
  });
});

describe('Back to today’s set', () => {
  const back = (path, route, el) => host(renderToStaticMarkup(
    <MemoryRouter initialEntries={[path]}><Routes><Route path={route} element={el} /></Routes></MemoryRouter>,
  ));

  it('shows on a coding problem opened from the daily set, and not otherwise', () => {
    const el = back('/me/practice/coding/basics-e1?from=daily', '/me/practice/coding/:id', <Problem />);
    const link = el.querySelector('[data-testid="dp-back"]');
    expect(link.getAttribute('href')).toBe(DAILY_PATH);
    expect(link.textContent).toBe('Back to today’s set');
    expect(back('/me/practice/coding/basics-e1', '/me/practice/coding/:id', <Problem />).querySelector('[data-testid="dp-back"]')).toBeNull();
  });

  it('shows on an aptitude or pseudocode question opened from the daily set', () => {
    const el = back('/me/practice/aptitude/pseudocode?q=apt-pseudocode-m12&from=daily', '/me/practice/aptitude/:topic', <AptitudeTopic />);
    expect(el.querySelector('[data-testid="dp-back"]').getAttribute('href')).toBe(DAILY_PATH);
    expect(back('/me/practice/aptitude/pseudocode?q=apt-pseudocode-m12', '/me/practice/aptitude/:topic', <AptitudeTopic />).querySelector('[data-testid="dp-back"]')).toBeNull();
  });

  it('shows for an SQL problem opened from the daily set', () => {
    const el = back('/me/practice/sql/sql-joins-e4?from=daily', '/me/practice/sql/:id', <DailyBack />);
    expect(el.querySelector('[data-testid="dp-back"]').getAttribute('href')).toBe(DAILY_PATH);
    expect(back('/me/practice/sql/sql-joins-e4?from=other', '/me/practice/sql/:id', <DailyBack />).textContent).toBe('');
  });
});

describe('Home chip', () => {
  const chip = (d) => host(renderToStaticMarkup(<MemoryRouter><DailyChipView d={d} /></MemoryRouter>));

  it('says Today’s set: N/5 and opens daily practice', () => {
    const el = chip({ done: 2, total: 5 });
    const a = el.querySelector('[data-testid="home-daily"]');
    expect(a.textContent).toBe('Today’s set: 2/5');
    expect(a.getAttribute('href')).toBe('/me/practice/daily');
    expect(a.dataset.done).toBeUndefined();
    expect(chip({ done: 5, total: 5 }).querySelector('[data-testid="home-daily"]').dataset.done).toBe('true');
  });

  it('shows nothing until the set has loaded', () => {
    expect(chip(null).innerHTML).toBe('');
    expect(chip({ done: 0, total: 0 }).innerHTML).toBe('');
  });
});
