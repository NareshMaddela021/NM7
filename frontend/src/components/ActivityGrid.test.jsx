// @vitest-environment happy-dom
// Practice points: the activity grid (53 weeks x 7 days, Monday first, month labels, 5 shades, labels for screen
// readers, opens scrolled to today), tapping or keyboard-selecting a square shows its date, activities by kind and
// points, the dashboard card (stats and the "Activity streak" wording), and the Job Profile's "Show my activity"
// toggle. Fake data only.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import ActivityGrid from './ActivityGrid';
import { ActivityCardView, ShowActivity } from '../pages/me/ActivityCard';
import { cellLabel, longDay } from '../lib/points';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const TODAY = '2026-12-08'; // a Tuesday
const add = (day, n) => new Date(Date.parse(`${day}T00:00:00Z`) + n * 864e5).toISOString().slice(0, 10);
const level = (n) => (n >= 10 ? 4 : n >= 6 ? 3 : n >= 3 ? 2 : n >= 1 ? 1 : 0);
/** The server's layout (app/seek/points_rules.py grid) for some fake days. */
function fakeGrid(rows = {}) {
  const start = add(TODAY, -1 - 52 * 7); // Monday 8 Dec 2025
  const weeks = Array.from({ length: 53 }, (_, w) => Array.from({ length: 7 }, (_, d) => {
    const date = add(start, w * 7 + d);
    if (date > TODAY) return null;
    const r = rows[date];
    if (!r) return { date, count: 0, points: 0, level: 0 };
    return { date, count: r.count, points: r.points, level: level(r.count), sources: r.sources };
  }));
  const months = [{ week: 0, label: 'Dec' }, { week: 4, label: 'Jan' }, { week: 8, label: 'Feb' }];
  return { start, end: TODAY, weeks, months };
}
const ROWS = {
  [TODAY]: { count: 3, points: 32, sources: [{ source: 'coding', count: 1, points: 20 }, { source: 'mcq', count: 1, points: 2 }, { source: 'essay', count: 1, points: 10 }] },
  '2026-12-07': { count: 12, points: 140, sources: [{ source: 'mcq', count: 12, points: 140 }] },
  '2026-12-01': { count: 7, points: 70, sources: [{ source: 'sql', count: 7, points: 70 }] },
  '2026-11-30': { count: 1, points: 25, sources: [{ source: 'proof', count: 1, points: 25 }] },
};
const DATA = {
  today: TODAY,
  cap: 300,
  stats: { total: 1240, week: 172, currentStreak: 2, bestStreak: 9, activitiesYear: 186 },
  grid: fakeGrid(ROWS),
  showOnJobProfile: false,
};

let root; let host;
beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });
const draw = (el) => act(() => root.render(createElement(MemoryRouter, null, el)));
const cell = (date) => host.querySelector(`[data-date="${date}"]`);

