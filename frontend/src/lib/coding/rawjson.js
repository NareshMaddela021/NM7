// Lossless JSON for coding tests. Some test values are bigger than 2^53, so JavaScript never turns the tests into
// numbers: this parser keeps every number as its digits ({ t: 'num', v: '2880067194370816120' }), and the checks
// compare those digits exactly (whole numbers) or within 1e-6 (numbers with a point or an exponent).
//   parse(text) -> node    node = { t: 'num'|'str'|'bool'|'null'|'arr'|'obj', v }
//   raw(node)   -> JSON text (numbers exactly as written)
//   same(got, expected, returns?)  -> true when they match (lists only; a 'bigint' answer may come back as digits)
//   splitTests(testsText) -> [{ args: [argText...], expected: text }]

export function parse(text) {
  const s = String(text);
  let i = 0;
  const ws = () => { while (i < s.length && ' \t\n\r'.includes(s[i])) i += 1; };
  const fail = () => { throw new SyntaxError(`Not valid JSON at ${i}`); };
  function value() {
    ws();
    const c = s[i];
    if (c === '[') {
      i += 1; const v = []; ws();
      if (s[i] === ']') { i += 1; return { t: 'arr', v }; }
      for (;;) { v.push(value()); ws(); if (s[i] === ',') { i += 1; continue; } if (s[i] === ']') { i += 1; return { t: 'arr', v }; } fail(); }
    }
    if (c === '{') {
      i += 1; const v = []; ws();
      if (s[i] === '}') { i += 1; return { t: 'obj', v }; }
      for (;;) {
        ws(); const k = value(); if (k.t !== 'str') fail(); ws(); if (s[i] !== ':') fail(); i += 1;
        v.push([k.v, value()]); ws();
        if (s[i] === ',') { i += 1; continue; } if (s[i] === '}') { i += 1; return { t: 'obj', v }; } fail();
      }
    }
    if (c === '"') {
      const start = i; i += 1;
      while (i < s.length && s[i] !== '"') i += s[i] === '\\' ? 2 : 1;
      if (s[i] !== '"') fail();
      i += 1;
      return { t: 'str', v: JSON.parse(s.slice(start, i)) };
    }
    const m = /^-?(0|[1-9]\d*)(\.\d+)?([eE][+-]?\d+)?/.exec(s.slice(i));
    if (m) { i += m[0].length; return { t: 'num', v: m[0] }; }
    for (const [w, node] of [['true', { t: 'bool', v: true }], ['false', { t: 'bool', v: false }], ['null', { t: 'null', v: null }]]) {
      if (s.startsWith(w, i)) { i += w.length; return node; }
    }
    return fail();
  }
  const out = value(); ws();
  if (i !== s.length) fail();
  return out;
}

export function raw(n) {
  if (!n) return 'null';
  if (n.t === 'num') return n.v;
  if (n.t === 'str') return JSON.stringify(n.v);
  if (n.t === 'bool') return n.v ? 'true' : 'false';
  if (n.t === 'null') return 'null';
  if (n.t === 'arr') return `[${n.v.map(raw).join(', ')}]`;
  return `{${n.v.map(([k, x]) => `${JSON.stringify(k)}: ${raw(x)}`).join(', ')}}`;
}

const isWhole = (v) => !/[.eE]/.test(v);
const sameNum = (a, b) => {
  if (isWhole(a) && isWhole(b)) return BigInt(a) === BigInt(b);
  const x = Number(a); const y = Number(b);
  return Math.abs(x - y) <= 1e-6 * Math.max(1, Math.abs(x), Math.abs(y));
};

/** Does the answer match? Lists and tuples are the same thing in the tests; a 'bigint' answer may be its digits. */
export function same(got, exp, returns = '') {
  if (!got || !exp) return false;
  if (got.t === 'num' && exp.t === 'num') return sameNum(got.v, exp.v);
  if (returns === 'bigint' && got.t === 'str' && exp.t === 'num' && /^-?\d+$/.test(got.v)) return BigInt(got.v) === BigInt(exp.v);
  if (got.t !== exp.t) return false;
  if (got.t === 'arr') return got.v.length === exp.v.length && got.v.every((x, k) => same(x, exp.v[k], returns.replace(/\[\]$/, '')));
  if (got.t === 'obj') {
    if (got.v.length !== exp.v.length) return false;
    const o = Object.fromEntries(exp.v);
    return got.v.every(([k, x]) => k in o && same(x, o[k]));
  }
  return got.v === exp.v;
}

/** The tests text [[args, expected], ...] as display text, without turning any number into a JavaScript number. */
export function splitTests(text) {
  const t = parse(text);
  return t.v.map((row) => ({ args: row.v[0].v.map(raw), expected: raw(row.v[1]) }));
}

/** One argument typed in the Testcase box: valid JSON (exact), or a bare word, which is read as a string. */
export function readArg(text) {
  const s = String(text ?? '').trim();
  try { return raw(parse(s)); } catch { return JSON.stringify(s); }
}

/** The cases as the JSON text the engines read: [{ "a": [args], "e": expected }] (no "e" for your own cases). */
export function casesText(cases) {
  return `[${cases.map((c) => `{"a": [${c.args.map(readArg).join(', ')}]${c.expected != null ? `, "e": ${c.expected}` : ''}}`).join(', ')}]`;
}
