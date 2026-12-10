// nm7 Practice, Git: my solved Git tasks. Saved to the account (GET /api/me/git, PUT /api/me/git/<task>, backend
// app/lessons/gittasks.py: the last commands typed, tries and when it was solved; a Git lesson completes once one of
// its 3 linked tasks is solved there). The preview build (no API) keeps them in this browser.
import { useCallback, useEffect, useState } from 'react';
import { LIVE, http } from '../../../services/http';

const KEY = 'nm7-git-tasks-v1';
const local = {
  get: () => { try { const v = JSON.parse(localStorage.getItem(KEY) || '{}'); return v && typeof v === 'object' ? v : {}; } catch { return {}; } },
  set: (v) => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { /* storage blocked */ } },
};
const shape = (tasks) => ({ tasks, solved: Object.keys(tasks).filter((k) => tasks[k]?.solved) });

/** { loading, error, solved: [taskId], tasks, reload }. `on` false skips loading (other courses' lesson pages). */
export function useGitTasks(on = true) {
  const [state, setState] = useState({ loading: on, error: '', solved: [], tasks: {} });
  const load = useCallback(() => {
    if (!on) return;
    if (!LIVE) { setState({ loading: false, error: '', ...shape(local.get()) }); return; }
    http('/api/me/git').then((r) => setState({ loading: false, error: '', ...shape(r.tasks || {}) }),
      (e) => setState((s) => ({ ...s, loading: false, error: e.message })));
  }, [on]);
  useEffect(load, [load]);
  return { ...state, reload: load };
}

export const MAX_COMMANDS = 2000;
/** Save a try: the commands typed (joined by new lines, cut to 2000 characters) and whether every goal was reached. */
export async function saveGitTask(id, { commands, passed }) {
  const body = { commands: (Array.isArray(commands) ? commands.join('\n') : String(commands || '')).slice(0, MAX_COMMANDS), passed: !!passed };
  if (LIVE) return http(`/api/me/git/${encodeURIComponent(id)}`, { method: 'PUT', body });
  const all = local.get();
  const was = all[id] || {};
  const first = !!passed && !was.solved;
  all[id] = { ...was, commands: body.commands, tries: (was.tries || 0) + 1, solved: !!was.solved || !!passed };
  local.set(all);
  return { solved: all[id].solved, first };
}
