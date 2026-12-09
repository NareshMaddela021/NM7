// nm7 Courses, How the web works and APIs: the request tester's calls. Every request goes to the nm7 API
// (POST /api/practice-api/send, backend app/practice_api/router.py), which answers it from MY sandbox of made-up jobs,
// students and applications. The lessons show the address as https://practice.nm7.si/api/...: that is only how the
// address reads; the nm7 server answers it (it checks the host is practice.nm7.si), so no new domain is needed.
import { useCallback, useEffect, useState } from 'react';
import { LIVE, http } from '../../../services/http';

export const METHODS = ['GET', 'POST', 'PUT', 'DELETE'];
export const PRACTICE_HOST = 'practice.nm7.si';
export const PRACTICE_BASE = `https://${PRACTICE_HOST}`;
/** Does this lesson build talk to a server? The preview build has no API, so the tester says it needs the live site. */
export const CAN_SEND = LIVE;

/** The tester's fields as the server takes them: headers without empty rows. */
export const toSend = ({ method, url, headers, body }, task) => ({
  method: String(method || 'GET').toUpperCase(),
  url: String(url || '').trim(),
  headers: (headers || []).filter((h) => String(h.name || '').trim()).map((h) => ({ name: String(h.name).trim(), value: String(h.value ?? '') })),
  body: String(body || ''),
  ...(task ? { task } : {}),
});

/** Send one request. -> { ok, error?, request, response, verdict?, solved?, ms }. */
export async function sendRequest(fields, task) {
  const t0 = Date.now();
  const r = await http('/api/practice-api/send', { method: 'POST', body: toSend(fields, task) });
  return { ...r, ms: Date.now() - t0 };
}

/** A read-only GET for a check's `after` (did the DELETE really delete?). */
export async function readBack(method, path) {
  const r = await http('/api/practice-api/send', { method: 'POST', body: { method, url: `${PRACTICE_BASE}${path}`, headers: [], body: '' } });
  return r?.response || null;
}

export const resetSandbox = () => http('/api/practice-api/reset', { method: 'POST', body: {} });
export const loadApiProgress = () => (LIVE ? http('/api/practice-api/progress') : Promise.resolve({ solved: [] }));

/** My solved API practice tasks: { loading, solved: [task ids], reload }. Asks only when `enabled` (a web lesson or
 *  the API practice pages), so other lessons make no extra call. */
export function useApiPractice(enabled = true) {
  const [state, setState] = useState({ loading: !!enabled, solved: [] });
  const load = useCallback(() => {
    if (!enabled) return;
    loadApiProgress().then((r) => setState({ loading: false, solved: r?.solved || [] }), () => setState((s) => ({ ...s, loading: false })));
  }, [enabled]);
  useEffect(load, [load]);
  return { ...state, reload: load };
}
