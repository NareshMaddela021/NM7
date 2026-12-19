// nm7 Courses, DSA course (PLAN DSA-BEGINNER): the recorders of Chapter 8, Recursion, for the lessons that are new in
// the course (8.2 Base case, 8.3 Factorial and sum of a list). Like every recorder (recorders.js), each one RUNS the
// idea on the lesson's input and records a snapshot at every step that matters, so what a lesson shows is what really
// happens. The helpers are a small copy of recorders.js's (this file is imported by it, so it cannot import from it).
// Views: calls (the call stack, one plate per waiting call), console (the screen) and array (the list being added).

const LIMIT = 400;
const clean = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined));
const copy = (x) => JSON.parse(JSON.stringify(x));
const need = (cond, msg) => { if (!cond) throw new Error(`dsa recorder: ${msg}`); };
const STOP = Symbol('stop');

function recorder() {
  const trace = [];
  const rec = {
    trace, checks: 0,
    snap(line, vars, ...views) {
      if (trace.length >= LIMIT) throw new Error('dsa recorder: too many steps');
      trace.push({ line, vars: copy(vars), checks: rec.checks, views });
    },
  };
  return rec;
}

const callsView = (frames, o = {}) => clean({ kind: 'calls', frames: copy(frames), pushed: o.pushed, popped: o.popped });
const consoleView = (lines, o = {}) => clean({ kind: 'console', name: o.name, lines: copy(lines), cur: o.cur, error: o.error });
const arrayView = (items, o = {}) => clean({ kind: 'array', name: o.name, items: copy(items), ptrs: o.ptrs, out: o.out?.length ? copy(o.out) : undefined, win: o.win, found: o.found });

/** 8.2 Base case: countdown(n) shows n on the screen and then calls countdown(n - 1); the base case, n = 0, shows Go
 *  and makes no more calls. Each call waits on the call stack until the call above it is done; then the calls come
 *  off from the top. checks = calls. Keys: start, call, show, base, back, done, overflow.
 *  "noBase": there is no base case, so the count goes 0, -1, -2 and the calls pile up until the stack is full. */
function countDown({ n }, variant) {
  need(Number.isInteger(n) && n >= 0 && n <= 6, 'countDown needs 0 <= n <= 6');
  const r = recorder();
  const frames = [];
  const screen = [];
  const views = (o = {}) => [callsView(frames, { pushed: o.pushed, popped: o.popped }), consoleView(screen, { name: 'screen', cur: o.cur, error: o.error })];
  r.snap('start', [['n', n]], ...views());
  const down = (k) => {
    frames.push({ call: `countdown(${k})` });
    r.checks += 1;
    if (frames.length > n + 4) {
      r.snap('overflow', [['call', `countdown(${k})`], ['waiting calls', frames.length], ['error', 'stack overflow']], ...views({ pushed: true, error: 'Error: too many calls waiting. The computer stops the program.' }));
      throw STOP;
    }
    r.snap('call', [['call', `countdown(${k})`], ['waiting calls', frames.length]], ...views({ pushed: true }));
    if (variant !== 'noBase' && k === 0) {
      screen.push('Go');
      frames[frames.length - 1].note = 'shows Go, stops';
      r.snap('base', [['call', `countdown(${k})`], ['waiting calls', frames.length], ['shown', 'Go']], ...views({ cur: screen.length - 1 }));
    } else {
      screen.push(String(k));
      frames[frames.length - 1].note = `shows ${k}`;
      r.snap('show', [['call', `countdown(${k})`], ['waiting calls', frames.length], ['shown', k]], ...views({ cur: screen.length - 1 }));
      down(k - 1);
    }
    const done = frames.pop();
    r.snap('back', [['call', `countdown(${k})`], ['waiting calls', frames.length]], ...views({ popped: done.call }));
  };
  try {
    down(n);
    r.snap('done', [['calls', r.checks], ['lines on screen', screen.length]], ...views());
  } catch (e) { if (e !== STOP) throw e; }
  return { trace: r.trace, other: n + 1 };
}

/** 8.3 Factorial and sum of a list: sum of a list = its first number + the sum of the rest; the sum of an empty list
 *  is 0 (the base case). The array view greys the numbers already handed to waiting calls and frames the part this
 *  call adds up. checks = calls. Keys: start, call, base, return, done, overflow.
 *  "sameList": the call passes the whole list again instead of the rest, so the problem never gets smaller and the
 *  calls pile up until the stack is full. */
function sumCalls({ a }, variant) {
  need(Array.isArray(a) && a.length <= 6 && a.every((x) => Number.isInteger(x)), 'sumCalls needs up to 6 whole numbers');
  const r = recorder();
  const frames = [];
  const n = a.length;
  const label = (i) => (i >= n ? 'sum of nothing' : `sum of ${a.slice(i).join(' ')}`);
  const views = (i, o = {}) => [arrayView(a, { name: 'list', win: i < n ? [i, n - 1] : undefined, out: i > 0 ? [[0, Math.min(i, n) - 1]] : undefined, ptrs: i < n ? { first: i } : undefined }), callsView(frames, { pushed: o.pushed, popped: o.popped })];
  r.snap('start', [['numbers', n]], ...views(0));
  const total = (i) => {
    frames.push({ call: label(i) });
    r.checks += 1;
    if (frames.length > n + 4) {
      r.snap('overflow', [['call', label(i)], ['waiting calls', frames.length], ['error', 'stack overflow']], ...views(i, { pushed: true }));
      throw STOP;
    }
    r.snap('call', [['call', label(i)], ['waiting calls', frames.length]], ...views(i, { pushed: true }));
    let v;
    if (i >= n) {
      v = 0;
      frames[frames.length - 1].note = '= 0';
      r.snap('base', [['call', label(i)], ['return', 0]], ...views(i));
    } else {
      const rest = total(variant === 'sameList' ? i : i + 1);
      v = a[i] + rest;
      frames[frames.length - 1].note = `= ${a[i]} + ${rest} = ${v}`;
      r.snap('return', [['call', label(i)], ['first', a[i]], ['rest', rest], ['return', v]], ...views(i));
    }
    frames.pop();
    return v;
  };
  try {
    const v = total(0);
    r.snap('done', [['answer', v], ['calls', r.checks]], ...views(0, { popped: `${label(0)} = ${v}` }));
  } catch (e) { if (e !== STOP) throw e; }
  return { trace: r.trace, other: n };
}

/** name -> { run, cost, keys, variants } (the same shape as recorders.js RECORDERS). */
export const RECURSION_RECORDERS = {
  countDown: { run: countDown, cost: ({ n }) => ({ mine: n + 1, other: n + 1 }), keys: ['start', 'call', 'show', 'base', 'back', 'done', 'overflow'], variants: ['noBase'] },
  sumCalls: { run: sumCalls, cost: ({ n }) => ({ mine: n + 1, other: n }), keys: ['start', 'call', 'base', 'return', 'done', 'overflow'], variants: ['sameList'] },
};
