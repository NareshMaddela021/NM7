// nm7 Courses: a lesson's cheat sheet must never hand out the answer to one of the same lesson's coding questions
// (practice questions and the assignment). Test code only: cheatSheetLeak.test.js runs it over every course that has
// both cheat sheets (content/courses/<course>/extras/<lesson>.json, cheatSheet) and coding questions (DSA:
// content/dsacourse/lessons/<lesson>.json, SQL: content/sqlcourse/questions/<lesson>.json).
// The Aptitude course (PR APT-L: content/aptitudecourse/lessons/) has equationLeaks: no equation written on a cheat sheet
// (an example, a key point, a note or a mistake) may be one a practice question or the assignment asks to solve, the
// same equation written another way included (times a number, or with its sides swapped).
// A course whose tasks are scored by a checklist and never run (the Power BI course: content/pbcourse/lessons/) has
// checklistLeaks: no cheat sheet example, as it is, may pass a task of its lesson.
//
// Code (DSA), language by language (the cheat sheet's code is Python, its langs the others):
//   - lines are compared after a light clean-up: comments, spaces, underscores, case and a last ; are dropped, so
//     `return a[len(a) - 1]` matches `return a[len(a)-1];` and lastItem matches last_item. Function and class
//     headers, braces and blank lines never count;
//   - a question leaks when one cheat sheet entry holds WHOLE (75%) or more of the body of its solution (a body of at
//     least MIN_CODE significant characters): the student could copy it. For a warm-up (a question with a broken
//     starter) the entry must also hold every line of the fix (the lines the solution adds to the starter): setting
//     the starter next to the cheat sheet would show the change;
//   - the cheat sheet's text (key points, notes, mistakes) must not spell out a warm-up's fix either;
//   - sharing a line or two of a well-known pattern (`while low <= high:`) inside other code is fine: teaching the
//     pattern is what a cheat sheet is for.
// SQL: statements are compared after the same clean-up (case, spaces, comments, a last ;). A question leaks when every
//   statement of its solution that the starter does not give is on the cheat sheet, whole, or by its fix (a cheat
//   sheet statement with every clause the solution changes from the starter, when what it adds is at least MIN_SQL
//   significant characters).
const MIN_CODE = 12;
const MIN_SQL = 12;
export const WHOLE = 0.75;

