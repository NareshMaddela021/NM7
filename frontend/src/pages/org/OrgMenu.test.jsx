// @vitest-environment happy-dom
// Plan DEMO-READY (D2), the college area: it opens on Dashboard (not My groups); the menu comes in five groups
// (Overview, Practice & tests, Placements, Reports, More) with the same plan, role and department rules as before;
// "Code playground: practice sets" stays in the college area; every page has its one line "what this page is for"
// (English, Telugu and Hindi); old addresses still work; the new Reports and Company prep packs pages follow the
// page address filters; the "Set up your college" card goes away once done. Fake data only.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { readFileSync } from 'node:fs';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
let orgAnswer;
vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return { ...real, API_BASE: '', http: (path, opts = {}) => { calls.push([path, opts.method || 'GET']); return answer(path); } };
});
vi.mock('../../components/Header', () => ({ default: () => null }));
vi.mock('../newhome/ParticleStage', () => ({ Still: () => null }));

const { orgMenu, playgroundPath, currentEntry, aboutKey, indexTarget, hasReadiness } = await import('./orgMenu');
const { OM_STRINGS, om } = await import('./orgMenuStrings');
const { PortalLayout, PortalIndex, PortalReports, PortalPrepPacks } = await import('./Portal');
const { FilterBar } = await import('./CollegePages');
const { doneAndQuiet } = await import('../me/TeamChecklist');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const ALL = { drives: true, offers: true, kiosk: true, recruiterLinks: true, alumni: true, facultyReview: true, branding: true, practiceInsights: true };
const owner = (over = {}) => ({ name: 'Sample Engineering College', type: 'college', typeName: 'College', role: 'owner', isOwner: true, canManage: true, departments: null, perms: null, features: ALL, groupList: [{ id: 'g1', name: 'CSE 2027' }], billing: { planName: 'Campus' }, ...over });
const coordinator = (over = {}) => owner({ role: 'coordinator', isOwner: false, perms: { readiness: true, plans: true, tests: true, drives: true, billing: false }, ...over });
const paths = (menu) => menu.map((g) => [g.key, g.items.map(([to]) => to)]);

function answer(path) {
  if (path === '/api/org/o1') return Promise.resolve(orgAnswer);
  if (path.includes('/readiness/dashboard')) return Promise.resolve({ options: { batches: [2027], departments: ['CSE', 'ECE'] } });
  if (path.includes('/readiness/reports')) {
    return Promise.resolve({ today: '2026-12-10', can: { pdf: true, csv: true, stats: true }, weekly: { eligible: false }, stats: { students: 3, seats: 0, active: 2, activePct: 67, ready: 1, readyPct: 33, bands: [], departments: [], activities: { recent: 1, year: 2, days: 3, plans: 0, sprints: 0 } } });
  }
  if (path.endsWith('/sprints')) return Promise.resolve({ canManage: true, sprints: [], packs: [{ id: 'tcs', name: 'TCS NQT', role: 'Fresher' }], rules: {} });
  return Promise.resolve({});
}

