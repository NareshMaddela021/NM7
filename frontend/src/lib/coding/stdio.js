// Whole-program problems (Programming basics): the program reads its input and prints its answer. The check compares
// what it printed with the expected output, ignoring spaces at the ends of lines and one final new line, and is
// case-sensitive. The same rules are in scripts/basics/build.py (compare), and both are tested against
// scripts/basics/compare_cases.json, so the message a student sees is the one CI checked.
//   compareOutput(expected, got) -> { ok, message }   message: '' when ok, else a plain sentence
//   stdioCases(p) / stdioAll(p) / stdioAnswers(p, cases): the Testcase panel's cases and Submit's tests

/** Spaces and tabs at the end of each line go; then one final new line goes (a second one is a real blank line). */
export function normOutput(text) {
  const s = String(text ?? '').replace(/\r\n/g, '\n').split('\n').map((l) => l.replace(/[ \t]+$/, '')).join('\n');
  return s.endsWith('\n') ? s.slice(0, -1) : s;
}

const linesOf = (s) => (s === '' ? [] : s.split('\n'));
const lines = (n) => `${n} ${n === 1 ? 'line' : 'lines'}`;
const show = (s) => `"${s}"`;

/** Why two lines differ, when it is only capital letters or spaces. */
function why(want, got) {
  if (want.toLowerCase() === got.toLowerCase()) return ' Check the capital letters: the check is case-sensitive.';
  if (want.replace(/\s+/g, '') === got.replace(/\s+/g, '')) return ' Check the spaces.';
  return '';
}

export function compareOutput(expected, got) {
  const e = normOutput(expected);
  const g = normOutput(got);
  if (e === g) return { ok: true, message: '' };
  const E = linesOf(e);
  const G = linesOf(g);
  if (!G.length) return { ok: false, message: `Expected ${show(E[0] ?? '')} but you printed nothing.` };
  const at = E.findIndex((l, k) => l !== G[k]);
  if (E.length !== G.length) {
    const head = `Expected ${lines(E.length)} but you printed ${lines(G.length)}.`;
    if (at >= 0 && at < G.length) return { ok: false, message: `${head} Line ${at + 1}: expected ${show(E[at])} but you printed ${show(G[at])}.${why(E[at], G[at])}` };
    if (G.length > E.length) return { ok: false, message: `${head} The extra line ${E.length + 1} is ${G[E.length] ? `${show(G[E.length])}.` : 'a blank line.'}` };
    return { ok: false, message: `${head} Line ${G.length + 1} should be ${E[G.length] ? `${show(E[G.length])}.` : 'a blank line.'}` };
  }
  if (E.length === 1) return { ok: false, message: `Expected ${show(E[0])} but you printed ${show(G[0])}.${why(E[0], G[0])}` };
  return { ok: false, message: `Line ${at + 1}: expected ${show(E[at])} but you printed ${show(G[at])}.${why(E[at], G[at])}` };
}

/* ---------- cases: a case is { args: [inputText], expected: outputText | null } like the function problems ---------- */

export const VISIBLE = 3;

const rows = (p) => (p.tests || []).map((t) => ({ args: [String(t.in ?? '')], expected: String(t.out ?? '') }));
/** Case 1..3 as the Testcase panel starts: each test's input is filled in for the student. */
export const stdioCases = (p) => rows(p).slice(0, p.visible ?? VISIBLE);
/** Every test, for Submit (the ones after the first 3 are hidden). */
export const stdioAll = (p) => rows(p);
const key = (s) => normOutput(String(s ?? '')).replace(/\n+$/, '');
/** The cases in the panel, each with its known answer (or null when the student typed their own input). */
export function stdioAnswers(p, cases) {
  const known = new Map(rows(p).map((r) => [key(r.args[0]), r.expected]));
  return cases.map((c) => ({ args: c.args, expected: known.get(key(c.args[0])) ?? null }));
}

/** The engine's rows ({ out, error }) -> per-case results for the test panel. */
export function judgeStdio(cases, rowsOut) {
  return cases.map((c, k) => {
    const r = rowsOut[k] || { out: '', error: 'Did not run.' };
    const got = String(r.out ?? '');
    let ok = null;
    let message = '';
    if (c.expected != null) {
      if (r.error) ok = false;
      else ({ ok, message } = compareOutput(c.expected, got));
    }
    return { ok, stdio: true, input: String(c.args[0] ?? ''), expected: c.expected ?? '', got, out: got, error: String(r.error || ''), message };
  });
}
