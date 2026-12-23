// JavaScript course: the step-through's recorder, the twin of the Python course's (lib/pycourse/trace.js) with the same
// lesson file format. A lesson (content/courses/js/lessons/<id>.json) names its example programs (programs.main, and
// programs.trap for the common-mistake step: the same program with one line wrong) and, per step, which recorded
// moments it plays (trace: [from, to], reveal: [from, to] for a guess's answer).
// recordJs runs a program here (Node at authoring time, scripts/js-steps.mjs, and in vitest, steps.test.js) with a
// call put in front of every statement outside functions (acorn; the calls go on the same line, so line numbers and
// error messages stay the program's own). Like Python's recorder it keeps a snapshot after every top-level line it
// runs (a function call is one step): the line (key L<n>), the program's let / const / var names in the order they
// are declared (only those in scope and set; functions and classes left out) and the screen (a console view: what
// console.log printed, and the error message when it stops on one).
//   - prompt() reads the program's input a line at a time (null once used up); its message is never printed, the
//     same as in practice problems (lib/coding/harnessStdioJs.js), so the screen shows only console.log.
//   - Loop headers: while and do-while tests and a for loop's update are a step each time round (as Python's for
//     line); a for..of or for..in line is one step, before its first round (its next value is set before the body,
//     so a step there would show the body's last line with the next value).
//   - Values: strings, numbers and true / false as they are, arrays as arrays, everything else as console.log
//     prints it ({ a: 1 }, Map(1) { 'a' => 1 }); null, undefined, NaN and Infinity as their names.
//   - The same on every run: Math.random is seeded, Date is fixed at 1 Jan 2026, setTimeout and setInterval run on
//     a pretend clock (no waiting, in time order), and fetch answers only from the program's own fetch map
//     (programs.main.fetch: { url: the JSON it gives }), never the network.
//   - Chapter 12: a program with a page (programs.main.page: the index.html it runs on, lib/coding/miniDom.js) has
//     document, and every snapshot has a second view, "page": the page's tidy lines as they are at that moment.
// Chapter 0 has no code: its steps carry their pictures by hand (frames written in the file, nothing to run).
import { parse } from 'acorn';
import { logLine, whereJs } from '../coding/harnessStdioJs.js'; // (with .js: scripts/js-steps.mjs loads this in plain Node)
import { DOM_SHOW, makeDocument, showPage } from '../coding/miniDom.js';

export const LIMIT = 300; // snapshots per run (as Python's)
const WORK = 200_000; // statements run in all (inside functions too): a loop that never ends stops here
const FIXED_NOW = Date.UTC(2026, 0, 1);

const FN = new Set(['FunctionDeclaration', 'FunctionExpression', 'ArrowFunctionExpression']);
const IDENT = /^[A-Za-z_$][\w$]*$/;

/** The names a pattern declares: a, { b, c: d }, [e, ...f], g = 1. */
function patternNames(p, out) {
  if (!p) return out;
  if (p.type === 'Identifier') out.push([p.name, p.start]);
  else if (p.type === 'ObjectPattern') p.properties.forEach((x) => patternNames(x.type === 'RestElement' ? x.argument : x.value, out));
  else if (p.type === 'ArrayPattern') p.elements.forEach((x) => patternNames(x, out));
  else if (p.type === 'RestElement') patternNames(p.argument, out);
  else if (p.type === 'AssignmentPattern') patternNames(p.left, out);
  return out;
}

/** Every var name outside functions (they all belong to the program). */
function varNames(n, out = []) {
  if (!n || typeof n.type !== 'string' || FN.has(n.type) || n.type === 'ClassBody') return out;
  if (n.type === 'VariableDeclaration' && n.kind === 'var') n.declarations.forEach((d) => patternNames(d.id, out));
  for (const k of Object.keys(n)) {
    if (k === 'loc') continue;
    const v = n[k];
    if (Array.isArray(v)) v.forEach((x) => varNames(x, out));
    else if (v && typeof v.type === 'string') varNames(v, out);
  }
  return out;
}

/** The let / const / class / function names a list of statements declares itself. */
function lexical(list) {
  const out = [];
  for (const st of list) {
    if (st.type === 'VariableDeclaration' && st.kind !== 'var') st.declarations.forEach((d) => patternNames(d.id, out));
    if ((st.type === 'ClassDeclaration' || st.type === 'FunctionDeclaration') && st.id) out.push([st.id.name, st.id.start]);
  }
  return out;
}