describe('activity grid', () => {
  it('lays out 53 weeks x 7 days, Monday first, ending today, with month labels', () => {
    draw(createElement(ActivityGrid, { grid: DATA.grid }));
    const cells = [...host.querySelectorAll('button.ag-cell')];
    expect(cells.length).toBe(52 * 7 + 2); // the last week only to Tuesday (today)
    expect(cells[0].dataset.date).toBe('2025-12-08');
    expect(new Date(`${cells[0].dataset.date}T00:00:00Z`).getUTCDay()).toBe(1); // Monday
    expect(cells[0].style.gridColumn).toMatch(/^2/);
    expect(cells[0].style.gridRow).toMatch(/^2/); // the first day row (row 1 is the months)
    expect(cell(TODAY).style.gridColumn).toMatch(/^54/);
    expect(cell(TODAY).style.gridRow).toMatch(/^3/); // Tuesday: the second day row
    expect([...host.querySelectorAll('.ag-month')].map((m) => m.textContent)).toEqual(['Dec', 'Jan', 'Feb']);
    expect([...host.querySelectorAll('.ag-rowname')].map((m) => m.textContent)).toEqual(['Mon', 'Wed', 'Fri']);
    expect(host.querySelector('[role="group"]').getAttribute('aria-label')).toBe('Practice activity in the last year');
  });

  it('shades by the number of activities: 0, 1-2, 3-5, 6-9, 10+', () => {
    draw(createElement(ActivityGrid, { grid: DATA.grid }));
    expect(cell('2026-12-02').dataset.level).toBe('0');
    expect(cell('2026-11-30').dataset.level).toBe('1');
    expect(cell(TODAY).dataset.level).toBe('2');
    expect(cell('2026-12-01').dataset.level).toBe('3');
    expect(cell('2026-12-07').dataset.level).toBe('4');
    expect(host.querySelectorAll('.ag-legend .ag-key').length).toBe(5);
  });

  it('labels every square for screen readers, with one square in the tab order', () => {
    draw(createElement(ActivityGrid, { grid: DATA.grid }));
    expect(cell(TODAY).getAttribute('aria-label')).toBe('Tue 8 Dec 2026: 3 activities, 32 points');
    expect(cell('2026-11-30').getAttribute('aria-label')).toBe('Mon 30 Nov 2026: 1 activity, 25 points');
    expect(cell('2026-12-02').getAttribute('aria-label')).toBe('Wed 2 Dec 2026: no activity');
    expect([...host.querySelectorAll('button.ag-cell')].filter((b) => b.tabIndex === 0).map((b) => b.dataset.date)).toEqual([TODAY]);
    expect(cellLabel({ date: TODAY, count: 1, points: 1 })).toBe('Tue 8 Dec 2026: 1 activity, 1 point');
    expect(longDay('2026-01-04')).toBe('Sun 4 Jan 2026');
  });

  it('tapping a square shows the date, the activities by kind and the points', () => {
    draw(createElement(ActivityGrid, { grid: DATA.grid }));
    expect(host.querySelector('[data-testid="ag-detail"]').textContent).toBe('Tap a square to see that day.');
    act(() => cell(TODAY).click());
    const detail = host.querySelector('[data-testid="ag-detail"]');
    expect(detail.getAttribute('aria-live')).toBe('polite');
    expect(detail.textContent).toContain('Tue 8 Dec 2026');
    expect(host.querySelector('[data-testid="ag-detail-total"]').textContent).toBe('3 activities, 32 points');
    const src = (s) => [...host.querySelector(`[data-testid="ag-src-${s}"]`).children].map((x) => x.textContent);
    expect(src('coding')).toEqual(['Coding: 1', '20 points']);
    expect(src('mcq')).toEqual(['Aptitude and technical MCQs: 1', '2 points']);
    expect(src('essay')).toEqual(['Essays: 1', '10 points']);
    expect(cell(TODAY).getAttribute('aria-pressed')).toBe('true');
    act(() => cell('2026-12-02').click());
    expect(host.querySelector('[data-testid="ag-detail-total"]').textContent).toBe('No activity');
  });

  it('moves with the arrow keys (a day up or down, a week left or right) and selects with Enter', () => {
    draw(createElement(ActivityGrid, { grid: DATA.grid }));
    const key = (el, k) => act(() => { el.dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true })); });
    cell(TODAY).focus();
    key(cell(TODAY), 'ArrowUp');
    expect(document.activeElement.dataset.date).toBe('2026-12-07');
    key(document.activeElement, 'ArrowLeft');
    expect(document.activeElement.dataset.date).toBe('2026-11-30');
    key(document.activeElement, 'ArrowUp'); // Monday is the top row: stays
    expect(document.activeElement.dataset.date).toBe('2026-11-30');
    key(document.activeElement, 'ArrowRight');
    key(document.activeElement, 'ArrowRight'); // no week after this one: stays
    expect(document.activeElement.dataset.date).toBe('2026-12-07');
    expect(cell('2026-12-07').tabIndex).toBe(0);
    act(() => document.activeElement.click()); // Enter / Space on a button
    expect(host.querySelector('[data-testid="ag-detail-total"]').textContent).toBe('12 activities, 140 points');
  });

  it('scrolls sideways on a phone and never on the page; PR D1: the squares are green, an empty day light grey', () => {
    const css = readFileSync(join(__dirname, '../styles/activity.css'), 'utf8');
    expect(css).toMatch(/\.ag-scroll \{[^}]*overflow-x: auto/);
    expect(css).toMatch(/\.ag \{[^}]*width: max-content/);
    expect(css).toMatch(/\.ag-cell\[data-level="1"\] \{ background: #9be9a8;/);
    expect(css).toMatch(/\.ag-cell\[data-level="2"\] \{ background: color-mix\(in srgb, #9be9a8 \d+%, #30a14e\);/);
    expect(css).toMatch(/\.ag-cell\[data-level="3"\] \{ background: color-mix\(in srgb, #9be9a8 \d+%, #30a14e\);/);
    expect(css).toMatch(/\.ag-cell\[data-level="4"\] \{ background: #30a14e;/);
    expect(css).toMatch(/\.ag-cell \{[^}]*background: #ebedf0;/); // empty: light grey
    expect(css).not.toMatch(/\.ag-cell[^{]*\{[^}]*var\(--accent\)/); // no purple left
  });
});

describe('dashboard card', () => {
  const html = (d) => { const el = document.createElement('div'); el.innerHTML = renderToStaticMarkup(createElement(MemoryRouter, null, createElement(ActivityCardView, { d }))); return el; };

  it('shows total points, this week, the activity streak, the best and the year, the grid and how points work', () => {
    const el = html(DATA);
    expect(el.querySelector('[data-testid="home-activity"]')).not.toBeNull();
    expect(el.querySelector('[data-testid="ac-total"]').textContent).toBe('1240');
    expect(el.querySelector('[data-testid="ac-week"]').textContent).toBe('172 points');
    expect(el.querySelector('[data-testid="ac-streak"]').textContent).toBe('2 days');
    expect(el.querySelector('[data-testid="ac-best"]').textContent).toBe('9 days');
    expect(el.querySelector('[data-testid="ac-year"]').textContent).toBe('186');
    expect(el.textContent).toContain('Activity streak');
    expect(el.textContent).toContain('Best activity streak');
    expect(el.textContent).not.toMatch(/Current streak|Daily streak/); // never the Daily practice streak's words
    expect(el.querySelector('[data-testid="activity-grid"]')).not.toBeNull();
    const how = el.querySelector('[data-testid="ac-how"]').textContent;
    expect(how).toContain('Easy 10, Medium 20, Hard 40');
    expect(how).toContain('Up to 300 points a day');
    expect(how).toContain('Your Daily practice streak (all 5 done) is on the Daily practice page.');
  });

  it('shows nothing until the data is there', () => {
    expect(html(null).innerHTML).toBe('');
    expect(html({ stats: DATA.stats }).innerHTML).toBe('');
  });
});

describe('Job Profile: Show my activity', () => {
  const preview = createElement(ActivityCardView, { d: DATA, title: 'My practice activity (shown on my Job Profile)', compact: true, testid: 'profile-activity' });

  it('is off by default and shows no activity until turned on', () => {
    const got = [];
    draw(createElement(ShowActivity, { on: false, onChange: (v) => got.push(v) }, preview));
    const box = host.querySelector('[data-testid="pf-show-activity"]');
    expect(box.checked).toBe(false);
    expect(box.getAttribute('role')).toBe('switch');
    expect(box.closest('label').textContent).toContain('Show my activity');
    expect(host.querySelector('[data-testid="profile-activity"]')).toBeNull();
    act(() => box.click());
    expect(got).toEqual([true]);
  });

  it('shows the grid and stats on the Job Profile while on, without the practice link', () => {
    const got = [];
    draw(createElement(ShowActivity, { on: true, onChange: (v) => got.push(v) }, preview));
    const card = host.querySelector('[data-testid="profile-activity"]');
    expect(card.querySelector('[data-testid="activity-grid"]')).not.toBeNull();
    expect(card.textContent).toContain('My practice activity (shown on my Job Profile)');
    expect(card.querySelector('a')).toBeNull();
    act(() => host.querySelector('[data-testid="pf-show-activity"]').click());
    expect(got).toEqual([false]);
  });

  it('MeProfile keeps it with the other Job Profile privacy switches', () => {
    const src = readFileSync(join(__dirname, '../pages/me/MeProfile.jsx'), 'utf8');
    const privacy = src.slice(src.indexOf('<Section id="privacy"'), src.indexOf('</Section>', src.indexOf('<Section id="privacy"')));
    expect(privacy).toContain('<ShowActivity on={!!pr.privacy.activity} onChange={(v) => setPrivacy({ activity: v })}>');
  });
});
