// @vitest-environment happy-dom
// Plans from my college (Plan C, C3) on the student's side: "My readiness" on Home shows an assigned 14-day plan (who
// assigned it, progress, today's task and Daily practice, all 14 days), and Daily practice shows today's task. Every
// link is an nm7 page. Fake data only.
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { PlanList, PlanTodayView, dayText } from './MyPlans';
import { ReadinessView } from './ReadinessCard';
import { rt } from './readinessStrings';

const task = (id, title, path, done = false) => ({ id, skill: 'sql', type: 'lesson', title, path, done });
const PLAN = {
  id: 'p1', kind: 'catchup', title: '14-day catch-up plan: SQL and Coding', from: 'JNTU Anantapur',
  skills: [{ key: 'sql', name: 'SQL' }, { key: 'coding', name: 'Coding' }], start: '2026-12-08', end: '2026-12-21',
  status: 'active', pct: 14, tasks: { done: 2, total: 14 }, daily: { done: 2, total: 14 }, day: 3, dailyPath: '/me/practice/daily',
  days: Array.from({ length: 14 }, (_, i) => ({
    n: i + 1, day: `2026-12-${String(8 + i).padStart(2, '0')}`, dailyDone: i < 2,
    tasks: [i % 2 ? task(`t${i + 1}`, `Coding problem ${i + 1}`, `/me/practice/coding/basics-e${i + 1}`, i < 2) : task(`t${i + 1}`, `SQL course: lesson 1.${i + 1}`, `/me/courses/sql/sql-1-${i + 1}`, i < 2)],
  })),
};
const wrap = (el) => {
  const div = document.createElement('div');
  div.innerHTML = renderToStaticMarkup(createElement(MemoryRouter, null, el));
  return div;
};
const READINESS = {
  skills: ['aptitude', 'coding', 'sql', 'resume', 'interview'].map((key) => ({ key, name: key, score: 50, band: 'building', label: 'Building up' })),
  overall: { score: 50, band: 'building', label: 'Building up' }, points: { total: 10, week: 5 }, streak: { current: 1 }, sources: [],
  sharing: { shared: true, colleges: ['JNTU Anantapur'] }, today: '2026-12-10', plans: [PLAN],
};

describe('plans from my college', () => {
  it('My readiness on Home shows the assigned plan with progress and today', () => {
    const div = wrap(createElement(ReadinessView, { d: READINESS }));
    const plan = div.querySelector('[data-testid="rd-plan-p1"]');
    expect(plan.textContent).toContain('14-day catch-up plan: SQL and Coding');
    expect(plan.textContent).toContain('From JNTU Anantapur');
    expect(plan.textContent).toContain('Day 3 of 14');
    expect(plan.textContent).toContain('14% done: 2 of 14 tasks, Daily practice on 2 days');
    const today = plan.querySelector('[data-testid="rd-plan-today"]');
    const links = [...today.querySelectorAll('a')].map((a) => [a.textContent, a.getAttribute('href')]);
    expect(links).toEqual([['SQL course: lesson 1.3', '/me/courses/sql/sql-1-3'], ['Finish today’s Daily practice set', '/me/practice/daily']]);
    expect(plan.querySelectorAll('details li.rd-task').length).toBe(14);
    for (const a of plan.querySelectorAll('a')) expect(a.getAttribute('href').startsWith('/')).toBe(true);
    expect(plan.querySelectorAll('[data-done="yes"]').length).toBeGreaterThan(0);
    expect(div.textContent).not.toContain('Nothing assigned yet');
  });

  it('no plan: the placeholder line; a finished plan says so and has no today', () => {
    expect(wrap(createElement(ReadinessView, { d: { ...READINESS, plans: [] } })).textContent).toContain('Nothing assigned yet');
    const done = wrap(createElement(PlanList, { plans: [{ ...PLAN, status: 'finished' }], today: '2026-12-25' }));
    expect(done.textContent).toContain('Finished');
    expect(done.querySelector('[data-testid="rd-plan-today"]')).toBeNull();
    expect(dayText(rt(), { status: 'active', day: 20 })).toBe('Day 14 of 14');
  });

  it('Daily practice shows today’s task from the plan', () => {
    const d = { today: '2026-12-10', plans: [PLAN], todayTasks: [{ planId: 'p1', title: PLAN.title, from: 'JNTU Anantapur', ...PLAN.days[2] }] };
    const div = wrap(createElement(PlanTodayView, { d }));
    expect(div.querySelector('[data-testid="dp-plan"]').textContent).toContain('Today in your plan from your college');
    expect(div.textContent).toContain('Day 3');
    expect(div.querySelector('a').getAttribute('href')).toBe('/me/courses/sql/sql-1-3');
    expect(div.textContent).toContain('part of your plan too');
    expect(wrap(createElement(PlanTodayView, { d: { todayTasks: [] } })).textContent).toBe('');
  });
});