/** The instrumented program: __nm7l(line, getters, id, skipFirst) in front of every top-level statement and on the
 *  loop headers; __nm7c() in front of every statement inside a function (it only counts). Throws acorn's error when
 *  the code does not parse. */
export function instrumentJs(code) {
  const ast = parse(code, { ecmaVersion: 'latest', sourceType: 'script', locations: true, allowAwaitOutsideFunction: true });
  const ins = []; // [position, order added, text]
  const at = (pos, text) => ins.push([pos, ins.length, text]);
  const vars = new Set(varNames(ast).map(([n]) => n));
  // getters for the names in scope: the innermost declaration of a name wins; in the order they are declared
  const getters = (scopes) => {
    const seen = new Map();
    for (const s of scopes) for (const [n, pos] of s) seen.set(n, pos);
    const names = [...seen].filter(([n]) => IDENT.test(n) && !n.startsWith('__nm7')).sort((a, b) => a[1] - b[1]).map(([n]) => n);
    return `[${names.map((n) => `[${JSON.stringify(n)},()=>${n}${vars.has(n) ? ',1' : ''}]`).join(',')}]`;
  };
  const line = (n) => n.loc.start.line;
  const step = (n, scopes, fn, skip = false, l = line(n)) => (fn ? '__nm7c()' : `__nm7l(${l},${getters(scopes)},${n.start}${skip ? ',1' : ''})`);

  const list = (stmts, scopes, fn) => {
    for (const st of stmts) {
      if (st.type === 'EmptyStatement') continue;
      at(st.start, `${step(st, scopes, fn)};`);
      stmt(st, scopes, fn);
    }
  };
  // a statement that is not in a list (if (x) y;): put in a block, with its own step
  const lone = (st, scopes, fn) => {
    if (!st) return;
    if (st.type === 'BlockStatement') { stmt(st, scopes, fn); return; }
    at(st.start, `{${step(st, scopes, fn)};`);
    stmt(st, scopes, fn);
    at(st.end, '}');
  };
  const wrap = (expr, text) => { at(expr.start, `(${text},`); at(expr.end, ')'); };
  const fnBody = (f) => { if (f.body.type === 'BlockStatement') list(f.body.body, [], true); else visitExpr(f.body); };
  // functions inside expressions (callbacks, arrow functions, methods): counted, never recorded
  function visitExpr(n) {
    if (!n || typeof n.type !== 'string') return;
    if (FN.has(n.type)) { fnBody(n); return; }
    if (n.type === 'ClassDeclaration' || n.type === 'ClassExpression') { n.body.body.forEach((m) => { if (m.value) visitExpr(m.value); }); return; }
    for (const k of Object.keys(n)) {
      if (k === 'loc') continue;
      const v = n[k];
      if (Array.isArray(v)) v.forEach(visitExpr);
      else if (v && typeof v.type === 'string') visitExpr(v);
    }
  }
  function stmt(st, scopes, fn) {
    switch (st.type) {
      case 'BlockStatement': list(st.body, [...scopes, lexical(st.body)], fn); break;
      case 'IfStatement':
        visitExpr(st.test);
        lone(st.consequent, scopes, fn);
        if (st.alternate?.type === 'IfStatement') {
          // else if: its test is a step of its own line
          wrap(st.alternate.test, step(st.alternate, scopes, fn));
          stmt({ ...st.alternate, test: { type: 'Literal' } }, scopes, fn);
          visitExpr(st.alternate.test);
        } else lone(st.alternate, scopes, fn);
        break;
      case 'WhileStatement':
        wrap(st.test, step(st, scopes, fn, true));
        visitExpr(st.test);
        lone(st.body, scopes, fn);
        break;
      case 'DoWhileStatement':
        lone(st.body, scopes, fn);
        wrap(st.test, step(st, scopes, fn, false, line(st.test)));
        visitExpr(st.test);
        break;
      case 'ForStatement': {
        const inner = st.init?.type === 'VariableDeclaration' && st.init.kind !== 'var' ? [...scopes, st.init.declarations.flatMap((d) => patternNames(d.id, []))] : scopes;
        visitExpr(st.init); visitExpr(st.test); visitExpr(st.update);
        // the header is a step each time round, before the update (the body's last line keeps the old value)
        if (st.update) wrap(st.update, step(st, inner, fn));
        else if (st.test) wrap(st.test, step(st, inner, fn, true));
        lone(st.body, inner, fn);
        break;
      }
      case 'ForOfStatement':
      case 'ForInStatement': {
        const inner = st.left.type === 'VariableDeclaration' && st.left.kind !== 'var' ? [...scopes, st.left.declarations.flatMap((d) => patternNames(d.id, []))] : scopes;
        visitExpr(st.right);
        lone(st.body, inner, fn);
        break;
      }
      case 'LabeledStatement': lone(st.body, scopes, fn); break;
      case 'TryStatement':
        stmt(st.block, scopes, fn);
        if (st.handler) {
          const inner = [...scopes, st.handler.param ? patternNames(st.handler.param, []) : []];
          const body = st.handler.body;
          // the catch line is a step: the line that threw shows first, then where the program goes on
          at(body.start + 1, `${step(st.handler, [...inner, lexical(body.body)], fn)};`);
          list(body.body, [...inner, lexical(body.body)], fn);
        }
        if (st.finalizer) stmt(st.finalizer, scopes, fn);
        break;
      case 'SwitchStatement': {
        visitExpr(st.discriminant);
        const inner = [...scopes, lexical(st.cases.flatMap((c) => c.consequent))];
        for (const c of st.cases) { visitExpr(c.test); list(c.consequent, inner, fn); }
        break;
      }
      case 'FunctionDeclaration': fnBody(st); break;
      default: visitExpr(st);
    }
  }
  const top = [...lexical(ast.body), ...varNames(ast)];
  list(ast.body, [top], false);
  // from the end, so positions stay right; at one position the text added first ends up first
  ins.sort((a, b) => b[0] - a[0] || b[1] - a[1]);
  let out = code;
  for (const [pos, , text] of ins) out = out.slice(0, pos) + text + out.slice(pos);
  return out;
}

