// @vitest-environment happy-dom
// PR D1 (one menu item per page): old addresses open the page and tab that hold them now, keeping their query and
// #part; the tabbed pages (Jobs, Payments & orders, My progress, Prompts) light the right tab and leave out a tab whose
// former page Admin switched Off; Company prep holds the Mock company tests; Courses, Learning paths, Practice and
// Company prep say in one line what they are for. Fake data only.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../../services/http', async (orig) => ({
  ...(await orig()),
  http: vi.fn(async () => { throw Object.assign(new Error('offline'), { status: 0 }); }),
}));
vi.mock('../../lib/auth', async (orig) => ({ ...(await orig()), useAuth: () => ({ ready: true, user: { id: 's1', role: 'student', name: 'Asha Rao' } }) }));

const { MOVED, movedTo } = await import('../../lib/movedPages');
const { default: PageTabs, pickTab } = await import('./PageTabs');
const { MeMoneyPage } = await import('./MeMoney');
const { default: MeProgress, MORE_TOOLS } = await import('./MeProgress');
const { default: PromptPractice } = await import('./practice/PromptPractice');
const { default: PrepHome } = await import('./prep/PrepHome');
const { default: CoursesHome } = await import('./courses/CoursesHome');
const { default: MeLearn } = await import('./MeLearn');
const { jobTabs } = await import('../jobs/JobSearch');
const { OffContext } = await import('./menuContext');

let root; let host;
afterEach(() => { if (root) act(() => root.unmount()); host?.remove(); root = null; });
async function mount(url, path, el, offPages = []) {
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
  const offs = { pageOff: (k) => offPages.includes(k), linkOff: () => false };
  await act(async () => {
    root.render(<MemoryRouter initialEntries={[url]}><OffContext.Provider value={offs}><Routes><Route path={path} element={el} /></Routes></OffContext.Provider></MemoryRouter>);
  });
  for (let i = 0; i < 20; i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 10)); });
}
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const tabsOf = (id) => [...host.querySelectorAll(`[data-testid="${id}"] a`)].map((a) => [a.textContent, a.getAttribute('href'), a.getAttribute('aria-current') === 'page']);

describe('old addresses', () => {
  it('each goes to its new page and tab, keeping its query and #part', () => {
    expect(MOVED).toEqual({
      '/me/certificates': '/me/progress?tab=certificates',
      '/me/payments': '/me/orders?tab=payments',
      '/me/upgrade': '/me/orders?tab=upgrade',
      '/me/practice/mock': '/me/prep#mock-tests',
      '/me/practice/prompt-challenges': '/me/practice/prompts?tab=challenges',
    });
    expect(movedTo(MOVED['/me/upgrade'], '?pass=1')).toBe('/me/orders?pass=1&tab=upgrade');
    expect(movedTo(MOVED['/me/payments'], '?tab=old&id=p1', '#refunds')).toBe('/me/orders?tab=payments&id=p1#refunds');
    expect(movedTo(MOVED['/me/practice/mock'], '')).toBe('/me/prep#mock-tests');
    expect(movedTo(MOVED['/me/practice/mock'], '?ref=email', '#x')).toBe('/me/prep?ref=email#x');
    expect(movedTo(MOVED['/me/certificates'], '')).toBe('/me/progress?tab=certificates');
  });

  it('App.jsx routes every old address through <Moved>; deeper pages (a mock attempt, a challenge role) keep their own routes', () => {
    const app = readFileSync(join(__dirname, '../../App.jsx'), 'utf8');
    for (const from of Object.keys(MOVED)) {
      expect(app).toContain(`<Route path="${from.replace('/me/', '')}" element={<Moved to={MOVED['${from}']} />} />`);
    }
    expect(app).toMatch(/<Route path="practice\/prompt-challenges\/:role"/);
    expect(app).toMatch(/<Route path="practice\/mock\/[^"]+"/);
  });
});

