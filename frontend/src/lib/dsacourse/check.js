// DSA course (PLAN DSA-BEGINNER): the format rules of the course's content, as plain functions that return a list of
// problems (empty when the content is right). content.test.js runs them on every finished lesson; solutions.test.js
// runs every Python and JavaScript reference solution and starter against the tests. The rules, in words, are in
// content/courses/dsa/WRITING.md (keep both the same).
import { CHAPTERS, lessonEntry, lessonLangs } from './order';
import { neutralProblems } from './neutral';
import { rule2Problems } from './rule2';

/** The 10 practice problems' levels, in order: 4 Easy, 4 Medium, 2 Hard. */
export const LEVELS = ['Easy', 'Easy', 'Easy', 'Easy', 'Medium', 'Medium', 'Medium', 'Medium', 'Hard', 'Hard'];
/** Every lesson teaches a picture, then an animation, then the code, then the name. */
export const STAGES = ['picture', 'animation', 'code', 'name'];
/** The 3 hint steps, before the full answer. */
export const HINTS = ['idea', 'approach', 'outline'];
/** Problems 1 and 2 are one-line warm-ups: change one line, or fill one blank (___). */
export const WARMUPS = ['change', 'blank'];
export const BLANK = '___';
export const MIN_TESTS = 4; // the 3 examples and at least one more
const TYPES = /^(int|long|double|string|bool)\??(\[\])*$/;
const FN = /^[a-z][a-z0-9_]*$/;
const VIEWS = ['array', 'buckets', 'stack', 'queue', 'list', 'tree', 'graph', 'grid', 'dp', 'calls', 'console'];

const text = (v, max = 2000) => typeof v === 'string' && v.trim().length > 0 && v.length <= max;
const NO_LINKS = /https?:|www\.|\.com\b/i;

/** How many lines differ between two texts with the same number of lines (Infinity when the counts differ). Trailing
 *  spaces and a final new line do not count. */
export function linesChanged(a, b) {
  const split = (s) => String(s ?? '').replace(/\r\n/g, '\n').replace(/\n+$/, '').split('\n').map((l) => l.replace(/\s+$/, ''));
  const A = split(a);
  const B = split(b);
  if (A.length !== B.length) return Infinity;
  return A.filter((l, k) => l !== B[k]).length;
}

/** The languages a problem of this lesson is written in (Python only in chapter 1). */
export const problemLangs = (lessonId) => lessonLangs(lessonId);
/** Python and JavaScript run in the browser; Java and C++ are shown and run later (the code runner). */
export const RUN_LANGS = ['python', 'javascript'];

