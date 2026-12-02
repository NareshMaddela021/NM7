// @vitest-environment happy-dom
// PR C: the /jobs search page. The state comes from the address and goes back into it (shareable), filters show
// each value's count, a fixed typo and the words read as filters are said, "No exact match" says what was let go
// and shows the nearby jobs, a few exact matches get nearby jobs below them, and saving a search asks for consent
// next to the daily email.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let who = null;
let answer;
const calls = [];
const saved = [];
let mine = { excludeStaffing: false, excludeCompany: [], at: null };
const mineCalls = [];
vi.mock('../../lib/auth', () => ({ useAuth: () => ({ user: who }) }));
vi.mock('../../components/Header', () => ({ default: () => null }));
vi.mock('../../components/SiteFooter', () => ({ default: () => null }));
vi.mock('../../components/LangSwitch', () => ({ default: () => null }));
vi.mock('../../components/PageHero', () => ({ PageArt: () => null }));
vi.mock('./HiringLane', () => ({ default: () => <section data-testid="hiring-lane" /> }));
vi.mock('./Jobs', () => ({
  JobCard: ({ job, extra, testId = 'job-card' }) => <article data-testid={testId}>{job.title}{extra}</article>,
  JobPreview: () => null,
}));
vi.mock('../../lib/jobBoard', () => ({ listSaved: () => Promise.resolve({ items: [] }), loadSaved: () => {}, useSaved: () => ({ count: 0 }) }));
vi.mock('../../lib/jobSearch', async (orig) => {
  const real = await orig();
  return {
    ...real,
    search: (s) => { calls.push(real.toQuery(s)); return Promise.resolve(answer); },
    listSearches: () => Promise.resolve({ items: [], max: 10, consent: { purpose: 'job_search_alerts', text: 'We email new jobs for your saved search at most once a day.', granted: false } }),
    saveSearch: (body) => { saved.push(body); return Promise.resolve({ item: { id: 's1' } }); },
    suggestWords: () => Promise.resolve({ items: [] }),
    getExcludeDefault: () => { mineCalls.push(['get']); return Promise.resolve(mine); },
    saveExcludeDefault: (st) => { mineCalls.push(['put', st]); mine = { excludeStaffing: st.excludeStaffing === 'true', excludeCompany: st.excludeCompany || [], at: 1 }; return Promise.resolve(mine); },
    clearExcludeDefault: () => { mineCalls.push(['delete']); mine = { excludeStaffing: false, excludeCompany: [], at: null }; return Promise.resolve(mine); },
  };
});

const { JobsList } = await import('./JobSearch');

const FACETS = {
  experience: [{ value: 'fresher', count: 12 }, { value: '1_3', count: 4 }],
  city: [{ value: 'Hyderabad', count: 9 }, { value: 'Pune', count: 3 }],
  work: [{ value: 'onsite', count: 10 }, { value: 'remote', count: 2 }],
  job_type: [{ value: 'full_time', count: 12 }], salary: [], posted: [{ value: '24h', count: 2 }],
  company: [{ value: 'Acme', count: 5 }], skills: [{ value: 'SQL', count: 7 }], education: [],
};
const job = (id, title) => ({ id, slug: id, title, company: { name: 'Acme' } });

let root; let host; let where;
function Where() { where = useLocation(); return null; }
async function open(path) {
  window.history.replaceState(null, '', path); // the filter setters read the address bar (lib/liveParams)
  await act(async () => root.render(
    <MemoryRouter initialEntries={[path]}><Routes><Route path="/jobs" element={<><JobsList /><Where /></>} /></Routes></MemoryRouter>,
  ));
  await act(async () => {});
}
const text = () => host.textContent;
const byTest = (id) => host.querySelector(`[data-testid="${id}"]`);

