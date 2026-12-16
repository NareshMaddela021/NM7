// @vitest-environment happy-dom
// PR D1: the dashboard Home in 6 blocks (Hi and Today's set; Placement readiness with its five parts, the weakest part
// as the next step and "See details"; Continue your course; Practice activity; Jobs for you; Applications with the
// Auto Apply summary), blocks whose page Admin switched Off left out, /me?pass=1 opening Payments & orders > Upgrade,
// and "What do the scores mean?" naming Placement readiness (on My progress now). Fake data only.
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const READY = { overall: { score: 58, band: 'building', label: 'Building' }, skills: [{ key: 'coding', score: 70 }, { key: 'sql', score: 61 }, { key: 'aptitude', score: 40 }, { key: 'resume', score: 66 }, { key: 'interview', score: 52 }], points: { total: 120, week: 30 }, streak: { current: 3 } };
vi.mock('../../services/http', async (orig) => ({
  ...(await orig()),
  LIVE: true,
  http: vi.fn(async (path) => {
    const p = String(path).split('?')[0];
    if (p === '/api/me/readiness') return READY;
    if (p === '/api/me/points') return { stats: { total: 120, week: 30, currentStreak: 3, bestStreak: 5, activitiesYear: 40 }, grid: { weeks: [], months: [] }, cap: 50 };
    if (p === '/api/me/auto-apply/summary') return { setUp: true, on: true, today: { applied: 2, needsAnswer: 1, ready: 1, waiting: 0 }, week: { applied: 5, viewed: 2, shortlisted: 1, interviews: 1, tips: [] } };
    throw Object.assign(new Error('offline'), { status: 0 });
  }),
}));
vi.mock('../../lib/auth', async (orig) => ({ ...(await orig()), LIVE: true, useAuth: () => ({ ready: true, user: { id: 's1', role: 'student', name: 'Asha Rao' } }) }));
vi.mock('../../lib/daily', async (orig) => ({ ...(await orig()), useDaily: () => ({ data: { done: 2, total: 5 } }) }));
vi.mock('../../lib/jobBoard', async (orig) => ({ ...(await orig()), jobsForYou: () => Promise.resolve({ state: 'ok', items: [], saved: 0, applications: 0 }) }));

const { default: MeHome, ScoresExplained } = await import('./MeHome');
const { PlacementReadinessView, partsOf, weakestPart } = await import('./homeParts');
const { OffContext } = await import('./menuContext');

let root; let host;
afterEach(() => { if (root) act(() => root.unmount()); host?.remove(); root = null; });
function Where() { const l = useLocation(); return <span data-testid="at">{l.pathname + l.search}</span>; }
async function mount(url = '/me', offPages = []) {
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
  const offs = { pageOff: (k) => offPages.includes(k), linkOff: (to) => offPages.some((k) => to.startsWith(`/me/${k === 'findjobs' ? 'find-jobs' : k}`)) };
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[url]}>
        <OffContext.Provider value={offs}>
          <Routes><Route path="/me" element={<MeHome />} /><Route path="/me/orders" element={<Where />} /></Routes>
        </OffContext.Provider>
      </MemoryRouter>,
    );
  });
  for (let i = 0; i < 40 && !host.querySelector('[data-testid="home-activity"]') && !url.includes('pass'); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 25)); }); // the lazy blocks load their chunks
  }
}
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);

describe('Home in 6 blocks', () => {
  it('shows Hi and Today’s set, Placement readiness, the course, Practice activity, Jobs for you and Applications, in that order', async () => {
    await mount();
    const ids = ['home-hi', 'home-readiness', 'home-activity', 'jobs-for-you', 'home-apps', 'aa-summary'];
    const order = ids.map($);
    ids.forEach((id, i) => expect(order[i], id).not.toBeNull());
    for (let i = 1; i < order.length; i += 1) expect(order[i - 1].compareDocumentPosition(order[i]) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect($('home-hi').textContent).toContain('Today’s set: 2/5');
    expect($('home-readiness').textContent).toContain('Placement readiness');
    expect($('home-rd-score').textContent).toBe('58');
    // the blocks that moved off Home are not here
    for (const id of ['scores-explained', 'level-card', 'rd-card']) expect($(id)).toBeNull();
    expect(host.textContent).not.toMatch(/\bJob readiness\b/);
  });

  it('a block whose page Admin switched Off is left out', async () => {
    await mount('/me', ['findjobs', 'auto']);
    expect($('jobs-for-you')).toBeNull();
    expect($('aa-summary')).toBeNull();
    expect($('home-auto-apply')).toBeNull();
    expect($('home-apps')).not.toBeNull();
  });

  it('/me?pass=1 opens Payments & orders on its Upgrade tab', async () => {
    await mount('/me?pass=1');
    expect($('at').textContent).toBe('/me/orders?tab=upgrade&pass=1');
  });
});

describe('Placement readiness', () => {
  const draw = (d, offs = null) => {
    const el = document.createElement('div');
    el.innerHTML = renderToStaticMarkup(<MemoryRouter><OffContext.Provider value={offs}><PlacementReadinessView d={d} /></OffContext.Provider></MemoryRouter>);
    return (id) => el.querySelector(`[data-testid="${id}"]`);
  };
  it('one score, the five parts in order, and the weakest part as the next step', () => {
    const q = draw(READY);
    expect(q('home-rd-score').textContent).toBe('58');
    expect(['coding', 'sql', 'aptitude', 'resume', 'interview'].map((k) => q(`home-rd-${k}`).textContent)).toEqual(['Coding70', 'SQL61', 'Aptitude40', 'Resume66', 'Interview52']);
    expect(q('home-rd-aptitude').getAttribute('data-weak')).toBe('true');
    expect(q('home-rd-next-go').getAttribute('href')).toBe('/me/practice/aptitude');
    expect(q('home-rd-details').textContent).toContain('See details');
  });
  it('a part with no score yet comes first; ties go by the order shown; a page that is Off is skipped', () => {
    const parts = partsOf({ skills: [{ key: 'coding', score: 30 }, { key: 'sql', score: 30 }, { key: 'aptitude', score: 50 }, { key: 'resume', score: 90 }] });
    expect(weakestPart(parts).key).toBe('interview'); // no score yet
    expect(weakestPart(parts, (k) => k === 'interview').key).toBe('coding');
    expect(weakestPart(parts, () => true)).toBeNull();
    const q = draw({ skills: [{ key: 'interview', score: 10 }] }, { linkOff: (to) => to === '/me/interviews', pageOff: () => false });
    expect(q('home-rd-score').textContent).toBe('-');
    expect(q('home-rd-next-go').getAttribute('href')).not.toBe('/me/interviews');
  });
  it('the interview step opens interview practice', () => {
    const q = draw({ skills: ['coding', 'sql', 'aptitude', 'resume'].map((key) => ({ key, score: 80 })).concat({ key: 'interview', score: 20 }) });
    expect(q('home-rd-next-go').getAttribute('href')).toBe('/me/interviews');
  });
});

describe('ScoresExplained (on My progress)', () => {
  it('names Placement readiness as the main score and shows the other two numbers', () => {
    const out = renderToStaticMarkup(<MemoryRouter><ScoresExplained score={72} profilePct={85} /></MemoryRouter>);
    expect(out).toContain('What do the scores mean?');
    expect(out).toContain('<strong>Placement readiness</strong> (the main score on Home)');
    expect(out).toContain('Resume score (ATS): 72/100');
    expect(out).toContain('Profile complete: 85%');
    expect(out).not.toContain('Profile strength');
  });
});