/** One code line, cleaned for comparing: comments, spaces, underscores, case and a last ; dropped. */
export function codeKey(line) {
  let s = String(line);
  if (/^\s*(#(?!include)|\/\/)/.test(s)) return '';
  s = s.replace(/\s(#|\/\/)\s.*$/, '');
  return s.toLowerCase().replace(/[\s_]+/g, '').replace(/;+$/, '');
}

const HEADER = /^(def |async def |function |class |public |private |static |#include|using |import |from \S+ import )/;
/** A function or class header, a brace or an empty line: never an answer on its own. */
export function isHeader(line) {
  const s = String(line).trim();
  if (!s || /^[{}();,\s]*$/.test(s)) return true;
  if (HEADER.test(s) || /^(public|private|protected):$/.test(s)) return true;
  // Java / C++ / JavaScript method headers: `long lastItem(long[] a) {`, `const f = (a) => {`
  if (/\)\s*(const\s*)?\{$/.test(s) && !/^(if|for|while|else|switch|catch|do|try|return)\b/.test(s) && !/=/.test(s.split('(')[0])) return true;
  if (/^(const|let|var)\s+\w+\s*=\s*(\([^)]*\)|\w+)\s*=>\s*\{?$/.test(s)) return true;
  return false;
}

const linesOf = (code) => String(code || '').split('\n');

/** The prose a cheat sheet shows (key points, notes, mistakes), cleaned like code for a contains check. */
export function cheatProse(sheet) {
  const texts = [...(sheet?.keyPoints || []), ...(sheet?.syntax || []).map((x) => x.note || ''),
    ...(sheet?.mistakes || []).flatMap((m) => [m.mistake, m.fix])];
  return texts.map((t) => ({ text: t, key: codeKey(t) }));
}

const LANGS = ['python', 'javascript', 'java', 'cpp'];
const bodyKeys = (code) => linesOf(code).filter((l) => !isHeader(l)).map(codeKey).filter(Boolean);
const sigOf = (keys) => keys.join('').length;

/** What answers a question in one language: full, the body of its solution (no headers, braces or comments); fix, the
 *  body lines its starter does not already give (for a warm-up, the change the student must find); warm, whether it
 *  has a starter in that language. */
export function answerBody(q, lang) {
  const given = new Set(bodyKeys(q.starter?.[lang]));
  const full = [...new Set(bodyKeys(q.solution?.[lang]))];
  return { full, fix: full.filter((k) => !given.has(k)), warm: given.size > 0 };
}

/** The lines of some code whose cleaned form is one of keys, as written, joined with / (for failure messages). */
const linesWith = (code, keys) => linesOf(code).filter((l) => keys.includes(codeKey(l))).map((l) => l.trim()).join(' / ');

/** The code of each cheat sheet entry in one language (codeLang, Python but JavaScript in the JavaScript course, is
 *  code, the others are langs). */
const entriesIn = (sheet, lang, codeLang) => (sheet?.syntax || []).map((x, k) => ({ k, code: lang === codeLang ? x.code : x.langs?.[lang] }))
  .filter((x) => x.code);

/** Code leaks of one lesson: [{ question, title, kind, line, where }]. A question leaks when, in some language, one
 *  cheat sheet entry holds WHOLE (75%) or more of its solution's body (and that body is not trivial: MIN_CODE
 *  significant characters), and, for a warm-up, every line of its fix: the student could copy the answer, or find the
 *  fix by setting the starter next to the cheat sheet. The cheat sheet's text must not spell out a warm-up's fix
 *  either. Sharing a line or two of a well-known pattern (`while low <= high:`) inside other code is fine: that is
 *  what a cheat sheet is for. */
export function codeLeaks(sheet, questions, codeLang = 'python') {
  const prose = cheatProse(sheet);
  const out = [];
  for (const q of questions || []) {
    let hit = null;
    for (const lang of LANGS) {
      const { full, fix, warm } = answerBody(q, lang);
      if (!fix.length || sigOf(full) < MIN_CODE) continue;
      for (const e of entriesIn(sheet, lang, codeLang)) {
        const have = new Set(bodyKeys(e.code));
        const shared = full.filter((k) => have.has(k));
        if (shared.length / full.length >= WHOLE && (!warm || fix.every((k) => have.has(k)))) {
          hit = { where: `syntax ${e.k + 1} (${lang})`, line: linesWith(q.solution[lang], warm ? fix : shared) };
          break;
        }
      }
      if (hit) break;
      if (warm && lang === codeLang && sigOf(fix) >= MIN_CODE) {
        const p = prose.find((t) => fix.every((k) => t.key.includes(k)));
        if (p) { hit = { where: `text: ${p.text}`, line: linesWith(q.solution[codeLang], fix) }; break; }
      }
    }
    if (hit) out.push({ question: q.display, title: q.title, kind: q.kind, ...hit });
  }
  return out;
}

// ---- SQL ----

/** SQL text cleaned for comparing: comments dropped, lower case, one space, no spaces next to , ( ) and no last ;. */
export function sqlKey(sql) {
  return String(sql || '').replace(/--[^\n]*/g, ' ').toLowerCase().replace(/\s+/g, ' ')
    .replace(/\s*([,()=<>+*/-])\s*/g, '$1').replace(/\s*;\s*$/, '').trim();
}

/** The statements of a SQL text (split on ; outside quotes), cleaned. */
export function sqlStatements(sql) {
  const parts = String(sql || '').replace(/--[^\n]*/g, ' ').match(/(?:'(?:[^']|'')*'|[^;'])+/g) || [];
  return parts.map(sqlKey).filter(Boolean);
}

const CLAUSE = /\b(select|from|where|group by|having|order by|limit|(?:left |right |inner |cross |full )?(?:outer )?join|on|union(?: all)?|values|set|with)\b/g;
/** The top-level clauses of one cleaned statement (`select name,cgpa`, `from students`, ...). */
export function sqlClauses(stmt) {
  const marks = [...stmt.matchAll(CLAUSE)].map((m) => m.index);
  if (!marks.length || marks[0] !== 0) marks.unshift(0);
  return marks.map((at, k) => stmt.slice(at, marks[k + 1]).trim()).filter(Boolean);
}

const tokens = (stmt) => stmt.match(/'(?:[^']|'')*'|[a-z_][a-z0-9_.]*|\d+(?:\.\d+)?|[^\sa-z0-9_']/g) || [];
/** The tokens a statement has beyond its starter's (a multiset difference), joined: what the student must add. */
const added = (stmt, given) => {
  const left = new Map();
  for (const t of given.flatMap(tokens)) left.set(t, (left.get(t) || 0) + 1);
  return tokens(stmt).filter((t) => { const n = left.get(t) || 0; if (n) left.set(t, n - 1); return !n; }).join('');
};

/** SQL leaks of one lesson: [{ question, title, kind, line, why }]. Every statement of the solution that the starter
 *  does not already give must be on the cheat sheet, whole or by its fix: the clauses it changes from the starter,
 *  when what it adds is not trivial (MIN_SQL significant characters). */
