// Python course (PLAN PY): the format rules of the course's content, as plain functions that return a list of
// problems (empty when the content is right). content.test.js runs them on every finished lesson; solutions.test.js
// runs every reference solution and starter against the tests; steps.test.js re-runs the step-through programs. The
// rules in words are in content/courses/py/WRITING.md (keep both the same). Sample lesson 4.2 of the approved plan is
// the pattern: a goal, a step-through of one example, a cheat sheet whose examples are not practice answers, 5 MCQs,
// 10 problems easy to hard with 3 examples and hidden edge tests, and 1 assignment using only what came before.
import { CHAPTERS, lessonEntry } from './order';
import { rule2Problems } from './rule2';
import { GIVEN_LINE, givenLines } from './given';
import { EXERCISE_TYPES } from '../../pages/me/courses/mode/dsa/PyExercise';

/** The 10 practice problems' levels: chapters 1 to 3 start gentler (6 Easy, 3 Medium, 1 Hard), then 4, 4, 2. */
export const levelsOf = (chapter) => (chapter <= 3
  ? ['Easy', 'Easy', 'Easy', 'Easy', 'Easy', 'Easy', 'Medium', 'Medium', 'Medium', 'Hard']
  : ['Easy', 'Easy', 'Easy', 'Easy', 'Medium', 'Medium', 'Medium', 'Medium', 'Hard', 'Hard']);
export const STAGES = ['picture', 'animation', 'code', 'name'];
export const LABELS = ['concept', 'result', 'guess', 'mistake'];
export const HINTS = ['idea', 'approach', 'outline'];
/** A problem that reads input or is given values has its 3 examples and at least 2 hidden tests. */
export const MIN_TESTS = 5;
/** Chapter 0's picture lessons (0.3 to 0.6) have this many exercises; 0.7 has 10 typing tasks. */
export const EXERCISES = 6;
export const TYPING_LESSON = 'py-0-7';
const FN = /^[a-z][a-z0-9_]*$/;
const TYPES = /^(int|double|string|bool)(\[\])*$/;
const text = (v, max = 2000) => typeof v === 'string' && v.trim().length > 0 && v.length <= max;
const NO_LINKS = /https?:|www\.|\.com\b/i;
const TELUGU = /[\u0C00-\u0C7F]/;

