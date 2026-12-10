// nm7 Courses, How the web works and APIs: is a request and its answer what a Try it asked for? The same rules as the
// server's judge (backend app/practice_api/judge.py, which checks the API practice tasks); content/courses/web/
// judge-cases.json holds cases both test suites run, so the two never drift apart.
// A check: method, path (or pathRe), query {name: value} (or noQuery), requestHeaders {name: regex}, status,
// headers {name: regex}, body {has, keys, length, each, first, none}, after {method, path, status, body?} (a read-only
// second request on the sandbox afterwards). -> { passed, failed: null | the first key that failed }.
export const ORDER = ['method', 'path', 'query', 'requestHeaders', 'status', 'headers', 'body', 'after'];

function same(a, b) {
  if (typeof a === 'string' && typeof b === 'string') return a.trim().toLowerCase() === b.trim().toLowerCase();
  if (Array.isArray(a) && Array.isArray(b)) return a.length === b.length && a.every((x, k) => same(x, b[k]));
  return a === b;
}
const has = (obj, want) => !!obj && typeof obj === 'object' && !Array.isArray(obj) && Object.entries(want).every(([k, v]) => k in obj && same(obj[k], v));
const items = (body) => (Array.isArray(body) ? body : body && typeof body === 'object' && Array.isArray(body.data) ? body.data : null);

export function bodyOk(want, body) {
  if (want.none) return body === null || body === undefined;
  if (want.has && !has(body, want.has)) return false;
  if (want.keys && !(body && typeof body === 'object' && !Array.isArray(body) && want.keys.every((k) => k in body))) return false;
  const list = items(body);
  if ('length' in want && (!list || list.length !== want.length)) return false;
  if (want.each && (!list || !list.every((x) => has(x, want.each)))) return false;
  if (want.first && (!list || !list.length || !has(list[0], want.first))) return false;
  return true;
}

const regexMap = (want, have) => {
  const low = Object.fromEntries(Object.entries(have || {}).map(([k, v]) => [String(k).toLowerCase(), String(v)]));
  return Object.entries(want).every(([k, re]) => k.toLowerCase() in low && new RegExp(re, 'i').test(low[k.toLowerCase()]));
};
const trim = (p) => String(p || '').replace(/\/+$/, '') || '/';

/** request: { method, path, query, headers }; response: { status, headers, json }; again(method, path) -> a promise of
 *  a response (for `after`). */
export async function judge(check, request, response, again) {
  const path = trim(request?.path);
  for (const key of ORDER) {
    if (key === 'path' && check.pathRe && !new RegExp(`^(?:${check.pathRe})$`).test(path)) return { passed: false, failed: 'path' };
    if (key === 'query' && check.noQuery && Object.keys(request?.query || {}).length) return { passed: false, failed: 'query' };
    if (!(key in check)) continue;
    const want = check[key];
    let bad = false;
    if (key === 'method') bad = String(request?.method || '').toUpperCase() !== String(want).toUpperCase();
    else if (key === 'path') bad = path !== trim(want);
    else if (key === 'query') bad = !Object.entries(want).every(([k, v]) => k in (request?.query || {}) && same(String(request.query[k]), String(v)));
    else if (key === 'requestHeaders') bad = !regexMap(want, request?.headers);
    else if (key === 'status') bad = response?.status !== want;
    else if (key === 'headers') bad = !regexMap(want, response?.headers);
    else if (key === 'body') bad = !bodyOk(want, response?.json ?? null);
    else if (key === 'after') {
      const r = again ? await again(want.method || 'GET', want.path) : null;
      bad = !r || r.status !== (want.status ?? 200) || (want.body ? !bodyOk(want.body, r.json ?? null) : false);
    }
    if (bad) return { passed: false, failed: key };
  }
  return { passed: true, failed: null };
}

/** The hint for a wrong try: the first of `hints` whose every `when` condition fits, else the fallback.
 *  when: path (regex on the path), status (number), method, failed (the judge's reason), error ("unknown_host"). */
export function hintFor(task, { request, response, verdict, error } = {}) {
  for (const h of task?.hints || []) {
    const w = h.when || {};
    const fits = Object.entries(w).every(([k, v]) => {
      if (k === 'error') return error === v;
      if (error) return false;
      if (k === 'path') return new RegExp(v, 'i').test(trim(request?.path));
      if (k === 'status') return response?.status === v;
      if (k === 'method') return String(request?.method || '').toUpperCase() === String(v).toUpperCase();
      if (k === 'failed') return verdict?.failed === v;
      return false;
    });
    if (Object.keys(w).length && fits) return h.text;
  }
  return task?.hint || '';
}
