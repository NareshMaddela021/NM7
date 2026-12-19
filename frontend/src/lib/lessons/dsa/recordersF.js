// nm7 Courses, DSA course (PLAN DSA-BEGINNER): the recorders added for chapters 18 to 20 (part F). Like every recorder
// (recorders.js), each one RUNS the idea on the lesson's input and records a snapshot at every step that matters. The
// helpers are a small copy of recorders.js's (this file is imported by it, so it cannot import from it).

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

const arrayView = (items, o = {}) => clean({ kind: 'array', name: o.name, items: copy(items), ptrs: o.ptrs, marks: o.marks && Object.keys(o.marks).length ? { ...o.marks } : undefined });

/** 19.1 binary numbers: turn a whole number n (1 to 100000) into binary by dividing by 2 again and again. Each division
 *  writes its remainder (0 or 1) in the next box; when n reaches 0 the remainders are read from the LAST box back to the
 *  first. Keys: start, divide, read, done. checks: the divisions. other: n (counting up to n one at a time).
 *  "forwardOrder": the remainders are read from the first box to the last, which gives the digits back to front. */
function toBinary({ n }, variant) {
  need(Number.isInteger(n) && n >= 1 && n <= 100000, 'toBinary needs a whole number n from 1 to 100000');
  const r = recorder();
  const rems = [];
  let left = n;
  r.snap('start', [['n', left], ['remainders', 0]], arrayView(rems, { name: 'remainders' }));
  while (left > 0) {
    const bit = left % 2;
    left = Math.floor(left / 2);
    rems.push(bit);
    r.checks += 1;
    r.snap('divide', [['n', left], ['remainder', bit]], arrayView(rems, { name: 'remainders', marks: { [rems.length - 1]: 'lit' } }));
  }
  const order = rems.map((_, k) => (variant === 'forwardOrder' ? k : rems.length - 1 - k));
  let answer = '';
  const marks = {};
  for (const k of order) {
    answer += String(rems[k]);
    marks[k] = 'ok';
    r.snap('read', [['reading box', k], ['answer', answer]], arrayView(rems, { name: 'remainders', ptrs: { read: k }, marks }));
  }
  r.snap('done', [['answer', answer]], arrayView(rems, { name: 'remainders', marks }));
  return { trace: r.trace, other: n };
}

const bitsOf = (n) => Math.floor(Math.log2(Math.max(1, n))) + 1;

/** name -> { run, cost, keys, variants } (the same shape as recorders.js RECORDERS). */
export const F_RECORDERS = {
  toBinary: { run: toBinary, cost: ({ n }) => ({ mine: bitsOf(n), other: n }), keys: ['start', 'divide', 'read', 'done'], variants: ['forwardOrder'] },
};
