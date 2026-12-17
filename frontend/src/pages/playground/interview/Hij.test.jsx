// @vitest-environment happy-dom
// pg-hij: Admin > Coding tests (read-only rounds list + challenge review), Hire now > own challenges, and the simple
// coding practice screen for colleges without Drives.
import { readFileSync } from 'node:fs';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
const replies = {};
const answer = (path) => {
  calls.push(path);
  const key = Object.keys(replies).find((k) => path.startsWith(k));
  return key ? Promise.resolve(typeof replies[key] === 'function' ? replies[key](path) : replies[key]) : Promise.reject(Object.assign(new Error('Not here'), { status: 404 }));
};
vi.mock('../../../services/http', async (orig) => ({ ...(await orig()), http: (p, o) => { if (o?.method) calls.push(`${o.method} ${p} ${JSON.stringify(o.body || {})}`); return answer(p); } }));
vi.mock('../../../lib/company', async (orig) => ({ ...(await orig()), rq: (p, o) => { if (o?.method) calls.push(`${o.method} ${p} ${JSON.stringify(o.body || {})}`); return answer(p); } }));
vi.mock('../../../components/ui', async (orig) => ({ ...(await orig()), useToast: () => () => {}, Spinner: () => null }));
vi.mock('../../admin/AdminUI', () => ({ PageHead: ({ title }) => <h1>{title}</h1> }));

const { LiveCodingTests, roundsQuery } = await import('../../admin/live/CodingTestsAdmin');
const { default: CompanyChallenges, toBody } = await import('./CompanyChallenges');
const { default: OrgPracticeSimple, countsLine } = await import('./OrgPracticeSimple');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let host;
const flush = async () => { for (let i = 0; i < 5; i += 1) await act(async () => { await Promise.resolve(); }); };
const render = async (el) => { act(() => root.render(el)); await flush(); };
const click = async (el) => { await act(async () => { el.dispatchEvent(new MouseEvent('click', { bubbles: true })); }); await flush(); };
const $ = (sel) => host.querySelector(sel);
const $$ = (sel) => [...host.querySelectorAll(sel)];

beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); calls.length = 0; Object.keys(replies).forEach((k) => delete replies[k]); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

const row = (over) => ({ id: 'a', kind: 'company', title: 'Backend screen', problem: 'Sum', minutes: 30, ownerType: 'company', owner: 'Acme', status: 'live', ownChallenge: false, invited: 3, started: 2, finished: 1, average: 80, createdAt: 1, ...over });

describe('Admin > Coding tests', () => {
  it('lists rounds with owner, status and counts, read only, and pages', async () => {
    replies['/api/admin/playground/tests'] = (p) => ({ items: [row(), row({ id: 'b', kind: 'drive', ownerType: 'college', owner: 'JNTU', status: 'scheduled', average: null })], total: 25, page: p.includes('page=2') ? 2 : 1, size: 20 });
    await render(<LiveCodingTests />);
    const rows = $$('[data-testid="ad-ct-row"]');
    expect(rows).toHaveLength(2);
    expect(rows[0].textContent).toContain('Acme');
    expect(rows[0].textContent).toContain('Live');
    expect(rows[1].textContent).toContain('Drive-day round');
    expect(rows[1].textContent).toContain('Scheduled');
    expect(rows[1].textContent).toContain('—');
    expect($('[data-testid="ad-ct-page"]').textContent).toBe('Page 1 of 2 · 25 in all');
    expect($$('table button')).toHaveLength(0); // read only: nothing to change in the list
    await click($$('button').find((b) => b.textContent === 'Next'));
    expect(calls.at(-1)).toContain('page=2');
    expect(roundsQuery('drive', 'closed', 1)).toBe('kind=drive&status=closed&page=1');
  });
  it('the challenges tab: approve, or send back only with a note', async () => {
    replies['/api/admin/playground/challenges'] = { items: [{ id: 'cc-1', title: 'Reverse', company: 'Acme', status: 'review', version: 1, languages: ['python'], minutes: 20, statement: 'Read a line', samples: [{ name: 's', stdin: 'a', expected: 'a' }], hidden: [{ name: 'h', stdin: '1', expected: '2' }], note: '' }], total: 1, page: 1, size: 20, on: false };
    await render(<LiveCodingTests />);
    await click($('[data-testid="ad-ct-tab-ch"]'));
    expect($('[data-testid="ad-ch-row"]').textContent).toContain('In review');
    expect($('[data-testid="ad-ch-switch"]').checked).toBe(false);
    expect($('[data-testid="ad-ch-back"]').disabled).toBe(true);
    await click($('[data-testid="ad-ch-approve"]'));
    expect(calls).toContain('POST /api/admin/playground/challenges/cc-1/approve {}');
  });
});