describe('the college menu', () => {
  it('an Owner with every feature: five groups in the agreed order', () => {
    expect(paths(orgMenu(owner()))).toEqual([
      ['overview', ['/dashboard', '/students']],
      ['practice', ['/student-practice', '/test-hall', '/prep-packs']],
      ['placements', ['/drives', '/offers', '/resumes', '/recruiters']],
      ['reports', ['/reports', '/activity']],
      ['more', ['/team', '/branding', '/billing', '/kiosks', '/alumni', '/reviewers']],
    ]);
    const t = om();
    expect(orgMenu(owner()).flatMap((g) => g.items).map(([, k]) => t(`om.${k}`))).toEqual([
      'Dashboard', 'Students & groups', 'Student practice', 'Test hall', 'Company prep packs', 'Drives', 'Offers', 'Shared resumes',
      'Recruiter links', 'Reports', 'Activity', 'Team & coordinators', 'Branding', 'Billing', 'Kiosks', 'Alumni', 'Reviewers',
    ]);
  });

  it('a plan without the extras: only what it includes, and Billing for the Owner', () => {
    expect(paths(orgMenu(owner({ features: {} })))).toEqual([
      ['overview', ['/dashboard', '/students']],
      ['practice', ['/test-hall', '/prep-packs']],
      ['placements', ['/resumes']],
      ['reports', ['/reports', '/activity']],
      ['more', ['/team', '/billing']],
    ]);
  });

  it('a coordinator: no Team; Billing only with the billing switch (as Plan and seats); no drives without that switch', () => {
    const items = (h) => orgMenu(h).flatMap((g) => g.items);
    expect(items(coordinator()).map(([to]) => to)).not.toContain('/team');
    expect(items(coordinator()).map(([to]) => to)).not.toContain('/billing');
    expect(items(coordinator({ perms: { readiness: true, drives: true, billing: true } })).find(([to]) => to === '/billing')[1]).toBe('planSeats');
    expect(items(coordinator({ perms: { readiness: true, drives: false } })).map(([to]) => to)).not.toContain('/drives');
  });

  it('a department coordinator: only the department-aware pages (no Students & groups, Shared resumes or Activity)', () => {
    const dept = coordinator({ departments: ['ECE'] });
    expect(paths(orgMenu(dept))).toEqual([
      ['overview', ['/dashboard']],
      ['practice', ['/test-hall', '/prep-packs']],
      ['placements', ['/drives']],
      ['reports', ['/reports']],
    ]);
    expect(playgroundPath(dept, 'o1')).toBe('/playground');
  });

  it('a viewer: no Student practice, no Team, no Billing', () => {
    const viewer = owner({ role: 'viewer', isOwner: false, canManage: false, perms: null });
    const to = orgMenu(viewer).flatMap((g) => g.items).map(([p]) => p);
    expect(to).not.toContain('/student-practice');
    expect(to).not.toContain('/team');
    expect(to).not.toContain('/billing');
    expect(to).toContain('/dashboard');
  });

  it('readiness switched off, or not a college: no Reports page and no Company prep packs; Activity stays', () => {
    const off = coordinator({ perms: { readiness: false } });
    expect(hasReadiness(off)).toBe(false);
    expect(paths(orgMenu(off)).find(([k]) => k === 'reports')[1]).toEqual(['/activity']);
    const fair = owner({ type: 'job_fair', features: {} });
    expect(paths(orgMenu(fair))).toEqual([['overview', ['/dashboard', '/students']], ['placements', ['/resumes']], ['reports', ['/activity']], ['more', ['/team', '/billing']]]);
    expect(playgroundPath(fair, 'o1')).toBe('/playground');
  });

  it('Code playground: practice sets stays in the college area', () => {
    expect(playgroundPath(owner(), 'o1')).toBe('/org/o1/practice');
    expect(playgroundPath(owner({ features: {} }), 'o1')).toBe('/org/o1/practice');
  });

  it('the page a path belongs to, and its one line', () => {
    const menu = orgMenu(owner());
    expect(currentEntry(menu, '/groups/g1')[0]).toBe('/students');
    expect(currentEntry(menu, '/invite-students')[0]).toBe('/students');
    expect(currentEntry(menu, '/practice')[1]).toBe('playground');
    expect(currentEntry(menu, '/reports')[0]).toBe('/reports');
    expect(aboutKey('/groups/g1', currentEntry(menu, '/groups/g1'))).toBe('om.a.group');
    expect(aboutKey('/reports', currentEntry(menu, '/reports'))).toBe('om.a.reports');
  });

  it('every page has its one line, and every string is in English, Telugu and Hindi', () => {
    const keys = [...orgMenu(owner()).flatMap((g) => g.items.map(([, k]) => k)), 'planSeats', 'playground'];
    for (const k of keys) {
      expect(OM_STRINGS.en[`om.${k}`], k).toBeTruthy();
      expect(OM_STRINGS.en[`om.a.${k}`], k).toBeTruthy();
    }
    expect(Object.keys(OM_STRINGS.te).sort()).toEqual(Object.keys(OM_STRINGS.en).sort());
    expect(Object.keys(OM_STRINGS.hi).sort()).toEqual(Object.keys(OM_STRINGS.en).sort());
    expect(om('te')('om.g.overview')).not.toBe(om('en')('om.g.overview'));
  });

  it('old addresses: /org/<id> opens Dashboard; a link to a part of My groups opens Students & groups there', () => {
    expect(indexTarget('o1')).toBe('/org/o1/dashboard');
    expect(indexTarget('o1', '#og-new')).toBe('/org/o1/students#og-new');
    expect(indexTarget('o1', '#og-groups')).toBe('/org/o1/students#og-groups');
    expect(indexTarget('o1', '#other')).toBe('/org/o1/dashboard');
  });

  it('the "Set up your college" card: on Dashboard only, and gone once done (renewals still show)', () => {
    expect(doneAndQuiet({ complete: true, renewals: [] })).toBe(true);
    expect(doneAndQuiet({ complete: true, renewals: [{ id: 'r' }] })).toBe(false);
    expect(doneAndQuiet({ complete: false })).toBe(false);
    expect(doneAndQuiet(null)).toBe(false);
    const src = readFileSync(`${process.cwd()}/src/pages/org/Portal.jsx`, 'utf8');
    expect(src).toMatch(/sub === '\/dashboard' && <Suspense fallback=\{null\}><TeamChecklist kind="college" id=\{orgId\} hideWhenDone \/>/);
  });
});

