// nm7 Practice, Excel: my solved tasks. Saved to the account (GET /api/me/excel, PUT /api/me/excel/<task>, backend
// app/lessons/excel.py: the last formula, tries and when it was solved; a lesson completes once one of its 3 linked
// tasks is solved there). The preview build (no API) keeps them in this browser.
import { useCallback, useEffect, useState } from 'react';
import { LIVE, http } from '../../services/http';

const KEY = 'nm7-excel-tasks-v1';
const local = {
  get: () => { try { const v = JSON.parse(localStorage.getItem(KEY) || '{}'); return v && typeof v === 'object' ? v : {}; } catch { return {}; } },
  set: (v) => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { /* storage blocked */ } },
};

const shape = (tasks) => ({ tasks, solved: Object.keys(tasks).filter((k) => tasks[k]?.solved) });

/** { loading, error, solved: [taskId], tasks: { id: { solved, tries, formula } }, reload }. `on` false skips loading
 *  (an SQL or DSA lesson page has no Excel tasks). */
export function useExcel(on = true) {
  const [state, setState] = useState({ loading: on, error: '', solved: [], tasks: {} });
  const load = useCallback(() => {
    if (!on) return;
    if (!LIVE) { setState({ loading: false, error: '', ...shape(local.get()) }); return; }
    http('/api/me/excel').then((r) => setState({ loading: false, error: '', ...shape(r.tasks || {}) }),
      (e) => setState((s) => ({ ...s, loading: false, error: e.message })));
  }, [on]);
  useEffect(load, [load]);
  return { ...state, reload: load };
}

/** Save a try: { formula, passed }. Returns { solved, first }. */
export async function saveTask(id, { formula, passed }) {
  const body = { formula: String(formula || '').slice(0, 500), passed: !!passed };
  if (LIVE) return http(`/api/me/excel/${encodeURIComponent(id)}`, { method: 'PUT', body });
  const all = local.get();
  const was = all[id] || {};
  const first = !!passed && !was.solved;
  all[id] = { ...was, formula: body.formula, tries: (was.tries || 0) + 1, solved: !!was.solved || !!passed };
  local.set(all);
  return { solved: all[id].solved, first };
}
