// @vitest-environment happy-dom
// One Auto Apply page (/me/auto-apply/v2): old URLs (/me/auto-apply, ?tab=, sub paths, #needs / #ready) land on the
// matching tab; 2.0 has the "Resume score" tab (the fix list with the ATS score) and "See what to fix" stays inside
// 2.0; "Earlier" shows the first Auto Apply's lists for people who set it up; people the launch switch doesn't let in
// see the first Auto Apply as tabs on the same URL (never a dead end); the menu, the phone bar and the Home Auto Apply
// card open the merged page.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { renderToStaticMarkup } from 'react-dom/server';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let v2Open = true;
let v1 = {};
const V2 = {
  public: true, siteOn: true, on: false, consent: { at: null, text: 'Nm7 may apply for me.' }, gate: { ok: false, score: 41, need: 60 },
  rules: { roles: [], mode: 'approve', cities: [], remote: false, experience: [], minSalary: null, noticePeriod: null, jobTypes: [], avoid: [], dailyLimit: 10 },
  limits: { maxDailyLimit: 25 }, thresholds: { auto: 70, suggest: 55 }, morning: null, learning: [], counts: { ready: 0, approvals: 0, waiting: 0, suggested: 0 }, inboxUnread: 0, today: { used: 0, limit: 10 }, pricing: null,
};
const SETTINGS = { setUp: false, on: false, roles: [], cities: [], remote: false, experience: [], minSalary: null, minScore: 70, dailyLimit: 10, avoid: [], jobTypes: [] };
const WEAK = { ok: false, score: 41, need: 60, resume: { id: 'r1', name: 'My resume' }, fixes: [{ key: 'summary', label: 'Write a summary', path: '/builder?start=section&sec=summary' }, { key: 'skills', label: 'Add skills', path: '/builder?start=section&sec=skills' }] };
const STRONG = { ok: true, score: 82, need: 60, resume: { id: 'r1', name: 'My resume' }, fixes: [] };
vi.mock('../../services/http', async (real) => {
  const mod = await real();
  return {
    ...mod,
    LIVE: false,
    http: vi.fn(async (url) => {
      if (url === '/api/me/auto-apply/v2') { if (!v2Open) throw Object.assign(new Error('Not found'), { status: 404 }); return V2; }
      if (url === '/api/me/auto-apply') return v1;
      if (url === '/api/me/auto-apply/suggest') return { roles: [], skills: [] };
      if (url === '/api/me/auto-apply/items') return { needsAnswer: [], waiting: [], ready: [], applied: [], queued: [], later: [] };
      if (url.endsWith('/tracker')) return { stages: [], items: [] };
      return {};
    }),
  };
});

const { autoApplyRedirect, isAaPage, aaTab, AA_PATH } = await import('../../lib/autoApplyPath');
const { default: AutoApply } = await import('./AutoApply');
const { classicTab, ResumeFix } = await import('./AutoApplyClassic');
const { shownTabs } = await import('./AutoApplyV2');

let host; let root;
const q = (sel) => document.querySelector(sel);
function Where() { const l = useLocation(); return <i data-testid="where" data-url={`${l.pathname}${l.search}${l.hash}`} />; }
const show = async (url) => {
  await act(async () => {
    root.render(<MemoryRouter key={url} initialEntries={[url]}><Routes><Route path="/me/auto-apply/*" element={<><AutoApply /><Where /></>} /></Routes></MemoryRouter>);
  });
  for (let i = 0; i < 5; i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); // the lazy 2.0 chunk and the loads
};
const where = () => q('[data-testid="where"]').getAttribute('data-url');

