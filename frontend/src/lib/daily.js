// Nm7 Practice: daily practice. The server picks one set of 5 items each IST day, the same for everyone (2 aptitude,
// 1 pseudocode, 1 SQL, 1 coding; a student new to coding gets 1 Programming basics problem instead of the coding
// one), works out what I solved today from my practice records, and keeps my streak
// (GET /api/me/daily, backend app/seek/daily.py). Each item opens its normal practice page with ?from=daily, which
// shows a "Back to today's set" link there. The preview build (no API) has no daily set: it needs an account.
// Kept small on purpose (no content imports): the dashboard Home chip uses it.
import { useEffect, useState } from 'react';
import { LIVE, http } from '../services/http';

export const DAILY_PATH = '/me/practice/daily';
export const FROM_DAILY = 'from=daily';

export const KIND_NAME = { aptitude: 'Aptitude', pseudocode: 'Pseudocode', sql: 'SQL', coding: 'Coding', basics: 'Basics' };

/** The normal practice page of an item, with ?from=daily. */
export function itemLink(item) {
  if (item.kind === 'aptitude' || item.kind === 'pseudocode') return `/me/practice/aptitude/${item.topic}?q=${encodeURIComponent(item.id)}&${FROM_DAILY}`;
  if (item.kind === 'sql') return `/me/practice/sql/${item.id}?${FROM_DAILY}`;
  if (item.kind === 'basics') return `/me/practice/basics/${item.id}?${FROM_DAILY}`; // new to coding: a basics problem
  return `/me/practice/coding/${item.id}?${FROM_DAILY}`;
}

/** { loading, data, error, preview }: today's set, done count, streak and the last 30 days. */
export function useDaily() {
  const [state, setState] = useState({ loading: LIVE, data: null, error: '', preview: !LIVE });
  useEffect(() => {
    if (!LIVE) return undefined;
    let on = true;
    http('/api/me/daily').then((data) => on && setState({ loading: false, data, error: '', preview: false }),
      (e) => on && setState({ loading: false, data: null, error: e.message, preview: false }));
    return () => { on = false; };
  }, []);
  return state;
}
