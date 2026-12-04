// PR C: the /jobs search page's state, all of it in the address (so a search can be shared or saved): the words,
// every filter (several values each where that makes sense), the sort. Plus the API calls: the search itself (with
// counts per filter value and nearby jobs when nothing matches exactly), the search box's suggestions, and saved
// searches with their daily alert email. Older links (/jobs?experience=fresher&city=Hyderabad, city=remote) still work.
import { http, LIVE } from '../services/http';

export const EXPERIENCE = ['internship', 'fresher', '0_1', '1_3', '3_5', '5_8', '8_12', '12_15', '15_plus'];
export const QUICK_EXPERIENCE = ['internship', 'fresher', '1_3', '3_5', '5_8', '8_plus'];
export const JOB_TYPES = ['full_time', 'internship', 'contract', 'part_time'];
export const WORK_TYPES = ['onsite', 'hybrid', 'remote'];
export const POSTED = ['24h', '3d', '7d'];
const POSTED_OK = ['6h', ...POSTED]; // 6h: older links
export const SALARIES = [200000, 300000, 500000, 800000, 1200000];
export const SALARY_MAX = [300000, 500000, 800000, 1200000, 2000000];
export const EDUCATION = ['10th', '12th', 'iti', 'diploma', 'graduate', 'postgraduate'];
export const SUPPORT = ['returners', 'immediate', 'inclusive', 'accessible'];
export const SORTS = ['relevance', 'new', 'match'];

// the address's keys, in this order; the list ones hold comma-separated values
export const LISTS = ['experience', 'city', 'workType', 'jobType', 'company', 'skills', 'excludeCompany'];
// p2d: excludeStaffing (true: no staffing agencies' jobs) and excludeCompany (companies to leave out); a saved search
// keeps them like any other filter
const KEYS = ['q', 'experience', 'city', 'workType', 'jobType', 'salary', 'salaryMax', 'posted', 'company', 'skills', 'education', 'support', 'level', 'excludeStaffing', 'excludeCompany', 'sort'];
const MAX_LIST = 10;

const clean = (v, n = 60) => String(v || '').replace(/\s+/g, ' ').trim().slice(0, n);
const list = (v, ok) => [...new Set(String(v || '').split(',').map((x) => clean(x)).filter((x) => x && (!ok || ok.includes(x))))].slice(0, MAX_LIST);

/** The search's state from the page's address (unknown values dropped). Lists are arrays, the rest strings. */
export function fromQuery(search) {
  const p = new URLSearchParams(search);
  const s = {
    q: clean(p.get('q'), 80),
    experience: list(p.get('experience'), [...EXPERIENCE, '8_plus']),
    city: list(p.get('city')),
    workType: list(p.get('workType'), WORK_TYPES),
    jobType: list(p.get('jobType'), JOB_TYPES),
    company: list(p.get('company')),
    skills: list(p.get('skills')),
  };
  if (p.get('remote') === 'true' && !s.city.includes('remote')) s.city.push('remote'); // older API-style links
  const salary = Number(p.get('salary'));
  if (SALARIES.includes(salary)) s.salary = salary;
  const salaryMax = Number(p.get('salaryMax'));
  if (SALARY_MAX.includes(salaryMax)) s.salaryMax = salaryMax;
  if (POSTED_OK.includes(p.get('posted'))) s.posted = p.get('posted');
  if (EDUCATION.includes(p.get('education'))) s.education = p.get('education');
  if (SUPPORT.includes(p.get('support'))) s.support = p.get('support');
  if (['internship', 'fresher', '0_1', '1_3', '3_5'].includes(p.get('level'))) s.level = p.get('level');
  if (SORTS.includes(p.get('sort'))) s.sort = p.get('sort');
  if (p.get('excludeStaffing') === 'true') s.excludeStaffing = 'true';
  const out = list(p.get('excludeCompany'));
  if (out.length) s.excludeCompany = out;
  return s;
}

/** The state as the address's query (only what is set, in a fixed order): the same string the API takes. */
export function toQuery(s = {}) {
  const out = new URLSearchParams();
  for (const k of KEYS) {
    const v = s[k];
    if (Array.isArray(v) ? v.length : v) out.set(k, Array.isArray(v) ? v.join(',') : String(v));
  }
  return out.toString();
}