describe('old Auto Apply URLs go to the one page', () => {
  it('maps paths, ?tab= and anchors to the matching tab', () => {
    expect(autoApplyRedirect('/me/auto-apply')).toBe('/me/auto-apply/v2');
    expect(autoApplyRedirect('/me/auto-apply/')).toBe('/me/auto-apply/v2');
    expect(autoApplyRedirect('/me/auto-apply', '?tab=rules')).toBe('/me/auto-apply/v2?tab=rules');
    expect(autoApplyRedirect('/me/auto-apply', '?tab=settings')).toBe('/me/auto-apply/v2?tab=rules');
    expect(autoApplyRedirect('/me/auto-apply', '?tab=ready&item=i9')).toBe('/me/auto-apply/v2?tab=ready&item=i9');
    expect(autoApplyRedirect('/me/auto-apply/rules')).toBe('/me/auto-apply/v2?tab=rules');
    expect(autoApplyRedirect('/me/auto-apply/resume')).toBe('/me/auto-apply/v2?tab=fix');
    expect(autoApplyRedirect('/me/auto-apply/tracker/x')).toBe('/me/auto-apply/v2?tab=tracker');
    expect(autoApplyRedirect('/me/auto-apply/v2/replies')).toBe('/me/auto-apply/v2?tab=replies');
    expect(autoApplyRedirect('/me/auto-apply', '', '#needs')).toBe('/me/auto-apply/v2?tab=applied#needs');
    expect(autoApplyRedirect('/me/auto-apply', '', '#ready')).toBe('/me/auto-apply/v2?tab=applied#ready');
    expect(autoApplyRedirect('/me/auto-apply/nonsense', '?tab=<script>')).toBe('/me/auto-apply/v2'); // unknown: no tab
    expect(autoApplyRedirect('/me/auto-apply', '?tab=prep&item=i1&from=replies')).toBe('/me/auto-apply/v2?tab=prep&item=i1&from=replies');
    expect(isAaPage('/me/auto-apply/v2')).toBe(true);
    expect(isAaPage('/me/auto-apply/v2/')).toBe(true);
    expect(isAaPage('/me/auto-apply')).toBe(false);
    expect(aaTab('fix')).toBe(`${AA_PATH}?tab=fix`);
  });
});

describe('the merged page', () => {
  beforeEach(() => {
    v2Open = true; v1 = { settings: SETTINGS, gate: WEAK, limits: { maxDailyLimit: 25, companyCap: 1 }, siteOn: true, previewLeft: 0 };
    host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
  });
  afterEach(() => { act(() => root.unmount()); host.remove(); });

  it('/me/auto-apply opens 2.0; deep links keep their tab', async () => {
    await show('/me/auto-apply');
    expect(where()).toBe('/me/auto-apply/v2');
    expect(q('[data-testid="aa2"]')).not.toBeNull();
    await show('/me/auto-apply?tab=fix');
    expect(where()).toBe('/me/auto-apply/v2?tab=fix');
    expect(q('[data-testid="aa2-tab-fix"]').getAttribute('aria-current')).toBe('page');
  });

  it('2.0: the Resume score tab shows the ATS score and the fix list; "See what to fix" stays in 2.0', async () => {
    await show('/me/auto-apply/v2');
    const see = q('[data-testid="aa2-see-fix"]');
    expect(see.getAttribute('href')).toBe('/me/auto-apply/v2?tab=fix');
    expect(q('[data-testid="aa2-tab-fix"]').textContent).toContain('Resume score');
    expect(q('[data-testid="aa2-tab-fix"] .aa2-badge').textContent).toBe('2');
    await act(async () => { see.click(); });
    expect(where()).toBe('/me/auto-apply/v2?tab=fix');
    const gate = q('[data-testid="aa-gate"]');
    expect(gate.textContent).toContain('Your resume needs a little work first');
    expect(gate.textContent).toContain('41');
    expect([...gate.querySelectorAll('[data-testid="aa-fixes"] a')].map((a) => a.getAttribute('href'))).toEqual(['/builder?start=section&sec=summary', '/builder?start=section&sec=skills']);
    expect(document.body.innerHTML).not.toMatch(/href="\/me\/auto-apply"/); // never back to the old page
  });

  it('2.0: "Earlier" only for people who set up the first Auto Apply; it shows its lists and Pause', async () => {
    await show('/me/auto-apply/v2');
    expect(q('[data-testid="aa2-tab-applied"]')).toBeNull();
    v1 = { ...v1, settings: { ...SETTINGS, setUp: true, on: true }, gate: STRONG };
    await show('/me/auto-apply/v2?tab=applied');
    expect(q('[data-testid="aa2-tab-applied"]').textContent).toBe('Earlier');
    expect(q('[data-testid="aa-earlier"]')).not.toBeNull();
    expect(q('[data-testid="aa-pause"]')).not.toBeNull();
    expect(q('[data-testid="aa-needs"]')).not.toBeNull();
    expect(shownTabs({ settings: { setUp: false } }, 'tracker').map(([k]) => k)).not.toContain('applied');
    expect(shownTabs({ settings: { setUp: false } }, 'applied').map(([k]) => k)).toContain('applied');
  });

  it('2.0 hidden by the launch switch: the first Auto Apply on the same URL, as tabs, not a dead end', async () => {
    v2Open = false;
    await show('/me/auto-apply');
    expect(where()).toBe('/me/auto-apply/v2');
    expect(q('[data-testid="aa2-missing"]')).toBeNull();
    expect(q('[data-testid="auto-apply"]')).not.toBeNull();
    // not set up yet: Rules first, with the gate and the form (Start is off while the resume is weak)
    expect(q('[data-testid="aa2-tab-rules"]').getAttribute('aria-current')).toBe('page');
    expect(q('[data-testid="aa-gate"]')).not.toBeNull();
    expect(q('[data-testid="aa-save"]').disabled).toBe(true);
    expect(q('[data-testid="aa2-tab-applied"]')).toBeNull();
    await act(async () => { q('[data-testid="aa2-tab-fix"]').click(); });
    expect(where()).toBe('/me/auto-apply/v2?tab=fix');
    expect(q('[data-testid="aa-form"]')).toBeNull();
    expect(q('[data-testid="aa-gate"] [data-testid="aa-fixes"]').children.length).toBe(2);
  });

  it('2.0 hidden, set up: Applied first with the status; a 2.0 link (#needs, ?tab=ready) shows the lists', async () => {
    v2Open = false;
    v1 = { ...v1, settings: { ...SETTINGS, setUp: true, on: true }, gate: STRONG, previewLeft: 2 };
    await show('/me/auto-apply#needs');
    expect(where()).toBe('/me/auto-apply/v2?tab=applied#needs');
    expect(q('[data-testid="aa-status"]')).not.toBeNull();
    expect(q('[data-testid="aa-preview"]')).not.toBeNull();
    expect(q('[data-testid="aa-needs"]')).not.toBeNull();
    await show('/me/auto-apply/v2?tab=ready');
    expect(q('[data-testid="aa2-tab-applied"]').getAttribute('aria-current')).toBe('page');
    expect(classicTab('ready', true)).toBe('applied');
    expect(classicTab('ready', false)).toBe('rules');
    expect(classicTab('fix', false)).toBe('fix');
    expect(classicTab(null, true)).toBe('applied');
  });
});