/** Does a Python program read input? */
const readsInput = (code) => /\binput\s*\(/.test(String(code || ''));

/** One problem (practice, assignment or grand assignment). ctx: { lessonId, chapter, k (1..10 for practice), kind }. */
export function problemProblems(q, ctx) {
  const bad = [];
  const at = (s) => bad.push(`${q?.id || '?'}: ${s}`);
  if (!q || typeof q !== 'object') return ['not an object'];
  const langs = ctx.langs || problemLangs(ctx.lessonId);
  const known = ['id', 'display', 'kind', 'level', 'warmup', 'title', 'prompt', 'type', 'fn', 'params', 'returns', 'tests', 'examples', 'hints', 'tutorial', 'solution', 'starter', 'mistake'];
  for (const k of Object.keys(q)) if (!known.includes(k)) at(`unknown key ${k}`);
  if (q.kind !== ctx.kind) at(`kind must be ${ctx.kind}`);
  if (!['Easy', 'Medium', 'Hard'].includes(q.level)) at('level: Easy, Medium or Hard');
  if (ctx.kind === 'practice' && q.level !== LEVELS[ctx.k - 1]) at(`level: problem ${ctx.k} is ${LEVELS[ctx.k - 1]} (4 Easy, 4 Medium, 2 Hard)`);
  if (ctx.kind === 'practice' && ctx.k <= 2) { if (!WARMUPS.includes(q.warmup)) at('warmup: problems 1 and 2 are one-line warm-ups ("change" or "blank")'); } else if (q.warmup !== undefined) at('warmup: only problems 1 and 2');
  if (!text(q.title, 80)) at('title: up to 80 characters');
  if (!text(q.prompt, 700)) at('prompt: up to 700 characters');
  if (NO_LINKS.test(JSON.stringify(q))) at('no links out of nm7');
  // the shape: a whole program (chapter 1, Python) or a function (any chapter once functions are taught)
  if (q.type === 'program') {
    if (ctx.chapter !== 1) at('type: a whole program only in chapter 1; later problems are functions');
    if (!Array.isArray(q.tests) || q.tests.length < 1 || !q.tests.every((t) => typeof t?.in === 'string' && typeof t?.out === 'string')) at('tests: [{ in, out }] for a program');
    for (const k of ['fn', 'params', 'returns']) if (q[k] !== undefined) at(`${k}: only for a function`);
  } else if (q.type === 'function') {
    if (!FN.test(q.fn || '')) at('fn: the function name in snake_case');
    if (!Array.isArray(q.params) || !q.params.every((p) => FN.test(p?.name || '') && TYPES.test(p?.type || ''))) at('params: [{ name, type }] (int, long, double, string, bool, lists with [])');
    if (!TYPES.test(q.returns || '')) at('returns: a type');
    const n = q.params?.length || 0;
    if (!Array.isArray(q.tests) || q.tests.length < MIN_TESTS) at(`tests: at least ${MIN_TESTS} (the 3 examples and more)`);
    else if (!q.tests.every((t) => Array.isArray(t) && t.length === 2 && Array.isArray(t[0]) && t[0].length === n)) at('tests: [[args...], expected] with one arg per param');
    else if (new Set(q.tests.map((t) => JSON.stringify(t[0]))).size !== q.tests.length) at('tests: no two with the same input');
  } else at('type: "program" or "function"');
  // the 3 examples are 3 of the tests, each with why; a program that reads nothing has 1 test and 1 example
  const fixed = q.type === 'program' && !readsInput(q.solution?.python);
  const want = fixed ? 1 : 3;
  if (fixed && q.tests?.length !== 1) at('tests: a program that reads no input has exactly 1 test');
  if (!Array.isArray(q.examples) || q.examples.length !== want) at(`examples: exactly ${want}`);
  else {
    const idx = q.examples.map((e) => e?.test);
    if (!idx.every((i) => Number.isInteger(i) && i >= 0 && i < (q.tests?.length || 0))) at('examples: each { test: index of a test, why }');
    if (new Set(idx).size !== idx.length) at('examples: 3 different tests');
    if (!q.examples.every((e) => text(e?.why, 300))) at('examples: each has why (up to 300 characters)');
  }
  if (!q.hints || !HINTS.every((h) => text(q.hints[h], 400)) || Object.keys(q.hints).length !== 3) at('hints: { idea, approach, outline } (3 steps before the full answer)');
  if (!q.tutorial || !Array.isArray(q.tutorial.steps) || q.tutorial.steps.length < 2 || q.tutorial.steps.length > 6 || !q.tutorial.steps.every((s) => text(s, 400)) || !text(q.tutorial.why, 600)) at('tutorial: { steps: 2 to 6, why }');
  if (q.mistake !== undefined && !(text(q.mistake?.text, 300) && text(q.mistake?.why, 300))) at('mistake: { text, why }');
  // code: a solution in every language of the lesson; starters where needed
  for (const l of langs) if (!text(q.solution?.[l], 6000)) at(`solution.${l}`);
  for (const l of Object.keys(q.solution || {})) if (!langs.includes(l)) at(`solution.${l}: this lesson's languages are ${langs.join(', ')}`);
  const runnable = langs.filter((l) => RUN_LANGS.includes(l));
  const needStarter = q.type === 'program' || ctx.k <= 2;
  for (const l of runnable) {
    const s = q.starter?.[l];
    if (needStarter && typeof s !== 'string') at(`starter.${l}`);
    if (s !== undefined && typeof s !== 'string') at(`starter.${l}: text`);
  }
  if (q.type === 'function') {
    if (q.solution?.python && !new RegExp(`\\bdef ${q.fn}\\s*\\(`).test(q.solution.python)) at(`solution.python: def ${q.fn}(...)`);
    const js = String(q.fn || '').replace(/_+([a-z0-9])/gi, (_, c) => c.toUpperCase());
    if (q.solution?.javascript && !new RegExp(`\\bfunction ${js}\\s*\\(`).test(q.solution.javascript)) at(`solution.javascript: function ${js}(...)`);
  }
  if (ctx.kind === 'practice' && ctx.k <= 2) {
    for (const l of runnable) {
      const s = q.starter?.[l];
      if (typeof s !== 'string') continue;
      const n = linesChanged(s, q.solution?.[l]);
      if (n !== 1) at(`starter.${l}: a warm-up starter differs from the solution in exactly one line (now ${n === Infinity ? 'a different number of lines' : n})`);
      if (q.warmup === 'blank' && !s.includes(BLANK)) at(`starter.${l}: a "blank" warm-up has ${BLANK} where the student writes`);
      if (q.warmup === 'change' && s.includes(BLANK)) at(`starter.${l}: a "change" warm-up has no blank`);
    }
  }
  // rule 2: no idea before its lesson
  for (const l of runnable) {
    bad.push(...rule2Problems(ctx.lessonId, `${q.id} solution.${l}`, { code: q.solution?.[l], lang: l, fn: q.fn }));
    if (typeof q.starter?.[l] === 'string') bad.push(...rule2Problems(ctx.lessonId, `${q.id} starter.${l}`, { code: q.starter[l], lang: l, fn: q.fn }));
  }
  const words = [q.prompt, q.title, ...(q.examples || []).map((e) => e?.why), ...HINTS.map((h) => q.hints?.[h]), ...(q.tutorial?.steps || []), q.tutorial?.why, q.mistake?.text, q.mistake?.why].join('\n');
  bad.push(...rule2Problems(ctx.lessonId, `${q.id} words`, { text: words }));
  return bad;
}

/** A finished lesson's course file (content/dsacourse/lessons/<id>.json): { lesson, finished, intro, questions }. */
export function courseFileProblems(file, lessonId) {
  const bad = [];
  const entry = lessonEntry(lessonId);
  if (!entry) return [`${lessonId}: not in order.json`];
  if (file?.lesson !== lessonId) bad.push(`lesson must be "${lessonId}"`);
  const known = ['_note', 'lesson', 'finished', 'intro', 'questions'];
  for (const k of Object.keys(file || {})) if (!known.includes(k)) bad.push(`unknown key ${k}`);
  bad.push(...introProblems(file?.intro, lessonId));
  const qs = Array.isArray(file?.questions) ? file.questions : [];
  const practice = qs.filter((q) => q?.kind === 'practice');
  const assignment = qs.filter((q) => q?.kind === 'assignment');
  if (practice.length !== 10) bad.push(`questions: exactly 10 practice problems (now ${practice.length})`);
  if (assignment.length !== 1 || qs[qs.length - 1]?.kind !== 'assignment') bad.push('questions: exactly 1 assignment, last');
  const ids = qs.map((q) => q?.id);
  if (new Set(ids).size !== ids.length) bad.push('questions: ids are unique');
  const idRe = new RegExp(`^${lessonId}-q\\d+$`);
  practice.forEach((q, i) => {
    if (!idRe.test(q?.id || '')) bad.push(`${q?.id}: the id is ${lessonId}-q<n>`);
    if (q?.display !== `${entry.display}.${i + 1}`) bad.push(`${q?.id}: display is ${entry.display}.${i + 1}`);
    bad.push(...problemProblems(q, { lessonId, chapter: entry.chapter, k: i + 1, kind: 'practice' }));
  });
  assignment.forEach((q) => {
    if (!idRe.test(q?.id || '')) bad.push(`${q?.id}: the id is ${lessonId}-q<n>`);
    if (q?.display !== `Assignment ${entry.display}`) bad.push(`${q?.id}: display is "Assignment ${entry.display}"`);
    bad.push(...problemProblems(q, { lessonId, chapter: entry.chapter, k: 99, kind: 'assignment' }));
  });
  const prompts = qs.map((q) => String(q?.prompt || '').trim().toLowerCase());
  if (new Set(prompts).size !== prompts.length) bad.push('questions: no two with the same prompt');
  return bad;
}

/** The lesson's intro card: picture first, then an everyday example, then the name and what it means. */
export function introProblems(x, lessonId) {
  const bad = [];
  if (!x || typeof x !== 'object') return ['intro: { picture, example, name, definition, usedIn }'];
  const known = ['picture', 'example', 'name', 'definition', 'usedIn'];
  for (const k of Object.keys(x)) if (!known.includes(k)) bad.push(`intro: unknown key ${k}`);
  if (!text(x.picture?.caption, 200)) bad.push('intro.picture.caption: what the picture shows (up to 200 characters)');
  if (x.picture?.views !== undefined && !(Array.isArray(x.picture.views) && x.picture.views.length >= 1 && x.picture.views.every((v) => VIEWS.includes(v?.kind)))) bad.push(`intro.picture.views: scene views (${VIEWS.join(', ')})`);
  if (!text(x.example, 300)) bad.push('intro.example: an everyday example (up to 300 characters)');
  if (!text(x.name, 48)) bad.push('intro.name: what it is called (up to 48 characters)');
  if (!text(x.definition, 200)) bad.push('intro.definition: one line (up to 200 characters)');
  if (!text(x.usedIn, 200)) bad.push('intro.usedIn: where it is used (up to 200 characters)');
  bad.push(...rule2Problems(lessonId, 'intro', { text: [x.example, x.name, x.definition, x.usedIn, x.picture?.caption].join('\n') }));
  return bad;
}

/** A finished lesson's steps (content/courses/dsa/lessons/<id>.json): every step names its stage, in the order
 *  picture, animation, code, name, each at least once; the video words carry no code; the code panel has Plain steps
 *  and the lesson's languages; the words follow rule 2. */
export function stepsProblems(lesson, lessonId) {
  const bad = [];
  const stages = (lesson?.steps || []).map((s) => s.stage);
  if (!stages.length || !stages.every((s) => STAGES.includes(s))) bad.push(`steps: every step has stage (${STAGES.join(', ')})`);
  else {
    const pos = stages.map((s) => STAGES.indexOf(s));
    if (pos.some((p, k) => k > 0 && p < pos[k - 1])) bad.push(`steps: stages go ${STAGES.join(', then ')} (now ${stages.join(', ')})`);
    for (const s of STAGES) if (!stages.includes(s)) bad.push(`steps: no ${s} step`);
  }
  bad.push(...neutralProblems(lesson));
  const langs = ['plain', ...lessonLangs(lessonId)];
  const have = Object.keys(lesson?.code || {}).sort();
  if (JSON.stringify(have) !== JSON.stringify([...langs].sort())) bad.push(`code: exactly ${langs.join(', ')} (now ${have.join(', ')})`);
  const words = (lesson?.steps || []).flatMap((s) => [s.title, s.text, s.guess?.question, s.guess?.right, s.guess?.wrong]).concat(lesson?.goal, ...(lesson?.keyPoints || []));
  bad.push(...rule2Problems(lessonId, 'steps', { text: words.join('\n') }));
  for (const l of lessonLangs(lessonId).filter((x) => RUN_LANGS.includes(x))) {
    bad.push(...rule2Problems(lessonId, `code.${l}`, { code: (lesson?.code?.[l] || []).map(([, t]) => t).join('\n'), lang: l }));
  }
  return bad;
}

/** A finished lesson's extras (content/courses/dsa/extras/<id>.json): a cheat sheet and a 5-question MCQ, each
 *  question with 3 or 4 options, exactly one right answer and an explanation. A cheat sheet line's code is the
 *  lesson's first language (Python); `langs` may give it in the others. */
export function extrasProblems(x, lessonId) {
  const bad = [];
  if (!x) return ['extras: missing (content/courses/dsa/extras/<id>.json)'];
  if (x.assignment !== undefined) bad.push('extras: no assignment (the lesson\'s assignment is its last course question)');
  const c = x.cheatSheet;
  if (!c) bad.push('cheatSheet: missing');
  else {
    if (!Array.isArray(c.keyPoints) || c.keyPoints.length < 3 || c.keyPoints.length > 6) bad.push('cheatSheet.keyPoints: 3 to 6');
    if (!Array.isArray(c.syntax) || c.syntax.length < 1 || c.syntax.length > 5) bad.push('cheatSheet.syntax: 1 to 5');
    const langs = lessonLangs(lessonId).filter((l) => l !== 'python');
    for (const s of c.syntax || []) {
      for (const l of Object.keys(s.langs || {})) if (!langs.includes(l)) bad.push(`cheatSheet.syntax langs.${l}: not a language of this lesson`);
      bad.push(...rule2Problems(lessonId, 'cheatSheet.syntax', { code: s.code, lang: 'python' }));
      if (typeof s.langs?.javascript === 'string') bad.push(...rule2Problems(lessonId, 'cheatSheet.syntax javascript', { code: s.langs.javascript, lang: 'javascript' }));
    }
    if (!Array.isArray(c.mistakes) || c.mistakes.length < 1 || c.mistakes.length > 3) bad.push('cheatSheet.mistakes: 1 to 3');
    bad.push(...rule2Problems(lessonId, 'cheatSheet words', { text: [...(c.keyPoints || []), ...(c.syntax || []).map((s) => s.note), ...(c.mistakes || []).flatMap((m) => [m.mistake, m.fix])].join('\n') }));
  }
  const q = x.quiz;
  if (!Array.isArray(q) || q.length !== 5) bad.push('quiz: exactly 5 questions');
  (q || []).forEach((it, k) => {
    if (!Array.isArray(it?.options) || it.options.length < 3 || it.options.length > 4) bad.push(`quiz[${k}].options: 3 or 4`);
    if (!Number.isInteger(it?.answer)) bad.push(`quiz[${k}].answer: exactly one right option`);
    if (!text(it?.explain, 400)) bad.push(`quiz[${k}].explain: why, in one or two sentences`);
  });
  if (Array.isArray(q) && q.length === 5 && new Set(q.map((it) => it.answer)).size < 2) bad.push('quiz: mix up where the right answer sits');
  bad.push(...rule2Problems(lessonId, 'quiz', { text: (q || []).flatMap((it) => [it.q, ...(it.options || []), it.explain]).join('\n') }));
  return bad;
}

/** A chapter's grand assignment (content/dsacourse/grand/dsa-ch<n>.json): { chapter, finished, problem }. Its
 *  problem is judged like a lesson problem, against the chapter's last lesson (it may use everything in the chapter). */
export function grandProblems(g, n) {
  const ch = CHAPTERS.find((c) => c.n === n);
  if (!ch) return [`chapter ${n}: not in order.json`];
  const bad = [];
  if (g?.chapter !== ch.id) bad.push(`chapter must be "${ch.id}"`);
  const p = g?.problem;
  if (p?.id !== `${ch.id}-grand`) bad.push(`problem.id: ${ch.id}-grand`);
  if (p?.display !== `Grand assignment ${n}`) bad.push(`problem.display: Grand assignment ${n}`);
  const last = ch.lessons[ch.lessons.length - 1].id;
  bad.push(...problemProblems(p, { lessonId: last, chapter: n, k: 99, kind: 'grand' }));
  return bad;
}

/** The Start here quick check (content/dsacourse/start/dsa-start-check.json): about 8 short Python questions, each
 *  with one right answer and an explanation, and the pass mark. */
export function quickCheckProblems(x) {
  const bad = [];
  if (!Array.isArray(x?.quiz) || x.quiz.length < 6 || x.quiz.length > 10) bad.push('quiz: 6 to 10 questions (about 8)');
  (x?.quiz || []).forEach((it, k) => {
    if (!text(it?.q, 300)) bad.push(`quiz[${k}].q`);
    if (!Array.isArray(it?.options) || it.options.length < 2 || it.options.length > 4 || !it.options.every((o) => text(o, 200))) bad.push(`quiz[${k}].options: 2 to 4`);
    if (!Number.isInteger(it?.answer) || it.answer < 0 || it.answer >= (it?.options?.length || 0)) bad.push(`quiz[${k}].answer: one option index`);
    if (!text(it?.explain, 400)) bad.push(`quiz[${k}].explain`);
  });
  const n = x?.quiz?.length || 0;
  if (!Number.isInteger(x?.pass) || x.pass < Math.ceil(n * 0.75) || x.pass > n) bad.push('pass: how many right answers pass (at least three quarters)');
  return bad;
}