describe('/jobs search page', () => {
  beforeEach(() => {
    who = null; calls.length = 0; saved.length = 0; mineCalls.length = 0;
    mine = { excludeStaffing: false, excludeCompany: [], at: null };
    answer = { items: [job('a', 'Data Analyst'), job('b', 'MIS Executive')], total: 2, page: 1, pages: 1, facets: FACETS, sort: 'relevance', match: 'signed_out',
      understood: { corrected: [{ from: 'analist', to: 'analyst' }], cities: ['Hyderabad'], families: ['Data analyst'] }, nearby: null };
    host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
  });
  afterEach(() => { act(() => root.unmount()); host.remove(); });

  it('searches with the address, shows counts per filter value and what the words were taken to mean', async () => {
    await open('/jobs?q=analist+hyderabad&experience=fresher');
    expect(calls).toEqual(['q=analist+hyderabad&experience=fresher']);
    expect(byTest('jobs-count').textContent).toBe('2 jobs');
    expect([...host.querySelectorAll('[data-testid="job-card"]')].map((x) => x.textContent)).toEqual(['Data Analyst', 'MIS Executive']);
    expect(byTest('search-understood').textContent).toBe('Showing results for “analyst”. You typed “analist”. From your search: Hyderabad. Also showing similar roles: Data analyst.');
    const exp = byTest('facet-experience');
    expect(exp.querySelector('legend').textContent).toBe('Experience');
    expect([...exp.querySelectorAll('label')].map((l) => l.textContent)).toEqual(['Fresher12', '1–3 years4']);
    expect(exp.querySelector('input').checked).toBe(true);
    expect(byTest('facet-city').textContent).toContain('Hyderabad9');
    expect(host.querySelector('#f-sort').value).toBe('relevance');
  });

  it('a filter picked goes into the address (several cities at once)', async () => {
    await open('/jobs?q=analyst&city=Hyderabad');
    const pune = [...byTest('facet-city').querySelectorAll('label')].find((l) => l.textContent.startsWith('Pune')).querySelector('input');
    await act(async () => { pune.click(); });
    await act(async () => {});
    expect(where.search).toBe('?q=analyst&city=Hyderabad%2CPune');
    expect(calls.at(-1)).toBe('q=analyst&city=Hyderabad%2CPune');
  });

  it('no exact match: says so, says what was let go, and shows the nearby jobs', async () => {
    answer = { ...answer, items: [], total: 0, understood: {}, nearby: { total: 1, relaxed: [{ kind: 'experience', values: ['1_3', 'not_stated'] }, { kind: 'dropped', filter: 'salary_min' }], items: [job('c', 'Java Developer')] } };
    await open('/jobs?q=java+developer&experience=fresher&salary=1200000');
    expect(byTest('jobs-nearby-note').textContent).toBe('No exact match for “java developer”. Showing nearby: 1–3 years, any salary.');
    expect(byTest('jobs-empty')).toBeNull();
    expect([...host.querySelectorAll('[data-testid="job-card-nearby"]')].map((x) => x.textContent)).toEqual(['Java Developer']);
    expect(host.querySelectorAll('[data-testid="job-card"]')).toHaveLength(0);
  });

  it('a few exact matches: nearby jobs below them, never counted with them', async () => {
    answer = { ...answer, items: [job('a', 'Helpdesk Executive')], total: 1, nearby: { total: 2, relaxed: [{ kind: 'remote' }, { kind: 'dropped', filter: 'city' }], items: [job('d', 'Customer Support Executive')] } };
    await open('/jobs?q=customer+support&city=Chennai');
    expect(byTest('jobs-count').textContent).toBe('1 job');
    expect(byTest('jobs-nearby').textContent).toContain('Only a few exact matches. More jobs like this: remote jobs, other cities.');
    expect(host.querySelectorAll('[data-testid="job-card-nearby"]')).toHaveLength(1);
  });

  it('the same job in more places is one card that lists them, and the count says what it counts', async () => {
    answer = { ...answer, items: [{ ...job('a', 'Customer Support Executive'), places: [{ slug: 'cse-mohali', city: 'Mohali' }, { slug: 'cse-noida', city: 'Noida' }], placesTotal: 2 }, job('b', 'Helpdesk Executive')], total: 2, postings: 4 };
    await open('/jobs?q=customer+support');
    expect(byTest('jobs-count').textContent).toBe('2 jobs (4 postings: the same job in more places is one card)');
    const places = byTest('job-places');
    expect(places.querySelector('summary').textContent).toBe('Also in 2 more places');
    expect([...places.querySelectorAll('a')].map((a) => [a.textContent, a.getAttribute('href')])).toEqual([['Mohali', '/jobs/cse-mohali'], ['Noida', '/jobs/cse-noida']]);
    expect(host.querySelectorAll('[data-testid="job-places"]')).toHaveLength(1);
  });

  it('nothing at all: the plain empty message', async () => {
    answer = { ...answer, items: [], total: 0, understood: {}, nearby: null };
    await open('/jobs?q=zzzz');
    expect(byTest('jobs-empty').textContent).toContain('No jobs match these filters.');
  });

  it('shows the Companies hiring on Nm7 lane first on the plain feed for a signed-in seeker only', async () => {
    await open('/jobs');
    expect(byTest('hiring-lane')).toBeNull();
    act(() => root.unmount());
    root = createRoot(host);
    who = { id: 'u1', role: 'customer' };
    await open('/jobs');
    expect(byTest('hiring-lane')).not.toBeNull();
  });

  it('signed out: saving asks to sign in; signed in: the daily email needs the consent ticked', async () => {
    await open('/jobs?q=analyst');
    expect(text()).toContain('Sign in to save this search');
    who = { id: 'u1', role: 'customer' };
    await open('/jobs?q=analyst&sort=new');
    expect(byTest('hiring-lane')).toBeNull(); // the Companies hiring on Nm7 lane: not over a search
    await act(async () => { byTest('save-search-open').click(); });
    await act(async () => {});
    const form = byTest('save-search');
    const alert = [...form.querySelectorAll('label')].find((l) => l.textContent.includes('Email me new jobs')).querySelector('input');
    await act(async () => { alert.click(); });
    expect(byTest('search-consent').textContent).toContain('at most once a day');
    const agree = [...byTest('search-consent').querySelectorAll('label')].find((l) => l.textContent.includes('I agree')).querySelector('input');
    expect(agree.required).toBe(true);
    await act(async () => { agree.click(); });
    await act(async () => { form.requestSubmit(); });
    await act(async () => {});
    expect(saved).toEqual([{ query: 'q=analyst', name: '', alert: true, consent: true }]);
    expect(text()).toContain('Search saved.');
  });

  it('p2d: Exclude staffing agencies and a chosen company go into the address (and so into a saved search)', async () => {
    await open('/jobs?q=analyst');
    await act(async () => { byTest('exclude-staffing').click(); });
    await act(async () => {});
    expect(where.search).toBe('?q=analyst&excludeStaffing=true');
    window.history.replaceState(null, '', `/jobs${where.search}`); // what the browser's address bar would say
    const box = host.querySelector('#js-exclude-co');
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
    await act(async () => { setter.call(box, 'Acme'); box.dispatchEvent(new Event('input', { bubbles: true })); });
    await act(async () => { byTest('exclude-add').click(); });
    await act(async () => {});
    expect(where.search).toBe('?q=analyst&excludeStaffing=true&excludeCompany=Acme');
    expect(calls.at(-1)).toBe('q=analyst&excludeStaffing=true&excludeCompany=Acme');
    expect(byTest('facet-exclude').textContent).toContain('Acme ×');
  });

  it('Save as my default: saves the current exclusions, used next time, and can be cleared', async () => {
    await open('/jobs?q=analyst&excludeStaffing=true&excludeCompany=Acme');
    expect(byTest('exclude-default')).toBeNull(); // signed out: no default
    expect(mineCalls).toHaveLength(0);
    act(() => root.unmount()); root = createRoot(host);
    who = { id: 'u1', role: 'customer' };
    await open('/jobs?q=analyst&excludeStaffing=true&excludeCompany=Acme');
    expect(byTest('exclude-default-on')).toBeNull();
    await act(async () => { byTest('exclude-save-default').click(); });
    expect(mineCalls.at(-1)[0]).toBe('put');
    expect(mineCalls.at(-1)[1]).toMatchObject({ excludeStaffing: 'true', excludeCompany: ['Acme'] });
    expect(byTest('exclude-default-msg').textContent).toBe('Saved. Jobs will use this each time.');
    expect(byTest('exclude-default-on').textContent).toBe('Your default: Staffing agencies, Acme. It is used each time you open Jobs.');
    expect(byTest('exclude-save-default')).toBeNull(); // the same as the default: nothing to save
    // next visit, with no Exclude in the address: the default goes on the search
    act(() => root.unmount()); root = createRoot(host);
    calls.length = 0;
    await open('/jobs?q=analyst');
    expect(where.search).toBe('?q=analyst&excludeStaffing=true&excludeCompany=Acme');
    expect(calls.at(-1)).toBe('q=analyst&excludeStaffing=true&excludeCompany=Acme');
    // a link with its own Exclude keeps it
    act(() => root.unmount()); root = createRoot(host);
    await open('/jobs?q=analyst&excludeStaffing=true');
    expect(where.search).toBe('?q=analyst&excludeStaffing=true');
    expect(byTest('exclude-save-default')).not.toBeNull(); // differs from the default
    // clear it
    await act(async () => { byTest('exclude-clear-default').click(); });
    expect(mineCalls.at(-1)).toEqual(['delete']);
    expect(byTest('exclude-default-on')).toBeNull();
    expect(byTest('exclude-default-msg').textContent).toBe('Your default is cleared.');
    act(() => root.unmount()); root = createRoot(host);
    await open('/jobs?q=analyst');
    expect(where.search).toBe('?q=analyst');
  });

  it('other accounts (companies, experts) get no default', async () => {
    who = { id: 'c1', role: 'company' };
    await open('/jobs?q=analyst&excludeStaffing=true');
    expect(byTest('exclude-default')).toBeNull();
    expect(mineCalls).toHaveLength(0);
  });
});
