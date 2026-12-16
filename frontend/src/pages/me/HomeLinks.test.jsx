// PR D1: a walk over every link on the dashboard Home and in the /me menu (both roles). Each one opens a real /me page
// (a route in App.jsx), never an old address that only redirects, and with any page switched Off by Admin (Admin >
// Setup > Dashboard menu) no Home link opens that page. Home's "Interviews" and "Practise an interview" open
// /me/interviews. Fake data only.
// @vitest-environment happy-dom
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const LEVEL_STEPS = ['Confirm your email', 'Upload a resume', 'Reach an ATS score of 60', 'Turn on Ready to join', 'Pass a skill check', 'Finish the AI screening', 'Book the human check'];
const FAKE = {
  '/api/me/auto-apply/summary': { setUp: true, on: true, emails: false, today: { applied: 2, needsAnswer: 1, ready: 1, waiting: 0 }, week: { applied: 5, viewed: 2, shortlisted: 1, interviews: 1, tips: [] } },
  '/api/me/level': { level: 1, label: 'Profile ready', readyNow: false, next: LEVEL_STEPS },
  '/api/me/health': { alerts: [] },
  '/api/me/points': { stats: { total: 120, week: 30, currentStreak: 3, bestStreak: 5, activitiesYear: 40 }, grid: { weeks: [], months: [] }, cap: 50 },
  '/api/me/skill-checks': { roles: [] },
};
vi.mock('../../services/http', async (orig) => ({
  ...(await orig()),
  http: vi.fn(async (path) => {
    const p = String(path).split('?')[0];
    if (p === '/api/me/readiness') return globalThis.__ready;
    if (p in FAKE) return FAKE[p];
    throw Object.assign(new Error('offline'), { status: 0 });
  }),
}));
vi.mock('../../lib/auth', async (orig) => ({ ...(await orig()), LIVE: true, useAuth: () => ({ ready: true, user: { id: 's1', role: 'student', name: 'Asha Rao' } }) }));
vi.mock('../../lib/vettingAccess', async (orig) => ({ ...(await orig()), vettingOn: () => Promise.resolve(true) }));
vi.mock('../../lib/daily', async (orig) => ({ ...(await orig()), useDaily: () => ({ data: { done: 2, total: 5 } }) }));
const JOB = (n) => ({ id: `j${n}`, slug: `data-analyst-acme-${n}`, title: 'Data Analyst', company: { name: 'Acme Analytics' }, match: { score: 80 - n, reasons: [] }, location: 'Hyderabad' });
vi.mock('../../lib/jobBoard', async (orig) => ({ ...(await orig()), jobsForYou: () => Promise.resolve({ state: 'ok', items: [JOB(1), JOB(2), JOB(3)], saved: 2, applications: 1 }) }));

const { default: MeHome, ApplicationsBlock } = await import('./MeHome');
const { PlacementReadinessView, ReadinessDetails, NEXT_STEP, PARTS } = await import('./homeParts');
const { default: JobsForYouCard } = await import('./JobsForYouCard');
const { default: AutoSummaryCard } = await import('./AutoSummaryCard');
const { ActivityCardView } = await import('./ActivityCard');
const { default: DailyChip } = await import('./practice/DailyChip');
const { default: LevelCard } = await import('./LevelCard');
const { HomeCourseView } = await import('./courses/LessonLinks');
const { ME_NAV, meGroups } = await import('./MeLayout');
const { OffContext } = await import('./menuContext');
const { keyOfPath, navEntry } = await import('./menuNav');
const { mergeMenu, pageOff, visibleGroups } = await import('../../lib/meMenu');
const { MOVED } = await import('../../lib/movedPages');

