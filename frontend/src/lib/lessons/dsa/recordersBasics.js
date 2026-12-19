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
// keys and variants in BASICS_RECORDERS. Two beginner recorders of chapter 3 (sumList for 3.2, searchList for 3.4,
// with the classic beginner bugs) live here too, next to the chapter 1 helpers they share.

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

const arrayView = (items, o = {}) => clean({ kind: 'array', name: o.name, items: copy(items), ptrs: o.ptrs, out: o.out?.length ? copy(o.out) : undefined,
  found: o.found ?? undefined, scan: o.scan ?? undefined, win: o.win, marks: o.marks && Object.keys(o.marks).length ? { ...o.marks } : undefined });
const gridView = (cells, o = {}) => clean({ kind: 'grid', name: o.name, cells: copy(cells), cur: o.cur, marks: o.marks && Object.keys(o.marks).length ? { ...o.marks } : undefined, rowLabels: o.rowLabels, colLabels: o.colLabels });
const callsView = (frames, o = {}) => clean({ kind: 'calls', frames: copy(frames), pushed: o.pushed, popped: o.popped });
const nums = (a, what = 'a') => need(Array.isArray(a) && a.length >= 1 && a.length <= 12 && a.every((x) => Number.isFinite(x)), `${what} must be a list of 1 to 12 numbers`);
/** A value as the screen shows it (whole numbers as they are, others with at most 2 decimals). */
const shown = (v) => (typeof v === 'number' && !Number.isInteger(v) ? String(Math.round(v * 100) / 100) : String(v));

/** 1.2 Values and variables: a short program of steps, run from the top. A variable is a labelled box that holds one
 *  value; the tracker shows every box. steps (1 to 6): { set: name, value } puts a value in a box (a box that already
 *  has a value gets the new one; the old one is gone), { ask: name, typed } waits for the person to type and puts what
 *  they typed in the box (it is shown on the screen as they type), { show: [part, ...] } shows one line: a part that
 *  starts with @ is the value in that box, any other part is shown as it is, one space between parts.
 *  Keys: start, s1 to s6 (the k-th step), done. "quoted": the box name was written inside quote marks, so the screen
 *  shows the name itself, not the value in the box. */
function variables({ steps }, variant) {
  need(Array.isArray(steps) && steps.length >= 1 && steps.length <= 6, 'variables needs 1 to 6 steps');
  const r = recorder();
  const boxes = [];
  const lines = [];
  const vars = () => boxes.map(([n, v]) => [n, v]);
  const put = (name, value) => { const b = boxes.find(([n]) => n === name); if (b) b[1] = value; else boxes.push([name, value]); };
  r.snap('start', vars(), consoleView(lines, { name: 'screen' }));
  steps.forEach((st, k) => {
    const key = `s${k + 1}`;
    if (st.set !== undefined) put(st.set, st.value);
    else if (st.ask !== undefined) { put(st.ask, st.typed); lines.push(String(st.typed)); }
    else if (Array.isArray(st.show)) {
      const parts = st.show.map((p) => {
        if (typeof p === 'string' && p.startsWith('@')) {
          const name = p.slice(1);
          if (variant === 'quoted') return name;
          const b = boxes.find(([n]) => n === name);
          need(b, `variables: no box called ${name} yet`);
          return shown(b[1]);
        }
        return shown(p);
      });
      lines.push(parts.join(' '));
      r.checks += 1;
    } else need(false, 'variables: a step is set, ask or show');
    r.snap(key, vars(), consoleView(lines, { name: 'screen', cur: lines.length ? lines.length - 1 : undefined }));
  });
  r.snap('done', vars(), consoleView(lines, { name: 'screen' }));
  return { trace: r.trace, other: steps.length };
}

/** 1.3 Numbers and maths: share `total` sweets, `per` to a packet. Each full packet takes `per` sweets; what cannot fill a
 *  packet is left over. packets = total // per, left over = total % per. Keys: start, pack (one more full packet),
 *  left (the sweets that are left over), done. "slash": the program used / instead of //, so the answer is not a
 *  whole number of packets (17 / 5 = 3.4). */
