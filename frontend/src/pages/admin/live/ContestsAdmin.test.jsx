// @vitest-environment happy-dom
// Admin -> Practice -> Contests: the list with counts and open flags, the menu entry in its own Practice group, one
// contest with the publish gate (Publish stays off while anything is missing, the list says what), Validate, the
// problem form's body, Import from file (drafts only), Preview, and copy-check flags: Keep or Disqualify only with a reason, sent as the decision.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const calls = [];
let one;
let preview = null;

const CARD = { id: 'coding-2026-12-13', title: 'Weekly Coding Contest, 13 Dec 2026', when: 'Sun 13 Dec, 8:00 pm IST', minutes: 90, phase: 'upcoming', status: 'draft', startAt: Date.UTC(2026, 11, 13, 14, 30), registeredCount: 0, participants: 0, problemCount: 1, openFlags: 0 };
const PROB = { id: 'coding-2026-12-13:p1', title: 'Fake sum', level: 'easy', points: 3, statement: 'Add.', inputFormat: '', outputFormat: '', constraints: '', samples: [{ stdin: '1 2', expected: '3' }], hidden: [{ stdin: '2 2', expected: '4' }], reference: { python: 'print(3)' }, explanation: '', validated: { ok: false, languages: {}, note: '' }, issues: [] };
const FLAG = { id: 'f1', problem: 'coding-2026-12-06:p2', language: 'python', users: ['u1', 'u2'], similarity: 0.96, tabs: { u1: 4 }, state: 'open', people: [{ id: 'u1', name: 'Asha Rao', tabs: 4 }, { id: 'u2', name: 'Ravi Kumar', tabs: 0 }] };

vi.mock('../../../components/ui', async (real) => ({ ...(await real()), useToast: () => () => {} }));
vi.mock('../../../services/http', async (real) => {
  const mod = await real();
  return {
    ...mod,
    http: vi.fn(async (url, opts = {}) => {
      calls.push({ url, method: opts.method || 'GET', body: opts.body });
      if (url === '/api/admin/contests') return { contests: [CARD, { ...CARD, id: 'coding-2026-12-06', title: 'Weekly Coding Contest, 6 Dec 2026', status: 'final', phase: 'final', openFlags: 1 }], kinds: [{ key: 'coding', label: 'Weekly Coding Contest' }] };
      if (url.endsWith('/preview') && preview) return preview;
      if (url.endsWith('/preview')) return { problems: [{ id: PROB.id, letter: 'A', title: 'Fake sum', statement: 'Add.', samples: PROB.samples, hiddenCount: 1 }] };
      if (url.startsWith('/api/admin/contests/') && (opts.method || 'GET') === 'GET') return one(url);
      return {};
    }),
  };
});

const { LiveContests, problemBody, blankProblem, localToMs } = await import('./ContestsAdmin');
const { NAV, NAV_GROUPS } = await import('./common');

let host; let root;
const q = (sel) => document.querySelector(sel);
const qa = (sel) => [...document.querySelectorAll(sel)];
const flush = async () => { await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const click = async (el) => { await act(async () => { (typeof el === 'string' ? q(el) : el).click(); }); await flush(); await flush(); };
const type = async (el, value) => {
  await act(async () => {
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, value);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  });
};
const show = async () => { await act(async () => { root.render(<MemoryRouter><LiveContests /></MemoryRouter>); }); await flush(); await flush(); };

