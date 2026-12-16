// Admin -> Demo college (D3): the status and the two Open demo buttons, the student picker, Reset, and the 10-minute
// demo script (timings add up to 10 minutes, every step opens the demo, prices come from the plans, never made up).
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { NAV, NAV_GROUPS } from './common';

const http = vi.fn(async () => ({ path: '/me' }));
vi.mock('../../../services/http', async (orig) => ({ ...(await orig()), http: (...a) => http(...a) }));

const { DemoCollegeView, DemoScriptView, SCRIPT_STEPS, planPrice, studentLabel, timeline } = await import('./DemoCollege');
const { openDemo, bannerText, isDemoPath } = await import('../../../lib/adminViews');

const plans = [
  { id: 'free', name: 'Free', blurb: 'Try Nm7 with one batch.', price: 0, periodDays: null, periodMonths: null },
  { id: 'drive', name: 'Drive', blurb: 'One placement drive or event.', price: 499900, periodDays: 60, periodMonths: null },
  { id: 'campus', name: 'Campus', blurb: 'A whole year of batches and drives.', price: 2499900, periodDays: null, periodMonths: 12 },
];
const students = [
  { id: 'demo-u-cse-001', name: 'Aarav Reddy', dept: 'CSE', overall: 76, band: 'ready', featured: true },
  { id: 'demo-u-ece-002', name: 'Kavya Nair', dept: 'ECE', overall: null, band: 'no_data', featured: false },
];
const d = {
  exists: true, name: 'Demo College', orgId: 'demo-engineering-college', featuredId: 'demo-u-cse-001', resetAt: 1765000000000,
  counts: { students: 30, groups: 2, testTaken: 26 }, students, plans,
  test: { id: 'demo-test-tcs-nqt', name: 'TCS NQT-style mock (demo)' }, drive: { id: 'demo-hiring-drive', company: 'Brightleaf Software (demo)' },
};
const html = (el) => renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);

describe('Admin -> Demo college', () => {
  it('is in the admin menu under Colleges', () => {
    expect(NAV.find(([, to]) => to === '/admin/demo-college')).toEqual(expect.arrayContaining(['organizations', '/admin/demo-college', 'Demo college']));
    expect(NAV_GROUPS.find(([g]) => g === 'Colleges')[1]).toContain('/admin/demo-college');
  });
  it('shows the demo, both Open demo buttons, Reset and the script link', () => {
    const out = html(<DemoCollegeView d={d} busy={false} onReset={() => {}} onOpen={() => {}} />);
    expect(out).toContain('30 made-up students in 2 batches (CSE 2027 and ECE 2027)');
    expect(out).toContain('TCS NQT-style mock (demo): 26 took it');
    expect(out).toContain('hiring drive with Brightleaf Software (demo)');
    expect(out).toContain('Open demo (college view)');
    expect(out).toContain('Open demo (student view)');
    expect(out).toContain('Reset demo data');
    expect(out).toContain('href="/admin/demo-college/script"');
    expect(out).toContain('left out of every real number and report');
    expect(out).toContain('Aarav Reddy is the student the demo script follows.');
  });
  it('lists the students with their readiness, the featured one marked', () => {
    expect(studentLabel(students[0])).toBe('Aarav Reddy · CSE · 76 (Placement ready) · featured in the script');
    expect(studentLabel(students[1])).toBe('Kavya Nair · ECE · Not enough data yet');
  });
  it('says when the demo is not made yet', () => {
    const out = html(<DemoCollegeView d={{ ...d, exists: false, students: [] }} busy={false} onReset={() => {}} onOpen={() => {}} />);
    expect(out).toContain('Not made yet');
    expect(out).not.toContain('dc-student');
  });
  it('opens the demo through the admin views endpoint and lands on the page asked for', async () => {
    const assign = vi.fn();
    vi.stubGlobal('window', { location: { assign } });
    await openDemo('student', 'demo-u-ece-002', '/me/practice');
    expect(http).toHaveBeenCalledWith('/api/admin/views/demo', { method: 'POST', body: { view: 'student', userId: 'demo-u-ece-002' } });
    expect(assign).toHaveBeenCalledWith('/me/practice');
    await openDemo('college');
    expect(http).toHaveBeenLastCalledWith('/api/admin/views/demo', { method: 'POST', body: { view: 'college' } });
    expect(assign).toHaveBeenLastCalledWith('/me');
    vi.unstubAllGlobals();
  });
});

describe('demo script', () => {
  it('takes 10 minutes, step by step', () => {
    const { starts, total } = timeline();
    expect(total).toBe(10);
    expect(starts[0]).toBe('0:00');
    expect(starts).toEqual(['0:00', '1:00', '2:30', '4:00', '6:30', '7:30', '8:30', '9:15']);
  });
  it('covers the dashboard, departments, at-risk, a student journey, Test hall, reports and price', () => {
    expect(SCRIPT_STEPS.map((s) => s.key)).toEqual(['dashboard', 'departments', 'atrisk', 'journey', 'testhall', 'drive', 'reports', 'price']);
    const journey = SCRIPT_STEPS.find((s) => s.key === 'journey');
    expect(journey.stops.map(([, to]) => to)).toEqual(['/me/courses/sql', '/me/practice', '/me/practice/leaderboard', '/me']);
    // every college step opens inside the demo college only
    for (const s of SCRIPT_STEPS.filter((x) => x.view === 'college')) expect(isDemoPath(s.to)).toBe(true);
  });
  it('shows each step with a way to open it and the real plan prices', () => {
    const out = html(<DemoScriptView d={d} busy={false} onOpen={() => {}} />);
    for (const s of SCRIPT_STEPS) expect(out).toContain(`data-testid="ds-step-${s.key}"`);
    expect(out).toContain('Open in college view');
    expect(out).toContain('Aarav Reddy: Follow the featured student');
    expect(out).toContain('Campus</strong>: ₹24,999 for a year (plus GST)');
    expect(out).toContain('Drive</strong>: ₹4,999 for 60 days (plus GST)');
    expect(out).toContain('href="/admin/plans"');
    expect(out).toContain('href="/for-orgs"');
  });
  it('words a plan price from the plan, never made up', () => {
    expect(planPrice(plans[0])).toBe('Free');
    expect(planPrice({ price: null })).toBe('Price set per college');
  });
});

describe('Demo data banner', () => {
  it('words demo views and knows the demo college pages', () => {
    expect(bannerText({ mode: 'demo', role: 'college', label: 'College', readOnly: true, demo: true })).toBe('Demo data: you are viewing Demo College as its coordinator (read-only)');
    // Switch to -> College view (the demo coordinator, admin preview): the usual words, with the Demo data tag on the banner
    expect(bannerText({ mode: 'persona', role: 'college', label: 'College', readOnly: false, demo: true })).toBe('You are viewing as College (admin preview)');
    expect(isDemoPath('/org/demo-engineering-college/test-hall')).toBe(true);
    expect(isDemoPath('/org/demo-engineering-college')).toBe(true);
    expect(isDemoPath('/org/real-college/dashboard')).toBe(false);
    expect(isDemoPath('/org/demo-engineering-college-2')).toBe(false);
  });
});