function shareSweets({ total, per }, variant) {
  need(Number.isInteger(total) && total >= 1 && total <= 20 && Number.isInteger(per) && per >= 1 && per <= total, 'shareSweets needs 1 <= per <= total <= 20');
  const r = recorder();
  const items = Array.from({ length: total }, (_, k) => k + 1);
  const marks = {};
  let packets = 0;
  r.snap('start', [['sweets', total], ['per packet', per]], arrayView(items, { name: 'sweets' }));
  if (variant === 'slash') {
    r.snap('done', [['sweets', total], ['per packet', per], ['answer', Math.round((total / per) * 100) / 100]], arrayView(items, { name: 'sweets' }));
    return { trace: r.trace, other: Math.floor(total / per) };
  }
  let at = 0;
  while (at + per <= total) {
    for (let k = at; k < at + per; k += 1) marks[k] = packets % 2 ? 'lit' : 'ok';
    packets += 1;
    at += per;
    r.checks += 1;
    r.snap('pack', [['sweets', total], ['per packet', per], ['packets', packets]], arrayView(items, { name: 'sweets', marks, win: [at - per, at - 1] }));
  }
  for (let k = at; k < total; k += 1) marks[k] = 'dim';
  r.snap('left', [['packets', packets], ['left over', total - at]], arrayView(items, { name: 'sweets', marks, win: at < total ? [at, total - 1] : undefined }));
  r.snap('done', [['packets', packets], ['left over', total - at]], arrayView(items, { name: 'sweets', marks }));
  return { trace: r.trace, other: packets };
}

/** 1.3 (and 1.4): two values are typed in and added. input() always gives text; the program turns each into a number
 *  first, so 12 and 30 make 42. Keys: start, a, b, add, done. "asText": no change into numbers, so adding two texts
 *  puts them side by side: 12 and 30 make 1230. */
function addInputs({ a, b }, variant) {
  need(/^\d{1,4}$/.test(String(a)) && /^\d{1,4}$/.test(String(b)), 'addInputs needs two whole numbers of up to 4 digits');
  const r = recorder();
  const lines = [];
  r.snap('start', [], consoleView(lines, { name: 'screen' }));
  lines.push(String(a));
  r.snap('a', [['a', String(a)]], consoleView(lines, { name: 'screen', cur: 0 }));
  lines.push(String(b));
  r.snap('b', [['a', String(a)], ['b', String(b)]], consoleView(lines, { name: 'screen', cur: 1 }));
  const total = variant === 'asText' ? `${a}${b}` : Number(a) + Number(b);
  r.checks += 1;
  r.snap('add', [['a', String(a)], ['b', String(b)], ['total', total]], consoleView(lines, { name: 'screen', cur: 1 }));
  lines.push(String(total));
  r.snap('done', [['a', String(a)], ['b', String(b)], ['total', total]], consoleView(lines, { name: 'screen', cur: 2 }));
  return { trace: r.trace, other: Number(a) + Number(b) };
}

/** 1.4 Text basics: a piece of text is a row of characters (letters, spaces, digits). The length is how many
 *  characters there are, counted one by one; the capitals version is a NEW text with every letter in capitals.
 *  Keys: start, count (one more character counted), length, upper, done. "noSave": the capitals version was made but
 *  not put back in the box, so the box still holds the old text. */
function textBasics({ word }, variant) {
  need(typeof word === 'string' && word.length >= 1 && word.length <= 12, 'textBasics needs a word of 1 to 12 characters');
  const r = recorder();
  const chars = [...word];
  r.snap('start', [['word', word]], arrayView(chars, { name: 'word' }));
  chars.forEach((_, i) => {
    r.checks += 1;
    r.snap('count', [['word', word], ['counted', i + 1]], arrayView(chars, { name: 'word', ptrs: { i }, win: [0, i] }));
  });
  r.snap('length', [['word', word], ['length', chars.length]], arrayView(chars, { name: 'word', win: [0, chars.length - 1] }));
  const up = word.toUpperCase();
  const keep = variant === 'noSave' ? word : up;
  r.snap('upper', [['word', keep], ['length', chars.length]], arrayView([...up], { name: 'capitals' }));
  r.snap('done', [['word', keep], ['length', chars.length]], arrayView([...keep], { name: 'word' }), consoleView([keep], { name: 'screen', cur: 0 }));
  return { trace: r.trace, other: chars.length };
}

