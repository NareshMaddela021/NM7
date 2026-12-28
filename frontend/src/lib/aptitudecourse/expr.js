// Aptitude course (part 2): a small, safe arithmetic language for `solve` specs, worked out exactly. Every answer of the
// course is computed from its question's spec (WRITING.md, "Every answer is worked out"); most specs are one
// expression, like "3/8 * 40" or "nCr(5, 2) / nCr(9, 2)". The same text is valid Python, and the backend test
// (backend/tests/apt_solve.py) works it out again with Python's own parser and fractions, so both must agree.
//
// The language is Python's expression syntax, cut down:
//   numbers 12, 0.25 (exact: 0.1 + 0.2 == 0.3); names (a solve spec's vars, or the people of an arrange puzzle);
//   + - * / // % ** and brackets (** binds tighter than a minus on its left: -2**2 is -4, as in Python);
//   == != < <= > >= (chains like 1 < x < 5 work), and, or, not (true is 1, false is 0);
//   functions: sqrt cbrt abs floor ceil rnd(x, places) min max gcd lcm fact nCr nPr log(x, base),
//   and the question's own data: cell(row, col) (its table) and pt(series, label) (its chart), counted from 0.
// Values stay exact fractions (BigInt) until a square root or a power is not exact; then they become decimals, and
// comparisons of answers allow a tolerance. Plain module (explicit .js imports) so node scripts can import it.

const big = (x) => BigInt(x);
const bgcd = (a, b) => { let x = a < 0n ? -a : a; let y = b < 0n ? -b : b; while (y) [x, y] = [y, x % y]; return x; };

/** An exact fraction { n, d } (BigInt, d > 0, reduced). */
export function Q(n, d = 1n) {
  let a = big(n);
  let b = big(d);
  if (b === 0n) throw new Error('division by zero');
  if (b < 0n) { a = -a; b = -b; }
  const g = bgcd(a, b) || 1n;
  return { n: a / g, d: b / g };
}
const isQ = (x) => typeof x === 'object' && x !== null && typeof x.n === 'bigint';
/** A value as a JavaScript number (exact fractions divided out). */
export const num = (x) => (isQ(x) ? Number(x.n) / Number(x.d) : x);
const isInt = (x) => (isQ(x) ? x.d === 1n : Number.isInteger(x));
const fromDecimal = (s) => { const [i, f = ''] = s.split('.'); return Q(big(i + f), 10n ** big(f.length)); };
const bool = (b) => Q(b ? 1n : 0n);
const truthy = (x) => num(x) !== 0;

function arith(op, a, b) {
  if (isQ(a) && isQ(b)) {
    if (op === '+') return Q(a.n * b.d + b.n * a.d, a.d * b.d);
    if (op === '-') return Q(a.n * b.d - b.n * a.d, a.d * b.d);
    if (op === '*') return Q(a.n * b.n, a.d * b.d);
    if (op === '/') { if (b.n === 0n) throw new Error('division by zero'); return Q(a.n * b.d, a.d * b.n); }
    if (op === '//') { if (b.n === 0n) throw new Error('division by zero'); const t = a.n * b.d; const u = a.d * b.n; const s = u < 0n ? -1n : 1n; return Q(floorDiv(t * s, u * s)); }
    if (op === '%') { const f = arith('//', a, b); return arith('-', a, arith('*', b, f)); }
    if (op === '**') return power(a, b);
  }
  const x = num(a);
  const y = num(b);
  if (op === '+') return x + y;
  if (op === '-') return x - y;
  if (op === '*') return x * y;
  if (op === '/') { if (y === 0) throw new Error('division by zero'); return x / y; }
  if (op === '//') return Math.floor(x / y);
  if (op === '%') return x - y * Math.floor(x / y);
  if (op === '**') return x ** y;
  throw new Error(`unknown operator ${op}`);
}
const floorDiv = (t, u) => { const q = t / u; return (t % u !== 0n && (t < 0n) !== (u < 0n)) ? q - 1n : q; };

