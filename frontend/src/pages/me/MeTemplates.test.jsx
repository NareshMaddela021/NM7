// @vitest-environment happy-dom
// /me/templates: the dashboard's Templates page (side menu stays, "Templates" highlighted), the Templates tab by
// default and Ready resumes with ?tab=ready; the menu item opens it; ready resume links for signed-in people open the
// Ready resumes tab; a ready resume opens large with "Use this resume", then the four steps (step 1: basic details
// and links).
import { describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../../services/http', async (real) => ({ ...(await real()), http: vi.fn(async () => { throw Object.assign(new Error('offline'), { status: 0 }); }) }));
vi.mock('../../lib/auth', async (orig) => ({ ...(await orig()), useAuth: () => ({ ready: true, user: { id: 'c1', role: 'customer', name: 'Asha' } }) }));

const { default: MeLayout, ME_NAV, meGroups } = await import('./MeLayout');
const { default: MeTemplates, ReadyUse, tabOf } = await import('./MeTemplates');
const { ME_READY_PATH } = await import('../builder/StartCards');
const { SAMPLES } = await import('../../lib/readyResumes');

// rendered in the page (the store needs a browser), the HTML read back, then taken down
const render = (el) => {
  const div = document.createElement('div');
  document.body.appendChild(div);
  const root = createRoot(div);
  act(() => root.render(el));
  const h = document.body.innerHTML;
  act(() => root.unmount());
  div.remove();
  return h;
};
const inDashboard = (url) => render(
  <MemoryRouter initialEntries={[url]}>
    <Routes><Route path="/me" element={<MeLayout />}><Route path="templates" element={<MeTemplates />} /></Route></Routes>
  </MemoryRouter>,
);
const src = (p) => readFileSync(fileURLToPath(new URL(p, import.meta.url)), 'utf8');

describe('Templates inside the dashboard', () => {
  it('the menu item opens /me/templates, in the Resume tools group', () => {
    expect(ME_NAV.find(([k]) => k === 'templates')[1]).toBe('/me/templates');
    for (const student of [false, true]) expect(meGroups(student).find(([g]) => g === 'Resume tools')[1]).toContain('templates');
  });

  it('renders inside the dashboard with the Templates tab open by default', () => {
    const h = inDashboard('/me/templates');
    expect(h).toContain('aria-label="My dashboard"'); // the side menu is there
    expect(h).toMatch(/<a[^>]*aria-current="page"[^>]*href="\/me\/templates"|<a[^>]*href="\/me\/templates"[^>]*aria-current="page"/);
    expect(h).toContain('data-testid="me-templates"');
    expect(h).toContain('aria-selected="true" data-testid="mt-tab-templates"');
    expect(h).toContain('aria-selected="false" data-testid="mt-tab-ready"');
    expect(h).toContain('data-tab="templates"');
    expect(h).toContain('data-testid="template-grid"');
    expect(h).toContain('Sample resume');
    expect(h).toContain('With photo');
    expect(h).not.toContain('data-testid="ready-search"');
    expect(inDashboard('/me/templates?tab=templates')).toContain('data-testid="template-grid"');
  });

  it('?tab=ready shows the ready resumes with the search and the course chips', () => {
    const h = inDashboard('/me/templates?tab=ready');
    expect(h).toContain('data-tab="ready"');
    expect(h).toContain('aria-selected="true" data-testid="mt-tab-ready"');
    expect(h).toContain('data-testid="ready-search"');
    expect(h).toContain('aria-label="Course groups"');
    expect(h).not.toContain('data-testid="template-grid"');
    expect((h.match(/data-testid="ready-[a-z0-9-]+"/g) || []).filter((x) => SAMPLES.some((s) => x === `data-testid="ready-${s.id}"`))).toHaveLength(SAMPLES.length);
    expect(SAMPLES.length).toBe(43);
    expect(tabOf(new URLSearchParams('tab=ready'))).toBe('ready');
    expect(tabOf(new URLSearchParams('tab=other'))).toBe('templates');
  });

  it('the Ready resumes heading says 4 steps and download (the builder is optional), and the old line is gone', () => {
    const h = inDashboard('/me/templates?tab=ready');
    expect(h).toContain('Pick your course, add your details in 4 steps and download it.');
    expect(h).not.toContain('edit it in the builder');
    expect(src('./MeTemplates.jsx')).not.toContain('edit it in the builder');
  });

  it('a ready resume opens large with Use this resume, then step 1 of the four steps', () => {
    const s = SAMPLES[0];
    const look = render(<MemoryRouter><ReadyUse s={s} onClose={() => {}} /></MemoryRouter>);
    expect(look).toContain('role="dialog"');
    expect(look).toContain('Use this resume');
    expect(look).toContain('>Close<');
    expect(look).not.toContain('<dialog');
    const ask = render(<MemoryRouter><ReadyUse s={s} onClose={() => {}} startAsk /></MemoryRouter>);
    expect(ask).toContain('Step 1 of 4');
    for (const l of ['Full name', 'Email', 'Phone', 'City', 'Experience level', 'LinkedIn', 'GitHub (optional)', 'Portfolio or website (optional)']) expect(ask).toContain(l);
  });

  it('ready resume links for signed-in people open /me/templates?tab=ready', () => {
    expect(ME_READY_PATH).toBe('/me/templates?tab=ready');
    expect(src('./NewResume.jsx')).toContain('nav(ME_READY_PATH)');
    expect(src('./NewResume.jsx')).not.toContain("'/ready-resumes'");
    expect(src('../Builder.jsx')).toContain("navigate(customer ? ME_READY_PATH : '/ready-resumes')");
  });
});
