// DSA course (PLAN DSA-BEGINNER): what the coding layout's Description shows for a course problem beyond its prompt:
// at least 3 examples (the problem's own, then more of its tests, without an explanation) and the constraints, read
// from the problem's typed signature and from its tests (nothing here is made up: every number comes from the tests).

const TYPE = { int: 'a whole number', long: 'a whole number', double: 'a decimal number', string: 'a string', bool: 'true or false', bigint: 'a whole number (may be very large)' };

/** long[] -> "a list of whole numbers", string[][] -> "a list of lists of strings". */
export function typeText(t) {
  const s = String(t || '');
  if (s.endsWith('[]')) {
    const inner = typeText(s.slice(0, -2));
    if (inner.endsWith(' or null')) return `${typeText(`${s.slice(0, -2).replace(/\?$/, '')}[]`)} (an item may be null)`;
    return `a list of ${inner.replace(/^an? /, '').replace(/^list/, 'lists').replace(/(number|string)$/, '$1s').replace(/true or false$/, 'true / false values')}`;
  }
  const plain = s.replace(/\?$/, '');
  return `${TYPE[plain] || plain}${s.endsWith('?') ? ' or null' : ''}`;
}

/** The examples to show: [{ test, why }], the problem's own first, then more tests until there are 3. */
export function examplesFor(q) {
  const own = (q.examples || []).filter((e) => q.tests?.[e.test]);
  const used = new Set(own.map((e) => e.test));
  const more = (q.tests || []).map((_, k) => k).filter((k) => !used.has(k)).slice(0, Math.max(0, 3 - own.length)).map((k) => ({ test: k, why: '' }));
  return [...own, ...more];
}

const flat = (v) => (Array.isArray(v) ? v.flatMap(flat) : [v]);
const nums = (vals) => vals.flatMap(flat).filter((x) => typeof x === 'number');
const span = (list) => (list.length ? [Math.min(...list), Math.max(...list)] : null);
const range = ([a, b]) => (a === b ? `${a}` : `${a} to ${b}`);

/** The Constraints lines for a course problem. */
export function constraintsOf(q) {
  const tests = q.tests || [];
  if (q.type === 'program') {
    const lines = tests.map((t) => String(t.in || '').split('\n').filter((l) => l !== '').length);
    const s = span(lines);
    // a program that only reads data files (the Data analysis course's CSV files): say so, not "read the input"
    const names = [...new Set(tests.flatMap((t) => Object.keys(t.files || q.files || {})).filter((n) => !n.endsWith('.py')))];
    const fileOnly = names.length > 0 && s && s[1] === 0;
    return [
      fileOnly ? `A whole program: read the data from ${names.join(' and ')} and print the answer.` : 'A whole program: read the input with input() (one line each) and print the answer.',
      fileOnly ? `Each test writes its own ${names.length === 1 ? 'file' : 'files'} first: the hidden tests use other rows.` : s ? (s[1] === 0 ? 'The tests give no input.' : `The tests give ${range(s)} line${s[1] === 1 ? '' : 's'} of input.`) : '',
      // tolerance (the Machine learning course): a number this close to the expected one passes (lib/coding/stdio.js)
      q.tolerance ? `Numbers are checked to within ${q.tolerance}: a different last digit still passes.` : '',
      `Submit checks all ${tests.length} tests.`,
    ].filter(Boolean);
  }
  const out = (q.params || []).map((p, j) => {
    const vals = tests.map((t) => t[0]?.[j]);
    let line = `${p.name} is ${typeText(p.type)}.`;
    if (String(p.type).endsWith('[]')) {
      const len = span(vals.filter(Array.isArray).map((v) => v.length));
      if (len) line += ` In the tests it has ${range(len)} item${len[1] === 1 ? '' : 's'}.`;
    }
    const n = span(nums(vals));
    if (n && ['int', 'long', 'double', 'int[]', 'long[]', 'double[]', 'long[][]', 'int[][]'].includes(String(p.type))) line += ` Values from ${range(n)}.`;
    if (String(p.type).replace(/\[\]/g, '') === 'string') {
      const len = span(vals.flatMap(flat).filter((x) => typeof x === 'string').map((x) => x.length));
      if (len) line += ` Strings of length ${range(len)}.`;
    }
    return line;
  });
  out.push(`Return ${typeText(q.returns)}.`);
  out.push(`Submit checks all ${tests.length} tests.`);
  return out;
}
