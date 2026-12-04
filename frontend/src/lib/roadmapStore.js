// Learning paths 2.0: my progress per roadmap and my "Notify me" taps. Saved to the account (/api/me/roadmaps);
// the preview build (no API) keeps them in this browser. Changes autosave a moment after the last tap.
import { useCallback, useEffect, useRef, useState } from 'react';
import { LIVE, http } from '../services/http';

const KEY = 'nm7-roadmaps-v1';
const local = {
  get: () => { try { return JSON.parse(localStorage.getItem(KEY) || '{}'); } catch { return {}; } },
  set: (v) => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { /* ignore */ } },
};
export const blankProgress = (slug) => ({ slug, started: false, level: '', done: [], known: [], unknown: [], cloud: '', projects: {} });

/** Every roadmap I started and the roadmaps I asked to be told about: { progress: [...], notify: [...] }. */
export function useRoadmaps() {
  const [state, setState] = useState({ loading: true, progress: [], notify: [], error: '' });
  useEffect(() => {
    if (!LIVE) { const l = local.get(); setState({ loading: false, progress: Object.values(l.progress || {}), notify: l.notify || [], error: '' }); return; }
    http('/api/me/roadmaps').then((r) => setState({ loading: false, ...r, error: '' }), (e) => setState((s) => ({ ...s, loading: false, error: e.message })));
  }, []);
  const setNotify = useCallback(async (slug, on) => {
    setState((s) => ({ ...s, notify: on ? [...new Set([...s.notify, slug])] : s.notify.filter((x) => x !== slug) }));
    if (!LIVE) { const l = local.get(); local.set({ ...l, notify: on ? [...new Set([...(l.notify || []), slug])] : (l.notify || []).filter((x) => x !== slug) }); return; }
    await http(`/api/me/roadmaps/${slug}/notify`, { method: 'POST', body: { on } });
  }, []);
  return { ...state, setNotify };
}

export async function requestRole(q) {
  if (!LIVE) return;
  await http('/api/me/roadmaps-request', { method: 'POST', body: { q } });
}

/** One roadmap's progress; save(patch) updates at once and autosaves. */
export function useRoadmap(slug) {
  const [prog, setProg] = useState(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const pending = useRef({}); const timer = useRef(null);
  useEffect(() => {
    if (!LIVE) { setProg({ ...blankProgress(slug), ...(local.get().progress?.[slug] || {}) }); return; }
    http(`/api/me/roadmaps/${slug}`).then(setProg, (e) => { setError(e.message); setProg(blankProgress(slug)); });
  }, [slug]);
  const flush = useCallback(async () => {
    const body = pending.current; pending.current = {}; timer.current = null;
    if (!Object.keys(body).length) return;
    if (!LIVE) { const l = local.get(); local.set({ ...l, progress: { ...(l.progress || {}), [slug]: { ...blankProgress(slug), ...(l.progress?.[slug] || {}), ...body, started: true } } }); setSaving(false); return; }
    try { await http(`/api/me/roadmaps/${slug}`, { method: 'PUT', body }); setError(''); } catch (e) { setError(e.message); } finally { setSaving(!!timer.current); }
  }, [slug]);
  useEffect(() => () => { if (timer.current) { clearTimeout(timer.current); flush(); } }, [flush]);
  const save = useCallback((patch) => {
    setProg((p) => ({ ...p, ...patch, started: true }));
    pending.current = { ...pending.current, ...patch };
    setSaving(true);
    clearTimeout(timer.current);
    timer.current = setTimeout(flush, 700);
  }, [flush]);
  return { prog, save, saving, error };
}
