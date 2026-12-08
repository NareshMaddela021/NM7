// Learning paths 2.0: my progress per roadmap and my "Notify me" taps. Saved to the account (/api/me/roadmaps);
// the preview build (no API) keeps them in this browser. Changes autosave a moment after the last tap.
import { useCallback, useEffect, useRef, useState } from 'react';
import { API_BASE, LIVE, http } from '../services/http';
import { fileError, normValue, proofError } from './taskProof';

const KEY = 'nm7-roadmaps-v1';
const local = {
  get: () => { try { return JSON.parse(localStorage.getItem(KEY) || '{}'); } catch { return {}; } },
  set: (v) => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { /* ignore */ } },
};
export const blankProgress = (slug) => ({ slug, started: false, level: '', done: [], known: [], unknown: [], cloud: '', projects: {}, tasks: {}, quiz: {} });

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
  /** A step quiz attempt: the best score per step is kept (on the server for the live site). */
  const recordQuiz = useCallback(async (step, score, total) => {
    const pct = Math.round((100 * score) / total);
    if (!LIVE) {
      const l = local.get();
      const was = { ...blankProgress(slug), ...(l.progress?.[slug] || {}) };
      const old = was.quiz?.[step];
      const quiz = { ...(was.quiz || {}), ...(!old || pct >= old.pct ? { [step]: { pct, score, total, passed: pct >= 70, at: Date.now() } } : {}) };
      local.set({ ...l, progress: { ...(l.progress || {}), [slug]: { ...was, quiz, started: true } } });
      setProg((p) => ({ ...p, quiz, started: true }));
      return quiz[step];
    }
    const r = await http(`/api/me/roadmaps/${slug}/quiz`, { method: 'POST', body: { step, score, total } });
    setProg((p) => ({ ...p, quiz: r.quiz, started: true }));
    return r.quiz[step];
  }, [slug]);
  /** Hands-on tasks (lib/taskProof.js): proof, done (needs proof) and "Show on my Job Profile". The live site saves
   *  each change at once on the server, which checks the same rules; the preview keeps them in this browser. */
  const taskAction = useCallback(async (tid, action) => {
    if (!LIVE) {
      const l = local.get();
      const was = { ...blankProgress(slug), ...(l.progress?.[slug] || {}) };
      const tasks = { ...(was.tasks || {}), [tid]: localTask(was.tasks?.[tid], action) };
      local.set({ ...l, progress: { ...(l.progress || {}), [slug]: { ...was, tasks, started: true } } });
      setProg((p) => ({ ...p, tasks, started: true }));
      return tasks[tid];
    }
    const base = `/api/me/roadmaps/${slug}/tasks/${tid}`;
    const r = action.kind === 'file'
      ? await http(`/api/me/roadmap-proofs/${slug}/${tid}?name=${encodeURIComponent(action.file.name || '')}`, { method: 'PUT', body: action.file, timeout: 60_000 })
      : action.kind === 'proof' ? await http(`${base}/proof`, { method: 'PUT', body: { type: action.type, value: action.value } })
        : action.kind === 'remove' ? await http(`${base}/proof`, { method: 'DELETE' })
          : await http(`${base}/${action.kind}`, { method: 'POST', body: { [action.kind]: action.on } });
    setProg((p) => ({ ...p, tasks: r.tasks, started: true }));
    return r.share ? { ...r.tasks[tid], share: r.share } : r.tasks[tid]; // share: the first "done with proof" only
  }, [slug]);
  return { prog, save, saving, error, recordQuiz, taskAction };
}

/** The preview build's copy of the server's task rules (no file is kept: only its name and size). */
export function localTask(v, action) {
  const n = normValue(v);
  const t = { done: n.done, show: n.show, ...(n.proof ? { proof: n.proof } : {}) };
  if (action.kind === 'proof') {
    if (proofError(action.type, action.value)) throw new Error(proofError(action.type, action.value));
    return { ...t, proof: action.type === 'text' ? { type: 'text', text: action.value.trim() } : { type: action.type, url: action.value.trim() } };
  }
  if (action.kind === 'file') {
    if (fileError(action.file)) throw new Error(fileError(action.file));
    return { ...t, proof: { type: 'file', file: { id: '', name: action.file.name, type: action.file.type, size: action.file.size } } };
  }
  if (action.kind === 'remove') return { done: false, show: false };
  if (action.kind === 'done') {
    if (action.on && !n.proof) throw new Error('Add your proof first, then mark the task as done.');
    return action.on ? { ...t, done: true } : { ...t, done: false, show: false };
  }
  if (action.kind === 'show') {
    if (action.on && !(n.done && n.proof)) throw new Error('Mark the task as done with proof before you show it on your Job Profile.');
    return { ...t, show: !!action.on };
  }
  return t;
}

/** Saves a task proof file the person may see (their own, or one shown to them on a shared Job Profile). */
export async function downloadProofFile(path, name = 'Nm7_task_proof') {
  if (!LIVE || !path) throw new Error('The file opens on the live site.');
  let res;
  try { res = await fetch(API_BASE + path, { credentials: 'include' }); } catch { throw new Error('We can’t reach the server. Check your internet and try again.'); }
  if (!res.ok) throw new Error(res.status === 404 ? 'This file isn’t available any more.' : 'Could not open the file. Please try again.');
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement('a');
  a.href = url; a.download = name; a.rel = 'noopener';
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30_000);
}

/** "Projects from learning paths": done tasks with proof that I chose to show on my Job Profile. */
export function useShownTasks() {
  const [state, setState] = useState({ loading: true, items: [] });
  useEffect(() => {
    if (!LIVE) { setState({ loading: false, items: shownFromLocal(local.get().progress) }); return undefined; }
    let on = true;
    http('/api/me/roadmaps-shown').then((r) => on && setState({ loading: false, items: r.items || [] }), () => on && setState({ loading: false, items: [] }));
    return () => { on = false; };
  }, []);
  return state;
}

export function shownFromLocal(progress) {
  const out = [];
  for (const [slug, p] of Object.entries(progress || {})) {
    for (const [taskId, v] of Object.entries(p?.tasks || {})) {
      const n = normValue(v);
      if (n.show) out.push({ slug, taskId, proof: n.proof });
    }
  }
  return out;
}
