// GenAI engineering course (slug ge): the rules every written piece keeps (content/courses/ge/WRITING.md). A finished
// lesson has a step-through (content/courses/ge/lessons/<id>.json), extras (cheat sheet and 5 MCQs,
// content/courses/ge/extras/<id>.json) and a course file (content/gecourse/lessons/<id>.json: the intro card, 10
// Python problems and 1 assignment). content.test.js runs these on every finished lesson; solutions.test.js runs every
// solution and starter in python3 with the browser's harness.
//
// Every practice item is a Python program like the Prompt engineering course's Chapter 7 (run in the browser by
// Pyodide, lib/coding/harnessStdio.js), but these students know Python, so there are no beginner limits (def, class,
// import, dict and list comprehensions are fine). No AI, no key, no network: a program may call ask_ai(prompt) (the
// problem's or test's canned "ai" replies) and import small pure-Python stub modules given as "files" (llm.py,
// pdf.py, vectors.py ...) in place of an LLM client, a PDF loader, an embedding model or a vector store. Heavy
// libraries (LangChain, Streamlit, transformers, FastAPI, pydantic ...) are never imported in practice: only the
// Python standard library and the problem's own stub modules.
// The Agentic AI course (lib/agcourse/check.js) keeps the same rules: courseFileProblems and stepsProblems take its
// course id and order as a third argument ({ id, lessonEntry }; this course's by default). The Data analysis course
// (lib/dacourse/check.js) too, with one more key: "packages": ["pandas"] (loaded before the program runs,
// lib/coding/engine-coding.js), so its programs may import pandas.
// The Statistics course (lib/stcourse/check.js) keeps the same rules too. So does the Machine learning course
// (lib/mlcourse/check.js): "packages": ["numpy", "pandas", "scikit-learn"] (its programs import numpy, pandas and
// sklearn) and "tolerance" (a printed number this close to the expected one passes, lib/coding/stdio.js). And the
// Deep learning course (lib/dlcourse/check.js): numpy, and pandas where a problem reads a course CSV. The NLP course
// (lib/nlcourse/check.js): plain Python with re, numpy or scikit-learn where needed, course CSVs read with csv.
import { lessonEntry } from './order';
import { framesOf } from './frames';
import { PACKAGE_MODULES, RUN_PACKAGES } from '../coding/harnessStdio';

const GE = { id: 'ge', lessonEntry };

export const LEVELS = ['Easy', 'Easy', 'Easy', 'Easy', 'Medium', 'Medium', 'Medium', 'Medium', 'Hard', 'Hard'];
export const PRACTICE = LEVELS.length;
export const STAGES = ['picture', 'code', 'name'];
export const LABELS = ['concept', 'result', 'guess', 'mistake'];
export const HINTS = ['idea', 'approach', 'outline'];
const text = (v, max = 2000) => typeof v === 'string' && v.trim().length > 0 && v.length <= max;
const lines = (v, max = 40) => Array.isArray(v) && v.length <= max && v.every((l) => typeof l === 'string' && l.length <= 300);
// the degree B.Com is not a link (the NLP course's 9.2 resumes are the video's exact texts; 2027-01-01)
export const NO_LINKS = /https?:|www\.|(?<!(?:^|\W|\\n)B)\.com\b/i; // \\n: a line break inside JSON.stringify
const TELUGU = /[\u0C00-\u0C7F]/;
/** The keys whose text is code or what code prints (a step's prompt and answer and the frames made from them, a cheat
 *  sheet example, a solution or starter): a course may allow some addresses there (course.codeAddresses). */
const CODE_KEYS = new Set(['prompt', 'answer', 'frames', 'revealFrames', 'code', 'python']);
/** Whether an object links out of nm7 (NO_LINKS). A course may give codeAddresses, a global regex of addresses allowed
 *  inside code only (the MLOps course: http://localhost:8000 and a service name like http://api:8000, on the student's
 *  own computer); everywhere else the rule stays the same. */
