// nm7 Courses, DSA visually: Try it on the existing coding practice runner. A DSA lesson's tryIt is a small coding
// problem in the practice format (fn, typed params and returns, tests), so it runs exactly like a Coding practice
// problem (lib/coding/run.js runCases: Python and JavaScript in this browser, Java and C++ on nm7's code runner) and is
// judged by the same rules. Its tests are `tests` (shown: input and expected) plus `hidden` (only "x of y passed").
//
// tryIt: { task, fn, params: [{name, type}], returns, tests: [[[args], expected]], hidden: [[[args], expected]],
//          starter: { python, javascript, java, cpp }  (each with the lesson's classic bug),
//          solution: { python, javascript, java, cpp },
//          hints: [{ when: { code: "regex", lang? } | { fails: [test index] } | { error: true }, text }], hint }
// Test indexes in `fails` count `tests` first, then `hidden`.

/** The tryIt as a Coding practice problem (lib/coding: runCases, allCases, starterFor ...). */
export function tryProblem(lesson) {
  const t = lesson.tryIt;
  return {
    id: `${lesson.id}-try`, title: lesson.title, topic: lesson.topic, fn: t.fn, params: t.params, returns: t.returns,
    tests: JSON.stringify(t.tests), hidden: JSON.stringify(t.hidden || []), visible: t.tests.length,
  };
}

/** The four languages Try it runs in (Plain steps is only for reading). */
export const TRY_LANGS = ['python', 'javascript', 'java', 'cpp'];

/** The hint for a wrong run: the first rule that fits, else the lesson's own hint.
 *  out: runCases' result ({ status, cases: [{ ok, error }] } or { status: 'error', error }). */
export function dsaHint(tryIt, code, lang, out) {
  const text = String(code || '');
  for (const h of tryIt?.hints || []) {
    const w = h.when || {};
    if (w.lang && w.lang !== lang) continue;
    if (w.code && new RegExp(w.code, 'm').test(text)) return h.text;
    if (w.error && (out?.status === 'error' || out?.cases?.some((c) => c.error))) return h.text;
    if (Array.isArray(w.fails) && out?.cases?.some((c, k) => c.ok === false && w.fails.includes(k))) return h.text;
  }
  return tryIt?.hint || 'Run your code on the shown tests by hand and compare with the expected answers.';
}

/** { passed, total, shownPassed, shownTotal, hiddenPassed, hiddenTotal } for a run. */
export function tally(tryIt, out) {
  const cases = out?.cases || [];
  const shown = tryIt.tests.length;
  const ok = (c) => c?.ok === true;
  return {
    passed: cases.filter(ok).length, total: cases.length,
    shownPassed: cases.slice(0, shown).filter(ok).length, shownTotal: Math.min(shown, cases.length),
    hiddenPassed: cases.slice(shown).filter(ok).length, hiddenTotal: Math.max(0, cases.length - shown),
  };
}
