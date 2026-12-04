// Nm7 Practice: my solved coding problems, my days with a solve, and my code per problem. Saved to the account
// (/api/me/coding); the preview build (no API) keeps them in this browser. Code autosaves a moment after typing.
import { useCallback, useEffect, useRef, useState } from 'react';
import { LIVE, http } from '../services/http';
import { istToday } from './coding';

const KEY = 'nm7-coding-v1';
const local = {
  get: () => { try { return JSON.parse(localStorage.getItem(KEY) || '{}'); } catch { return {}; } },
  set: (v) => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { /* ignore */ } },
};

function mondayOf(day) {
  const d = new Date(`${day}T00:00:00Z`);
  return new Date(d.getTime() - ((d.getUTCDay() + 6) % 7) * 86400000).toISOString().slice(0, 10);
}

function localSummary() {
  const l = local.get();
  const today = istToday();
  const code = l.code || {};
  const solved = Object.keys(code).filter((id) => code[id].solved).sort();
  const monday = mondayOf(today);
  const week = solved.filter((id) => (code[id].solvedOn || '') >= monday).length;
  return { solved, days: l.days || [], week, goal: 10, today };
}

/** { loading, solved: [ids], days: [YYYY-MM-DD], week, goal, today, error }. */
export function useCoding() {
  const [state, setState] = useState({ loading: true, solved: [], days: [], week: 0, goal: 10, today: istToday(), error: '' });
  useEffect(() => {
    if (!LIVE) { setState({ loading: false, error: '', ...localSummary() }); return; }
    http('/api/me/coding').then((r) => setState({ loading: false, error: '', ...r }), (e) => setState((s) => ({ ...s, loading: false, error: e.message })));
  }, []);
  return state;
}

async function put(id, body) {
  if (!LIVE) {
    const l = local.get();
    const today = istToday();
    const was = (l.code || {})[id] || {};
    const next = { ...was, ...(body.code !== undefined ? { code: body.code } : {}) };
    if (body.passed) { next.solved = true; next.solvedOn = was.solvedOn || today; }
    const days = body.passed ? [...new Set([...(l.days || []), today])].sort().slice(-60) : l.days || [];
    local.set({ ...l, days, code: { ...(l.code || {}), [id]: next } });
    return { id, code: next.code || '', solved: !!next.solved };
  }
  return http(`/api/me/coding/${id}`, { method: 'PUT', body });
}

/** One problem: { saved: { code, solved } | null, setCode(code), passed(code), saving, error }. */
export function useProblem(id) {
  const [saved, setSaved] = useState(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const pending = useRef(null);
  const timer = useRef(null);
  useEffect(() => {
    setSaved(null); setError('');
    if (!LIVE) { const c = (local.get().code || {})[id] || {}; setSaved({ code: c.code || '', solved: !!c.solved }); return; }
    let on = true;
    http(`/api/me/coding/${id}`).then((r) => on && setSaved({ code: r.code, solved: r.solved }), (e) => { if (on) { setError(e.message); setSaved({ code: '', solved: false }); } });
    return () => { on = false; };
  }, [id]);
  const flush = useCallback(async () => {
    const code = pending.current; pending.current = null; timer.current = null;
    if (code === null) return;
    try { await put(id, { code }); setError(''); } catch (e) { setError(e.message); } finally { setSaving(!!timer.current); }
  }, [id]);
  useEffect(() => () => { if (timer.current) { clearTimeout(timer.current); flush(); } }, [flush]);
  const setCode = useCallback((code) => {
    pending.current = code; setSaving(true);
    clearTimeout(timer.current);
    timer.current = setTimeout(flush, 800);
  }, [flush]);
  const passed = useCallback(async (code) => {
    clearTimeout(timer.current); timer.current = null; pending.current = null;
    setSaved((s) => ({ ...(s || {}), code, solved: true }));
    try { await put(id, { code, passed: true }); setError(''); } catch (e) { setError(e.message); } finally { setSaving(false); }
  }, [id]);
  return { saved, setCode, passed, saving, error };
}
