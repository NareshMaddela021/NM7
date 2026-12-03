// The JavaScript side of the debugger (see trace.js): the visitor's code is parsed (acorn, open source, loaded only
// for the debugger) and a call to __nm7s(...) is put before every statement in a block, with getters for the
// variables in scope there (the enclosing functions' parameters and declarations). A getter that can't be read yet
// (let / const before their line) is skipped. Then it runs in the playground's JavaScript engine as usual.
// Limits (said on the page): statements that are not in a block (if (x) y;) are part of the line before, values are
// shown as text (60 characters), and recursive calls share one set of variables per function name.
import { parse } from 'acorn';
import { END, MAX_STEPS, STEP } from './trace';

const FN = new Set(['FunctionDeclaration', 'FunctionExpression', 'ArrowFunctionExpression']);
const LISTS = { Program: 'body', BlockStatement: 'body', StaticBlock: 'body', SwitchCase: 'consequent' };

/** The names a pattern declares: a, { b, c: d }, [e, ...f], g = 1. */
function patternNames(p, out) {
  if (!p) return out;
  if (p.type === 'Identifier') out.push(p.name);
  else if (p.type === 'ObjectPattern') p.properties.forEach((x) => patternNames(x.type === 'RestElement' ? x.argument : x.value, out));
  else if (p.type === 'ArrayPattern') p.elements.forEach((x) => patternNames(x, out));
  else if (p.type === 'RestElement') patternNames(p.argument, out);
  else if (p.type === 'AssignmentPattern') patternNames(p.left, out);
  return out;
}

/** Every name declared inside a function (or the program), not inside the functions nested in it. */
function declared(fnNode) {
  const out = [];
  if (fnNode.params) fnNode.params.forEach((p) => patternNames(p, out));
  const walk = (n, top) => {
    if (!n || typeof n.type !== 'string') return;
    if (!top && FN.has(n.type)) { if (n.type === 'FunctionDeclaration' && n.id) out.push(n.id.name); return; }
    if (n.type === 'VariableDeclaration') n.declarations.forEach((d) => patternNames(d.id, out));
    if (n.type === 'ClassDeclaration' && n.id) out.push(n.id.name);
    for (const k of Object.keys(n)) {
      if (k === 'loc' || k === 'start' || k === 'end') continue;
      const v = n[k];
      if (Array.isArray(v)) v.forEach((x) => walk(x, false));
      else if (v && typeof v.type === 'string') walk(v, false);
    }
  };
  walk(fnNode.type === 'Program' ? { type: 'Block', body: fnNode.body } : fnNode.body, true);
  return out;
}

const fnName = (n, parent) => n.id?.name || (parent?.type === 'VariableDeclarator' && parent.id?.name) || (parent?.type === 'Property' && parent.key?.name) || (parent?.type === 'MethodDefinition' && parent.key?.name) || '(anonymous)';
const IDENT = /^[A-Za-z_$][\w$]*$/;

/** The instrumented code (throws the parser's SyntaxError, with its line, when the code doesn't parse). */
export function instrument(code) {
  const ast = parse(code, { ecmaVersion: 'latest', sourceType: 'script', locations: true, allowAwaitOutsideFunction: true, allowReturnOutsideFunction: true });
  const inserts = [];
  const visit = (n, parent, scopes, fn, depth) => {
    if (!n || typeof n.type !== 'string') return;
    let sc = scopes;
    let name = fn;
    let d = depth;
    if (FN.has(n.type)) { sc = [...scopes, declared(n)]; name = fnName(n, parent); d = depth + 1; }
    const list = LISTS[n.type];
    if (list) {
      const names = [...new Set(sc.flat())].filter((x) => IDENT.test(x) && !x.startsWith('__nm7'));
      const getters = `[${names.map((x) => `[${JSON.stringify(x)},()=>${x}]`).join(',')}]`;
      for (const st of n[list]) {
        if (st.type === 'FunctionDeclaration' || st.type === 'ClassDeclaration' || st.type === 'EmptyStatement') continue;
        inserts.push([st.start, `__nm7s(${st.loc.start.line},${JSON.stringify(name)},${d},${getters});`]);
      }
    }
    for (const k of Object.keys(n)) {
      if (k === 'loc') continue;
      const v = n[k];
      if (Array.isArray(v)) v.forEach((x) => visit(x, n, sc, name, d));
      else if (v && typeof v.type === 'string') visit(v, n, sc, name, d);
    }
  };
  visit(ast, null, [declared(ast)], '<main>', 0);
  inserts.sort((a, b) => b[0] - a[0]);
  let out = code;
  for (const [pos, text] of inserts) out = out.slice(0, pos) + text + out.slice(pos);
  return out;
}

/** The program the engine runs: the recorder, the instrumented code, then the recording as marked lines. */
export function jsTrace(code, maxSteps = MAX_STEPS) {
  const body = instrument(code);
  return `const __nm7Log = console.log;
const __nm7Out = [];
const __nm7Steps = [];
const __nm7Prev = {};
const __nm7End = { stopped: false, error: '' };
class __Nm7Stop extends Error {}
const __nm7Show = (v) => {
  let r;
  try { r = typeof v === 'string' ? JSON.stringify(v) : typeof v === 'function' ? null : v === undefined ? 'undefined' : typeof v === 'bigint' ? v + 'n' : JSON.stringify(v) ?? String(v); } catch { r = String(v); }
  return r === null ? null : r.length <= 60 ? r : r.slice(0, 57) + '...';
};
const __nm7Text = () => __nm7Out.join('\\n');
function __nm7s(l, f, d, getters) {
  if (__nm7Steps.length >= ${Number(maxSteps)}) { __nm7End.stopped = true; throw new __Nm7Stop('step limit'); }
  const now = {};
  for (const [k, g] of getters) { try { const s = __nm7Show(g()); if (s !== null && Object.keys(now).length < 15) now[k] = s; } catch { /* not there yet */ } }
  const before = __nm7Prev[f] || {};
  const v = {};
  for (const k of Object.keys(now)) if (before[k] !== now[k]) v[k] = now[k];
  __nm7Prev[f] = now;
  __nm7Steps.push({ l, f, k: f, e: 'line', d, v, x: Object.keys(before).filter((k) => !(k in now)), o: __nm7Text().length });
}
const __nm7Line = (a) => a.map((x) => (typeof x === 'string' ? x : (__nm7Show(x) ?? '[Function]'))).join(' ');
try {
  await (async (console) => {
${body}
  })({ log: (...a) => __nm7Out.push(__nm7Line(a)), info: (...a) => __nm7Out.push(__nm7Line(a)), warn: (...a) => __nm7Out.push(__nm7Line(a)), error: (...a) => __nm7Out.push(__nm7Line(a)), debug: () => {}, table: (x) => __nm7Out.push(__nm7Line([x])) });
} catch (e) {
  if (!(e instanceof __Nm7Stop)) __nm7End.error = e instanceof Error ? e.name + ': ' + e.message : String(e);
}
if (__nm7Out.length) __nm7Log(__nm7Text());
for (const s of __nm7Steps) __nm7Log(${JSON.stringify(STEP)} + JSON.stringify(s));
__nm7Log(${JSON.stringify(END)} + JSON.stringify(__nm7End));
`;
}