/** How many filters are on (not the words, not the sort). */
export const filterCount = (s = {}) => KEYS.filter((k) => !['q', 'sort', 'level'].includes(k)).reduce((n, k) => n + (Array.isArray(s[k]) ? s[k].length : s[k] ? 1 : 0), 0);

/** The state with one list value added or taken away. */
export function toggle(s, key, value) {
  const have = s[key] || [];
  return { ...s, [key]: have.includes(value) ? have.filter((x) => x !== value) : [...have, value].slice(0, MAX_LIST) };
}

/** {value: count} for one facet of the answer. */
export const counts = (facets, key) => Object.fromEntries(((facets || {})[key] || []).map((f) => [f.value, f.count]));

const EMPTY = { items: [], total: 0, page: 1, pages: 1, cities: [], facets: {}, understood: {}, nearby: null, sort: 'new' };

/** One page of results for this state. Offline (no API): an empty board. */
export function search(s, page = 1) {
  if (!LIVE) return Promise.resolve(EMPTY);
  const qs = new URLSearchParams(toQuery(s));
  if (page > 1) qs.set('page', String(page));
  const str = qs.toString();
  return http(`/api/jobs${str ? `?${str}` : ''}`);
}

/** The search box's suggestions: [{kind: role | skill | company | city, label, count?}]. */
export function suggestWords(q) {
  if (!LIVE || clean(q).length < 2) return Promise.resolve({ items: [] });
  return http(`/api/jobs/suggest?q=${encodeURIComponent(clean(q))}`);
}

/* ---------- saved searches ---------- */

export const listSearches = () => http('/api/me/saved-searches');
export const saveSearch = (body) => http('/api/me/saved-searches', { method: 'POST', body });
export const changeSearch = (id, body) => http(`/api/me/saved-searches/${encodeURIComponent(id)}`, { method: 'PATCH', body });
export const deleteSearch = (id) => http(`/api/me/saved-searches/${encodeURIComponent(id)}`, { method: 'DELETE' });

/* ---------- the Exclude filter saved as the person's default ---------- */

const DEFAULT_URL = '/api/me/job-search-default';
/** {excludeStaffing, excludeCompany, at}: at is null when nothing is saved. Offline: nothing saved. */
export const getExcludeDefault = () => (LIVE ? http(DEFAULT_URL) : Promise.resolve({ excludeStaffing: false, excludeCompany: [], at: null }));
export const saveExcludeDefault = (s) => http(DEFAULT_URL, { method: 'PUT', body: { excludeStaffing: s.excludeStaffing === 'true', excludeCompany: s.excludeCompany || [] } });
export const clearExcludeDefault = () => http(DEFAULT_URL, { method: 'DELETE' });
/** The default as the search's state ({} when nothing is saved). */
export function excludeState(d) {
  const out = {};
  if (d?.excludeStaffing) out.excludeStaffing = 'true';
  if (d?.excludeCompany?.length) out.excludeCompany = d.excludeCompany.slice(0, MAX_LIST);
  return out;
}
/** The same exclusions (case aside, order aside)? */
export function sameExclusions(a = {}, b = {}) {
  const key = (x) => `${x.excludeStaffing === 'true' ? 1 : 0}|${(x.excludeCompany || []).map((c) => c.toLowerCase()).sort().join(',')}`;
  return key(a) === key(b);
}

/* ---------- "No exact match" ---------- */

/** The parts of "Showing nearby: ..." for what the API let go of, in the page's words. */
export function relaxedParts(relaxed, s, t) {
  const out = [];
  for (const r of relaxed || []) {
    if (r.kind === 'experience') out.push(s('js.relax.experience', { list: r.values.filter((v) => v !== 'not_stated').map((v) => t(`jobs.exp.${v}`)).join(', ') }));
    else if (r.kind === 'remote') out.push(s('js.relax.remote'));
    else if (r.kind === 'dropped') out.push(s(`js.relax.dropped.${r.filter}`));
    else if (r.kind === 'description') out.push(s('js.relax.description'));
    else if (r.kind === 'words') out.push(r.related?.length ? s('js.relax.related', { list: r.related.join(', ') }) : s('js.relax.words'));
  }
  return out;
}
