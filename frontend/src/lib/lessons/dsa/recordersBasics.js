// nm7 Courses, DSA course (PLAN DSA-BEGINNER): the recorders of Chapter 1, Coding basics in Python. Like every recorder
// (recorders.js), each one RUNS the idea on the lesson's input and records a snapshot at every step that matters, so
// what a lesson shows is what really happens. The helpers are a small copy of recorders.js's (this file is imported by
// it, so it cannot import from it).
//
// The console view (the computer's screen, a scene type added for chapter 1):
//   console  { kind, name?, lines: [text, ...] (what is on the screen, top first), cur?: index of the newest line,
//              error?: a plain-words error the screen shows instead }
//
// Content agents: add the recorders of a new chapter 1 lesson here (one per idea, never one per lesson file), with its
// keys and variants in BASICS_RECORDERS.

const LIMIT = 400;
const clean = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined));
const copy = (x) => JSON.parse(JSON.stringify(x));
const need = (cond, msg) => { if (!cond) throw new Error(`dsa recorder: ${msg}`); };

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

export const consoleView = (lines, o = {}) => clean({ kind: 'console', name: o.name, lines: copy(lines), cur: o.cur, error: o.error });

/** 1.1 print: a program of print lines (lines: the words each one shows, 1 to 6), run from the top, one line at a
 *  time. Each print adds one line under the ones before. Keys: start, p1 to p6 (the k-th print), done.
 *  "noQuotes": the first line's words were written without quote marks, so the computer reads them as a name it does
 *  not know and stops with an error before anything is shown. */
function printLines({ lines }, variant) {
  need(Array.isArray(lines) && lines.length >= 1 && lines.length <= 6 && lines.every((s) => typeof s === 'string'), 'printLines needs 1 to 6 lines of text');
  const r = recorder();
  const shown = [];
  r.snap('start', [['lines on screen', 0]], consoleView(shown, { name: 'screen' }));
  if (variant === 'noQuotes') {
    r.snap('p1', [['lines on screen', 0]], consoleView(shown, { name: 'screen', error: `Error: the computer does not know a name called ${lines[0].split(' ')[0]}. Nothing is shown.` }));
    return { trace: r.trace, other: lines.length };
  }
  lines.forEach((text, k) => {
    shown.push(text);
    r.checks += 1;
    r.snap(`p${k + 1}`, [['lines on screen', shown.length]], consoleView(shown, { name: 'screen', cur: k }));
  });
  r.snap('done', [['lines on screen', shown.length]], consoleView(shown, { name: 'screen' }));
  return { trace: r.trace, other: lines.length };
}

/** name -> { run, cost, keys, variants } (the same shape as recorders.js RECORDERS). */
export const BASICS_RECORDERS = {
  printLines: { run: printLines, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'done'], variants: ['noQuotes'] },
};
