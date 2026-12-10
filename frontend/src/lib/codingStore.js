// Nm7 Practice: my solved coding problems, my days with a solve, and my code per problem. Saved to the account
// (/api/me/coding); the preview build (no API) keeps them in this browser. Code autosaves a moment after typing.
import { useCallback, useEffect, useRef, useState } from 'react';
import { LIVE, http } from '../services/http';
import { istToday } from './codingLite';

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

const LANGS = ['python', 'javascript', 'java', 'cpp'];
const blankCodes = () => Object.fromEntries(LANGS.map((l) => [l, '']));

/** The server's view of one problem -> { codes, notes, submissions, solved }. */
function shape(r) {
  return {
    codes: { ...blankCodes(), ...(r?.codes || {}), python: r?.codes?.python ?? r?.code ?? '' },
    notes: r?.notes || '',
    submissions: Array.isArray(r?.submissions) ? r.submissions : [],
    solved: !!r?.solved,
    sawSolution: !!r?.sawSolution, // Programming basics: the solution was opened before the first solve (no points)
  };
}

async function put(id, body) {
  if (!LIVE) {
    const l = local.get();
    const today = istToday();
    const was = (l.code || {})[id] || {};
    const lang = body.lang || 'python';
    const next = { ...was, codes: { ...(was.codes || {}) } };
    if (body.code !== undefined) { if (lang === 'python') next.code = body.code; else next.codes[lang] = body.code; }
    if (body.notes !== undefined) next.notes = body.notes;
    if (body.sawSolution && !was.solved) next.sawSolution = true;
    if (body.submission) next.submissions = [...(was.submissions || []), { ...body.submission, at: Date.now() }].slice(-50);
    if (body.passed) { next.solved = true; next.solvedOn = was.solvedOn || today; }
    const days = body.passed ? [...new Set([...(l.days || []), today])].sort().slice(-60) : l.days || [];
    local.set({ ...l, days, code: { ...(l.code || {}), [id]: next } });
    return localView(next);
  }
  return http(`/api/me/coding/${id}`, { method: 'PUT', body });
}

function localView(c) {
  return { code: c.code || '', codes: { python: c.code || '', ...(c.codes || {}) }, notes: c.notes || '', submissions: [...(c.submissions || [])].reverse(), solved: !!c.solved, sawSolution: !!c.sawSolution };
}

/** One problem: { saved: { codes, notes, submissions, solved } | null, setCode(lang, code), setNotes(text),
 *  passed(lang, code, submission), submitted(submission), sawSolution(), saving, savedOnce, error, share }. `share`: the server's
 *  share block after an accepted submit (the once-a-day panel or first-practice note; components/PracticeShare.jsx). Code and notes autosave a moment
 *  after typing (each language on its own). */
export function useProblem(id) {
  const [saved, setSaved] = useState(null);
  const [saving, setSaving] = useState(false);
  const [savedOnce, setSavedOnce] = useState(false);
  const [error, setError] = useState('');
  const [share, setShare] = useState(null); // the server's share block after an accepted submit (live only)
  const pending = useRef({});
  const timer = useRef(null);
  useEffect(() => {
    setSaved(null); setError(''); setSavedOnce(false);
    if (!LIVE) { setSaved(shape(localView((local.get().code || {})[id] || {}))); return; }
    let on = true;
    http(`/api/me/coding/${id}`).then((r) => on && setSaved(shape(r)), (e) => { if (on) { setError(e.message); setSaved(shape(null)); } });
    return () => { on = false; };
  }, [id]);
  const flush = useCallback(async () => {
    const jobs = pending.current; pending.current = {}; timer.current = null;
    const keys = Object.keys(jobs);
    if (!keys.length) { setSaving(false); return; }
    try {
      for (const k of keys) await put(id, k === 'notes' ? { notes: jobs[k] } : { lang: k, code: jobs[k] });
      setError(''); setSavedOnce(true);
    } catch (e) { setError(e.message); } finally { setSaving(!!timer.current); }
  }, [id]);
  useEffect(() => () => { if (timer.current) { clearTimeout(timer.current); flush(); } }, [flush]);
  const later = useCallback((k, v) => {
    pending.current = { ...pending.current, [k]: v }; setSaving(true);
    clearTimeout(timer.current);
    timer.current = setTimeout(flush, 800);
  }, [flush]);
  const setCode = useCallback((lang, code) => {
    setSaved((s) => (s ? { ...s, codes: { ...s.codes, [lang]: code } } : s));
    later(lang, code);
  }, [later]);
  const setNotes = useCallback((text) => { setSaved((s) => (s ? { ...s, notes: text } : s)); later('notes', text); }, [later]);
  const record = useCallback(async (lang, code, submission, pass) => {
    const sub = { ...submission, at: Date.now() };
    setSaved((s) => ({ ...(s || shape(null)), solved: (s?.solved || false) || pass, submissions: [sub, ...(s?.submissions || [])].slice(0, 50) }));
    const { [lang]: _drop, ...rest } = pending.current;
    pending.current = rest;
    try {
      const r = await put(id, { lang, code, submission, ...(pass ? { passed: true } : {}) });
      setError(''); setSavedOnce(true);
      if (r?.share) setShare(r.share);
    } catch (e) { setError(e.message); }
  }, [id]);
  const passed = useCallback((lang, code, submission) => record(lang, code, submission, true), [record]);
  /** Programming basics: the solution was opened (before a solve it means no points for this problem). */
  const sawSolution = useCallback(async () => {
    setSaved((s) => (s ? { ...s, sawSolution: true } : s));
    try { await put(id, { sawSolution: true }); setError(''); } catch (e) { setError(e.message); }
  }, [id]);
  const submitted = useCallback((lang, code, submission) => record(lang, code, submission, false), [record]);
  return { saved, setCode, setNotes, passed, submitted, sawSolution, saving, savedOnce, error, share };
}