describe('the resume check', () => {
  const t = (k, v) => (v ? `${k}:${JSON.stringify(v)}` : k);
  it('a passing resume says it is ready (in the tab), and nothing in the rules', () => {
    expect(renderToStaticMarkup(<MemoryRouter><ResumeFix g={STRONG} t={t} /></MemoryRouter>)).toBe('');
    const h = renderToStaticMarkup(<MemoryRouter><ResumeFix g={STRONG} t={t} always /></MemoryRouter>);
    expect(h).toContain('data-testid="aa-fix-ok"');
    expect(h).toContain('ATS score 82 of 100. Auto Apply needs 60.');
  });
  it('no resume yet: make one', () => {
    const h = renderToStaticMarkup(<MemoryRouter><ResumeFix g={{ ok: false, score: null, need: 60, resume: null, fixes: [{ key: 'resume', path: '/builder' }] }} t={t} /></MemoryRouter>);
    expect(h).toContain('aa.gate.noResume');
    expect(h).toContain('href="/builder"');
  });
});

describe('links to Auto Apply open the merged page', () => {
  it('the side menu, the More sheet and the phone bar', async () => {
    const { ME_NAV, meGroups } = await import('./MeLayout');
    const { phoneTabs } = await import('../../lib/meTabs');
    expect(ME_NAV.find(([k]) => k === 'auto')[1]).toBe('/me/auto-apply/v2');
    expect(meGroups(false).some(([, keys]) => keys.includes('auto'))).toBe(true);
    expect(phoneTabs(true)).toContain('auto');
    expect(ME_NAV.filter(([, to]) => to === '/me/auto-apply')).toEqual([]);
  });
  it('the Home Auto Apply card without 2.0 goes to the lists tab', async () => {
    // a fresh copy of the card with the server on (this file's http mock is offline), fake numbers
    vi.resetModules();
    const SUM = { setUp: true, on: true, today: { applied: 4, needsAnswer: 2, ready: 3, waiting: 0 }, week: { applied: 0, viewed: 0, shortlisted: 0, interviews: 0, tips: [] } };
    vi.doMock('../../services/http', async (real) => ({ ...(await real()), LIVE: true, http: vi.fn(async (url) => (url === '/api/me/auto-apply/summary' ? SUM : {})) }));
    const { default: AutoSummaryCard } = await import('./AutoSummaryCard');
    const el = document.createElement('div'); document.body.appendChild(el);
    const r = createRoot(el);
    await act(async () => { r.render(<MemoryRouter><AutoSummaryCard /></MemoryRouter>); });
    for (let i = 0; i < 5 && !el.querySelector('[data-testid="aa-summary"]'); i += 1) await act(async () => { await new Promise((res) => setTimeout(res, 0)); });
    const hrefs = [...el.querySelectorAll('.maa-today a')].map((a) => a.getAttribute('href'));
    expect(hrefs).toEqual(['/me/jobs', '/me/auto-apply/v2?tab=applied#needs', '/me/auto-apply/v2?tab=applied#ready']);
    act(() => r.unmount()); el.remove();
    vi.doUnmock('../../services/http'); vi.resetModules();
  });
});