/** An error as its name and message: its stack names places on the machine that ran it. */
const errorText = (e) => `${e.name}: ${e.message}`;

/** A value for the tracker, the same on every run (see the top of this file). */
export function jsValue(v, seen = []) {
  if (typeof v === 'string' || typeof v === 'boolean') return v;
  if (typeof v === 'number') return Number.isFinite(v) && !Object.is(v, -0) ? v : Object.is(v, -0) ? '-0' : String(v);
  if (v === null || v === undefined) return String(v);
  if (Array.isArray(v)) return seen.includes(v) ? '[Circular *1]' : v.map((x) => jsValue(x, [...seen, v]));
  if (v instanceof Error) return errorText(v);
  if (typeof v === 'object' && typeof v[DOM_SHOW] === 'function') return v[DOM_SHOW](); // a page element: <li.done>
  return logLine([v]).slice(0, -1);
}

/** A Math with a seeded random (the same numbers every run) and a Date fixed at 1 Jan 2026 00:00 UTC. */
function fixedMath() {
  const m = Object.create(Math);
  let seed = 20260101;
  m.random = () => { seed = (seed + 0x6D2B79F5) >>> 0; let t = seed; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  return m;
}
const RealDate = Date;
const FixedDate = class Date extends RealDate {
  constructor(...a) { super(...(a.length ? a : [FIXED_NOW])); }
  static now() { return FIXED_NOW; }
};

class Stop extends Error {}
class Exit extends Error {}
const AsyncFunction = (async () => {}).constructor;
const flush = () => new Promise((r) => { setTimeout(r, 0); });

/** Run a program and record it: { frames, output, error } (error: 'Line N: TypeError: ...' or null). input: what
 *  prompt() reads; fetch: { url: JSON value } the program may fetch. Throws when the run needs more than LIMIT
 *  snapshots or never ends. */
export async function recordJs(code, input = '', { fetch: answers = null, page = null } = {}) {
  const frames = [];
  const doc = typeof page === 'string' ? makeDocument(page) : null;
  let text = '';
  let shown = 0;
  let prev = null;
  let curG = [];
  let lastId = null;
  let work = 0;
  let stopped = null;
  const screen = () => { const l = text.split('\n'); if (l.at(-1) === '') l.pop(); return l; };
  const snap = (line, getters, error = null) => {
    const vars = [];
    for (const [n, g, isVar] of getters) {
      let v;
      try { v = g(); } catch { continue; } // not declared yet (let / const before their line)
      if (typeof v === 'function' || (isVar && v === undefined)) continue;
      vars.push([n, jsValue(v)]);
    }
    const lines = screen();
    const view = { kind: 'console', name: 'screen', lines };
    if (lines.length && lines.length > shown) view.cur = lines.length - 1;
    if (error) view.error = error;
    const views = [view];
    if (doc) views.push({ kind: 'console', name: 'page', lines: showPage(doc).split('\n').filter(Boolean) });
    frames.push({ line: `L${line}`, vars, checks: 0, views });
    shown = lines.length;
  };
  const stop = (why) => { stopped = stopped || new Stop(why); throw stopped; };
  const __nm7l = (line, getters, id, skipFirst) => {
    if (stopped) throw stopped;
    if (skipFirst && lastId === id) { lastId = null; curG = getters; return; }
    lastId = id;
    if ((work += 1) > WORK) stop('the program never ends (more than 200,000 steps)');
    if (prev !== null) {
      if (frames.length >= LIMIT) stop(`too many steps (more than ${LIMIT}): use a shorter example`);
      snap(prev, curG);
    }
    prev = line;
    curG = getters;
  };
  const __nm7c = () => { if (stopped) throw stopped; if ((work += 1) > WORK) stop('the program never ends (more than 200,000 steps)'); };

  let body;
  try {
    body = instrumentJs(code);
  } catch (e) {
    // the message as JavaScript itself words it (acorn gives the line)
    let msg = e.message.replace(/ \(\d+:\d+\)$/, '');
    try { new AsyncFunction(code); } catch (v8) { msg = v8.message; }
    const l = e.loc?.line || 1;
    snap(l, [], `Line ${l}: SyntaxError: ${msg}`);
    return { frames, output: '', error: ['SyntaxError', msg, l] };
  }

  let rest = String(input || '').replace(/\r\n/g, '\n');
  const prompt = () => {
    if (rest === '') return null;
    const k = rest.indexOf('\n');
    const lineText = k < 0 ? rest : rest.slice(0, k);
    rest = k < 0 ? '' : rest.slice(k + 1);
    return lineText;
  };
  // (an error printed whole shows its name and message, not its stack: see errorText)
  const log = (...a) => { text += logLine(a.map((x) => (x instanceof Error ? errorText(x) : x && typeof x === 'object' && typeof x[DOM_SHOW] === 'function' ? x[DOM_SHOW]() : x))); if (text.length > 200_000) stop('the program printed too much'); };
  const quiet = () => {};
  const console = { log, info: log, debug: log, error: quiet, warn: quiet };
  // the pretend clock: timers run in time order once the program waits (or ends), with no real waiting
  let clock = 0;
  let seq = 0;
  const timers = [];
  const addTimer = (fn, ms, args, every) => { seq += 1; timers.push({ id: seq, at: clock + Math.max(0, Number(ms) || 0), seq, fn, args, every: every ? Math.max(1, Number(ms) || 0) : 0 }); return seq; };
  const clear = (id) => { const k = timers.findIndex((t) => t.id === id); if (k >= 0) timers.splice(k, 1); };
  const fetch = (url) => {
    const key = String(url);
    if (!answers || !(key in answers)) return Promise.reject(new TypeError('Failed to fetch')); // (as harnessWebJs.js words it)
    const v = answers[key];
    const own = v && typeof v === 'object' && !Array.isArray(v) && 'status' in v && 'body' in v && Object.keys(v).length === 2;
    const status = own ? Number(v.status) : 200;
    const body2 = JSON.stringify(own ? v.body : v);
    return Promise.resolve({ ok: status >= 200 && status < 300, status, url: key, json: async () => JSON.parse(body2), text: async () => body2 });
  };
  const params = {
    console, prompt, fetch, Math: fixedMath(), Date: FixedDate, document: doc || undefined,
    setTimeout: (fn, ms, ...args) => addTimer(fn, ms, args, false), setInterval: (fn, ms, ...args) => addTimer(fn, ms, args, true),
    clearTimeout: clear, clearInterval: clear,
    process: { argv: ['node', 'main.js'], env: {}, exit: () => { throw new Exit(); } },
    require: (name) => { throw new Error(`Cannot find module '${name}'`); },
    __nm7l, __nm7c,
  };
  let failure = null;
  let program = null;
  try {
    program = new AsyncFunction(...Object.keys(params), `${body}\n//# sourceURL=main.js`);
  } catch (e) {
    snap(1, [], `Line 1: SyntaxError: ${e.message}`); // acorn let it through, JavaScript does not
    return { frames, output: '', error: ['SyntaxError', e.message, 1] };
  }
  program(...Object.values(params)).catch((e) => { failure = e; });
  let ran = 0;
  for (;;) {
    await flush(); // every waiting promise that can go on goes on
    if (failure || stopped) break;
    if (!timers.length) break; // the program is done (or waits for something that never comes)
    timers.sort((a, b) => a.at - b.at || a.seq - b.seq);
    const t = timers.shift();
    clock = t.at;
    if (t.every) { seq += 1; timers.push({ ...t, at: clock + t.every, seq }); }
    if ((ran += 1) > 1000) stop('too many timer calls (is a setInterval never cleared?)');
    try { await t.fn(...t.args); } catch (e) { failure = e; }
  }
  if (stopped) throw new Error(stopped.message);
  if (failure && !(failure instanceof Exit)) {
    const where = whereJs(failure);
    const m = /^Line (\d+): /.exec(where);
    const l = m ? Number(m[1]) : prev || 1;
    snap(l, curG, m ? where : `Line ${l}: ${where}`);
    return { frames, output: text, error: [failure?.name || 'Error', failure?.message ?? String(failure), l] };
  }
  if (prev !== null) snap(prev, curG);
  return { frames, output: text, error: null };
}

/** The code panel's lines for a program: [['L1', text], ...]. */
export const codeKeys = (code) => String(code).replace(/\n+$/, '').split('\n').map((t, k) => [`L${k + 1}`, t]);

/** The one line that differs between a program and its trap (the common mistake): { key, text } of the trap's line. */
export function bugOf(main, trap) {
  const a = codeKeys(main);
  const b = codeKeys(trap);
  if (a.length !== b.length) throw new Error('a trap program has the same number of lines as the main program');
  const diff = a.map(([key, t], k) => [key, t, b[k][1]]).filter(([, x, y]) => x !== y);
  if (diff.length !== 1) throw new Error(`a trap program differs from the main program in exactly one line (now ${diff.length})`);
  return { key: diff[0][0], text: { javascript: diff[0][2] } };
}

/** A lesson with its recorded steps: code.javascript from programs.main, each step's frames (and revealFrames) from
 *  its run's trace, the mistake step's wrong line (bug). run(code, input, program) -> Promise<{ frames }> (recordJs;
 *  program: the program's entry, for its fetch map). Chapter 0 lessons (no programs) are left as they are. */
export async function fillJsLesson(lesson, run = (code, input, p) => recordJs(code, input, { fetch: p?.fetch || null, page: p?.page ?? null })) {
  if (!lesson.programs?.main) return lesson;
  const traces = {};
  const traceOf = async (name) => {
    if (!traces[name]) {
      const p = lesson.programs[name];
      if (!p) throw new Error(`${lesson.id}: no program "${name}"`);
      traces[name] = (await run(p.code, p.input || '', p)).frames;
    }
    return traces[name];
  };
  const pick = (t, [a, b], what) => {
    if (!(Number.isInteger(a) && Number.isInteger(b) && a >= 0 && b >= a && b < t.length)) throw new Error(`${lesson.id}: ${what} [${a}, ${b}] is outside the run (0 to ${t.length - 1})`);
    return t.slice(a, b + 1);
  };
  const steps = [];
  for (const st of lesson.steps) {
    const { frames: _f, revealFrames: _r, bug: _b, ...rest } = st;
    const name = st.run || 'main';
    const t = await traceOf(name);
    const out = { ...rest, frames: pick(t, st.trace, 'trace') };
    if (st.reveal) out.revealFrames = pick(t, st.reveal, 'reveal');
    if (name === 'trap') out.bug = bugOf(lesson.programs.main.code, lesson.programs.trap.code);
    steps.push(out);
  }
  return { ...lesson, code: { javascript: codeKeys(lesson.programs.main.code) }, steps };
}

/** The lesson file's text, as the generator writes it (one space indents, like the Python lessons). */
export const jsLessonText = (lesson) => `${JSON.stringify(lesson, null, 1)}\n`;
