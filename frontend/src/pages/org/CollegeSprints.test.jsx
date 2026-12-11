// @vitest-environment happy-dom
// Drive prep sprints on the college Dashboard (Plan C, C4): the list (assigned, average progress, next milestone,
// behind, the drive day link), the empty states for staff who manage and viewers, one sprint's student list (exactly
// the students the server sends: only those who share), the new-sprint form (preset or custom company, the
// Dashboard's group / batch / department, the plan preview) and the section on Org > Dashboard. Fake data only.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
const over = { list: {} }; // extra fields of the list answer for one test
vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return { ...real, API_BASE: '', http: (path, opts = {}) => { calls.push([path, opts.method || 'GET', opts.body]); return Promise.resolve(answer(path, opts)); } };
});

const { SprintsView, SprintDetail, SprintForm, statusText, audienceText, driveHref, default: CollegeSprints } = await import('./CollegeSprints');
const { st, SP_STRINGS } = await import('./collegeSprintStrings');
const { default: Placement } = await import('./Placement');
const { default: Drives } = await import('./Drives');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const t = st();
const RULES = { maxDays: 30, minDays: 7, maxAhead: 365, behindAfter: 2, companies: ['TCS', 'Infosys', 'Wipro', 'Accenture', 'Cognizant', 'Capgemini'], steps: [] };
const MS = [
  { day: 7, date: '2026-12-16', step: 'aptitude', n: 1, title: 'Aptitude basics' },
  { day: 15, date: '2026-12-24', step: 'coding', n: 2, title: 'Coding and SQL' },
  { day: 22, date: '2026-12-31', step: 'mock', n: 3, title: 'Mock test' },
  { day: 30, date: '2027-01-08', step: 'interview', n: 4, title: 'Interview and resume' },
];
const sprint = (over = {}) => ({
  id: 's1', kind: 'sprint', company: 'TCS', driveDate: '2027-01-09', start: '2026-12-10', end: '2027-01-08', days: 30,
  status: 'running', dayOf: 4, mock: { id: 'tcs-nqt', name: 'TCS NQT-style test' }, group: null, groups: ['B.Tech 2026', 'B.Tech 2027'],
  batch: 2026, dept: 'CSE', assigned: 42, avgProgress: 37, behind: 6, nextMilestone: MS[0], drive: { id: 'd9', name: 'January drive', date: '2027-01-09' },
  drivesOn: true, createdAt: null, ...over,
});
const list = (over = {}) => ({ today: '2026-12-13', sprints: [sprint(), sprint({ id: 's2', company: 'Zoho', status: 'upcoming', dayOf: null, start: '2027-01-20', assigned: 10, avgProgress: 0, behind: 0, drive: null, nextMilestone: MS[3] })], canManage: true, rules: RULES, ...over });
const DAYS = Array.from({ length: 30 }, (_, i) => ({ day: i + 1, date: `2026-12-${String(10 + i).padStart(2, '0')}`, week: Math.floor(i / 7) + 1, step: 'aptitude', kind: i % 2 ? 'aptitude' : 'course', title: i % 2 ? 'Aptitude practice: 10 questions on one topic' : 'Aptitude course: the next lesson', link: i % 2 ? '/me/practice/aptitude' : '/me/courses/aptitude', minutes: 20, milestone: null }));
const detail = (over = {}) => ({
  ...sprint(), today: '2026-12-13', plan: { days: DAYS, milestones: MS }, canManage: true, rules: RULES,
  students: [
    { id: 'm2', name: 'Ravi Kumar', roll: '21A02', branch: 'CSE', group: 'B.Tech 2026', pct: 0, done: 0, total: 30, due: 3, overdue: 3, behind: true },
    { id: 'm1', name: 'Asha Rao', roll: '21A01', branch: 'CSE', group: 'B.Tech 2026', pct: 10, done: 3, total: 30, due: 3, overdue: 0, behind: false },
  ],
  ...over,
});
const PREVIEW = { company: 'Infosys', start: '2026-12-13', days: 20, mock: { id: 'infosys', name: 'Infosys-style test' }, plan: { days: DAYS.slice(0, 20), milestones: MS } };