function power(a, b) {
  if (b.d === 1n) {
    const e = b.n;
    if (e > 4000n || e < -4000n) throw new Error('power too big');
    const p = (x) => x ** (e < 0n ? -e : e);
    return e < 0n ? Q(p(a.d), p(a.n)) : Q(p(a.n), p(a.d));
  }
  const r = exactRoot(a, b.d); // a ** (n/d): exact when a has an exact d-th root
  if (r) return power(r, Q(b.n));
  return num(a) ** num(b);
}
function iroot(n, k) {
  if (n < 0n) { if (k % 2n === 0n) return null; const r = iroot(-n, k); return r === null ? null : -r; }
  let x = big(Math.round(Number(n) ** (1 / Number(k))));
  for (const c of [x - 1n, x, x + 1n]) if (c >= 0n && c ** k === n) return c;
  // big numbers: Newton's method
  if (n > 2n ** 50n) {
    x = n;
    let y = ((k - 1n) * x + n / x ** (k - 1n)) / k;
    while (y < x) { x = y; y = ((k - 1n) * x + n / x ** (k - 1n)) / k; }
    return x ** k === n ? x : null;
  }
  return null;
}
function exactRoot(a, k) {
  if (!isQ(a)) return null;
  const n = iroot(a.n, k);
  const d = iroot(a.d, k);
  return n === null || d === null ? null : Q(n, d);
}

function cmp(a, b) {
  if (isQ(a) && isQ(b)) { const t = a.n * b.d - b.n * a.d; return t === 0n ? 0 : t < 0n ? -1 : 1; }
  const x = num(a); const y = num(b);
  return x === y ? 0 : x < y ? -1 : 1;
}

const intArg = (x, f) => { if (!isInt(x)) throw new Error(`${f} takes whole numbers`); return isQ(x) ? x.n : big(x); };
const factB = (n) => { if (n < 0n || n > 1000n) throw new Error('fact takes 0 to 1000'); let r = 1n; for (let k = 2n; k <= n; k += 1n) r *= k; return r; };

function rnd(x, places = Q(0n)) {
  const p = Number(intArg(places, 'rnd'));
  if (isQ(x)) {
    const s = 10n ** big(Math.abs(p));
    const scaled = p >= 0 ? Q(x.n * s, x.d) : Q(x.n, x.d * s);
    const sign = scaled.n < 0n ? -1n : 1n;
    const m = sign * ((2n * sign * scaled.n + scaled.d) / (2n * scaled.d)); // half away from zero
    return p >= 0 ? Q(m, s) : Q(m * s);
  }
  const s = 10 ** p;
  return Math.sign(x) * Math.round(Math.abs(x) * s) / s;
}

export const FUNCS = {
  sqrt: (x) => exactRoot(x, 2n) || (num(x) < 0 ? (() => { throw new Error('sqrt of a negative'); })() : Math.sqrt(num(x))),
  cbrt: (x) => exactRoot(x, 3n) || Math.cbrt(num(x)),
  abs: (x) => (isQ(x) ? Q(x.n < 0n ? -x.n : x.n, x.d) : Math.abs(x)),
  floor: (x) => (isQ(x) ? Q(floorDiv(x.n, x.d)) : Math.floor(x)),
  ceil: (x) => (isQ(x) ? Q(-floorDiv(-x.n, x.d)) : Math.ceil(x)),
  rnd,
  min: (...xs) => xs.reduce((m, x) => (cmp(x, m) < 0 ? x : m)),
  max: (...xs) => xs.reduce((m, x) => (cmp(x, m) > 0 ? x : m)),
  gcd: (...xs) => Q(xs.map((x) => intArg(x, 'gcd')).reduce(bgcd)),
  lcm: (...xs) => Q(xs.map((x) => intArg(x, 'lcm')).reduce((m, x) => (m * x < 0n ? -m * x : m * x) / bgcd(m, x))),
  fact: (x) => Q(factB(intArg(x, 'fact'))),
  nCr: (n, r) => { const a = intArg(n, 'nCr'); const b = intArg(r, 'nCr'); return b < 0n || b > a ? Q(0n) : Q(factB(a) / (factB(b) * factB(a - b))); },
  nPr: (n, r) => { const a = intArg(n, 'nPr'); const b = intArg(r, 'nPr'); return b < 0n || b > a ? Q(0n) : Q(factB(a) / factB(a - b)); },
  log: (x, base) => {
    if (isQ(x) && isQ(base)) { // exact when x is a whole power of base: log(8, 2) = 3, log(1/9, 3) = -2
      for (let e = -64n; e <= 64n; e += 1n) if (cmp(power(base, Q(e)), x) === 0) return Q(e);
    }
    return Math.log(num(x)) / Math.log(num(base));
  },
};

