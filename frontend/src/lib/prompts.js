// nm7 Practice: Prompt practice (nm7 Courses I2, next to AI basics for everyone). 60 pre-written tasks in 3 kinds:
// choose the better prompt, pick the missing instruction, fix the weak prompt (content/prompts/tasks.json: the
// situation, the prompt and the options only). The server keeps the answer key and marks each answer
// (POST /api/me/prompts/<task>, backend app/seek/prompts.py): right shows the explanation, wrong shows a hint. No AI is
// ever called. The preview build has no server, so it shows the tasks but cannot mark them (the answers are not here).
import { useCallback, useEffect, useState } from 'react';
import DATA from '../content/prompts/tasks.json';
import { LIVE, http } from '../services/http';

export const PROMPTS_BASE = '/me/practice/prompts';
export const KINDS = DATA.kinds; // { better, missing, fix }: their titles
export const KIND_IDS = Object.keys(KINDS);
export const TASKS = DATA.tasks;
export const TOTAL = TASKS.length;
export const POINTS_PER_TASK = 2; // backend points_rules.MCQ, once per task

export const taskById = (id) => TASKS.find((t) => t.id === id) || null;
export const tasksOf = (kind) => TASKS.filter((t) => t.kind === kind);
export const taskPath = (id) => `${PROMPTS_BASE}/${id}`;
/** The task after this one in its kind, then the next kind's first (null after the last). */
export function nextTask(id) {
  const k = TASKS.findIndex((t) => t.id === id);
  return k >= 0 && k < TASKS.length - 1 ? TASKS[k + 1] : null;
}

/** Marks one answer on the server: { right, first, points, solved, tries, answer?, why?, hint? }. */
export async function answerTask(id, choice) {
  if (!LIVE) throw new Error('Prompt practice is marked on the nm7 server. Sign in on nm7 to check your answer.');
  return http(`/api/me/prompts/${encodeURIComponent(id)}`, { method: 'POST', body: { choice } });
}

/** { loading, answers: { task: { solved, tries } }, solved, error, mark(id, reply) } */
export function usePrompts() {
  const [state, setState] = useState({ loading: LIVE, answers: {}, error: '' });
  useEffect(() => {
    if (!LIVE) return undefined;
    let on = true;
    http('/api/me/prompts').then((r) => on && setState({ loading: false, answers: r?.answers || {}, error: '' }),
      (e) => on && setState({ loading: false, answers: {}, error: e?.message || 'Could not load your answers.' }));
    return () => { on = false; };
  }, []);
  const mark = useCallback((id, reply) => setState((s) => ({ ...s, answers: { ...s.answers, [id]: { solved: !!reply.solved, tries: reply.tries || 0 } } })), []);
  const solved = Object.values(state.answers).filter((a) => a.solved).length;
  return { ...state, solved, mark };
}
