// College contests (C4, the collegeContests feature, Campus plan): the shared words and small rules for the
// coordinator's section (pages/org/CollegeContests.jsx, on the Student practice page) and the student's pages
// (pages/me/practice/CollegeContests.jsx). The server (app/college/contests.py) decides everything that matters:
// who may see a contest, what of a problem may leave it before the start, the timer and the scoring.

export const STAFF_BASE = (orgId) => `/api/org/${encodeURIComponent(orgId)}/college-contests`;
export const ME_BASE = '/api/me/college-contests';
export const ME_PATH = '/me/practice/college-contests';

export const PHASE_LABEL = { draft: 'Draft', upcoming: 'Upcoming', live: 'Live now', ended: 'Ended', final: 'Results final' };
export const PHASE_TONE = { draft: 'neutral', upcoming: 'info', live: 'ok', ended: 'neutral', final: 'neutral' };
export const LEVELS = [['easy', 'Easy'], ['medium', 'Medium'], ['hard', 'Hard']];

export const STAFF_PRIVACY = 'Only your college’s verified students who agreed to share with you can see, register and take part. You see their names and results even if they choose Anonymous on the contest board. College contests give no activity points.';
export const STUDENT_PRIVACY = 'Your college’s coordinators see your name, roll number and result for this contest, even if you choose Anonymous on the board. College contests give no activity points.';
export const RULES = [
  'Problems open at the start time. Register before it starts.',
  'Points per solved problem, no partial credit. Ties go to less total time.',
  'Each wrong submit adds 5 minutes, only on problems you solve later.',
  'Paste is off in the editor. Tab switches and leaving full screen are counted and shown to your coordinator.',
  'Everything locks at the end. After that you can practise the problems, but nothing counts.',
];

/** 'H:MM:SS' or 'M:SS' for a countdown. */
export function clock(seconds) {
  const s = Math.max(0, Math.floor(Number(seconds) || 0));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const ss = String(s % 60).padStart(2, '0');
  return h ? `${h}:${String(m).padStart(2, '0')}:${ss}` : `${m}:${ss}`;
}

/** Total time on a board, from seconds: '1 h 05 min' or '12 min'. */
export function timeText(seconds) {
  const m = Math.round((Number(seconds) || 0) / 60);
  if (m < 60) return `${m} min`;
  return `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, '0')} min`;
}

/** The IST date (YYYY-MM-DD) a number of days from now, for the form's default. */
export function istDay(days = 0, nowMs = Date.now()) {
  return new Date(nowMs + days * 864e5).toLocaleDateString('en-CA', { timeZone: 'Asia/Kolkata' });
}

export const emptyTest = () => ({ stdin: '', expected: '' });
export function emptyProblem() {
  return { title: '', statement: '', inputFormat: '', outputFormat: '', constraints: '', level: 'easy', points: 3,
    samples: [emptyTest()], hidden: [emptyTest(), emptyTest(), emptyTest()], reference: { python: '' }, explanation: '' };
}

/** The request body for a written problem: blank tests and blank solutions left out. */
export function problemBody(f) {
  const tests = (xs) => (xs || []).filter((t) => String(t.expected || '').trim() || String(t.stdin || '').trim());
  const reference = Object.fromEntries(Object.entries(f.reference || {}).filter(([, v]) => String(v || '').trim()));
  return { title: f.title.trim(), statement: f.statement.trim(), inputFormat: f.inputFormat || '', outputFormat: f.outputFormat || '',
    constraints: f.constraints || '', level: f.level, points: Number(f.points) || 0, samples: tests(f.samples), hidden: tests(f.hidden),
    reference, explanation: f.explanation || '' };
}

/** The request body for the contest's settings. */
export function settingsBody(f) {
  return { title: (f.title || '').trim(), format: f.format || 'coding', day: f.day, time: f.time, minutes: Number(f.minutes) || 0 };
}

/** A publish refusal in words: the server's message plus which problems failed the gate (by letter). */
export function publishError(err, problems = []) {
  const d = err?.details || {};
  const msg = err?.message || 'That didn’t work. Please try again.';
  const letters = (ids) => (ids || []).map((id) => problems.find((p) => p.id === id)?.letter).filter(Boolean);
  const which = err?.code === 'reference_failed' ? letters(d.failed) : err?.code === 'problem_check' ? letters(Object.keys(d.checks || {})) : [];
  return which.length ? `${msg} Problem ${which.join(', ')}.` : msg;
}

/** Whether the coordinator's section shows (the server checks it again on every request). */
export function showsContests(home) {
  return !!home?.features?.collegeContests && ['college', 'institute'].includes(home?.type) && home?.role !== 'viewer';
}