beforeEach(() => {
  calls.length = 0;
  preview = null;
  one = () => ({ contest: CARD, problems: [PROB], flags: [], issues: ['Problem A: every reference solution must pass its tests. Press Validate.'] });
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('Admin contests', () => {
  it('is in the admin menu under Practice with jobs access', () => {
    expect(NAV.find((n) => n[1] === '/admin/contests').slice(0, 3)).toEqual(['jobs', '/admin/contests', 'Contests']);
    expect(NAV_GROUPS.find(([g]) => g === 'Practice')[1]).toEqual(['/admin/contests', '/admin/practice-courses', '/admin/prep-packs', '/admin/role-programs']);
  });

  it('lists the contests and keeps Publish off until every reference passes', async () => {
    await show();
    expect(qa('[data-testid="ad-cn-table"] tbody tr').length).toBe(2);
    await click(qa('[data-testid="ad-cn-open"]')[0]);
    expect(q('[data-testid="ad-cn-issues"]').textContent).toContain('every reference solution must pass its tests');
    expect(q('[data-testid="ad-cn-publish"]').disabled).toBe(true);
    expect(q('[data-testid="ad-cn-valid"]').textContent).toBe('Not validated');
    one = () => ({ contest: CARD, problems: [{ ...PROB, validated: { ok: true, by: 'u-admin', languages: { python: { verdict: 'accepted', passed: 2, total: 2 } } } }], flags: [], issues: [] });
    await click('[data-testid="ad-cn-validate"]');
    expect(calls.some((c) => c.method === 'POST' && c.url === '/api/admin/contests/coding-2026-12-13/validate')).toBe(true);
    expect(q('[data-testid="ad-cn-valid"]').textContent).toBe('Validated (Python 3)');
    expect(q('[data-testid="ad-cn-publish"]').disabled).toBe(false);
    await click('[data-testid="ad-cn-publish"]');
    expect(calls.some((c) => c.method === 'POST' && c.url === '/api/admin/contests/coding-2026-12-13/publish')).toBe(true);
    await click('[data-testid="ad-cn-preview-btn"]');
    expect(q('[data-testid="ad-cn-preview"]').textContent).toContain('1 hidden tests');
  });

  it('imports problems from a JSON file the admin picks, only on a draft', async () => {
    await show();
    await click(qa('[data-testid="ad-cn-open"]')[0]);
    const input = q('[data-testid="ad-cn-import"]');
    const data = { problems: [{ key: 'a', title: 'Fake import' }] };
    const pick = async (text) => {
      const file = new File([text], 'problems.json', { type: 'application/json' });
      Object.defineProperty(input, 'files', { value: [file], configurable: true });
      await act(async () => { input.dispatchEvent(new Event('change', { bubbles: true })); });
      await flush(); await flush();
    };
    await pick(JSON.stringify(data));
    expect(calls.find((c) => c.url.endsWith('/import'))).toEqual({ url: '/api/admin/contests/coding-2026-12-13/import', method: 'POST', body: { data } });
    calls.length = 0;
    await pick('{not json');
    expect(calls.some((c) => c.url.endsWith('/import'))).toBe(false);
    one = () => ({ contest: { ...CARD, status: 'published' }, problems: [PROB], flags: [], issues: [] });
    await click(qa('button').find((b) => b.textContent === 'All contests'));
    await click(qa('[data-testid="ad-cn-open"]')[0]);
    expect(q('[data-testid="ad-cn-one"]')).not.toBe(null);
    expect(q('[data-testid="ad-cn-import"]')).toBe(null);
  });

  it('decides a copy-check flag only with a reason, and sends who is disqualified', async () => {
    one = () => ({ contest: { ...CARD, status: 'final', phase: 'final' }, problems: [], flags: [FLAG], issues: [] });
    await show();
    await click(qa('[data-testid="ad-cn-open"]')[1]);
    const f = q('[data-testid="ad-cn-flag"]');
    expect(f.textContent).toContain('96% alike');
    expect(f.textContent).toContain('A warning, not proof');
    expect(f.textContent).toContain('Asha Rao · left the tab 4 times');
    expect(q('[data-testid="ad-cn-decide"]').disabled).toBe(true);
    await click(qa('[data-testid="ad-cn-flag"] input[type="radio"]')[1]);
    await type(q('[data-testid="ad-cn-reason"]'), 'Same code');
    expect(q('[data-testid="ad-cn-decide"]').textContent).toBe('Disqualify');
    await click('[data-testid="ad-cn-decide"]');
    expect(calls.find((c) => c.url === '/api/admin/contests/flags/f1')).toEqual({ url: '/api/admin/contests/flags/f1', method: 'POST', body: { decision: 'disqualify:u1', reason: 'Same code' } });
  });

  it('builds the problem body the server takes', () => {
    const b = problemBody({ ...blankProblem(), title: 'T', points: '4', reference: { python: 'x', java: '  ' } });
    expect(b.points).toBe(4);
    expect(b.reference).toEqual({ python: 'x' });
    expect(Object.keys(b)).toEqual(['title', 'level', 'points', 'statement', 'inputFormat', 'outputFormat', 'constraints', 'samples', 'hidden', 'reference', 'explanation']);
    expect(Number.isNaN(localToMs(''))).toBe(true);
  });

  it('runs an Aptitude Sprint from imported questions: no coding form, and its Preview shows the options', async () => {
    const APT = { ...CARD, id: 'aptitude-2026-12-16', kind: 'aptitude', title: 'Aptitude Sprint, 16 Dec 2026' };
    const Q = { id: 'aptitude-2026-12-16:q1', source: 'aptitude', title: 'Fake question?', statement: 'Fake question?', level: 'easy', points: 4, samples: [], hidden: [], reference: {}, explanation: 'x', validated: { ok: true, by: 'server', languages: {} }, issues: [] };
    one = () => ({ contest: APT, problems: [Q], flags: [], issues: [] });
    preview = { problems: [{ id: Q.id, letter: 'A', level: 'easy', points: 4, statement: 'Fake question?', options: ['1', '2', '3', '4'], topic: 'series' }] };
    await show();
    await click(qa('[data-testid="ad-cn-open"]')[0]);
    expect(q('[data-testid="ad-cn-addp"]')).toBe(null);
    expect(q('[data-testid="ad-cn-import"]')).not.toBe(null);
    expect(q('[data-testid="ad-cn-prob"]').textContent).toContain('aptitude');
    expect(qa('[data-testid="ad-cn-prob"] button').map((b) => b.textContent)).toEqual(['Remove']);
    await click('[data-testid="ad-cn-preview-btn"]');
    expect(q('[data-testid="ad-cn-preview"]').textContent).toContain('4 options');
  });
});