/** 1.5 if, elif and else: rules checked from the top, one at a time. rules: [{ at, out }] (value at least `at` gives
 *  `out`), other: what to show when no rule is true. The first true rule is used and the rest are skipped. The
 *  picture is a table of the rules: the row being checked is lit, a false one is marked bad, the chosen one ok.
 *  Keys: start, c1 to c3 (check rule k), o1 to o3 (rule k is true: show its answer), else, done. "separateIfs": every
 *  rule is its own if (no elif), so every true rule shows its answer, and the else belongs to the last if only. */
function ifChain({ value, rules, other, name = 'marks' }, variant) {
  need(Number.isFinite(value) && Array.isArray(rules) && rules.length >= 1 && rules.length <= 3 && typeof other === 'string', 'ifChain needs a value, 1 to 3 rules and other');
  const r = recorder();
  const cells = [...rules.map((x) => [`${x.at} or more`, x.out]), ['none of these', other]];
  const marks = {};
  const lines = [];
  const grid = (cur) => gridView(cells, { name: 'rules', colLabels: ['when', 'show'], cur, marks });
  r.snap('start', [[name, value]], grid(), consoleView(lines, { name: 'screen' }));
  let picked = false;
  for (let k = 0; k < rules.length; k += 1) {
    if (picked && variant !== 'separateIfs') break;
    r.checks += 1;
    const yes = value >= rules[k].at;
    marks[`${k},0`] = yes ? 'ok' : 'bad';
    r.snap(`c${k + 1}`, [[name, value], ['rule', k + 1], ['true?', yes]], grid([k, 0]), consoleView(lines, { name: 'screen' }));
    if (yes) {
      picked = true;
      marks[`${k},1`] = 'ok';
      lines.push(rules[k].out);
      r.snap(`o${k + 1}`, [[name, value], ['rule', k + 1], ['true?', true]], grid([k, 1]), consoleView(lines, { name: 'screen', cur: lines.length - 1 }));
    }
  }
  const lastTrue = value >= rules[rules.length - 1].at;
  if (variant === 'separateIfs' ? !lastTrue : !picked) {
    const k = rules.length;
    marks[`${k},1`] = 'ok';
    lines.push(other);
    r.snap('else', [[name, value], ['true?', false]], grid([k, 1]), consoleView(lines, { name: 'screen', cur: lines.length - 1 }));
  }
  r.snap('done', [[name, value], ['lines shown', lines.length]], grid(), consoleView(lines, { name: 'screen' }));
  return { trace: r.trace, other: 1 };
}

/** 1.6 for and range: the numbers from `start` up to (not including) `end` are lined up as boxes; the loop variable i
 *  takes each one in turn and the body shows one line of the times table: times x i = answer. Keys: start, loop (i
 *  takes the next number), body (the line is shown), done. "stopShort": the end was written as the last number
 *  wanted, but the end is never included, so the last line is missing. */
function forRange({ start, end, times }, variant) {
  need(Number.isInteger(start) && Number.isInteger(end) && end > start && end - start <= 10 && Number.isInteger(times), 'forRange needs start < end (up to 10 numbers) and times');
  const r = recorder();
  const stop = variant === 'stopShort' ? end - 1 : end;
  const items = [];
  for (let i = start; i < stop; i += 1) items.push(i);
  const lines = [];
  r.snap('start', [['times', times]], arrayView(items, { name: 'range' }), consoleView(lines, { name: 'screen' }));
  items.forEach((i, k) => {
    r.snap('loop', [['times', times], ['i', i]], arrayView(items, { name: 'range', ptrs: { i: k }, out: k ? [[0, k - 1]] : undefined }), consoleView(lines, { name: 'screen' }));
    lines.push(`${times} x ${i} = ${times * i}`);
    r.checks += 1;
    r.snap('body', [['times', times], ['i', i], ['turns', r.checks]], arrayView(items, { name: 'range', ptrs: { i: k }, out: k ? [[0, k - 1]] : undefined }), consoleView(lines, { name: 'screen', cur: lines.length - 1 }));
  });
  r.snap('done', [['times', times], ['turns', r.checks]], arrayView(items, { name: 'range', out: items.length ? [[0, items.length - 1]] : undefined }), consoleView(lines, { name: 'screen' }));
  return { trace: r.trace, other: end - start };
}