/* ---------- parsing: a Pratt parser for the Python subset ---------- */
const TOKEN = /\s*(?:(\d+(?:\.\d+)?)|([A-Za-z_][A-Za-z_0-9]*)|(\*\*|\/\/|==|!=|<=|>=|[-+*/%()<>,]))/y;

function tokens(src) {
  const out = [];
  TOKEN.lastIndex = 0;
  const s = String(src);
  while (TOKEN.lastIndex < s.length) {
    if (/^\s*$/.test(s.slice(TOKEN.lastIndex))) break;
    const at = TOKEN.lastIndex;
    const m = TOKEN.exec(s);
    if (!m) throw new Error(`cannot read "${s.slice(at).trim().slice(0, 12)}" in ${s}`);
    if (m[1] !== undefined) out.push({ t: 'num', v: m[1] });
    else if (m[2] !== undefined) out.push(['and', 'or', 'not'].includes(m[2]) ? { t: 'op', v: m[2] } : { t: 'name', v: m[2] });
    else out.push({ t: 'op', v: m[3] });
  }
  return out;
}

const CMP = ['==', '!=', '<', '<=', '>', '>='];

/** An expression parsed into a tree (throws on anything outside the language). */
export function parse(src) {
  const ts = tokens(src);
  let i = 0;
  const peek = () => ts[i];
  const isOp = (v) => ts[i]?.t === 'op' && ts[i].v === v;
  const eat = (v) => { if (!isOp(v)) throw new Error(`expected ${v} in ${src}`); i += 1; };
  const orE = () => { let l = andE(); while (isOp('or')) { i += 1; l = { or: [l, andE()] }; } return l; };
  const andE = () => { let l = notE(); while (isOp('and')) { i += 1; l = { and: [l, notE()] }; } return l; };
  const notE = () => { if (isOp('not')) { i += 1; return { not: notE() }; } return cmpE(); };
  const cmpE = () => {
    const first = addE();
    const chain = [];
    while (peek()?.t === 'op' && CMP.includes(peek().v)) { const op = ts[i].v; i += 1; chain.push([op, addE()]); }
    return chain.length ? { cmp: first, chain } : first;
  };
  const addE = () => { let l = mulE(); while (isOp('+') || isOp('-')) { const op = ts[i].v; i += 1; l = { op, a: l, b: mulE() }; } return l; };
  const mulE = () => { let l = unary(); while (['*', '/', '//', '%'].some(isOp)) { const op = ts[i].v; i += 1; l = { op, a: l, b: unary() }; } return l; };
  const unary = () => { if (isOp('-') || isOp('+')) { const op = ts[i].v; i += 1; const x = unary(); return op === '-' ? { neg: x } : x; } return pow(); };
  const pow = () => { const base = atom(); if (isOp('**')) { i += 1; return { op: '**', a: base, b: unary() }; } return base; };
  const atom = () => {
    const t = peek();
    if (!t) throw new Error(`${src} ends too soon`);
    if (t.t === 'num') { i += 1; return { num: t.v }; }
    if (t.t === 'name') {
      i += 1;
      if (isOp('(')) {
        i += 1;
        const args = [];
        if (!isOp(')')) { args.push(orE()); while (isOp(',')) { i += 1; args.push(orE()); } }
        eat(')');
        return { call: t.v, args };
      }
      return { name: t.v };
    }
    if (isOp('(')) { i += 1; const e = orE(); eat(')'); return e; }
    throw new Error(`unexpected ${t.v} in ${src}`);
  };
  const tree = orE();
  if (i !== ts.length) throw new Error(`unexpected ${ts[i].v} in ${src}`);
  return tree;
}

