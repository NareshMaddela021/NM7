// @vitest-environment happy-dom
// The /me menu with Admin's Dashboard menu changes: renamed items in the side menu, the phone bottom bar, the More
// sheet and the browser tab title; "Also use as the page heading" changing the page's h1; renamed sections; new
// sections and items; an outside link opening in a new tab with rel="noopener noreferrer" and the external-link icon;
// the "New" tag by the server's date; and a person's own menu keeping its order and hiding.
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const state = { simple: null };
vi.mock('../../services/http', async (real) => ({
  ...(await real()),
  http: vi.fn(async (path) => {
    if (String(path).startsWith('/api/me/simple')) return state.simple;
    throw Object.assign(new Error('offline'), { status: 0 });
  }),
}));
vi.mock('../../lib/auth', async (orig) => ({ ...(await orig()), useAuth: () => ({ ready: true, user: { id: 'c1', role: 'customer', name: 'Asha' } }) }));

const { default: MeLayout, MeHead, AutoStatusLine, artFor, SECTION_ART } = await import('./MeLayout');
const { activeKeys } = await import('./menuNav');

const ADMIN = {
  groups: [],
  hidden: [],
  tabs: ['home', 'practice', 'resumes'],
  names: { practice: 'Practice zone', resumes: 'CV studio' },
  groupNames: { 'Manual apply': 'Work' },
  heading: ['practice'],
  sections: [{ id: 's_tests1', name: 'Tests &amp; more' }],
  items: [
    { key: 'x_mock01', name: 'Mock tests', icon: 'book', to: '/me/practice/mock', external: false, section: 's_tests1' },
    { key: 'x_gov001', name: 'Govt jobs', icon: 'globe', to: 'https://example.org/jobs', external: true, section: 'Manual apply' },
    { key: 'x_bad001', name: 'Bad link', icon: 'link', to: 'javascript:alert(1)', external: true, section: 'Manual apply' },
  ],
  newUntil: { x_mock01: '2026-12-31', resumes: '2026-12-01' },
};
const simple = (own) => ({ on: false, menu: own ? { seeker: own } : {}, menuDefault: { seeker: ADMIN, student: null }, today: '2026-12-08' });

let root; let host;
afterEach(() => { act(() => root.unmount()); host.remove(); document.body.innerHTML = ''; });
async function mount(url, own = null) {
  state.simple = simple(own);
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[url]}>
        <Routes><Route path="/me" element={<MeLayout />}>
          <Route path="practice" element={<MeHead title="Practice" />} />
          <Route path="practice/mock" element={<MeHead title="Mock company tests" />} />
          <Route path="resumes" element={<MeHead title="My resumes" />} />
          <Route path="jobs" element={<MeHead title="My applications" />} />
        </Route></Routes>
      </MemoryRouter>,
    );
  });
  await act(async () => { await new Promise((r) => setTimeout(r, 0)); });
}
const side = () => host.querySelector('[aria-label="My dashboard"]') || host;