/** 1.7 while: a countdown. n starts at `from`; while n > 0 the loop shows n and takes 1 away; when the check is false
 *  the loop stops and Go is shown. Keys: start, check (is n > 0?), show, change (n goes down by 1), go, stuck.
 *  "noChange": n is never made smaller, so the check is always true and the loop never stops (the recording stops it
 *  after 3 turns and the screen says so). */
function countdown({ from }, variant) {
  need(Number.isInteger(from) && from >= 1 && from <= 6, 'countdown needs 1 <= from <= 6');
  const r = recorder();
  const lines = [];
  let n = from;
  r.snap('start', [['n', n]], consoleView(lines, { name: 'screen' }));
  for (;;) {
    r.checks += 1;
    const yes = n > 0;
    r.snap('check', [['n', n], ['n > 0', yes], ['checks', r.checks]], consoleView(lines, { name: 'screen' }));
    if (!yes) break;
    if (variant === 'noChange' && r.checks > 3) {
      r.snap('stuck', [['n', n], ['n > 0', true], ['checks', r.checks]], consoleView(lines, { name: 'screen', error: `n is still ${n}, so the check is always true. This loop never stops.` }));
      return { trace: r.trace, other: from + 1 };
    }
    lines.push(String(n));
    r.snap('show', [['n', n], ['n > 0', yes], ['checks', r.checks]], consoleView(lines, { name: 'screen', cur: lines.length - 1 }));
    if (variant !== 'noChange') n -= 1;
    r.snap('change', [['n', n], ['checks', r.checks]], consoleView(lines, { name: 'screen' }));
  }
  lines.push('Go');
  r.snap('go', [['n', n], ['checks', r.checks]], consoleView(lines, { name: 'screen', cur: lines.length - 1 }));
  return { trace: r.trace, other: from + 1 };
}

/** 1.8 Lists: one name for a row of boxes, each with an index from 0. ops (1 to 6): { read: k } (show the item at
 *  index k; an index outside 0 to length - 1 stops with an error), { change: [k, v] } (put v in box k), { add: v }
 *  (a new box at the end), { length: true } (show how many boxes). Keys: start, o1 to o6, done. */
function listBasics({ items, ops, name = 'marks' }) {
  need(Array.isArray(items) && items.length <= 8 && Array.isArray(ops) && ops.length >= 1 && ops.length <= 6, 'listBasics needs up to 8 items and 1 to 6 ops');
  const r = recorder();
  const a = [...items];
  const lines = [];
  r.snap('start', [['length', a.length]], arrayView(a, { name }), consoleView(lines, { name: 'screen' }));
  for (let k = 0; k < ops.length; k += 1) {
    const op = ops[k];
    const key = `o${k + 1}`;
    if (op.read !== undefined) {
      const i = op.read;
      if (!(Number.isInteger(i) && i >= 0 && i < a.length)) {
        r.snap(key, [['length', a.length], ['index', i]], arrayView(a, { name }), consoleView(lines, { name: 'screen', error: `Error: there is no box ${i}. The boxes go from 0 to ${a.length - 1}.` }));
        return { trace: r.trace, other: a.length };
      }
      lines.push(String(a[i]));
      r.checks += 1;
      r.snap(key, [['length', a.length], ['index', i], ['item', a[i]]], arrayView(a, { name, ptrs: { i }, found: i }), consoleView(lines, { name: 'screen', cur: lines.length - 1 }));
    } else if (op.change !== undefined) {
      const [i, v] = op.change;
      need(Number.isInteger(i) && i >= 0 && i < a.length, 'listBasics change needs an index inside the list');
      a[i] = v;
      r.checks += 1;
      r.snap(key, [['length', a.length], ['index', i], ['item', v]], arrayView(a, { name, ptrs: { i }, marks: { [i]: 'lit' } }), consoleView(lines, { name: 'screen' }));
    } else if (op.add !== undefined) {
      a.push(op.add);
      r.checks += 1;
      r.snap(key, [['length', a.length], ['item', op.add]], arrayView(a, { name, marks: { [a.length - 1]: 'ok' } }), consoleView(lines, { name: 'screen' }));
    } else if (op.length) {
      lines.push(String(a.length));
      r.snap(key, [['length', a.length]], arrayView(a, { name, win: a.length ? [0, a.length - 1] : undefined }), consoleView(lines, { name: 'screen', cur: lines.length - 1 }));
    } else need(false, 'listBasics: an op is read, change, add or length');
  }
  r.snap('done', [['length', a.length]], arrayView(a, { name }), consoleView(lines, { name: 'screen' }));
  return { trace: r.trace, other: a.length };
}