describe('tabs', () => {
  it('PageTabs: links with their own addresses; the shown one is aria-current; one tab draws nothing', () => {
    expect(pickTab([{ id: 'a' }, { id: 'b' }], 'b')).toBe('b');
    expect(pickTab([{ id: 'a' }, { id: 'b' }], 'zzz')).toBe('a');
    host = document.createElement('div');
    root = createRoot(host);
    act(() => root.render(<MemoryRouter><PageTabs label="X" tabs={[{ id: 'a', to: '/me/a', text: 'A' }]} value="a" /></MemoryRouter>));
    expect(host.innerHTML).toBe('');
  });

  it('Jobs: All jobs, For you, Saved, by the address; a tab Admin switched Off is left out', () => {
    const t = (k) => k;
    const p = (q) => new URLSearchParams(q);
    expect(jobTabs('/me/find-jobs', p(''), t)).toEqual({ value: 'all', tabs: [{ id: 'all', to: '/me/find-jobs', text: 'jobs.tabs.all' }, { id: 'foryou', to: '/me/find-jobs?sort=match', text: 'jobs.tabs.foryou' }, { id: 'saved', to: '/me/find-jobs?saved=1', text: 'jobs.tabs.saved' }] });
    expect(jobTabs('/me/find-jobs', p('sort=match'), t).value).toBe('foryou');
    expect(jobTabs('/me/find-jobs', p('saved=1&q=sql'), t).value).toBe('saved');
    const off = jobTabs('/me/find-jobs', p('saved=1'), t, (to) => to === '/me/find-jobs?saved=1');
    expect(off.tabs.map((x) => x.id)).toEqual(['all', 'foryou']);
    expect(off.value).toBe('all');
  });

  it('Payments & orders: Orders, Payments & refunds, Upgrade', async () => {
    await mount('/me/orders?tab=payments', '/me/orders', <MeMoneyPage />);
    expect(host.querySelector('h1').textContent).toBe('Payments & orders');
    expect(tabsOf('money-tabs')).toEqual([['Orders', '/me/orders', false], ['Payments & refunds', '/me/orders?tab=payments', true], ['Upgrade', '/me/orders?tab=upgrade', false]]);
    act(() => root.unmount()); host.remove(); root = null;
    await mount('/me/orders?tab=upgrade', '/me/orders', <MeMoneyPage />, ['upgrade']);
    expect(tabsOf('money-tabs').map(([x, , on]) => [x, on])).toEqual([['Orders', true], ['Payments & refunds', false]]);
  });

  it('My progress: Certificates is a tab; the pages that left the menu are linked under More for your job search', async () => {
    await mount('/me/progress?tab=certificates', '/me/progress', <MeProgress />);
    expect(tabsOf('progress-tabs')).toEqual([['My progress', '/me/progress', false], ['Certificates', '/me/progress?tab=certificates', true]]);
    act(() => root.unmount()); host.remove(); root = null;
    await mount('/me/progress', '/me/progress', <MeProgress />, ['certificates', 'launch']);
    expect($('progress-tabs')).toBeNull();
    expect($('scores-explained')).not.toBeNull();
    const tools = [...host.querySelectorAll('[data-testid^="pr-tool-"]')].map((a) => a.dataset.testid.slice(8));
    expect(tools).toEqual(MORE_TOOLS.map(([k]) => k).filter((k) => k !== 'launch'));
  });

  it('Prompts: one track with Quick drills and Real-work challenges', async () => {
    await mount('/me/practice/prompts', '/me/practice/prompts', <PromptPractice />);
    expect(host.querySelector('h1').textContent).toBe('Prompts');
    expect(tabsOf('prompt-tabs').map(([x, to, on]) => [x, to, on])).toEqual([['Quick drills', '/me/practice/prompts', true], ['Real-work challenges', '/me/practice/prompts?tab=challenges', false]]);
    expect($('pp-progress')).not.toBeNull();
    act(() => root.unmount()); host.remove(); root = null;
    await mount('/me/practice/prompts?tab=challenges', '/me/practice/prompts', <PromptPractice />);
    expect(tabsOf('prompt-tabs')[1][2]).toBe(true);
    expect($('pc-roles')).not.toBeNull();
    expect($('pc-roles').querySelector('a').getAttribute('href')).toMatch(/^\/me\/practice\/prompt-challenges\/[a-z-]+$/);
  });
});

describe('Company prep and the purpose lines', () => {
  it('Company prep holds the Mock company tests, at #mock-tests', async () => {
    await mount('/me/prep', '/me/prep', <PrepHome />);
    const sec = $('pp-mock-tests');
    expect(sec.id).toBe('mock-tests');
    expect(sec.textContent).toContain('Mock company tests');
    expect($('page-purpose').textContent.length).toBeGreaterThan(20);
  });

  it.each([['/me/courses', CoursesHome], ['/me/learn', MeLearn]])('%s says what it is for', async (url, Page) => {
    await mount(url, url, <Page />);
    expect($('page-purpose').textContent.length).toBeGreaterThan(20);
  });
});
