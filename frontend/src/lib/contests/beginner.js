// The Beginner Contest (backend app/contests/beginner.py, API app/contests/beginner_api.py): every Saturday 6:00-7:00
// pm IST, 4 Programming basics problems (Easy 2, Easy 2, Medium 3, Medium 3 points; no Hard), not rated, only for
// students new to coding. Everything is decided on the server: who may register (new to coding, from records before
// the contest's day), the timer, and what of a problem may be seen (nothing before the start; solutions once it ends).
// Everyone else sees the contest with a friendly "for students new to coding" note and can practise after it ends.
// The card sits on the Contests page; the problems open on the basics-style contest problem page.
import { useCallback, useEffect, useState } from 'react';
import { LIVE, http } from '../../services/http';
import { registerKindPage } from '../contests';

export const BEGINNER_BASE = '/me/practice/contests/beginner';
// C1's links to a beginner contest (Contests page, past contests, the site notice) open this page: one current contest.
registerKindPage('beginner', () => BEGINNER_BASE);
export const API = '/api/contests/beginner';
export const SLOT = 'Saturdays, 6:00 to 7:00 pm IST';
export const LEVEL_POINTS = [['Easy', 2], ['Easy', 2], ['Medium', 3], ['Medium', 3]];
export const NOTE = 'This contest is for students new to coding. You can practise its problems after it ends.';
export const RULES = [
  '4 Programming basics problems: 2 Easy and 2 Medium. No Hard problems.',
  'Your program reads the input and prints the answer. Spaces at the ends of lines and one final new line are ignored; capital letters count.',
  'Points for each solved problem, no partial credit. Ties go to the faster total time; each wrong submit adds 5 minutes, only on problems you solve.',
  'Not rated. Taking part earns 20 activity points, and the top 10% earn 10 more.',
  'Solutions and explanations open when the contest ends, and anyone can practise the problems then.',
];
export const PHASE_NAME = { upcoming: 'Starts soon', live: 'Live now', ended: 'Ended', final: 'Results are final' };

const IST_MS = 330 * 60 * 1000;
const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** 'Sat 12 Dec, 6:00 pm IST' for a UTC time in ms (always IST, whatever the browser's time zone). */
export function istText(ms) {
  const d = new Date(ms + IST_MS);
  const h = d.getUTCHours();
  const mm = String(d.getUTCMinutes()).padStart(2, '0');
  return `${DAYS[d.getUTCDay()]} ${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}, ${h % 12 || 12}:${mm} ${h < 12 ? 'am' : 'pm'} IST`;
}

/** '2d 3h', '1h 05m', '4m 09s' for a number of seconds. */
export function countdown(sec) {
  const s = Math.max(0, Math.floor(sec || 0));
  const d = Math.floor(s / 86400);
  const h = Math.floor((s % 86400) / 3600);
  const m = Math.floor((s % 3600) / 60);
  const pad = (n) => String(n).padStart(2, '0');
  if (d) return `${d}d ${h}h`;
  if (h) return `${h}h ${pad(m)}m`;
  return `${m}m ${pad(s % 60)}s`;
}

/** 'mm:ss' or 'h:mm:ss' for a board's total time in seconds. */
export function clock(sec) {
  const s = Math.max(0, Math.floor(sec || 0));
  const h = Math.floor(s / 3600);
  const pad = (n) => String(n).padStart(2, '0');
  return h ? `${h}:${pad(Math.floor((s % 3600) / 60))}:${pad(s % 60)}` : `${pad(Math.floor(s / 60))}:${pad(s % 60)}`;
}

/** What the card's main line says for this person now. */
export function standing(c) {
  if (!c) return 'No Beginner Contest is scheduled yet.';
  if (c.phase === 'upcoming') {
    if (!c.eligible) return NOTE;
    return c.registered ? 'You are registered. The problems open at the start.' : 'Free to enter. Register before it starts.';
  }
  if (c.phase === 'live') {
    if (!c.eligible) return NOTE;
    return c.registered ? 'The contest is on. Open a problem to start.' : 'Registration closed when the contest started. You can practise after it ends.';
  }
  return 'The contest has ended. Practise its problems and read the solutions (no rank).';
}

export const getBeginner = () => http(API);
export const registerBeginner = (id, anonymous = false) => http(`${API}/${encodeURIComponent(id)}/register`, { method: 'POST', body: { anonymous } });
export const runBeginner = (id, pid, language, code) => http(`${API}/${encodeURIComponent(id)}/problems/${encodeURIComponent(pid)}/run`, { method: 'POST', body: { language, code } });
export const submitBeginner = (id, pid, language, code) => http(`${API}/${encodeURIComponent(id)}/problems/${encodeURIComponent(pid)}/submit`, { method: 'POST', body: { language, code } });
export const boardBeginner = (id) => http(`${API}/${encodeURIComponent(id)}/board`);

/** { loading, contest, error, preview, reload }: the current or next Beginner Contest as the server shows it to me. */
export function useBeginner() {
  const [state, setState] = useState({ loading: LIVE, contest: null, error: '', preview: !LIVE });
  const reload = useCallback(() => {
    if (!LIVE) return Promise.resolve();
    return getBeginner().then((d) => setState({ loading: false, contest: d.contest, error: '', preview: false }),
      (e) => setState((s) => ({ ...s, loading: false, error: e.message })));
  }, []);
  useEffect(() => { reload(); }, [reload]);
  return { ...state, reload };
}

/** Seconds counting down from the server's figure (the server's timer decides; this only redraws). */
export function useTicker(seconds) {
  const [left, setLeft] = useState(seconds || 0);
  useEffect(() => {
    setLeft(seconds || 0);
    if (!seconds) return undefined;
    const t0 = Date.now();
    const id = setInterval(() => setLeft(Math.max(0, seconds - Math.floor((Date.now() - t0) / 1000))), 1000);
    return () => clearInterval(id);
  }, [seconds]);
  return left;
}