/** 1.9 Functions: a function is a named set of steps with inputs. It is written once (def) and used many times. Each
 *  use (a call) puts a box on the call stack with its own inputs; the body works out the answer and gives it back
 *  (return); the box goes away and the answer is shown. fn: { name, params: [p, q], op: times | plus }, calls: [[x,
 *  y], ...] (1 to 3). Keys: def, call, body, ret, show, done. "noReturn": the body shows its answer but gives nothing
 *  back, so the caller gets None and shows None. */
function functionCalls({ fn, calls }, variant) {
  need(fn && typeof fn.name === 'string' && Array.isArray(fn.params) && fn.params.length === 2 && ['times', 'plus'].includes(fn.op), 'functionCalls needs fn { name, params (2), op }');
  need(Array.isArray(calls) && calls.length >= 1 && calls.length <= 3, 'functionCalls needs 1 to 3 calls');
  const r = recorder();
  const lines = [];
  const [p, q] = fn.params;
  r.snap('def', [['calls made', 0]], callsView([]), consoleView(lines, { name: 'screen' }));
  calls.forEach(([x, y], k) => {
    const call = `${fn.name} ${x}, ${y}`;
    r.checks += 1;
    r.snap('call', [[p, x], [q, y], ['calls made', k + 1]], callsView([{ call }], { pushed: true }), consoleView(lines, { name: 'screen' }));
    const ans = fn.op === 'times' ? x * y : x + y;
    if (variant === 'noReturn') {
      lines.push(String(ans));
      r.snap('body', [[p, x], [q, y], ['answer', ans]], callsView([{ call, note: `shows ${ans}` }]), consoleView(lines, { name: 'screen', cur: lines.length - 1 }));
      r.snap('ret', [['gives back', 'None']], callsView([], { popped: call }), consoleView(lines, { name: 'screen' }));
      lines.push('None');
      r.snap('show', [['gives back', 'None']], callsView([]), consoleView(lines, { name: 'screen', cur: lines.length - 1 }));
      return;
    }
    r.snap('body', [[p, x], [q, y], ['answer', ans]], callsView([{ call, note: `answer ${ans}` }]), consoleView(lines, { name: 'screen' }));
    r.snap('ret', [['gives back', ans]], callsView([], { popped: call }), consoleView(lines, { name: 'screen' }));
    lines.push(String(ans));
    r.snap('show', [['gives back', ans]], callsView([]), consoleView(lines, { name: 'screen', cur: lines.length - 1 }));
  });
  r.snap('done', [['calls made', calls.length]], callsView([]), consoleView(lines, { name: 'screen' }));
  return { trace: r.trace, other: calls.length };
}

/** 1.10 Dry run with a table: we play the computer. Each turn of the loop adds one row to the table: the turn, the
 *  item x and total after the turn. The program adds up a list: total starts at 0, then total = total + x for each
 *  x. Keys: start, row, done. "resetInside": total = 0 was written inside the loop, so every turn starts again from 0
 *  and the answer is only the last item. */
function dryRunTable({ a }, variant) {
  nums(a);
  const r = recorder();
  const cells = [];
  let total = 0;
  const table = (cur) => gridView(cells.length ? cells : [['', '', '']], { name: 'dry run table', colLabels: ['turn', 'x', 'total'], cur });
  r.snap('start', [['total', total]], arrayView(a, { name: 'list' }), table());
  a.forEach((x, k) => {
    if (variant === 'resetInside') total = 0;
    total += x;
    cells.push([k + 1, x, total]);
    r.checks += 1;
    r.snap('row', [['turn', k + 1], ['x', x], ['total', total]], arrayView(a, { name: 'list', ptrs: { x: k }, out: k ? [[0, k - 1]] : undefined }), table([k, 2]));
  });
  r.snap('done', [['total', total]], arrayView(a, { name: 'list' }), table());
  return { trace: r.trace, other: a.length };
}

/** 3.2 Sum and average: walk the list once, adding each item to total and counting it; the average is total divided by
 *  the count. Keys: start, add, avg, done. "wholeDiv": the average used whole-number division, so the part after the
 *  point is lost (15 // 4 = 3 instead of 3.75). */