export function linksOut(obj, course) {
  const allow = course?.codeAddresses;
  if (!allow) return NO_LINKS.test(JSON.stringify(obj));
  const strip = (v, code) => {
    if (typeof v === 'string') return code ? v.replace(allow, '') : v;
    if (Array.isArray(v)) return v.map((x) => strip(x, code));
    if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, strip(x, code || CODE_KEYS.has(k))]));
    return v;
  };
  return NO_LINKS.test(JSON.stringify(strip(obj, false)));
}

/** The standard-library modules a program may import (Pyodide has them without loading anything). */
export const STDLIB = new Set(['json', 're', 'math', 'time', 'random', 'collections', 'itertools', 'functools', 'string', 'datetime', 'dataclasses', 'typing', 'statistics', 'fractions', 'textwrap', 'csv', 'io', 'hashlib', 'heapq', 'bisect', 'enum', 'abc', 'copy', 'operator', 'unicodedata', 'difflib', 'sys', 'os']);
/** The code only: text inside quotes and comments emptied (a prompt may say "import" or "from"). */
export const codeOnly = (code) => String(code || '').split('\n').map((l) => l.replace(/(["'])(?:\\.|(?!\1).)*\1/g, '$1$1').replace(/#.*$/, '')).join('\n');
/** The top-level modules a program imports ("from pdf import load_pdf" and "import json, re" give pdf, json, re). */
export function importsOf(code) {
  const out = [];
  for (const l of codeOnly(code).split('\n')) {
    const from = l.match(/^\s*from\s+([A-Za-z_][\w.]*)\s+import\b/);
    if (from) { out.push(from[1].split('.')[0]); continue; }
    const imp = l.match(/^\s*import\s+(.+)$/);
    if (imp) for (const part of imp[1].split(',')) { const m = part.trim().match(/^([A-Za-z_][\w.]*)/); if (m) out.push(m[1].split('.')[0]); }
  }
  return out;
}

/** The new words of a lesson: [{ te, en, meaning }], Telugu first, then the English term. */
export function wordsProblems(ws, where = 'words') {
  const bad = [];
  if (!Array.isArray(ws) || ws.length < 1 || ws.length > 6) return [`${where}: 1 to 6 new words`];
  ws.forEach((w, k) => {
    if (!text(w?.te, 60) || !TELUGU.test(w.te)) bad.push(`${where}[${k}].te: the word in Telugu script`);
    if (!text(w?.en, 40) || TELUGU.test(w.en)) bad.push(`${where}[${k}].en: the English term`);
    if (!text(w?.meaning, 200)) bad.push(`${where}[${k}].meaning: one plain line`);
  });
  return bad;
}

/** The intro card: a picture, an everyday example, then the name and what it means. */
export function introProblems(x) {
  const bad = [];
  if (!x || typeof x !== 'object') return ['intro: { picture, example, name, definition, usedIn }'];
  for (const k of Object.keys(x)) if (!['picture', 'example', 'name', 'definition', 'usedIn'].includes(k)) bad.push(`intro: unknown key ${k}`);
  if (!text(x.picture?.caption, 200)) bad.push('intro.picture.caption');
  if (!text(x.example, 300)) bad.push('intro.example');
  if (!text(x.name, 48)) bad.push('intro.name');
  if (!text(x.definition, 200)) bad.push('intro.definition');
  if (!text(x.usedIn, 200)) bad.push('intro.usedIn');
  return bad;
}

const okAi = (ai) => Array.isArray(ai) && ai.length > 0 && ai.every((r) => Array.isArray(r?.when) && r.when.length > 0 && r.when.every((w) => typeof w === 'string' && w.trim()) && typeof r?.say === 'string');
const okFiles = (f) => f && typeof f === 'object' && !Array.isArray(f) && Object.keys(f).length > 0
  && Object.entries(f).every(([n, t]) => /^[a-z][a-z0-9_]*\.(py|txt|csv|json|md|html)$/.test(n) && typeof t === 'string' && t.length <= 20000);

/** One Python problem (practice or assignment). ctx: { lessonId, k (1-10; 99 the assignment), kind }. */
export function programProblems(q, ctx) {
  const bad = [];
  const at = (m) => bad.push(`${q?.id || '?'}: ${m}`);
  if (!q || typeof q !== 'object') return ['not an object'];
  const known = ['id', 'display', 'kind', 'level', 'title', 'prompt', 'type', 'ai', 'files', 'packages', 'tolerance', 'tests', 'examples', 'hints', 'tutorial', 'solution', 'starter', 'mistake'];
  for (const k of Object.keys(q)) if (!known.includes(k)) at(`unknown key ${k}`);
  if (q.kind !== ctx.kind) at(`kind must be ${ctx.kind}`);
  if (ctx.kind === 'practice' && q.level !== LEVELS[ctx.k - 1]) at(`level: problem ${ctx.k} is ${LEVELS[ctx.k - 1]}`);
  if (ctx.kind === 'assignment' && !['Medium', 'Hard'].includes(q.level)) at('level: the assignment is Medium or Hard');
  if (q.type !== 'program') at('type: "program"');
  if (!text(q.title, 80)) at('title: up to 80 characters');
  if (!text(q.prompt, 1200)) at('prompt: up to 1200 characters');
  if (linksOut(q, ctx?.course)) at('no links');
  if (q.ai !== undefined && !okAi(q.ai)) at('ai: [{ when: ["word", ...], say: "the canned reply" }]');
  if (q.files !== undefined && !okFiles(q.files)) at('files: { "name.py": "the stub module", "notes.txt": "..." }');
  const pkgs = Array.isArray(q.packages) ? q.packages : [];
  if (q.packages !== undefined && !(pkgs.length > 0 && pkgs.every((x) => RUN_PACKAGES.includes(x)) && new Set(pkgs).size === pkgs.length)) at(`packages: some of ${RUN_PACKAGES.join(', ')}`);
  if (q.tolerance !== undefined && !(typeof q.tolerance === 'number' && q.tolerance > 0 && q.tolerance <= 1)) at('tolerance: a number above 0, at most 1');
  const modules = pkgs.map((x) => PACKAGE_MODULES[x] || x);
  const tests = Array.isArray(q.tests) ? q.tests : [];
  if (tests.length < 5 || !tests.every((t) => typeof t?.in === 'string' && typeof t?.out === 'string')) at('tests: at least 5 { in, out } (3 examples and hidden ones)');
  for (const [k, t] of tests.entries()) {
    for (const key of Object.keys(t || {})) if (!['in', 'out', 'ai', 'files'].includes(key)) at(`tests[${k}]: unknown key ${key}`);
    if (t?.ai !== undefined && !okAi(t.ai)) at(`tests[${k}].ai: [{ when, say }]`);
    if (t?.files !== undefined && !okFiles(t.files)) at(`tests[${k}].files: { "name.py": "..." }`);
  }
  if (new Set(tests.map((t) => JSON.stringify([t?.in, t?.ai || null, t?.files || null]))).size !== tests.length) at('tests: no two the same');
  if (!Array.isArray(q.examples) || q.examples.length !== 3) at('examples: exactly 3');
  else {
    const idx = q.examples.map((e) => e?.test);
    if (!idx.every((i) => Number.isInteger(i) && i >= 0 && i < tests.length) || new Set(idx).size !== 3) at('examples: { test: index of a test, why }, 3 different tests');
    if (!q.examples.every((e) => text(e?.why, 300))) at('examples: each has why');
  }
  if (!q.hints || Object.keys(q.hints).length !== 3 || !HINTS.every((h) => text(q.hints[h], 400))) at('hints: { idea, approach, outline }');
  if (!q.tutorial || !Array.isArray(q.tutorial.steps) || q.tutorial.steps.length < 2 || q.tutorial.steps.length > 6 || !q.tutorial.steps.every((x) => text(x, 400)) || !text(q.tutorial.why, 600)) at('tutorial: { steps: 2 to 6, why }');
  if (q.mistake !== undefined && !(text(q.mistake?.text, 300) && text(q.mistake?.why, 300))) at('mistake: { text, why }');
  if (!text(q.solution?.python, 4000) || Object.keys(q.solution || {}).some((l) => l !== 'python')) at('solution: { python }');
  if (typeof q.starter?.python !== 'string') at('starter.python');
  // only the standard library and the problem's (or a test's) own stub modules
  const mods = new Set([q.files, ...tests.map((t) => t?.files)].flatMap((f) => Object.keys(f || {})).filter((n) => n.endsWith('.py')).map((n) => n.slice(0, -3)));
  const stubs = [q.files, ...tests.map((t) => t?.files)].flatMap((f) => Object.entries(f || {})).filter(([n]) => n.endsWith('.py'));
  for (const [where, code] of [['solution', q.solution?.python], ['starter', q.starter?.python], ...stubs]) {
    if (typeof code !== 'string') continue;
    const odd = importsOf(code).filter((m) => !STDLIB.has(m) && !mods.has(m) && !modules.includes(m));
    if (odd.length) at(`${where}: imports ${odd.join(', ')}; only the standard library and the problem's stub files (no LangChain, Streamlit, transformers, FastAPI or other installs)`);
  }
  return bad;
}

/** A finished lesson's course file: { lesson, finished, intro, questions } with 10 problems and 1 assignment. */
export function courseFileProblems(file, lessonId, course = GE) {
  const bad = [];
  const entry = course.lessonEntry(lessonId);
  if (!entry) return [`${lessonId}: not in order.json`];
  if (file?.lesson !== lessonId) bad.push(`lesson must be "${lessonId}"`);
  for (const k of Object.keys(file || {})) if (!['_note', 'lesson', 'finished', 'intro', 'questions'].includes(k)) bad.push(`unknown key ${k}`);
  bad.push(...introProblems(file?.intro));
  const qs = Array.isArray(file?.questions) ? file.questions : [];
  const practice = qs.filter((q) => q?.kind === 'practice');
  const assignment = qs.filter((q) => q?.kind === 'assignment');
  if (new Set(qs.map((q) => q?.id)).size !== qs.length) bad.push('questions: ids are unique');
  if (practice.length !== PRACTICE) bad.push(`questions: exactly ${PRACTICE} practice problems (now ${practice.length})`);
  if (assignment.length !== 1 || qs[qs.length - 1]?.kind !== 'assignment') bad.push('questions: exactly 1 assignment, last');
  const idRe = new RegExp(`^${lessonId}-q\\d+$`);
  practice.forEach((q, i) => {
    if (q?.id !== `${lessonId}-q${i + 1}`) bad.push(`${q?.id}: the id is ${lessonId}-q${i + 1}`);
    if (q?.display !== `${entry.display}.${i + 1}`) bad.push(`${q?.id}: display is ${entry.display}.${i + 1}`);
    bad.push(...programProblems(q, { lessonId, k: i + 1, kind: 'practice', course }));
  });
  assignment.forEach((q) => {
    if (!idRe.test(q?.id || '')) bad.push(`${q?.id}: the id is ${lessonId}-q<n>`);
    if (q?.display !== `Assignment ${entry.display}`) bad.push(`${q?.id}: display is "Assignment ${entry.display}"`);
    bad.push(...programProblems(q, { lessonId, k: 99, kind: 'assignment', course }));
  });
  const prompts = qs.map((q) => String(q?.prompt || '').trim().toLowerCase());
  if (new Set(prompts).size !== prompts.length) bad.push('questions: no two with the same task');
  return bad;
}

/** A step's graph (lib/gecourse/frames.js: the code on the left, the graph on the right): { kind: bars | line, title,
 *  labels (2 to 12), series (1 to 3, one number per label), line?: { name, value } }. */
export function chartProblems(c, where = 'chart') {
  const bad = [];
  if (!c || typeof c !== 'object') return [`${where}: { kind, title, labels, series }`];
  for (const k of Object.keys(c)) if (!['kind', 'title', 'labels', 'series', 'line'].includes(k)) bad.push(`${where}: unknown key ${k}`);
  if (!['bars', 'line'].includes(c.kind)) bad.push(`${where}.kind: bars or line`);
  if (!text(c.title, 80)) bad.push(`${where}.title: up to 80 characters`);
  const labels = Array.isArray(c.labels) ? c.labels : [];
  if (labels.length < 2 || labels.length > 12 || !labels.every((l) => text(l, 24))) bad.push(`${where}.labels: 2 to 12 short labels`);
  const series = Array.isArray(c.series) ? c.series : [];
  if (series.length < 1 || series.length > 3) bad.push(`${where}.series: 1 to 3`);
  for (const [j, x] of series.entries()) {
    if (!text(x?.name, 40)) bad.push(`${where}.series[${j}].name`);
    if (!Array.isArray(x?.values) || x.values.length !== labels.length || !x.values.every((v) => typeof v === 'number' && Number.isFinite(v))) bad.push(`${where}.series[${j}].values: one number per label`);
  }
  if (c.line !== undefined && !(text(c.line?.name, 40) && typeof c.line?.value === 'number' && Number.isFinite(c.line.value))) bad.push(`${where}.line: { name, value }`);
  return bad;
}

/** A finished lesson's step-through: 4 to 7 steps (picture, code, name), one guess, one common mistake, the new
 *  words, every step's code and output, and frames that are what lib/gecourse/frames.js gives. */
export function stepsProblems(lesson, lessonId, course = GE) {
  const bad = [];
  const entry = course.lessonEntry(lessonId);
  if (lesson?.id !== lessonId) bad.push(`id must be ${lessonId}`);
  if (lesson?.course !== course.id) bad.push(`course: ${course.id}`);
  if (lesson?.title !== entry?.title) bad.push(`title: "${entry?.title}" (as order.json)`);
  if (!text(lesson?.goal, 240)) bad.push('goal: one line');
  bad.push(...(course.wordsProblems || wordsProblems)(lesson?.words)); // a course may keep its own words rule (MLOps: English only)
  const steps = lesson?.steps || [];
  if (steps.length < 4 || steps.length > 7) bad.push(`steps: 4 to 7 (now ${steps.length})`);
  const stages = steps.map((s) => s.stage);
  if (!stages.every((s) => STAGES.includes(s))) bad.push(`steps: every step has stage (${STAGES.join(', ')})`);
  else if (stages.some((s, k) => k > 0 && STAGES.indexOf(s) < STAGES.indexOf(stages[k - 1]))) bad.push('steps: stages go picture, code, name');
  if (stages[stages.length - 1] !== 'name') bad.push('steps: the last step is the name step');
  for (const [k, s] of steps.entries()) {
    if (!LABELS.includes(s.label)) bad.push(`steps[${k}].label`);
    if (!text(s.title, 80) || !text(s.text, 700)) bad.push(`steps[${k}]: title and text`);
    if (!lines(s.prompt) || !lines(s.answer)) bad.push(`steps[${k}]: prompt (the code) and answer (what it prints), one line each`);
    if (s.program !== undefined && s.program !== true) bad.push(`steps[${k}].program: true or left out`);
    if (s.newLine !== undefined && s.newLine !== null && !(Number.isInteger(s.newLine) && s.newLine >= 0 && s.newLine < (s.prompt || []).length)) bad.push(`steps[${k}].newLine: a line of the code`);
    if (s.label === 'guess') {
      const g = s.guess;
      if (!g || !text(g.question, 200) || !Array.isArray(g.options) || g.options.length < 2 || g.options.length > 4 || !Number.isInteger(g.answer) || !text(g.explain, 300)) bad.push(`steps[${k}].guess: { question, options, answer, explain }`);
    }
    if (s.chart !== undefined) bad.push(...chartProblems(s.chart, `steps[${k}].chart`));
    const want = framesOf(s);
    if (JSON.stringify(s.frames) !== JSON.stringify(want.frames) || JSON.stringify(s.revealFrames) !== JSON.stringify(want.revealFrames)) bad.push(`steps[${k}]: frames are not what the code and output give (run node scripts/${course.id}-steps.mjs)`);
  }
  if (steps.filter((s) => s.label === 'guess').length !== 1) bad.push('steps: exactly one guess');
  if (steps.filter((s) => s.label === 'mistake').length !== 1) bad.push('steps: exactly one common mistake');
  if (!Array.isArray(lesson?.keyPoints) || lesson.keyPoints.length < 3 || lesson.keyPoints.length > 6) bad.push('keyPoints: 3 to 6');
  if (!Array.isArray(lesson?.recap) || lesson.recap.length < 2 || lesson.recap.length > 4) bad.push('recap: 2 to 4 lines');
  if (linksOut(lesson, course)) bad.push('no links out of nm7');
  return bad;
}

/** A finished lesson's extras: a one-page cheat sheet (key points, 1 to 5 Python examples, common mistakes) and 5 MCQs. */
export function extrasProblems(x, lessonId, course = null) {
  const bad = [];
  if (!x) return ['extras: missing'];
  for (const k of Object.keys(x)) if (!['_note', 'lesson', 'cheatSheet', 'quiz'].includes(k)) bad.push(`extras: unknown key ${k}`);
  if (x.lesson !== lessonId) bad.push(`lesson must be "${lessonId}"`);
  const c = x.cheatSheet;
  if (!c) bad.push('cheatSheet: missing');
  else {
    if (!Array.isArray(c.keyPoints) || c.keyPoints.length < 3 || c.keyPoints.length > 6) bad.push('cheatSheet.keyPoints: 3 to 6');
    if (!Array.isArray(c.syntax) || c.syntax.length < 1 || c.syntax.length > 5) bad.push('cheatSheet.syntax: 1 to 5 Python examples');
    for (const s of c.syntax || []) if (!text(s.code, 1200) || !text(s.note, 300) || s.langs !== undefined) bad.push('cheatSheet.syntax: { code (Python), note }');
    if (!Array.isArray(c.mistakes) || c.mistakes.length < 1 || c.mistakes.length > 3 || !c.mistakes.every((m) => text(m?.mistake, 300) && text(m?.fix, 300))) bad.push('cheatSheet.mistakes: 1 to 3 { mistake, fix }');
  }
  const q = x.quiz;
  if (!Array.isArray(q) || q.length !== 5) bad.push('quiz: exactly 5 questions');
  (q || []).forEach((it, k) => {
    if (!text(it?.q, 400)) bad.push(`quiz[${k}].q`);
    const low = (it?.options || []).map((o) => String(o).trim().toLowerCase());
    if (!Array.isArray(it?.options) || it.options.length < 3 || it.options.length > 4 || new Set(low).size !== low.length) bad.push(`quiz[${k}].options: 3 or 4, all different (capitals ignored)`);
    if (!Number.isInteger(it?.answer) || it.answer < 0 || it.answer >= (it?.options?.length || 0)) bad.push(`quiz[${k}].answer`);
    if (!text(it?.explain, 400)) bad.push(`quiz[${k}].explain`);
  });
  if (Array.isArray(q) && q.length === 5 && new Set(q.map((it) => it.answer)).size < 2) bad.push('quiz: mix up where the right answer sits');
  if (linksOut(x, course)) bad.push('no links out of nm7');
  return bad;
}
