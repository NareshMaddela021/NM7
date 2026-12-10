// nm7 Practice, Prompt challenges (/me/practice/prompt-challenges): write a prompt for a work task, see its exact token
// count, and check it against the challenge's 5 must-haves (scoring.js). Free: no AI is ever called. The challenges are
// data (content/promptChallenges/<role>.json, one file per role, format in the README.md there), loaded only on these
// pages. A check is scored in the browser at once (unlimited), then saved to my account (backend
// app/prompt_challenges/router.py), which works the score out again, keeps my best attempt and gives +10 points the
// first time I reach 90. The preview build (no API) keeps my best scores in this browser and has no points or board.
import { useCallback, useEffect, useState } from 'react';
import ROLES_FILE from '../../content/promptChallenges/roles.json';
import { LIVE, http } from '../../services/http';

const FILES = import.meta.glob(['../../content/promptChallenges/*.json', '!../../content/promptChallenges/roles.json'], { import: 'default' });

export const BASE = '/me/practice/prompt-challenges';
export const ROLES = ROLES_FILE.roles;
export const LIVE_ROLES = ROLES.filter((r) => r.status === 'live');
export const LEVELS = ['easy', 'medium', 'hard'];
export const LEVEL_NAME = { easy: 'Easy', medium: 'Medium', hard: 'Hard' };
export const PER_LEVEL = { easy: 20, medium: 20, hard: 10 };
export const PER_ROLE = 50;
export const POINTS = 10; // backend points_rules.PROMPT: once per challenge, the first time the score reaches 90
export const MAX_PROMPT = 2000; // backend router.MAX_PROMPT
export const HIDDEN_NOTE = (n) => `${n} more inputs like these are used when Run on AI arrives.`;

export const rolePath = (role) => `${BASE}/${role}`;
export const challengePath = (role, id) => `${BASE}/${role}/${id}`;
export const roleById = (id) => ROLES.find((r) => r.id === id) || null;

const cache = {};
/** A live role's file ({ role, title, line, challenges }), or null for a role that is not live. */
export function loadRole(id) {
  const role = roleById(id);
  const load = role?.status === 'live' && FILES[`../../content/promptChallenges/${id}.json`];
  if (!load) return Promise.resolve(null);
  if (!cache[id]) cache[id] = load().catch((e) => { delete cache[id]; throw e; });
  return cache[id];
}

/** { file, error } for a role, loading once. file is undefined while loading and null for an unknown role. */
export function useRole(id) {
  const [state, setState] = useState({ file: undefined, error: '' });
  useEffect(() => {
    let on = true;
    setState({ file: undefined, error: '' });
    loadRole(id).then((file) => on && setState({ file, error: '' }), () => on && setState({ file: null, error: 'The challenges did not load. Check your connection and try again.' }));
    return () => { on = false; };
  }, [id]);
  return state;
}

/* ---------- my results ---------- */

const KEY = 'nm7-prompt-challenges-v1';
const local = {
  get: () => { try { const v = JSON.parse(localStorage.getItem(KEY) || '{}'); return v && typeof v === 'object' ? v : {}; } catch { return {}; } },
  set: (v) => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { /* storage blocked */ } },
};

/** { loading, error, results: { challengeId: { best, tokens, tries, reached90 } }, reload } */
export function useResults() {
  const [state, setState] = useState({ loading: true, error: '', results: {} });
  const load = useCallback(() => {
    if (!LIVE) { setState({ loading: false, error: '', results: local.get() }); return; }
    http('/api/me/prompt-challenges').then((r) => setState({ loading: false, error: '', results: r?.results || {} }),
      (e) => setState((s) => ({ ...s, loading: false, error: e?.message || 'Your results did not load.' })));
  }, []);
  useEffect(load, [load]);
  return { ...state, reload: load };
}

/** My kept result for one challenge ({ best, tokens, prompt, tries, reached90 } or null). */
export async function getResult(id) {
  if (!LIVE) return local.get()[id] || null;
  const r = await http(`/api/me/prompt-challenges/${encodeURIComponent(id)}`);
  return r?.result || null;
}

/** Saves one check. Live: the server scores it again and answers { score, best, reached90, first90, points, ... }.
 *  Preview: the browser's own score is kept here (best only), with no points. */
export async function saveCheck(id, { prompt, tokens, score }) {
  const body = { prompt: String(prompt || '').slice(0, MAX_PROMPT), tokens: Math.max(0, Math.round(Number(tokens) || 0)) };
  if (LIVE) return http(`/api/me/prompt-challenges/${encodeURIComponent(id)}/check`, { method: 'POST', body });
  const all = local.get();
  const was = all[id] || null;
  const keep = !!body.prompt.trim() && (!was || score > was.best || (score === was.best && body.tokens < was.tokens));
  const first90 = score >= 90 && !was?.reached90;
  all[id] = keep ? { best: score, tokens: body.tokens, prompt: body.prompt, tries: (was?.tries || 0) + 1, reached90: !!was?.reached90 || score >= 90 }
    : { ...was, tries: (was?.tries || 0) + 1, reached90: !!was?.reached90 || score >= 90 };
  local.set(all);
  return { score, best: all[id].best, reached90: all[id].reached90, first90, points: 0 };
}

/** The challenge's board in my college (live only): { state, college, rows, me, total, hidden }. */
export const getBoard = (id) => http(`/api/me/prompt-challenges/${encodeURIComponent(id)}/leaderboard`);

/** "n of 50 at 90+" for a role from my results. */
export function roleProgress(file, results) {
  const list = file?.challenges || [];
  return { passed: list.filter((c) => results[c.id]?.reached90).length, total: list.length };
}