describe('Hire now > own challenges', () => {
  it('shows nothing while the switch is off (the server says 404)', async () => {
    await render(<CompanyChallenges c={{ id: 'c1' }} />);
    expect(host.innerHTML).toBe('');
  });
  it('lists the company\'s challenges with their review state and Nm7\'s note', async () => {
    replies['/api/company/c1/playground/challenges'] = { items: [{ id: 'cc-1', title: 'Reverse', status: 'sent_back', note: 'Add an empty line test', languages: ['python'], minutes: 20, statement: 'x', samples: [], hidden: [] }], languages: [{ key: 'python', label: 'Python 3' }], limits: { samples: 5, hidden: [3, 30], io: 10000, minutes: [5, 180] } };
    await render(<CompanyChallenges c={{ id: 'c1' }} />);
    expect($('[data-testid="ch-row"]').textContent).toContain('Sent back by Nm7');
    expect($('[data-testid="ch-note"]').textContent).toContain('Add an empty line test');
    await click($('[data-testid="ch-new"]'));
    expect($$('[data-testid="ch-hidden"]')).toHaveLength(3); // at least 3 hidden tests to start with
    expect($$('[data-testid="ch-sample"]')).toHaveLength(1);
    expect(toBody({ title: 't', statement: 's', languages: ['python'], minutes: '20', samples: [], hidden: [] }).minutes).toBe(20);
  });
});

describe('Org > Coding practice (no Drives plan)', () => {
  it('shares a ready set with the chosen groups and shows simple counts', async () => {
    replies['/api/org/o1/playground/sets/ready'] = { sets: [{ id: 'sum-even', title: 'Sum of the even numbers', minutes: 30, languages: [{ key: 'python', label: 'Python 3' }], skills: [] }], drives: false };
    replies['/api/org/o1/playground/sets/simple'] = { sets: [{ id: 's1', title: 'Sum of the even numbers', minutes: 30, groups: ['B.Tech'], counts: { students: 40, started: 5, done: 3, average: 72 } }] };
    await render(<OrgPracticeSimple orgId="o1" groups={[{ id: 'g1', name: 'B.Tech' }]} canManage />);
    expect($('[data-testid="ops-set"]').textContent).toContain('3 of 40 students done · 5 started · average score 72');
    expect(host.textContent).toContain('drive-day coding rounds come with the Drives plan');
    expect(host.textContent).not.toContain('Drive-day round (fixed window)');
    await click($('[data-testid="ops-share"]'));
    expect(calls).toContain('POST /api/org/o1/playground/sets/ready {"problem":"sum-even","groupIds":["g1"]}');
    expect(countsLine({ students: 2, started: 0, done: 0, average: null })).toBe('0 of 2 students done · 0 started');
  });
  it('viewers only look', async () => {
    replies['/api/org/o1/playground/sets/ready'] = { sets: [{ id: 'sum-even', title: 'Sum', minutes: 30, languages: [], skills: [] }], drives: false };
    replies['/api/org/o1/playground/sets/simple'] = { sets: [] };
    await render(<OrgPracticeSimple orgId="o1" groups={[{ id: 'g1', name: 'B.Tech' }]} canManage={false} />);
    expect($('[data-testid="ops-share"]')).toBeNull();
  });
  it('the portal keeps the practice sets in the college area (D2: Code playground: practice sets), loaded lazily', () => {
    const src = readFileSync(`${process.cwd()}/src/pages/org/Portal.jsx`, 'utf8');
    // without Drives: Nm7's ready sets; with Drives: the full coding sets screen (no longer a jump to Org > Drives)
    expect(src).toMatch(/if \(home\.features\?\.drives\) return .*<CodingSets /);
    expect(src).toMatch(/<PracticeSimple orgId=\{ctx\.orgId\}/);
    expect(src).toMatch(/lazy\(\(\) => import\('\.\.\/playground\/interview\/OrgPracticeSimple'\)\)/);
  });
});
