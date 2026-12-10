// @vitest-environment happy-dom
// College hiring drives (PR H): the college's funnel, drive list and drive (eligible list with readiness, nm7 ID and
// status; Share list with company; Schedule round), the company's opted-in list (only what the server sends) and the
// student's card (opt in with the words on what the company sees, withdraw). Fake data only.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';

const calls = [];
let answers = {};
vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return {
    ...real,
    API_BASE: '',
    http: (path, opts = {}) => { calls.push([path, opts.method || 'GET', opts.body]); const a = answers[`${opts.method || 'GET'} ${path}`]; return a instanceof Error ? Promise.reject(a) : Promise.resolve(typeof a === 'function' ? a(opts) : a); },
  };
});

const { FunnelView, DriveList, DriveDetail, default: HiringDrives } = await import('./HiringDrives');
const { StudentList, PostForm } = await import('../recruit/CompanyDrive');
const { HiringDrivesView, default: HiringDrivesCard } = await import('../me/HiringDrivesCard');
const { ht, HD_STRINGS } = await import('./hiringDriveStrings');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const t = ht();
const SEES = 'If you opt in and your college shares the list, the company sees your name, nm7 ID ...';
const FN = { eligible: 12, optedIn: 7, shared: 6, shortlisted: 4, interviewed: 2, offers: 1 };
const POST = { role: 'Graduate engineer', salaryLpa: 4.5, salaryMaxLpa: 6, city: 'Hyderabad', batch: 2026, departments: ['CSE'], minReadiness: 50, driveDate: '2027-01-20', about: '' };
const drive = (over = {}) => ({
  id: 'd1', company: 'Acme Systems', role: 'Graduate engineer', contactName: 'Hari', contactEmail: 'hr@acme.example.com', status: 'posted', statusName: 'Posted',
  inviteExpiresAt: Date.UTC(2027, 0, 9), post: POST, salary: '4.5 to 6 LPA', sharedAt: null, rounds: [], funnel: FN, createdAt: 0, ...over,
});
const student = (over = {}) => ({ id: 'm1', name: 'Asha Rao', nm7Id: 'NM7-26-000123', dept: 'CSE', batch: 2026, group: 'B.Tech 2026', overall: 78, band: 'ready', status: 'opted_in', statusName: 'Opted in', eligible: true, inCompanyList: false, ...over });
const detail = (over = {}) => ({ ...drive(), students: [student(), student({ id: 'm2', name: 'Ravi K', overall: 61, band: 'on_track', status: 'shortlisted', statusName: 'Shortlisted', inCompanyList: true })], toShare: 1, companySees: SEES, ...over });

let root; let host;
async function mount(el) {
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
  await act(async () => { root.render(createElement(MemoryRouter, null, el)); });
  return host;
}
/** Waits for page state (never a fixed sleep). */
async function ready(sel) {
  for (let i = 0; i < 50; i += 1) {
    const el = host.querySelector(sel);
    if (el) return el;
    await act(async () => { await Promise.resolve(); });
  }
  throw new Error(`not found: ${sel}`);
}
afterEach(() => { if (root) act(() => root.unmount()); host?.remove(); root = null; calls.length = 0; answers = {}; });

describe('college side', () => {
  it('draws the five funnel steps in order with their numbers', () => {
    const html = renderToStaticMarkup(createElement(FunnelView, { t, f: FN }));
    const steps = [...html.matchAll(/data-step="(\w+)"><dt>([^<]+)<\/dt><dd>(\d+)<\/dd>/g)].map((m) => [m[1], m[2], m[3]]);
    expect(steps).toEqual([['eligible', 'Eligible', '12'], ['optedIn', 'Opted in', '7'], ['shortlisted', 'Shortlisted', '4'], ['interviewed', 'Interviewed', '2'], ['offers', 'Offers', '1']]);
  });

  it('lists drives: an invited one waits for the company, a posted one shows its funnel', () => {
    const html = renderToStaticMarkup(createElement(DriveList, { t, rows: [drive(), drive({ id: 'd2', status: 'invited', statusName: 'Waiting for the company', post: null, funnel: null })], onOpen: () => {} }));
    expect(html).toContain('Acme Systems');
    expect(html).toContain('Waiting for Acme Systems to post the drive');
    expect((html.match(/data-testid="hd-funnel"/g) || []).length).toBe(1);
    expect(renderToStaticMarkup(createElement(DriveList, { t, rows: [], onOpen: () => {} }))).toContain(HD_STRINGS.en['hd.none']);
  });

  it('a drive shows the eligible list with readiness, nm7 ID and status, and the share and round buttons', () => {
    const html = renderToStaticMarkup(createElement(DriveDetail, { t, d: detail(), busy: false, onShare() {}, onRound() {}, onResend() {}, onCancel() {}, onBack() {} }));
    expect(html).toContain('NM7-26-000123');
    expect(html).toContain('>78<');
    expect(html).toContain('Shortlisted');
    expect(html).toContain('Share list with company');
    expect(html).toContain('Schedule round');
    expect(html).toContain('Only students who opted in to this drive are shared. 1 waiting to be shared.');
    expect(html).toContain(SEES);
    const invited = renderToStaticMarkup(createElement(DriveDetail, { t, d: detail({ status: 'invited', statusName: 'Waiting', post: null }), busy: false, onShare() {}, onRound() {}, onResend() {}, onCancel() {}, onBack() {} }));
    expect(invited).not.toContain('Share list with company');
  });

  it('the section invites a company, opens a drive and shares only through the server', async () => {
    answers = {
      'GET /api/org/o1/hiring-drives': { canRun: true, drives: [drive()], companySees: SEES },
      'POST /api/org/o1/hiring-drives': () => drive({ id: 'd3' }),
      'GET /api/org/o1/hiring-drives/d1': detail(),
      'POST /api/org/o1/hiring-drives/d1/share': { ...detail({ toShare: 0 }), shared: 1 },
    };
    await mount(createElement(HiringDrives, { orgId: 'o1' }));
    const form = await ready('[data-testid="hd-invite"]');
    expect(form).toBeTruthy();
    (await ready('[data-testid="hd-open-d1"]')).click();
    const share = await ready('[data-testid="hd-share"]');
    await act(async () => { share.click(); });
    await ready('[data-testid="hd-to-share"]');
    expect(calls.some(([p, m]) => p === '/api/org/o1/hiring-drives/d1/share' && m === 'POST')).toBe(true);
  });

  it('staff who may not run drives see a note and no data', async () => {
    answers = { 'GET /api/org/o1/hiring-drives': { canRun: false, drives: [], companySees: SEES } };
    await mount(createElement(HiringDrives, { orgId: 'o1' }));
    expect((await ready('[data-testid="hd-no-access"]')).textContent).toBe(HD_STRINGS.en['hd.noAccess']);
    expect(host.querySelector('[data-testid="hd-invite"]')).toBeNull();
  });
});