/** Does a program read input? */
export const readsInput = (code) => /\binput\s*\(/.test(String(code || ''));
/** Functions are taught in chapter 8 (8.2 Parameters and return): problems before are whole programs. */
const FUNCTIONS_FROM = 'py-8-2';
const beforeFunctions = (lessonId) => {
  const order = CHAPTERS.flatMap((c) => c.lessons.map((l) => l.id));
  return order.indexOf(lessonId) < order.indexOf(FUNCTIONS_FROM);
};

/** The new words of a lesson: [{ te, en, meaning }], Telugu first, then the English term. */
export function wordsProblems(words, where = 'words') {
  const bad = [];
  if (!Array.isArray(words) || words.length < 1 || words.length > 6) return [`${where}: 1 to 6 new words`];
  words.forEach((w, k) => {
    if (!text(w?.te, 60) || !TELUGU.test(w.te)) bad.push(`${where}[${k}].te: the word in Telugu script`);
    if (!text(w?.en, 40) || TELUGU.test(w.en)) bad.push(`${where}[${k}].en: the English term`);
    if (!text(w?.meaning, 200)) bad.push(`${where}[${k}].meaning: one plain line`);
  });
  return bad;
}

/** One coding problem (practice, assignment or grand). ctx: { lessonId, chapter, k, kind }. */
export function problemProblems(q, ctx) {
  const bad = [];
  const at = (s) => bad.push(`${q?.id || '?'}: ${s}`);
  if (!q || typeof q !== 'object') return ['not an object'];
  const known = ['id', 'display', 'kind', 'level', 'title', 'prompt', 'type', 'given', 'fn', 'params', 'returns', 'tests', 'examples', 'hints', 'tutorial', 'solution', 'starter', 'mistake', 'files', 'outFile'];
  for (const k of Object.keys(q)) if (!known.includes(k)) at(`unknown key ${k}`);
  if (q.kind !== ctx.kind) at(`kind must be ${ctx.kind}`);
  const levels = levelsOf(ctx.chapter);
  if (ctx.kind === 'practice' && q.level !== levels[ctx.k - 1]) at(`level: problem ${ctx.k} is ${levels[ctx.k - 1]}`);
  if (!['Easy', 'Medium', 'Hard'].includes(q.level)) at('level: Easy, Medium or Hard');
  if (!text(q.title, 80)) at('title: up to 80 characters');
  if (!text(q.prompt, 900)) at('prompt: up to 900 characters');
  if (NO_LINKS.test(JSON.stringify(q))) at('no links out of nm7');
  const typing = ctx.lessonId === TYPING_LESSON;
  if (q.type === 'program') {
    if (!Array.isArray(q.tests) || q.tests.length < 1 || !q.tests.every((t) => typeof t?.in === 'string' && typeof t?.out === 'string')) at('tests: [{ in, out }] for a program');
    for (const k of ['fn', 'params', 'returns']) if (q[k] !== undefined) at(`${k}: only for a function`);
    // PLAN PY Chapter 10: files ready before the program runs (the problem's, or a test's own), and a file it writes
    const okFiles = (f) => f && typeof f === 'object' && !Array.isArray(f) && Object.keys(f).length > 0 && Object.entries(f).every(([n, t]) => /^[\w-]+\.(txt|csv|py)$/.test(n) && typeof t === 'string');
    if (q.files !== undefined && !okFiles(q.files)) at('files: { "name.txt": "text" } (.txt, .csv or .py names)');
    if ((q.tests || []).some((t) => t?.files !== undefined && !okFiles(t.files))) at('tests: a test\'s files are { "name.txt": "text" }');
    if (q.outFile !== undefined && !(typeof q.outFile === 'string' && /^[\w-]+\.(txt|csv)$/.test(q.outFile))) at('outFile: the name of the file the program writes');
    if (q.outFile && !(q.tests || []).every((t) => String(t?.out).includes(`--- ${q.outFile} ---`))) at(`tests: each out ends with "--- ${q.outFile} ---" and the file's lines`);
    if (q.given !== undefined) {
      if (!Array.isArray(q.given) || !q.given.every((g) => FN.test(g))) at('given: the names the program is given');
      if (readsInput(q.solution?.python)) at('given: a given-values problem does not read input');
      for (const t of q.tests || []) {
        const lines = givenLines(t.in);
        if (!lines.every((l) => GIVEN_LINE.test(l)) || JSON.stringify(lines.map((l) => l.split(' = ')[0])) !== JSON.stringify(q.given)) at(`tests: each in gives ${q.given?.join(', ')} in order, one "name = value" line each`);
      }
    }
  } else if (q.type === 'function') {
    if (beforeFunctions(ctx.lessonId)) at('type: functions come in 8.2; before that a problem is a whole program');
    if (!FN.test(q.fn || '')) at('fn: the function name in snake_case');
    if (!Array.isArray(q.params) || !q.params.every((p) => FN.test(p?.name || '') && TYPES.test(p?.type || ''))) at('params: [{ name, type }]');
    if (!TYPES.test(q.returns || '')) at('returns: a type');
    const n = q.params?.length || 0;
    if (!Array.isArray(q.tests) || !q.tests.every((t) => Array.isArray(t) && t.length === 2 && Array.isArray(t[0]) && t[0].length === n)) at('tests: [[args...], expected]');
    if (q.solution?.python && !new RegExp(`\\bdef ${q.fn}\\s*\\(`).test(q.solution.python)) at(`solution.python: def ${q.fn}(...)`);
  } else at('type: "program" or "function"');
  // examples: 3 of the tests (1 for a program that is given nothing and reads nothing: it has one right output)
  const usesFiles = Boolean(q.files || (q.tests || []).some((t) => t?.files));
  const fixed = q.type === 'program' && q.given === undefined && !usesFiles && !readsInput(q.solution?.python);
  const want = fixed ? 1 : 3;
  if (fixed && q.tests?.length !== 1) at('tests: a program that reads nothing and is given nothing has exactly 1 test');
  if (!fixed && (q.tests?.length || 0) < MIN_TESTS) at(`tests: at least ${MIN_TESTS} (the 3 examples and hidden edge cases)`);
  if (Array.isArray(q.tests) && new Set(q.tests.map((t) => JSON.stringify(q.type === 'program' ? [t.in, t.files || null] : t[0]))).size !== q.tests.length) at('tests: no two with the same input');
  if (!Array.isArray(q.examples) || q.examples.length !== want) at(`examples: exactly ${want}`);
  else {
    const idx = q.examples.map((e) => e?.test);
    if (!idx.every((i) => Number.isInteger(i) && i >= 0 && i < (q.tests?.length || 0))) at('examples: each { test: index of a test, why }');
    if (new Set(idx).size !== idx.length) at('examples: different tests');
    if (!q.examples.every((e) => text(e?.why, 300))) at('examples: each has why (up to 300 characters)');
  }
  if (!q.hints || !HINTS.every((h) => text(q.hints[h], 400)) || Object.keys(q.hints).length !== 3) at('hints: { idea, approach, outline }');
  if (!q.tutorial || !Array.isArray(q.tutorial.steps) || q.tutorial.steps.length < 2 || q.tutorial.steps.length > 6 || !q.tutorial.steps.every((s) => text(s, 400)) || !text(q.tutorial.why, 600)) at('tutorial: { steps: 2 to 6, why }');
  else if (!/O\([^)]*\)\s+time/i.test(q.tutorial.why) || !/O\([^)]*\)\s+(extra\s+)?(memory|space)/i.test(q.tutorial.why)) at('tutorial.why: says the time and memory, like "O(n) time and O(1) memory"');
  if (q.mistake !== undefined && !(text(q.mistake?.text, 300) && text(q.mistake?.why, 300))) at('mistake: { text, why }');
  if (!text(q.solution?.python, 6000)) at('solution.python');
  if (Object.keys(q.solution || {}).some((l) => l !== 'python')) at('solution: Python only');
  if (q.type === 'program' && typeof q.starter?.python !== 'string') at('starter.python');
  // rule 2: nothing before its lesson (0.7's typing tasks copy a print line the prompt shows)
  const allow = typing ? ['print'] : [];
  bad.push(...rule2Problems(ctx.lessonId, `${q.id} solution`, { code: q.solution?.python, allow }));
  if (typeof q.starter?.python === 'string') bad.push(...rule2Problems(ctx.lessonId, `${q.id} starter`, { code: q.starter.python, allow }));
  const words = [q.prompt, q.title, ...(q.examples || []).map((e) => e?.why), ...HINTS.map((h) => q.hints?.[h]), ...(q.tutorial?.steps || []), q.tutorial?.why, q.mistake?.text, q.mistake?.why].join('\n');
  bad.push(...rule2Problems(ctx.lessonId, `${q.id} words`, { text: words, allow }));
  return bad;
}

