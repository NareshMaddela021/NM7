// Programming basics: my checkpoints (passed, best score, tries), my topic badges and the certificate. Saved to the
// account (GET /api/me/basics, POST /api/me/basics/checkpoints/<topic>, backend app/seek/basics.py), which marks the
// answers again and gives the +10 points and the badge; the preview build (no API) keeps them in this browser.
// Solved problems come from the coding store (useCoding): a basics problem is saved like any practice problem.
import { useCallback, useEffect, useState } from 'react';
import { LIVE, http } from '../services/http';
import { checkpointOf, markCheckpoint, basicsTopicById } from './basics';

const KEY = 'nm7-basics-v1';
const local = {
  get: () => { try { return JSON.parse(localStorage.getItem(KEY) || '{}'); } catch { return {}; } },
  set: (v) => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { /* ignore */ } },
};

/** { loading, error, checkpoints: { topic: { passed, best, tries } }, certificate: { earned, at, showOnJobProfile } } */
export function useBasics() {
  const [state, setState] = useState({ loading: true, error: '', checkpoints: {}, certificate: { earned: false } });
  const load = useCallback(() => {
    if (!LIVE) { const l = local.get(); setState({ loading: false, error: '', checkpoints: l.checkpoints || {}, certificate: { earned: false, preview: true } }); return; }
    http('/api/me/basics').then((r) => setState({ loading: false, error: '', checkpoints: r.checkpoints || {}, certificate: r.certificate || { earned: false } }),
      (e) => setState((s) => ({ ...s, loading: false, error: e.message })));
  }, []);
  useEffect(load, [load]);
  return { ...state, reload: load };
}

/** Sends one checkpoint: { right, total, passed, results: [bool], firstPass, points, certificate }. */
export async function submitCheckpoint(topic, lang, answers) {
  if (LIVE) return http(`/api/me/basics/checkpoints/${topic}`, { method: 'POST', body: { lang, answers } });
  const t = basicsTopicById(topic);
  const m = markCheckpoint(checkpointOf(t, lang), answers);
  const l = local.get();
  const was = (l.checkpoints || {})[topic] || {};
  const now = { passed: !!was.passed || m.passed, best: Math.max(was.best || 0, m.right), tries: (was.tries || 0) + 1 };
  local.set({ ...l, checkpoints: { ...(l.checkpoints || {}), [topic]: now } });
  return { ...m, firstPass: m.passed && !was.passed, points: 0 };
}
