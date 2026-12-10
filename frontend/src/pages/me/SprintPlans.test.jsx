// @vitest-environment happy-dom
// My drive prep sprints (Plan C, C4): on Home (the plans area of My readiness) and in Daily practice, today's task
// with its Nm7 practice link (or Done today), progress, past tasks to catch up on, the next milestone, a plan that
// hasn't started yet, and nothing when I have no sprint. Fake data only.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

let mine = { today: '2026-12-13', sprints: [] };
const calls = [];
vi.mock('../../lib/auth', async () => ({ ...(await vi.importActual('../../lib/auth')), LIVE: true }));
vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return { ...real, http: (path) => { calls.push(path); return Promise.resolve(mine); } };
});

const { SprintCard, SprintPlansView, SprintToday } = await import('./SprintPlans');
const { ReadinessView } = await import('./ReadinessCard');
const { DailyView } = await import('./practice/DailyHome');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const plan = Array.from({ length: 30 }, (_, i) => ({ day: i + 1, date: `2026-12-${String(10 + i).padStart(2, '0')}`, kind: i % 2 ? 'aptitude' : 'course', title: i % 2 ? 'Aptitude practice: 10 questions on one topic' : 'Aptitude course: the next lesson', link: i % 2 ? '/me/practice/aptitude' : '/me/courses/aptitude', minutes: 20, milestone: null, done: i < 2 }));
const sprint = (over = {}) => ({
  id: 's1', kind: 'sprint', company: 'TCS', college: 'JNTU Anantapur', driveDate: '2027-01-09', start: '2026-12-10', end: '2027-01-08',
  days: 30, status: 'running', dayOf: 4, progress: { pct: 7, done: 2, total: 30, due: 3, overdue: 1, behind: false },
  today: { day: 4, date: '2026-12-13', kind: 'aptitude', title: 'Aptitude practice: 10 questions on one topic', link: '/me/practice/aptitude', minutes: 20, milestone: null, done: false },
  nextMilestone: { day: 7, date: '2026-12-16', step: 'aptitude', n: 1, title: 'Aptitude basics' }, milestones: [], mock: { id: 'tcs-nqt', name: 'TCS NQT-style test' }, plan, ...over,
});
const draw = (el) => renderToStaticMarkup(createElement(MemoryRouter, null, el));
const text = (html) => html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');

let root; let host;
beforeEach(() => { calls.length = 0; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });
const flush = async () => { for (let i = 0; i < 5; i += 1) await act(async () => { await Promise.resolve(); }); };

describe('my sprint card', () => {
  it('today’s task links to its Nm7 practice page, with progress and the next milestone', () => {
    const html = draw(createElement(SprintCard, { p: sprint() }));
    const words = text(html);
    expect(words).toContain('TCS drive prep');
    expect(words).toContain('From JNTU Anantapur');
    expect(words).toContain('Aptitude practice: 10 questions on one topic');
    expect(html).toContain('href="/me/practice/aptitude"');
    expect(words).toContain('7% of the plan done (2 of 30 tasks)');
    expect(words).toContain('Next milestone: Aptitude basics');
    expect(html).not.toContain('sp-mine-behind'); // one missed task is not behind
    expect(html).not.toMatch(/href="https?:/); // never an outside site
  });

  it('done today, behind, and a plan that starts later', () => {
    const done = draw(createElement(SprintCard, { p: sprint({ today: { ...sprint().today, done: true } }) }));
    expect(done).toContain('sp-mine-done'); expect(done).not.toContain('sp-mine-go');
    const behind = text(draw(createElement(SprintCard, { p: sprint({ progress: { pct: 0, done: 0, total: 30, due: 3, overdue: 3, behind: true } }) })));
    expect(behind).toContain('You have 3 past tasks to catch up on');
    const later = draw(createElement(SprintCard, { p: sprint({ status: 'upcoming', today: null, start: '2026-12-20' }) }));
    expect(text(later)).toContain('Your plan starts on');
    expect(later).not.toContain('sp-mine-today');
  });

  it('only sprints among the plans; nothing without one', () => {
    expect(draw(createElement(SprintPlansView, { plans: [] }))).toBe('');
    expect(draw(createElement(SprintPlansView, { plans: [{ id: 'c1', kind: 'catchup' }] }))).toBe('');
    expect(draw(createElement(SprintPlansView, { plans: [sprint()] }))).toContain('sp-mine-s1');
  });
});

describe('on Home and in Daily practice', () => {
  it('Home: the My readiness plans area shows the sprint', () => {
    const skill = (key) => ({ key, name: key, score: 50, band: 'building', label: 'Building up' });
    const d = { skills: ['aptitude', 'coding', 'sql', 'resume', 'interview'].map(skill), overall: { score: 50, band: 'building', label: 'Building up' }, points: { total: 1, week: 1 }, streak: { current: 1 }, sources: [], sharing: { shared: true, colleges: ['JNTU Anantapur'] }, plans: [sprint()] };
    const html = draw(createElement(ReadinessView, { d }));
    expect(html).toContain('data-testid="rd-plans"');
    expect(html).toContain('sp-mine-s1');
    expect(text(html)).not.toContain('Nothing assigned yet');
    expect(text(draw(createElement(ReadinessView, { d: { ...d, plans: [] } })))).toContain('Nothing assigned yet');
  });

  it('Daily practice: today’s sprint task under the set, nothing without a sprint', async () => {
    const day = { day: '2026-12-13', items: [], done: 0, total: 5, streak: { current: 0, best: 0 }, calendar: [] };
    mine = { today: '2026-12-13', sprints: [sprint()] };
    await act(async () => root.render(createElement(MemoryRouter, null, createElement(DailyView, { d: day }))));
    await flush();
    expect(calls).toContain('/api/me/sprints');
    const box = host.querySelector('[data-testid="dp-sprints"]');
    expect(box).not.toBeNull();
    expect(box.textContent).toContain('Aptitude practice: 10 questions on one topic');
    expect(box.querySelector('[data-testid="sp-mine-plan"]')).toBeNull(); // the short card in Daily practice
    act(() => root.unmount());
    root = createRoot(host);
    mine = { today: '2026-12-13', sprints: [] };
    await act(async () => root.render(createElement(MemoryRouter, null, createElement(SprintToday))));
    await flush();
    expect(host.querySelector('[data-testid="dp-sprints"]')).toBeNull();
  });
});