/** The names an expression uses (not its functions). */
export function namesIn(src) {
  const out = new Set();
  const walk = (n) => {
    if (!n || typeof n !== 'object') return;
    if (n.name) out.add(n.name);
    for (const v of Object.values(n)) {
      if (Array.isArray(v)) v.forEach((x) => (Array.isArray(x) ? x.forEach(walk) : walk(x)));
      else if (typeof v === 'object') walk(v);
    }
  };
  walk(parse(src));
  return out;
}

/** A parsed tree as a function of an environment ({ names, funcs }): fast enough to run on every arrangement of a
 *  seating puzzle. */
export function compile(tree) {
  if (tree.num !== undefined) { const v = fromDecimal(tree.num); return () => v; }
  if (tree.name !== undefined) {
    const k = tree.name;
    return (env) => { if (!(k in env.names)) throw new Error(`unknown name ${k}`); return env.names[k]; };
  }
  if (tree.neg) { const f = compile(tree.neg); return (env) => arith('-', Q(0n), f(env)); }
  if (tree.not) { const f = compile(tree.not); return (env) => bool(!truthy(f(env))); }
  if (tree.and) { const [a, b] = tree.and.map(compile); return (env) => bool(truthy(a(env)) && truthy(b(env))); }
  if (tree.or) { const [a, b] = tree.or.map(compile); return (env) => bool(truthy(a(env)) || truthy(b(env))); }
  if (tree.op) { const a = compile(tree.a); const b = compile(tree.b); const op = tree.op; return (env) => arith(op, a(env), b(env)); }
  if (tree.cmp) {
    const first = compile(tree.cmp);
    const chain = tree.chain.map(([op, e]) => [op, compile(e)]);
    return (env) => {
      let l = first(env);
      for (const [op, f] of chain) {
        const r = f(env);
        const c = cmp(l, r);
        const ok = { '==': c === 0, '!=': c !== 0, '<': c < 0, '<=': c <= 0, '>': c > 0, '>=': c >= 0 }[op];
        if (!ok) return bool(false);
        l = r;
      }
      return bool(true);
    };
  }
  if (tree.call) {
    const args = tree.args.map(compile);
    const k = tree.call;
    return (env) => {
      const f = env.funcs?.[k] || FUNCS[k];
      if (!f) throw new Error(`unknown function ${k}`);
      return f(...args.map((a) => a(env)));
    };
  }
  throw new Error('bad expression');
}

/** Work out an expression: names (a value each, a number or an exact fraction) and extra functions (data readers). */
export function evaluate(src, names = {}, funcs = {}) {
  const env = { names: Object.fromEntries(Object.entries(names).map(([k, v]) => [k, typeof v === 'number' ? toQ(v) : v])), funcs };
  return compile(parse(src))(env);
}

/** A JavaScript number as an exact fraction when it is a short decimal (data from a table or chart). */
export function toQ(x) {
  if (isQ(x)) return x;
  if (typeof x !== 'number' || !Number.isFinite(x)) throw new Error(`not a number: ${x}`);
  const s = String(x);
  return /e/i.test(s) ? x : fromDecimal(s);
}

/** A spec's vars ({ name: expression }, in order, each may use the ones before) and then its expression. */
export function evalWithVars(spec, funcs = {}) {
  const names = {};
  for (const [k, e] of Object.entries(spec.vars || {})) names[k] = evaluate(e, names, funcs);
  return { value: spec.expr === undefined ? undefined : evaluate(spec.expr, names, funcs), names };
}

/** Two values are the same answer: exactly equal fractions, or decimals within 1e-9 (relative for big numbers). */
export function sameValue(a, b) {
  if (isQ(a) && isQ(b)) return cmp(a, b) === 0;
  const x = num(a); const y = num(b);
  return Math.abs(x - y) <= 1e-9 * Math.max(1, Math.abs(x), Math.abs(y));
}

export { isQ, cmp };
