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

const { default: MeLayout, MeHead } = await import('./MeLayout');

const ADMIN = {
  groups: [],
  hidden: [],
  tabs: ['home', 'practice', 'resumes'],
  names: { practice: 'Practice zone', resumes: 'CV studio' },
  groupNames: { Jobs: 'Work' },
  heading: ['practice'],
  sections: [{ id: 's_tests1', name: 'Tests &amp; more' }],
  items: [
    { key: 'x_mock01', name: 'Mock tests', icon: 'book', to: '/me/practice/mock', external: false, section: 's_tests1' },
    { key: 'x_gov001', name: 'Govt jobs', icon: 'globe', to: 'https://example.org/jobs', external: true, section: 'Jobs' },
    { key: 'x_bad001', name: 'Bad link', icon: 'link', to: 'javascript:alert(1)', external: true, section: 'Jobs' },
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
    expect(mock.getAttribute('href')).toBe('/me/practice/mock');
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
    expect(labels.slice(0, 4)).toEqual(['Courses', 'Learning paths', 'Practice zone', 'Skill checks']); // Courses is new: first in its group
    expect(labels).not.toContain('Code playground'); // still hidden by them
    expect(side().textContent).toContain('Mock tests'); // Admin's new item, in its own section
    expect([...host.querySelectorAll('.me-tabs [data-tab]')].map((t) => t.textContent)).toEqual(['Home', 'Jobs']);
  });
});