function sumList({ a }, variant) {
  nums(a);
  const r = recorder();
  let total = 0;
  let count = 0;
  r.snap('start', [['total', 0], ['count', 0]], arrayView(a));
  a.forEach((x, i) => {
    total += x;
    count += 1;
    r.checks += 1;
    r.snap('add', [['i', i], ['a[i]', x], ['total', total], ['count', count]], arrayView(a, { ptrs: { i }, win: [0, i] }));
  });
  const avg = variant === 'wholeDiv' ? Math.floor(total / count) : Math.round((total / count) * 100) / 100;
  r.snap('avg', [['total', total], ['count', count], ['average', avg]], arrayView(a, { win: [0, a.length - 1] }));
  r.snap('done', [['total', total], ['average', avg]], arrayView(a));
  return { trace: r.trace, other: a.length };
}

/** 3.4 Linear search: check the boxes one by one from index 0; stop at the first match (give back its index); say -1
 *  only after every box was checked. Keys: start, check, found, notfound. "earlyNo": the not-found answer was put
 *  inside the loop, so it gives up after the first box that does not match. */
function searchList({ a, target }, variant) {
  nums(a);
  const r = recorder();
  r.snap('start', [['target', target]], arrayView(a));
  for (let i = 0; i < a.length; i += 1) {
    r.checks += 1;
    const out = i > 0 ? [[0, i - 1]] : undefined;
    r.snap('check', [['i', i], ['a[i]', a[i]], ['target', target], ['checks', r.checks]], arrayView(a, { ptrs: { i }, scan: i, out }));
    if (a[i] === target) {
      r.snap('found', [['i', i], ['checks', r.checks], ['answer', i]], arrayView(a, { ptrs: { i }, found: i, out }));
      return { trace: r.trace, other: a.length };
    }
    if (variant === 'earlyNo') {
      r.snap('notfound', [['i', i], ['checks', r.checks], ['answer', -1]], arrayView(a, { ptrs: { i }, marks: { [i]: 'bad' }, out }));
      return { trace: r.trace, other: a.length };
    }
  }
  r.snap('notfound', [['checks', r.checks], ['answer', -1]], arrayView(a, { out: [[0, a.length - 1]] }));
  return { trace: r.trace, other: a.length };
}

/** name -> { run, cost, keys, variants } (the same shape as recorders.js RECORDERS). */
export const BASICS_RECORDERS = {
  printLines: { run: printLines, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'done'], variants: ['noQuotes'] },
  variables: { run: variables, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 's1', 's2', 's3', 's4', 's5', 's6', 'done'], variants: ['quoted'] },
  shareSweets: { run: shareSweets, cost: ({ n }) => ({ mine: 1, other: n }), keys: ['start', 'pack', 'left', 'done'], variants: ['slash'] },
  addInputs: { run: addInputs, cost: () => ({ mine: 1, other: 1 }), keys: ['start', 'a', 'b', 'add', 'done'], variants: ['asText'] },
  textBasics: { run: textBasics, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'count', 'length', 'upper', 'done'], variants: ['noSave'] },
  ifChain: { run: ifChain, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'c1', 'c2', 'c3', 'o1', 'o2', 'o3', 'else', 'done'], variants: ['separateIfs'] },
  forRange: { run: forRange, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'loop', 'body', 'done'], variants: ['stopShort'] },
  countdown: { run: countdown, cost: ({ n }) => ({ mine: n + 1, other: n + 1 }), keys: ['start', 'check', 'show', 'change', 'go', 'stuck'], variants: ['noChange'] },
  listBasics: { run: listBasics, cost: ({ n }) => ({ mine: 1, other: n }), keys: ['start', 'o1', 'o2', 'o3', 'o4', 'o5', 'o6', 'done'], variants: [] },
  functionCalls: { run: functionCalls, cost: ({ n }) => ({ mine: n, other: n }), keys: ['def', 'call', 'body', 'ret', 'show', 'done'], variants: ['noReturn'] },
  dryRunTable: { run: dryRunTable, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'row', 'done'], variants: ['resetInside'] },
  sumList: { run: sumList, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'add', 'avg', 'done'], variants: ['wholeDiv'] },
  searchList: { run: searchList, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'check', 'found', 'notfound'], variants: ['earlyNo'] },
};