/** One Chapter 0 picture exercise: order, missing or flow. */
export function exerciseProblems(q) {
  const bad = [];
  const at = (s) => bad.push(`${q?.id || '?'}: ${s}`);
  const known = ['id', 'display', 'kind', 'level', 'title', 'prompt', 'type', 'steps', 'gap', 'flow', 'blank', 'options', 'answer', 'hint', 'explain'];
  for (const k of Object.keys(q || {})) if (!known.includes(k)) at(`unknown key ${k}`);
  if (!EXERCISE_TYPES.includes(q?.type)) return [`${q?.id}: type order, missing or flow`];
  if (!text(q.title, 80)) at('title');
  if (!text(q.prompt, 400)) at('prompt');
  if (!text(q.hint, 300)) at('hint: a nudge before the answer');
  if (!text(q.explain, 400)) at('explain: why the answer is right');
  if (/[{}();=]|`/.test([q.prompt, q.title, ...(q.steps || []), ...(q.options || [])].join(' '))) at('no code in Chapter 0 (no brackets, braces or equals signs)');
  if (q.type === 'order' || q.type === 'missing') {
    if (!Array.isArray(q.steps) || q.steps.length < 3 || q.steps.length > 8 || !q.steps.every((s) => text(s, 120))) at('steps: 3 to 8 short steps, in the right order');
    else if (new Set(q.steps).size !== q.steps.length) at('steps: all different');
  }
  if (q.type === 'missing' && !(Number.isInteger(q.gap) && q.gap >= 0 && q.gap < (q.steps?.length || 0))) at('gap: the index of the missing step');
  if (q.type === 'missing' && q.options?.[q.answer] !== q.steps?.[q.gap]) at('answer: the option that is the missing step');
  if (q.type === 'flow') {
    const nodes = q.flow?.nodes || [];
    const ids = nodes.map((n) => n.id);
    if (nodes.length < 3 || !nodes.every((n) => text(n.id, 20) && ['start', 'end', 'step', 'io', 'decision'].includes(n.shape) && text(n.text, 80))) at('flow.nodes: 3 or more { id, shape, text }');
    if (nodes[0]?.shape !== 'start' || !nodes.some((n) => n.shape === 'end')) at('flow: starts with a start node and has an end node');
    if (!(q.flow?.edges || []).every((e) => ids.includes(e.from) && ids.includes(e.to))) at('flow.edges: from and to name nodes');
    for (const n of nodes.filter((x) => x.shape === 'decision')) {
      const labels = (q.flow.edges || []).filter((e) => e.from === n.id).map((e) => e.label).sort();
      if (JSON.stringify(labels) !== '["No","Yes"]') at(`flow: decision ${n.id} has a Yes and a No arrow`);
    }
    const blank = nodes.find((n) => n.id === q.blank);
    if (!blank || ['start', 'end'].includes(blank.shape)) at('blank: the id of a step, io or decision node');
    else if (q.options?.[q.answer] !== blank.text) at('answer: the option that is the blank node\'s text');
  }
  if (q.type !== 'order') {
    if (!Array.isArray(q.options) || q.options.length < 3 || q.options.length > 4 || new Set(q.options).size !== q.options.length) at('options: 3 or 4 different choices');
    if (!Number.isInteger(q.answer)) at('answer: an option index');
  }
  return bad;
}

/** A finished lesson's course file (content/pycourse/lessons/<id>.json): { lesson, finished, intro, words, questions }. */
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
  const ids = qs.map((q) => q?.id);
  if (new Set(ids).size !== ids.length) bad.push('questions: ids are unique');
  const idRe = new RegExp(`^${lessonId}-q\\d+$`);
  const chapter0 = entry.chapter === 0;
  const picture = chapter0 && lessonId !== TYPING_LESSON;
  const count = picture ? EXERCISES : 10;
  if (practice.length !== count) bad.push(`questions: exactly ${count} ${picture ? 'exercises' : 'practice problems'} (now ${practice.length})`);
  if (chapter0 && assignment.length) bad.push('questions: Chapter 0 has no assignment');
  if (!chapter0 && (assignment.length !== 1 || qs[qs.length - 1]?.kind !== 'assignment')) bad.push('questions: exactly 1 assignment, last');
  practice.forEach((q, i) => {
    if (!idRe.test(q?.id || '')) bad.push(`${q?.id}: the id is ${lessonId}-q<n>`);
    if (q?.display !== `${entry.display}.${i + 1}`) bad.push(`${q?.id}: display is ${entry.display}.${i + 1}`);
    if (picture) {
      bad.push(...exerciseProblems(q));
      if (!['Easy', 'Medium'].includes(q?.level)) bad.push(`${q?.id}: level Easy or Medium`);
    } else bad.push(...problemProblems(q, { lessonId, chapter: Math.max(1, entry.chapter), k: i + 1, kind: 'practice' }));
  });
  if (picture) {
    for (const t of EXERCISE_TYPES) if (!practice.some((q) => q?.type === t)) bad.push(`questions: at least one ${t} exercise`);
  }
  assignment.forEach((q) => {
    if (!idRe.test(q?.id || '')) bad.push(`${q?.id}: the id is ${lessonId}-q<n>`);
    if (q?.display !== `Assignment ${entry.display}`) bad.push(`${q?.id}: display is "Assignment ${entry.display}"`);
    bad.push(...problemProblems(q, { lessonId, chapter: entry.chapter, k: 99, kind: 'assignment' }));
  });
  const prompts = qs.map((q) => String(q?.prompt || '').trim().toLowerCase());
  if (new Set(prompts).size !== prompts.length) bad.push('questions: no two with the same prompt');
  return bad;
}

/** The intro card: a picture, an everyday example, then the name and what it means. */
export function introProblems(x, lessonId) {
  const bad = [];
  if (!x || typeof x !== 'object') return ['intro: { picture, example, name, definition, usedIn }'];
  for (const k of Object.keys(x)) if (!['picture', 'example', 'name', 'definition', 'usedIn'].includes(k)) bad.push(`intro: unknown key ${k}`);
  if (!text(x.picture?.caption, 200)) bad.push('intro.picture.caption');
  if (!text(x.example, 300)) bad.push('intro.example');
  if (!text(x.name, 48)) bad.push('intro.name');
  if (!text(x.definition, 200)) bad.push('intro.definition');
  if (!text(x.usedIn, 200)) bad.push('intro.usedIn');
  bad.push(...rule2Problems(lessonId, 'intro', { text: [x.example, x.name, x.definition, x.usedIn, x.picture?.caption].join('\n') }));
  return bad;
}

/** A finished lesson's step-through (content/courses/py/lessons/<id>.json): 4 to 7 steps, stages in order, one guess
 *  and one common mistake, the new words, and (from chapter 1) the example programs the steps play. */
export function stepsProblems(lesson, lessonId) {
  const bad = [];
  const entry = lessonEntry(lessonId);
  if (lesson?.id !== lessonId) bad.push(`id must be ${lessonId}`);
  if (lesson?.course !== 'py') bad.push('course: py');
  if (lesson?.title !== entry?.title) bad.push(`title: "${entry?.title}" (as order.json)`);
  if (!text(lesson?.goal, 240)) bad.push('goal: one line');
  bad.push(...wordsProblems(lesson?.words));
  const steps = lesson?.steps || [];
  if (steps.length < 4 || steps.length > 7) bad.push(`steps: 4 to 7 (now ${steps.length})`);
  const stages = steps.map((s) => s.stage);
  if (!stages.every((s) => STAGES.includes(s))) bad.push(`steps: every step has stage (${STAGES.join(', ')})`);
  else if (stages.some((s, k) => k > 0 && STAGES.indexOf(s) < STAGES.indexOf(stages[k - 1]))) bad.push('steps: stages go picture, animation, code, name');
  if (stages[stages.length - 1] !== 'name') bad.push('steps: the last step is the name step');
  for (const [k, s] of steps.entries()) {
    if (!LABELS.includes(s.label)) bad.push(`steps[${k}].label`);
    if (!text(s.title, 80) || !text(s.text, 700)) bad.push(`steps[${k}]: title and text`);
    if (!Array.isArray(s.frames) || !s.frames.length) bad.push(`steps[${k}]: frames (run node scripts/py-steps.mjs)`);
    if (s.label === 'guess') {
      const g = s.guess;
      if (!g || !text(g.question, 200) || !Array.isArray(g.options) || g.options.length < 2 || g.options.length > 4 || !Number.isInteger(g.answer) || !text(g.right, 300) || !text(g.wrong, 300)) bad.push(`steps[${k}].guess: { question, options, answer, right, wrong }`);
      if (!Array.isArray(s.revealFrames) || !s.revealFrames.length) bad.push(`steps[${k}]: a guess has reveal frames`);
    }
  }
  if (steps.filter((s) => s.label === 'guess').length !== 1) bad.push('steps: exactly one guess');
  const chapter0 = entry?.chapter === 0;
  if (!chapter0) {
    if (steps.filter((s) => s.label === 'mistake').length !== 1) bad.push('steps: exactly one common mistake');
    if (!text(lesson?.programs?.main?.code, 1500)) bad.push('programs.main: the lesson example');
    if (steps.some((s) => s.label === 'mistake' && s.run !== 'trap')) bad.push('steps: the mistake step plays programs.trap');
    for (const [name, p] of Object.entries(lesson?.programs || {})) bad.push(...rule2Problems(lessonId, `programs.${name}`, { code: p.code }));
  } else if (lesson?.programs) bad.push('programs: Chapter 0 has no Python');
  if (!Array.isArray(lesson?.keyPoints) || lesson.keyPoints.length < 3 || lesson.keyPoints.length > 6) bad.push('keyPoints: 3 to 6');
  const words = steps.flatMap((s) => [s.title, s.text, s.guess?.question, ...(s.guess?.options || []), s.guess?.right, s.guess?.wrong]).concat(lesson?.goal, ...(lesson?.keyPoints || []));
  bad.push(...rule2Problems(lessonId, 'steps', { text: words.join('\n') }));
  return bad;
}

/** A finished lesson's extras (content/courses/py/extras/<id>.json): a one-page cheat sheet and 5 MCQs. */
export function extrasProblems(x, lessonId) {
  const bad = [];
  if (!x) return ['extras: missing'];
  for (const k of Object.keys(x)) if (!['_note', 'lesson', 'cheatSheet', 'quiz'].includes(k)) bad.push(`extras: unknown key ${k}`);
  const c = x.cheatSheet;
  const chapter0 = lessonEntry(lessonId)?.chapter === 0;
  if (!c) bad.push('cheatSheet: missing');
  else {
    if (!Array.isArray(c.keyPoints) || c.keyPoints.length < 3 || c.keyPoints.length > 6) bad.push('cheatSheet.keyPoints: 3 to 6');
    if (!Array.isArray(c.syntax) || c.syntax.length < (chapter0 ? 0 : 1) || c.syntax.length > 5) bad.push('cheatSheet.syntax: 1 to 5');
    for (const s of c.syntax || []) {
      if (!text(s.code, 600) || !text(s.note, 300)) bad.push('cheatSheet.syntax: { code, note }');
      if (s.langs !== undefined) bad.push('cheatSheet.syntax: Python only (no langs)');
      // Chapter 0 (0.3 to 0.6) has no Python: its example is plain numbered steps or a flowchart in words
      if (chapter0 && lessonId !== TYPING_LESSON) { if (/[{}();=]|`/.test(s.code || '')) bad.push('cheatSheet.syntax: Chapter 0 examples are plain steps (no code)'); } else bad.push(...rule2Problems(lessonId, 'cheatSheet.syntax', { code: s.code, allow: lessonId === TYPING_LESSON ? ['print'] : [] }));
    }
    if (!Array.isArray(c.mistakes) || c.mistakes.length < 1 || c.mistakes.length > 3) bad.push('cheatSheet.mistakes: 1 to 3');
    bad.push(...rule2Problems(lessonId, 'cheatSheet words', { text: [...(c.keyPoints || []), ...(c.syntax || []).map((s) => s.note), ...(c.mistakes || []).flatMap((m) => [m.mistake, m.fix])].join('\n') }));
  }
  const q = x.quiz;
  if (!Array.isArray(q) || q.length !== 5) bad.push('quiz: exactly 5 questions');
  (q || []).forEach((it, k) => {
    if (!text(it?.q, 400)) bad.push(`quiz[${k}].q`);
    if (!Array.isArray(it?.options) || it.options.length < 3 || it.options.length > 4 || new Set(it.options).size !== it.options.length) bad.push(`quiz[${k}].options: 3 or 4 different`);
    if (!Number.isInteger(it?.answer) || it.answer < 0 || it.answer >= (it?.options?.length || 0)) bad.push(`quiz[${k}].answer`);
    if (!text(it?.explain, 400)) bad.push(`quiz[${k}].explain`);
  });
  if (Array.isArray(q) && q.length === 5 && new Set(q.map((it) => it.answer)).size < 2) bad.push('quiz: mix up where the right answer sits');
  bad.push(...rule2Problems(lessonId, 'quiz', { text: (q || []).flatMap((it) => [it.q, ...(it.options || []), it.explain]).join('\n') }));
  return bad;
}

/** A chapter's grand assignment (content/pycourse/grand/py-ch<n>.json): judged against the chapter's last lesson. */
export function grandProblems(g, n) {
  const ch = CHAPTERS.find((c) => c.n === n);
  if (!ch) return [`chapter ${n}: not in order.json`];
  if (n === 0) return ['Chapter 0 has no grand assignment'];
  const bad = [];
  if (g?.chapter !== ch.id) bad.push(`chapter must be "${ch.id}"`);
  const p = g?.problem;
  if (p?.id !== `${ch.id}-grand`) bad.push(`problem.id: ${ch.id}-grand`);
  if (p?.display !== `Grand assignment ${n}`) bad.push(`problem.display: Grand assignment ${n}`);
  const last = ch.lessons[ch.lessons.length - 1].id;
  bad.push(...problemProblems(p, { lessonId: last, chapter: n, k: 99, kind: 'grand' }));
  return bad;
}