const app = readFileSync(join(__dirname, '../../App.jsx'), 'utf8');
const meStart = app.indexOf('<Route path="/me" element={C(<MeLayout />)}>');
const meBlock = app.slice(meStart, app.indexOf('\n        </Route>', meStart));
const meRoutes = [...meBlock.matchAll(/<Route path="([^"/][^"]*)"\s+element=\{([^\n]*)\}/g)].map((m) => [m[1], m[2]]);
/** The /me route an address opens, or null; `moved`: that route only redirects (<Moved>). */
function routeOf(to) {
  const path = to.split(/[?#]/)[0].replace(/\/+$/, '');
  if (path === '/me') return { path, moved: false };
  const rest = path.replace(/^\/me\//, '');
  const hit = meRoutes.find(([r]) => new RegExp(`^${r.replace(/:[a-zA-Z]+/g, '[^/]+').replace(/\/\*$/, '(/.*)?')}$`).test(rest));
  return hit ? { path, moved: hit[1].includes('<Moved') } : null;
}

const DAY = 864e5;
const APPS = [
  { id: 'a1', title: 'Data Analyst', company: 'Acme Analytics', status: 'applied', date: Date.now() - 9 * DAY, followed: false },
  { id: 'a2', title: 'QA Engineer', company: 'Testwell', status: 'interview', date: Date.now() - 3 * DAY },
];
const READY = { overall: { score: 58, band: 'building', label: 'Building' }, skills: [{ key: 'coding', score: 70 }, { key: 'sql', score: 61 }, { key: 'aptitude', score: 40 }, { key: 'resume', score: 66 }, { key: 'interview', score: 52 }], points: { total: 120, week: 30 }, streak: { current: 3 } };

/** Every Home block, each card drawn on its own (the lazy ones too), inside an OffContext like MeLayout's. */
async function homeHtml(menu) {
  const offs = menu ? { pageOff: (k) => pageOff(menu, k), linkOff: (to) => pageOff(menu, keyOfPath(ME_NAV, to)) } : null;
  globalThis.__ready = READY;
  const parts = [
    <MeHome key="home" />,
    <ApplicationsBlock key="apps" apps={APPS} saved={[]} t={(k) => k} />,
    <ApplicationsBlock key="apps0" apps={[]} saved={[]} t={(k) => k} />,
    ...PARTS.map((weak) => (
      <PlacementReadinessView key={weak} d={{ ...READY, skills: READY.skills.map((s) => (s.key === weak ? { ...s, score: 5 } : s)) }} />
    )),
    <ReadinessDetails key="more" d={READY} sk={{ v2: true, taken: 1, best: 70, verified: [] }} />,
    <JobsForYouCard key="jobs" />, <AutoSummaryCard key="auto" />, <DailyChip key="daily" />, <LevelCard key="level" />,
    <ActivityCardView key="act" d={FAKE['/api/me/points']} />,
    // Home draws the course card only while Courses is On (MeHome), as here
    ...(menu && pageOff(menu, 'courses') ? [] : [<HomeCourseView key="course0" done={{}} />]),
  ];
  const host = document.createElement('div');
  document.body.appendChild(host);
  const root = createRoot(host);
  await act(async () => {
    root.render(<MemoryRouter initialEntries={['/me']}><OffContext.Provider value={offs}>{parts}</OffContext.Provider></MemoryRouter>);
  });
  await act(async () => { await new Promise((r) => setTimeout(r, 20)); });
  const html = host.innerHTML;
  act(() => root.unmount());
  host.remove();
  return html;
}
const hrefs = (html) => [...new Set([...html.matchAll(/href="([^"]+)"/g)].map((m) => m[1].replace(/&amp;/g, '&')))];
const meLinks = (html) => hrefs(html).filter((h) => h.startsWith('/me'));

const menuLinks = () => [true, false].flatMap((student) => {
  const menu = mergeMenu(meGroups(student), null, null, {});
  return visibleGroups(menu).flatMap(([, keys]) => keys).map((k) => navEntry(menu, ME_NAV, k)?.to).filter(Boolean);
});

describe('every Home and menu link opens a real page', () => {
  it('Home: each /me link is a real route, not an old address that redirects', async () => {
    const links = meLinks(await homeHtml(null));
    expect(links.length).toBeGreaterThan(10);
    // every block drew its links (the cards loaded their fake data)
    expect(links).toEqual(expect.arrayContaining(['/me/practice/daily', '/me/find-jobs/data-analyst-acme-1', '/me/find-jobs?sort=match', '/me/auto-apply/v2', '/me/verification', '/me/interviews', '/me/jobs', '/me/progress']));
    expect(links.some((l) => l.startsWith('/me/courses/'))).toBe(true);
    for (const to of links) {
      const r = routeOf(to);
      expect(r, to).toBeTruthy();
      expect(r.moved, `${to} only redirects`).toBe(false);
      expect(MOVED[r.path], to).toBeUndefined();
    }
  });

  it('the menu: each item (students and job seekers) is a real route, not a redirect', () => {
    const links = menuLinks();
    expect(links.length).toBeGreaterThanOrEqual(26);
    for (const to of links) {
      const r = routeOf(to);
      expect(r, to).toBeTruthy();
      expect(r.moved, `${to} only redirects`).toBe(false);
    }
  });

  it('the readiness next steps open real pages; Interviews and Practise an interview open /me/interviews', async () => {
    for (const to of Object.values(NEXT_STEP)) expect(routeOf(to)?.moved, to).toBe(false);
    expect(NEXT_STEP.interview).toBe('/me/interviews');
    const host = document.createElement('div');
    const html = await homeHtml(null);
    host.innerHTML = html;
    const go = [...host.querySelectorAll('[data-testid="home-interviews-go"]')];
    expect(go.map((a) => a.textContent)).toEqual(expect.arrayContaining(['Prepare for your interviews', 'Practise an interview']));
    for (const a of go) expect(a.getAttribute('href')).toBe('/me/interviews');
    const toInterview = [...host.querySelectorAll('a')].filter((a) => /interview/i.test(a.textContent));
    expect(toInterview.length).toBeGreaterThan(0);
    for (const a of toInterview) expect(a.getAttribute('href'), a.textContent).toBe('/me/interviews');
  });
});

describe('no Home link opens a page Admin switched Off', () => {
  const keys = [...new Set(ME_NAV.map(([k]) => k))].filter((k) => k !== 'home');
  it.each(keys)('%s Off', async (k) => {
    const menu = { offPages: [k] };
    const bad = meLinks(await homeHtml(menu)).filter((to) => pageOff(menu, keyOfPath(ME_NAV, to)));
    expect(bad).toEqual([]);
  });

  it('Admin’s Off reaches Home through the real menu (mergeMenu)', async () => {
    const menu = mergeMenu(meGroups(true), null, { groups: [], hidden: ['findjobs', 'auto', 'courses'] }, {});
    expect(pageOff(menu, 'findjobs')).toBe(true);
    const html = await homeHtml(menu);
    expect(html).not.toContain('data-testid="home-auto-apply"');
    expect(meLinks(html).filter((to) => to.startsWith('/me/find-jobs') || to.startsWith('/me/auto-apply'))).toEqual([]);
  });
});