function answer(path, opts = {}) {
  if (path.includes('/sprints/plan')) return PREVIEW;
  if (path.includes('/drives')) return path.endsWith('/drives') ? [] : null; // a drive day still loading
  if (opts.method === 'POST') return { ...sprint({ id: 's3' }), assigned: 12 };
  if (/\/sprints\/s1$/.test(path)) return detail();
  if (path.endsWith('/sprints')) return list(over.list);
  if (path.includes('/readiness/dashboard')) return null;
  return { tiles: { joined: 48, invited: 60, shared: 30, sharedPct: 63, approved: 20, ready: 25, atsAvg: 71, atsBands: { low: 5, mid: 10, high: 15 }, linkedinReady: 22, linkedinReadyPct: 46, printed: 18, readyNotPrinted: 7, shortlisted: 4 }, insights: false, role: 'owner', group: null, groups: [] };
}

let root; let host;
beforeEach(() => { calls.length = 0; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });
const flush = async () => { for (let i = 0; i < 6; i += 1) await act(async () => { await Promise.resolve(); }); };
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const text = (html) => html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');
const draw = (el) => renderToStaticMarkup(createElement(MemoryRouter, null, el));
const click = async (el) => { await act(async () => { el.click(); }); await flush(); };
const pick = async (el, v) => {
  await act(async () => {
    const proto = el.tagName === 'SELECT' ? window.HTMLSelectElement.prototype : window.HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, v);
    el.dispatchEvent(new Event(el.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true }));
  });
  await flush();
};

describe('the sprint list', () => {
  it('shows assigned, average progress, next milestone and behind per sprint, with the drive day link', () => {
    const html = draw(createElement(SprintsView, { d: list(), t, orgId: 'o1', onOpen: () => {}, onNew: () => {} }));
    const words = text(html);
    expect(words).toContain('Drive prep sprints');
    expect(words).toContain('Nm7 is not linked to these companies');
    expect(html).toContain('data-testid="sp-assigned-s1">42<');
    expect(html).toContain('data-testid="sp-behind-s1"');
    expect(words).toContain('37%');
    expect(words).toContain('Step 1: Aptitude basics');
    expect(words).toContain('Day 4 of 30');
    expect(words).toContain('All your groups · Batch 2026 · CSE');
    expect(html).toContain('href="/org/o1/drives?drive=d9"');
    expect(words).toContain('Drive day: January drive');
    expect(html).toContain('href="/org/o1/drives"'); // no drive day for Zoho: the Drives page
    expect(words).toContain('Starts');
    expect(html).toContain('data-testid="sp-new"');
  });

  it('empty states for staff who manage and for viewers; no New sprint for viewers', () => {
    const mine = text(draw(createElement(SprintsView, { d: list({ sprints: [] }), t, orgId: 'o1' })));
    expect(mine).toContain('Make one for your next campus drive');
    const viewer = draw(createElement(SprintsView, { d: list({ sprints: [], canManage: false }), t, orgId: 'o1' }));
    expect(text(viewer)).toContain('hasn’t made one yet');
    expect(viewer).not.toContain('sp-new');
  });

  it('helpers: status, audience and the Drives link', () => {
    expect(statusText(t, sprint({ status: 'finished' }))).toBe('Plan finished');
    expect(audienceText(t, sprint())).toBe('All your groups · Batch 2026 · CSE');
    expect(audienceText(t, sprint({ group: 'g1', groups: ['B.Tech 2026'], batch: null, dept: null }))).toBe('B.Tech 2026');
    expect(driveHref('o1', sprint({ drivesOn: false }))).toBeNull(); // no Drives on the plan: no link
    expect(driveHref(null, sprint())).toBeNull(); // Nm7's console: no portal links
  });
});

