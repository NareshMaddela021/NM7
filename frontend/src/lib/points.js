// Nm7 Practice points and the activity grid. The server keeps the ledger and works everything out (GET /api/me/points,
// backend app/seek/points.py and points_rules.py): total points, this week's (Monday to today, IST), the activity
// streak (days with at least one award: not the Daily practice streak, which needs all 5 items), the activities in
// the last year and a 53-week grid, Monday first. The preview build (no API) has no points: they need an account.
// Kept small on purpose (no content imports): the dashboard Home card uses it.
import { useEffect, useState } from 'react';
import { LIVE, http } from '../services/http';

export const SOURCE_NAME = {
  coding: 'Coding',
  sql: 'SQL',
  mcq: 'Aptitude and technical MCQs',
  daily: 'Daily practice set',
  mock: 'Mock tests',
  proof: 'Learning-path tasks',
  essay: 'Essays',
  basics: 'Programming basics',
  contest: 'Contests',
  lesson: 'Courses lessons',
  prompt: 'Prompt challenges',
};

/** How points are earned, in the order shown under "How points work". */
export const POINTS_RULES = [
  ['Coding problem, first solve', 'Easy 10, Medium 20, Hard 40'],
  ['SQL problem, first solve', 'Easy 10, Medium 20, Hard 30'],
  ['Aptitude or technical MCQ right in practice', '2'],
  ['Daily practice set finished', '15, plus 5 when all are right the first time'],
  ['Mock test', 'Your score % (up to 100), once per test a day; half with 3 or more tab-switch warnings'],
  ['Learning-path task done with proof', '25'],
  ['Essay checked by AI', 'Overall score × 3 (up to 30)'],
  ['Programming basics problem, first solve', '5 (0 if you opened the solution first)'],
  ['Programming basics checkpoint passed', '10, once per topic'],
  ['Courses lesson finished', '5, once per lesson'],
  ['Prompt challenge scored 90 or more', '10, once per challenge'],
  ['Weekly Coding Contest', '20 for taking part; top 3 get 50, 30 or 20 more; the top 10% get 10 more. Once per contest'],
];

const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** "Tue 8 Dec 2026" for a YYYY-MM-DD day (read as a calendar day, not a time). */
export function longDay(day) {
  const d = new Date(`${day}T00:00:00Z`);
  return `${WEEKDAYS[d.getUTCDay()]} ${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
}

export const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

/** The words a screen reader says for one square. */
export function cellLabel(c) {
  if (!c.count) return `${longDay(c.date)}: no activity`;
  return `${longDay(c.date)}: ${plural(c.count, 'activity', 'activities')}, ${plural(c.points, 'point')}`;
}

/** { loading, data, error, preview }: my points, stats and grid. */
export function usePoints(on = true) {
  const [state, setState] = useState({ loading: LIVE && on, data: null, error: '', preview: !LIVE });
  useEffect(() => {
    if (!LIVE || !on) return undefined;
    let live = true;
    http('/api/me/points').then((data) => live && setState({ loading: false, data, error: '', preview: false }),
      (e) => live && setState({ loading: false, data: null, error: e.message, preview: false }));
    return () => { live = false; };
  }, [on]);
  return state;
}