describe('the /me menu with Admin’s names, sections and items', () => {
  it('shows renamed items and sections, new sections and items, and the New tag by the server date', async () => {
    await mount('/me/resumes');
    const text = side().textContent;
    expect(text).toContain('Practice zone');
    expect(text).toContain('CV studio');
    expect(text).toContain('Work');
    expect(text).toContain('Tests & more'); // stored escaped, shown as text
    expect(text).toContain('Mock tests');
    expect(text).not.toContain('Bad link'); // a stored javascript: link is never shown
    expect(host.querySelector('[data-testid="me-new-x_mock01"]').textContent).toBe('New');
    expect(host.querySelector('[data-testid="me-new-resumes"]')).toBeNull(); // ended on 1 December
    expect(host.innerHTML).not.toContain('javascript:');
  });

  it('opens an outside link in a new tab with rel="noopener noreferrer" and the external-link icon', async () => {
    await mount('/me/resumes');
    const a = host.querySelector('a[href="https://example.org/jobs"]');
    expect(a.getAttribute('target')).toBe('_blank');
    expect(a.getAttribute('rel')).toBe('noopener noreferrer');
    expect(a.querySelector('svg.me-ext')).not.toBeNull();
    expect(a.textContent).toContain('(opens another website)');
    // an nm7 shortcut stays a normal in-app link
    const mock = [...host.querySelectorAll('a')].find((l) => l.textContent.includes('Mock tests'));
    expect(mock.getAttribute('href')).toBe('/me/prep#mock-tests'); // PR D1: its old address is stored as the new one
    expect(mock.getAttribute('target')).toBeNull();
  });

  it('the phone bottom bar uses the new names', async () => {
    await mount('/me/resumes');
    const tabs = [...host.querySelectorAll('.me-tabs [data-tab]')].map((t) => t.textContent);
    expect(tabs).toEqual(['Home', 'Practice zone', 'CV studio']);
  });

  it('the h1 tick changes the page heading (that page only); without it the page keeps its own', async () => {
    await mount('/me/practice');
    expect(host.querySelector('h1').textContent).toBe('Practice zone');
    act(() => root.unmount()); host.remove();
    await mount('/me/practice/mock');
    expect(host.querySelector('h1').textContent).toBe('Mock company tests');
    act(() => root.unmount()); host.remove();
    await mount('/me/resumes'); // renamed, but not ticked
    expect(host.querySelector('h1').textContent).toBe('My resumes');
  });

  it('the browser tab title is the new name', async () => {
    await mount('/me/resumes');
    expect(document.title).toContain('CV studio');
    act(() => root.unmount()); host.remove();
    await mount('/me/practice');
    expect(document.title).toContain('Practice zone');
  });

  it('a person’s own menu keeps its order and hiding but gets Admin’s names and new items', async () => {
    await mount('/me/resumes', { groups: [['Learning', ['learn', 'practice', 'skills']]], hidden: ['playground'], tabs: ['home', 'jobs'] });
    const learning = host.querySelector('[role="group"][aria-label="Learning"]');
    const labels = [...learning.querySelectorAll('a')].map((a) => a.textContent);
    expect(labels).toEqual(['Courses', 'Programs', 'Learning paths', 'Practice zone', 'Company prep']); // PR D1: a menu saved before takes the new layout and keeps its hiding; Skill checks is on My progress now
    expect(host.querySelector('[role="group"][aria-label="Learning"]').textContent).not.toContain('Contests'); // a Practice card now
    expect(labels).not.toContain('Code playground'); // still hidden by them
    expect(side().textContent).toContain('Mock tests'); // Admin's new item, in its own section
    expect([...host.querySelectorAll('.me-tabs [data-tab]')].map((t) => t.textContent)).toEqual(['Home', 'Applications']); // PR D1: My applications; Jobs is the job search
  });
});