describe('one sprint', () => {
  it('lists exactly the students the server sends, behind ones flagged, with the plan and milestones', async () => {
    await act(async () => root.render(createElement(MemoryRouter, null, createElement(SprintDetail, { t, d: detail(), orgId: 'o1', onBack: () => {}, onEdit: () => {}, onDelete: () => {} }))));
    const rows = host.querySelectorAll('[data-testid="sp-students"] tbody tr');
    expect(rows.length).toBe(2);
    expect($('sp-student-m2').textContent).toContain('Behind');
    expect($('sp-student-m2').textContent).toContain('3 past tasks not done');
    expect($('sp-student-m1').textContent).toContain('On schedule');
    expect($('sp-student-m1').textContent).toContain('3 of 30');
    expect(host.textContent).toContain('Mock test: TCS NQT-style test');
    expect(host.querySelectorAll('.sp-steps li').length).toBe(4);
    expect($('sp-plan')).toBeNull();
    await click($('sp-plan-toggle'));
    expect(host.querySelectorAll('[data-testid="sp-plan"] li').length).toBe(30);
    expect($('sp-edit')).not.toBeNull();
  });

  it('no students sharing now, and viewers get no Edit or Delete', () => {
    const html = draw(createElement(SprintDetail, { t, d: detail({ students: [], canManage: false }), orgId: 'o1' }));
    expect(html).toContain('sp-no-students');
    expect(html).not.toContain('sp-edit');
    expect(html).not.toContain('sp-delete');
  });
});