describe('company side', () => {
  const rows = [{ cid: 'c1', name: 'Asha Rao', nm7Id: 'NM7-26-000123', dept: 'CSE', batch: 2026, overall: 78, skills: [{ key: 'coding', name: 'Coding', score: 85 }], stage: 'none', stageName: 'Opted in' }];
  it('shows only the students the server sends, with skill scores, a stage picker and Make offer', () => {
    const html = renderToStaticMarkup(createElement(StudentList, { t, rows, stages: { none: 'Opted in', shortlisted: 'Shortlisted', interviewed: 'Interviewed', not_selected: 'Not selected' }, busy: false, onView() {}, onStage() {}, onOffer() {} }));
    expect(html).toContain('Asha Rao');
    expect(html).toContain('Coding</span> 85');
    expect(html).toContain('Make offer');
    expect((html.match(/class="hd-card"/g) || []).length).toBe(1);
    expect(renderToStaticMarkup(createElement(StudentList, { t, rows: [], busy: false }))).toContain(HD_STRINGS.en['hd.co.noStudents']);
  });
  it('an offered student has no stage picker or offer button', () => {
    const html = renderToStaticMarkup(createElement(StudentList, { t, rows: [{ ...rows[0], stage: 'offered', stageName: 'Offer made' }], busy: false, onView() {}, onStage() {}, onOffer() {} }));
    expect(html).toContain('Offer made');
    expect(html).not.toContain('Make offer');
  });
  it('the post form offers the college’s batches and departments', () => {
    const html = renderToStaticMarkup(createElement(PostForm, { t, info: { role: 'SDE', options: { batches: [2026, 2027], departments: ['CSE', 'ECE'] } }, busy: false, onSave() {} }));
    expect(html).toContain('>2027<');
    expect(html).toContain(' ECE');
    expect(html).toContain('Post the drive');
  });
});

describe('student card', () => {
  const mine = (over = {}) => ({ id: 'd1', college: 'JNTU Anantapur', company: 'Acme Systems', role: 'Graduate engineer', salary: '4.5 LPA', city: 'Hyderabad', driveDate: '2027-01-20', about: '', minReadiness: 50, optedIn: false, shared: false, stage: null, stageName: null, eligible: true, rounds: [], ...over });
  it('shows nothing when there are no drives', () => {
    expect(renderToStaticMarkup(createElement(HiringDrivesView, { t, data: { drives: [], companySees: SEES } }))).toBe('');
  });
  it('before opting in: what the company will see and the opt-in button', () => {
    const html = renderToStaticMarkup(createElement(HiringDrivesView, { t, data: { drives: [mine()], companySees: SEES }, busy: false, onOptIn() {}, onWithdraw() {} }));
    expect(html).toContain(SEES);
    expect(html).toContain('Opt in to this drive');
  });
  it('after opting in: the stage, rounds and Withdraw', () => {
    const html = renderToStaticMarkup(createElement(HiringDrivesView, { t, data: { drives: [mine({ optedIn: true, shared: true, stage: 'shortlisted', stageName: 'Shortlisted', rounds: [{ name: 'Technical interview', date: '2027-01-22', time: '10:30', place: '' }] })], companySees: SEES }, busy: false, onOptIn() {}, onWithdraw() {} }));
    expect(html).toContain('Shortlisted');
    expect(html).toContain('Technical interview');
    expect(html).toContain('Withdraw');
    expect(html).not.toContain('Opt in to this drive');
  });
  it('opting in and withdrawing go to the server, per drive', async () => {
    answers = {
      'GET /api/me/hiring-drives': { drives: [mine()], companySees: SEES },
      'POST /api/me/hiring-drives/d1/opt-in': mine({ optedIn: true }),
      'POST /api/me/hiring-drives/d1/withdraw': mine({ optedIn: false }),
    };
    await mount(createElement(HiringDrivesCard));
    const btn = await ready('[data-testid="hd-me-optin"]');
    await act(async () => { btn.click(); });
    const w = await ready('[data-testid="hd-me-withdraw"]');
    await act(async () => { w.click(); });
    await ready('[data-testid="hd-me-optin"]');
    expect(calls.filter(([, m]) => m === 'POST').map(([p]) => p)).toEqual(['/api/me/hiring-drives/d1/opt-in', '/api/me/hiring-drives/d1/withdraw']);
  });
});