describe('PR D1: Jobs and Jobs automation in the /me menu', () => {
  const linkFor = (label) => [...side().querySelectorAll('a')].find((a) => a.textContent === label);
  it('shows both sections with Admin’s rename; one item per page, so My applications is lit on any filter', async () => {
    await mount('/me/jobs?by=auto');
    expect(host.querySelector('[role="group"][aria-label="Work"]')).not.toBeNull(); // the Jobs section, renamed by Admin
    const auto = host.querySelector('[role="group"][aria-label="Jobs automation"]');
    expect([...auto.querySelectorAll('a')].map((a) => a.textContent)).toEqual(['Auto Apply', 'Integrations', 'Job alerts']);
    expect(linkFor('My applications').getAttribute('aria-current')).toBe('page');
    expect(linkFor('My applications').className).toContain('active');
    expect(linkFor('Job alerts').getAttribute('href')).toBe('/me/settings#job-alerts');
    expect(linkFor('Jobs').getAttribute('href')).toBe('/me/find-jobs');
    expect(linkFor('Saved jobs')).toBeUndefined(); // a tab of Jobs now
    expect(linkFor('Jobs for you')).toBeUndefined();
    expect(linkFor('Auto Apply results')).toBeUndefined(); // a filter of My applications now
  });
  it('lights My applications on /me/jobs', async () => {
    await mount('/me/jobs');
    expect(linkFor('My applications').getAttribute('aria-current')).toBe('page');
  });
  it('a menu saved after the split keeps its order and hiding', async () => {
    await mount('/me/resumes', { groups: [['Jobs', ['hire', 'jobs', 'findjobs', 'integrations', 'auto']]], hidden: ['auto'], tabs: ['home', 'jobs'] });
    const manual = host.querySelector('[role="group"][aria-label="Work"]');
    expect([...manual.querySelectorAll('a')].map((a) => a.textContent).slice(0, 3)).toEqual(['Ready to join', 'My applications', 'Jobs']);
    const auto = host.querySelector('[role="group"][aria-label="Jobs automation"]');
    const labels = [...auto.querySelectorAll('a')].map((a) => a.textContent);
    expect(labels).toEqual(['Integrations', 'Job alerts']); // Auto Apply hidden by them
    expect(host.querySelector('[data-testid="me-hidden"]')).toBeNull(); // PR MS: no Hidden list in the menu any more
  });
  it('the section art: Jobs automation has its own shape', () => {
    expect(artFor('/me/jobs', '?by=auto')).toEqual(SECTION_ART['Manual apply']); // PR D1: a filter of My applications
    expect(artFor('/me/jobs', '')).toEqual(SECTION_ART['Manual apply']);
    expect(artFor('/me/integrations')).toEqual(SECTION_ART['Jobs automation']);
    expect(artFor('/me/progress', '?tab=certificates')).toEqual(SECTION_ART.More);
    expect(artFor('/me/settings')).toEqual(SECTION_ART.More); // Job alerts (#job-alerts) doesn't take Settings' art
    expect(artFor('/me/jobs', '?by=all')).toEqual(SECTION_ART['Manual apply']);
    expect(SECTION_ART['Jobs automation'][0]).not.toBe(SECTION_ART['Manual apply'][0]);
  });
  it('activeKeys: a ?query or #part counts; a plain link gives way to it on the same page', () => {
    const e = [{ key: 'jobs', to: '/me/jobs' }, { key: 'autoresults', to: '/me/jobs?by=auto' }, { key: 'settings', to: '/me/settings' }, { key: 'alerts', to: '/me/settings#job-alerts' }, { key: 'x', to: 'https://example.org', external: true }];
    expect([...activeKeys(e, '/me/jobs', '?by=auto')]).toEqual(['autoresults']);
    expect([...activeKeys(e, '/me/jobs', '?by=all')]).toEqual(['jobs']);
    expect([...activeKeys(e, '/me/settings', '', '#job-alerts')]).toEqual(['alerts']);
    expect([...activeKeys(e, '/me/settings', '', '')]).toEqual(['settings']);
    expect([...activeKeys([{ key: 'home', to: '/me' }], '/me/jobs')]).toEqual([]); // Home only on /me itself
  });
  it('the status line: on with today’s numbers, or Off with a Turn on link', () => {
    host = document.createElement('div');
    document.body.appendChild(host);
    root = createRoot(host);
    const t = (k, v) => ({ 'aa.menu.on': `Auto Apply on, ${v?.sent} sent today, ${v?.needs} needs you`, 'aa.menu.off': 'Off', 'aa.menu.turnOn': 'Turn on' }[k]);
    act(() => root.render(<MemoryRouter><AutoStatusLine t={t} d={{ on: true, today: { applied: 3, needsAnswer: 1, waiting: 2, ready: 1 } }} /></MemoryRouter>));
    const on = host.querySelector('[data-testid="aa-menu-status"]');
    expect(on.textContent).toBe('Auto Apply on, 3 sent today, 4 needs you');
    expect(on.getAttribute('href')).toBe('/me/jobs?by=auto');
    act(() => root.render(<MemoryRouter><AutoStatusLine t={t} d={{ on: false, today: { applied: 0 } }} /></MemoryRouter>));
    expect(host.querySelector('[data-testid="aa-menu-status"]').textContent).toBe('Off Turn on');
    expect(host.querySelector('[data-testid="aa-menu-turn-on"]').getAttribute('href')).toBe('/me/auto-apply/v2');
    act(() => root.render(<MemoryRouter><AutoStatusLine t={t} d={null} /></MemoryRouter>));
    expect(host.querySelector('[data-testid="aa-menu-status"]')).toBeNull();
  });
});