describe('the new-sprint form', () => {
  it('starts from the Dashboard filters, previews the plan and sends the company, date, group, batch and department', async () => {
    const done = [];
    const options = { groups: [{ id: 'g1', name: 'B.Tech 2026' }], batches: [2026, 2027], departments: ['CSE'] };
    await act(async () => root.render(createElement(SprintForm, { t, base: '/api/org/o1/sprints', filters: { group: 'g1', batch: '2026', dept: 'CSE' }, options, rules: RULES, onDone: (s) => done.push(s), onCancel: () => {} })));
    expect([...$('sp-company').options].map((o) => o.textContent)).toEqual([...RULES.companies, 'Other company']);
    expect($('sp-group').value).toBe('g1');
    expect($('sp-batch').value).toBe('2026');
    expect($('sp-dept').textContent).toBe('Department: CSE (from the filter above)');
    await pick($('sp-company'), 'Infosys');
    await pick($('sp-date'), '2027-01-02');
    expect(calls.map((c) => c[0])).toContain('/api/org/o1/sprints/plan?company=Infosys&driveDate=2027-01-02');
    expect($('sp-preview').textContent).toContain('A 20-day plan from');
    expect($('sp-preview').textContent).toContain('Infosys-style test');
    await act(async () => { $('sp-form').requestSubmit ? $('sp-form').requestSubmit() : $('sp-form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
    await flush();
    const post = calls.find((c) => c[1] === 'POST');
    expect(post[0]).toBe('/api/org/o1/sprints');
    expect(post[2]).toEqual({ company: 'Infosys', driveDate: '2027-01-02', group: 'g1', batch: 2026, dept: 'CSE' });
    expect(done[0].id).toBe('s3');
  });

  it('a custom company name', async () => {
    await act(async () => root.render(createElement(SprintForm, { t, base: '/api/org/o1/sprints', rules: RULES, onDone: () => {}, onCancel: () => {} })));
    await pick($('sp-company'), '__other');
    await pick($('sp-other'), 'Zoho');
    await pick($('sp-date'), '2027-01-02');
    expect(calls.map((c) => c[0])).toContain('/api/org/o1/sprints/plan?company=Zoho&driveDate=2027-01-02');
  });
});

describe('on Org > Dashboard', () => {
  it('the section loads its list and opens a sprint', async () => {
    await act(async () => root.render(createElement(MemoryRouter, null, createElement(CollegeSprints, { base: '/api/org/o1', filters: {}, options: null }))));
    await flush();
    expect($('sp-table')).not.toBeNull();
    await click(host.querySelector('[data-testid="sp-row-s1"] .sp-pick'));
    expect($('sp-detail')).not.toBeNull();
    expect(calls.map((c) => c[0])).toContain('/api/org/o1/sprints/s1');
    await click($('sp-back'));
    expect($('sp-table')).not.toBeNull();
  });

  it('Placement shows sprints under readiness for a college, not for other organizations', async () => {
    const page = (props) => createElement(MemoryRouter, { initialEntries: ['/org/o1/dashboard'] },
      createElement(Routes, null, createElement(Route, { path: '/org/:orgId/dashboard', element: createElement(Placement, { base: '/api/org/o1', role: 'owner', canManage: true, ...props }) })));
    await act(async () => root.render(page({ college: false })));
    await flush();
    expect(calls.map((c) => c[0]).filter((p) => p.includes('/sprints'))).toEqual([]);
    expect($('sp')).toBeNull();
    expect($('pl-joined')).not.toBeNull(); // the rest of the Dashboard is still there
  });

  it('the drive day link opens that drive day on the Drives page', async () => {
    await act(async () => root.render(createElement(MemoryRouter, { initialEntries: ['/org/o1/drives?drive=d9'] },
      createElement(Routes, null, createElement(Route, { path: '/org/:orgId/drives', element: createElement(Drives, { orgId: 'o1', groups: [], canManage: false, features: {} }) })))));
    await flush();
    expect(calls.map((c) => c[0])).toContain('/api/org/o1/drives/d9');
  });

  it('English strings only, Telugu and Hindi fall back', () => {
    expect(SP_STRINGS.te).toEqual({}); expect(SP_STRINGS.hi).toEqual({});
    expect(st('te')('sp.title')).toBe('Drive prep sprints');
  });
});

describe('company prep packs (Assign this pack)', () => {
  const PACKS = [{ id: 'tcs-nqt', name: 'TCS NQT', company: 'TCS', role: 'Fresher software roles' }, { id: 'wipro', name: 'Wipro', company: 'Wipro', role: 'Project Engineer' }];

  it('lists the packs with Assign this pack for staff who manage, not for viewers', () => {
    const html = draw(createElement(SprintsView, { d: list({ packs: PACKS }), t, orgId: 'o1', onOpen: () => {}, onNew: () => {}, onAssign: () => {} }));
    expect(html).toContain('data-testid="sp-assign-tcs-nqt"');
    expect(text(html)).toContain('Assign this pack');
    expect(text(html)).toContain('Only students who share with your college get it');
    const viewer = draw(createElement(SprintsView, { d: list({ packs: PACKS, canManage: false }), t, orgId: 'o1', onAssign: () => {} }));
    expect(viewer).not.toContain('sp-assign-');
  });

  it('a pack picked: the company comes from the pack, the preview and the new sprint name the pack', async () => {
    await act(async () => root.render(createElement(SprintForm, { t, base: '/api/org/o1/sprints', rules: RULES, packs: PACKS, pack: 'wipro', onDone: () => {}, onCancel: () => {} })));
    expect($('sp-pack').value).toBe('wipro');
    expect($('sp-company')).toBeNull();
    expect($('sp-pack-company').textContent).toContain('Company: Wipro (from the pack)');
    await pick($('sp-date'), '2027-01-02');
    expect(calls.map((c) => c[0])).toContain('/api/org/o1/sprints/plan?company=Wipro&driveDate=2027-01-02&pack=wipro');
    await act(async () => { $('sp-form').requestSubmit ? $('sp-form').requestSubmit() : $('sp-form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
    await flush();
    expect(calls.find((c) => c[1] === 'POST')[2]).toEqual({ company: 'Wipro', driveDate: '2027-01-02', group: null, batch: null, dept: '', pack: 'wipro' });
    // back to no pack: the company picker returns
    await pick($('sp-pack'), '');
    expect($('sp-company')).not.toBeNull();
  });

  it('Assign this pack on the Dashboard opens the form with that pack', async () => {
    over.list = { packs: PACKS };
    try {
      await act(async () => root.render(createElement(MemoryRouter, null, createElement(CollegeSprints, { base: '/api/org/o1', filters: {}, options: null }))));
      await flush();
      expect($('sp-packs')).not.toBeNull();
      await click($('sp-assign-wipro'));
      expect($('sp-form')).not.toBeNull();
      expect($('sp-pack').value).toBe('wipro');
    } finally { over.list = {}; }
  });

  it('a sprint made from a pack says so', () => {
    const html = text(draw(createElement(SprintDetail, { t, d: detail({ pack: { id: 'tcs-nqt', name: 'TCS NQT' } }), orgId: 'o1' })));
    expect(html).toContain('From the TCS NQT prep pack');
  });
});