let root; let host;
beforeEach(() => { calls.length = 0; orgAnswer = owner(); host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });
const flush = async () => { for (let i = 0; i < 8; i += 1) await act(async () => { await Promise.resolve(); }); };
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const Where = () => { const l = useLocation(); return createElement('span', { 'data-testid': 'where' }, `${l.pathname}${l.search}${l.hash}`); };
const page = (name) => createElement('div', { 'data-testid': `page-${name}` });

async function open(url) {
  const routes = createElement(Route, { path: '/org/:orgId', element: createElement(PortalLayout) },
    createElement(Route, { index: true, element: createElement(PortalIndex) }),
    createElement(Route, { path: 'dashboard', element: page('dashboard') }),
    createElement(Route, { path: 'students', element: page('students') }),
    createElement(Route, { path: 'groups/:groupId', element: page('group') }),
    createElement(Route, { path: 'reports', element: createElement(PortalReports) }),
    createElement(Route, { path: 'prep-packs', element: createElement(PortalPrepPacks) }),
    createElement(Route, { path: 'activity', element: page('activity') }));
  await act(async () => root.render(createElement(MemoryRouter, { initialEntries: [url] }, createElement(Where), createElement(Routes, null, routes))));
  await flush();
}

describe('the college area', () => {
  it('opens on Dashboard, with the group titles, the page title and its one line', async () => {
    await open('/org/o1');
    expect($('where').textContent).toBe('/org/o1/dashboard');
    expect($('page-dashboard')).not.toBeNull();
    expect([...host.querySelectorAll('.og-nav-title')].map((e) => e.textContent)).toEqual(['Overview', 'Practice & tests', 'Placements', 'Reports', 'More']);
    expect($('og-title').textContent).toBe('Dashboard');
    expect($('og-about').textContent).toBe(om()('om.a.dashboard'));
    expect($('og-link-dashboard').getAttribute('aria-current')).toBe('page');
    expect(host.querySelectorAll('.og-link.on')).toHaveLength(1);
    expect($('og-playground').getAttribute('href')).toBe('/org/o1/practice');
    expect(host.textContent).not.toContain('My groups');
  });

  it('an old setup link to New group opens Students & groups; a group page lights Students & groups', async () => {
    await open('/org/o1#og-new');
    expect($('where').textContent).toBe('/org/o1/students#og-new');
    expect($('og-title').textContent).toBe('Students & groups');
    act(() => root.unmount()); root = createRoot(host);
    await open('/org/o1/groups/g1');
    expect($('og-link-students').className).toContain('on');
    expect($('og-about').textContent).toBe(om()('om.a.group'));
  });

  it('Reports: the exports for the page address filters, with the group, batch and department pickers', async () => {
    await open('/org/o1/reports?dept=CSE');
    expect($('og-title').textContent).toBe('Reports');
    expect($('cp-filters')).not.toBeNull();
    expect($('cp-dept').value).toBe('CSE');
    expect($('rp-pdf')).not.toBeNull();
    expect(calls.map((c) => c[0])).toContain('/api/org/o1/readiness/reports?dept=CSE');
  });

  it('Company prep packs: the drive prep sprints with the packs list open', async () => {
    await open('/org/o1/prep-packs');
    expect($('og-title').textContent).toBe('Company prep packs');
    expect($('sp-packs').open).toBe(true);
    expect($('sp-pack-tcs')).not.toBeNull();
  });

  it('a department coordinator: no Students & groups in the menu, and Reports is theirs', async () => {
    orgAnswer = coordinator({ departments: ['ECE'] });
    await open('/org/o1/reports');
    expect($('og-link-students')).toBeNull();
    expect($('og-link-reports')).not.toBeNull();
    expect($('og-playground').getAttribute('href')).toBe('/playground');
  });

  it('a page outside what the plan includes goes to a page that is', async () => {
    orgAnswer = owner({ type: 'job_fair' });
    await open('/org/o1/reports');
    expect($('where').textContent).toBe('/org/o1/activity');
  });

  it('the filter bar lists the groups and clears every filter', async () => {
    const seen = [];
    await act(async () => root.render(createElement(FilterBar, { filters: { group: 'g1', batch: '2027', dept: 'cse' }, groups: [{ id: 'g1', name: 'CSE 2027' }], options: { batches: [2027], departments: ['CSE'] }, onChange: (c) => seen.push(c) })));
    expect($('cp-dept').value).toBe('CSE');
    await act(async () => $('cp-clear').click());
    expect(seen).toEqual([{ group: '', batch: '', dept: '' }]);
  });
});