export function sqlLeaks(sheet, questions) {
  const cheats = (sheet?.syntax || []).flatMap((x) => sqlStatements(x.code).map((s) => ({ s, clauses: new Set(sqlClauses(s)), code: x.code })));
  const out = [];
  for (const q of questions || []) {
    const starter = sqlStatements(q.starter);
    const givenClauses = new Set(starter.flatMap(sqlClauses));
    const todo = sqlStatements(q.solution).filter((s) => !starter.includes(s));
    if (!todo.length) continue;
    const found = todo.map((sol) => {
      const whole = cheats.find((c) => c.s === sol);
      if (whole) return { code: whole.code, why: 'the whole solution' };
      const fix = sqlClauses(sol).filter((c) => !givenClauses.has(c));
      if (!fix.length || !starter.length || added(sol, starter).length < MIN_SQL) return null;
      const hit = cheats.find((c) => fix.every((f) => c.clauses.has(f)));
      return hit ? { code: hit.code, why: `the fix: ${fix.join(' ')}` } : null;
    });
    if (found.every(Boolean) && todo.join('').replace(/\s/g, '').length >= MIN_SQL) {
      out.push({ question: q.display, title: q.title, kind: q.kind, line: [...new Set(found.map((f) => f.code))].join(' + '), why: found.map((f) => f.why).join('; ') });
    }
  }
  return out;
}

/** Checklist leaks of one lesson (a course whose tasks are scored by a checklist, not run: the Power BI course's DAX
 *  measures and written answers, lib/promptChallenges/scoring.js): [{ question, title, kind, line, why }]. A task leaks
 *  when one cheat sheet example, as it is, would pass it (score PASS or more with the model answer's token count). */
export function checklistLeaks(sheet, questions, score) {
  const out = [];
  for (const q of questions || []) {
    for (const x of sheet?.syntax || []) {
      const s = score(q, x.code, q.refTokens);
      if (s.score >= 90) out.push({ question: q.display, title: q.title, kind: q.kind, line: x.code, why: `scores ${s.score}` });
    }
  }
  return out;
}

/** Sheet leaks of one lesson (the Excel course: a formula task is judged on nm7's own sheet, with hidden checks,
 *  lib/excelcourse/judge.js): [{ question, title, kind, line, why }]. A formula task leaks when one cheat sheet
 *  example, typed as it is into the task's cell, would pass it (submit: the sheet on screen and every hidden check).
 *  `submit(q, formula)` is the course's judge, passed in so this file stays free of the engine. Examples that are not
 *  formulas (a note like "Ctrl+T") are skipped for them. A choice or order task (an action lesson) leaks when the cheat
 *  sheet's examples or key points hold its right option word for word (an option of 4 words or more), or all of its
 *  steps in the right order. */
export function sheetLeaks(sheet, questions, submit) {
  const out = [];
  const plain = (t) => String(t || '').toLowerCase().replace(/[^a-z0-9%$]+/g, ' ').trim();
  const texts = [...(sheet?.syntax || []).flatMap((x) => [x.code, x.note]), ...(sheet?.keyPoints || [])].filter(Boolean).map(plain);
  for (const q of questions || []) {
    if (q.type === 'choice') {
      const right = plain(q.options?.[q.answer]);
      const line = right.split(' ').length >= 4 && texts.find((t) => t.includes(right));
      if (line) out.push({ question: q.display, title: q.title, kind: q.kind, line, why: 'holds the right option' });
      continue;
    }
    if (q.type === 'order') {
      const steps = (q.steps || []).map(plain);
      const line = texts.find((t) => { let at = 0; return steps.every((st) => { const k = t.indexOf(st, at); if (k < 0) return false; at = k + st.length; return true; }); });
      if (line) out.push({ question: q.display, title: q.title, kind: q.kind, line, why: 'lists every step in order' });
      continue;
    }
    for (const x of sheet?.syntax || []) {
      const f = String(x.code || '').trim();
      if (!f.startsWith('=')) continue;
      const r = submit(q, f);
      if (r.ok) out.push({ question: q.display, title: q.title, kind: q.kind, line: f, why: `passes ${r.passed} of ${r.total}` });
    }
  }
  return out;
}

/** Equation leaks of one Aptitude lesson: [{ question, title, kind, line, why }]. equationsIn reads the equations in a
 *  text and equationsOf gives a question's own (lib/aptitudecourse/quad.js); normal makes the same equation written
 *  another way equal. */
export function equationLeaks(sheet, questions, { equationsIn, equationsOf, normal }) {
  const texts = [...(sheet?.syntax || []).flatMap((x) => [x.code, x.note]), ...(sheet?.keyPoints || []),
    ...(sheet?.mistakes || []).flatMap((m) => [m.mistake, m.fix])].filter(Boolean);
  const shown = texts.flatMap((t) => equationsIn(t).map((e) => ({ key: normal(e).join(','), line: t })));
  const out = [];
  for (const q of questions || []) {
    for (const e of equationsOf(q)) {
      const hit = shown.find((x) => x.key === normal(e).join(','));
      if (hit) out.push({ question: q.display, title: q.title, kind: q.kind, line: hit.line, why: `the equation ${normal(e).join(', ')}` });
    }
  }
  return out;
}
