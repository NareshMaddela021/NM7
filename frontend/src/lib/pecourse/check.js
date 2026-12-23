// Prompt engineering course (slug pe): the rules every written piece keeps (content/courses/pe/WRITING.md). A
// finished lesson has a step-through (content/courses/pe/lessons/<id>.json), extras (cheat sheet and 5 MCQs,
// content/courses/pe/extras/<id>.json) and a course file (content/pecourse/lessons/<id>.json: the intro card, 10 prompt
// challenges and 1 assignment). content.test.js runs these on every finished lesson.
import { PASS, scorePrompt, words, meets } from '../promptChallenges/scoring';
import { framesOf } from './frames';
import { lessonEntry, CHAPTERS } from './order';

export const LEVELS = ['Easy', 'Easy', 'Easy', 'Easy', 'Medium', 'Medium', 'Medium', 'Medium', 'Hard', 'Hard'];
export const PRACTICE = LEVELS.length;
export const STAGES = ['picture', 'prompt', 'name'];
export const LABELS = ['concept', 'result', 'guess', 'mistake'];
export const GENERIC = 'Please help me with this task and do a good job.';
const text = (v, max = 2000) => typeof v === 'string' && v.trim().length > 0 && v.length <= max;
const lines = (v, max = 40) => Array.isArray(v) && v.length <= max && v.every((l) => typeof l === 'string' && l.length <= 300);
const NO_LINKS = /https?:|www\.|\.com\b/i;
const TELUGU = /[\u0C00-\u0C7F]/;
/** Chapter 7 (Prompts in Python) has Python problems with a stub ask_ai(); every other chapter has prompt challenges. */
export const PYTHON_CHAPTER = 7;

const ORDER_IDS = () => CHAPTERS.flatMap((c) => c.lessons.map((l) => l.id));
const before = (lessonId, from) => { const o = ORDER_IDS(); return o.indexOf(lessonId) < o.indexOf(from); };

/**
 * Nothing before its lesson: an idea a prompt challenge leans on (its model prompt or a checklist item) is taught by
 * then. Each rule: the lesson that teaches it, and how it shows in a prompt.
 */
export const TEACHES = [
  { lesson: 'pe-2-4', what: 'tags around the data (<email> ... </email>)', re: /<\/?[a-z][a-z_ -]*>/i },
  { lesson: 'pe-3-2', what: 'examples in the prompt (few-shot)', re: /\b(example|examples|few-shot)\s*\d*\s*:/i },
  { lesson: 'pe-4-1', what: 'asking for step-by-step thinking', re: /\bstep by step\b|\bstep-by-step\b/i },
  { lesson: 'pe-5-1', what: 'JSON output', re: /\bjson\b/i },
  { lesson: 'pe-5-2', what: 'a schema (keys, types, null if missing)', re: /\bschema\b|\bnull if\b/i },
  { lesson: 'pe-6-1', what: 'a system message', re: /\bsystem (message|prompt)\b/i },
];
/** The ideas a text uses before the lesson that teaches them (empty: all fine). */
export function earlyIdeas(lessonId, s) {
  return TEACHES.filter((t) => before(lessonId, t.lesson) && t.re.test(String(s || ''))).map((t) => `${t.what} (taught in ${t.lesson.replace(/^pe-(\d+)-(\d+)$/, '$1.$2')})`);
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

/** One checklist item: { id, text, hint, concepts: [[synonym, ...], ...] }. */
function mustHaveProblems(m, at) {
  if (!m || !/^[a-z][a-z0-9-]{1,30}$/.test(m.id || '')) at('mustHaves: each has a short id (a-z, 0-9, -)');
  if (!text(m?.text, 90)) at(`mustHaves ${m?.id}: text (what the student sees as met or missed)`);
  if (!text(m?.hint, 200)) at(`mustHaves ${m?.id}: hint (what to add, without the whole answer)`);
  const c = m?.concepts;
  if (!Array.isArray(c) || !c.length || !c.every((g) => Array.isArray(g) && g.length && g.every((x) => text(x, 60)))) at(`mustHaves ${m?.id}: concepts, a list of synonym groups`);
}

/** One prompt challenge (practice or assignment). ctx: { lessonId, k (1-5; 99 the assignment), kind }. */
export function challengeProblems(q, ctx) {
  const bad = [];
  const at = (s) => bad.push(`${q?.id || '?'}: ${s}`);
  if (!q || typeof q !== 'object') return ['not an object'];
  const known = ['id', 'display', 'kind', 'level', 'title', 'prompt', 'type', 'output', 'samples', 'examples', 'mustHaves', 'hints', 'tutorial', 'reference', 'refTokens', 'mistake', 'starter'];
  for (const k of Object.keys(q)) if (!known.includes(k)) at(`unknown key ${k}`);
  if (q.kind !== ctx.kind) at(`kind must be ${ctx.kind}`);
  if (q.type !== 'prompt') at('type: "prompt"');
  if (ctx.kind === 'practice' && q.level !== LEVELS[ctx.k - 1]) at(`level: challenge ${ctx.k} is ${LEVELS[ctx.k - 1]}`);
  if (ctx.kind === 'assignment' && !['Medium', 'Hard'].includes(q.level)) at('level: an assignment is Medium or Hard');
  if (!text(q.title, 60)) at('title: short and plain');
  if (!text(q.prompt, 700)) at('prompt: the task in 1 to 4 sentences');
  if (!text(q.output, 300)) at('output: what a good answer looks like, in words');
  if (!Array.isArray(q.samples) || q.samples.length !== 2 || !q.samples.every((s) => text(s, 1500))) at('samples: exactly 2 inputs the prompt will be used with');
  if (!Array.isArray(q.examples) || q.examples.length !== 3 || !q.examples.every((e) => text(e?.input, 1500) && text(e?.answer, 1500) && text(e?.explain, 400))) at('examples: exactly 3 { input, answer, explain }');
  const m = q.mustHaves;
  if (!Array.isArray(m) || m.length !== 5) at('mustHaves: exactly 5');
  else {
    m.forEach((x) => mustHaveProblems(x, at));
    if (new Set(m.map((x) => x?.id)).size !== m.length) at('mustHaves: ids are unique');
  }
  if (!Array.isArray(q.hints) || q.hints.length !== 3 || !q.hints.every((h) => text(h, 300))) at('hints: exactly 3, opened one at a time');
  if (!Array.isArray(q.tutorial?.steps) || q.tutorial.steps.length < 2 || q.tutorial.steps.length > 6 || !q.tutorial.steps.every((s) => text(s, 300))) at('tutorial.steps: 2 to 6');
  if (!text(q.tutorial?.why, 400)) at('tutorial.why: why the model prompt works');
  if (!text(q.reference, 1500)) at('reference: the model prompt');
  if (!Number.isInteger(q.refTokens) || q.refTokens < 1) at('refTokens: run node scripts/pe-steps.mjs');
  if (q.mistake !== undefined && !text(q.mistake, 300)) at('mistake: one line');
  if (Array.isArray(m) && m.length === 5 && text(q.reference)) {
    const ref = scorePrompt(q, q.reference, q.refTokens);
    if (ref.score < PASS) at(`reference: scores ${ref.score}; it must score ${PASS} or more (missed: ${ref.missed.map((x) => x.id).join(', ') || 'none'})`);
    const stems = words(GENERIC);
    const generic = m.filter((x) => x && Array.isArray(x.concepts) && meets(stems, x)).map((x) => x.id);
    if (generic.length) at(`mustHaves ${generic.join(', ')}: a generic prompt ("${GENERIC}") meets it`);
    if (q.starter !== undefined) {
      if (typeof q.starter !== 'string') at('starter: a weak prompt to improve, or left out');
      else if (scorePrompt(q, q.starter, Math.max(1, Math.ceil(q.starter.length / 4))).score >= PASS) at('starter: must not pass already');
    }
  }
  if (NO_LINKS.test(JSON.stringify(q))) at('no links out of nm7');
  const used = earlyIdeas(ctx.lessonId, [q.reference, ...(m || []).flatMap((x) => [x?.text, x?.hint])].join('\n'));
  if (used.length) at(`uses what comes later: ${used.join('; ')}`);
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

/** A finished lesson's course file: { lesson, finished, intro, questions } with 10 challenges and 1 assignment. */
export function courseFileProblems(file, lessonId) {
  const bad = [];
  const entry = lessonEntry(lessonId);
  if (!entry) return [`${lessonId}: not in order.json`];
  if (file?.lesson !== lessonId) bad.push(`lesson must be "${lessonId}"`);
  for (const k of Object.keys(file || {})) if (!['_note', 'lesson', 'finished', 'intro', 'questions'].includes(k)) bad.push(`unknown key ${k}`);
  bad.push(...introProblems(file?.intro));
  if (entry.chapter === PYTHON_CHAPTER) return [...bad, 'Chapter 7 (Python with ask_ai) is checked by its own rules, added with that chapter'];
  const qs = Array.isArray(file?.questions) ? file.questions : [];
  const practice = qs.filter((q) => q?.kind === 'practice');
  const assignment = qs.filter((q) => q?.kind === 'assignment');
  if (new Set(qs.map((q) => q?.id)).size !== qs.length) bad.push('questions: ids are unique');
  if (practice.length !== PRACTICE) bad.push(`questions: exactly ${PRACTICE} prompt challenges (now ${practice.length})`);
  if (assignment.length !== 1 || qs[qs.length - 1]?.kind !== 'assignment') bad.push('questions: exactly 1 assignment, last');
  const idRe = new RegExp(`^${lessonId}-q\\d+$`);
  practice.forEach((q, i) => {
    if (!idRe.test(q?.id || '')) bad.push(`${q?.id}: the id is ${lessonId}-q<n>`);
    if (q?.display !== `${entry.display}.${i + 1}`) bad.push(`${q?.id}: display is ${entry.display}.${i + 1}`);
    bad.push(...challengeProblems(q, { lessonId, k: i + 1, kind: 'practice' }));
  });
  assignment.forEach((q) => {
    if (!idRe.test(q?.id || '')) bad.push(`${q?.id}: the id is ${lessonId}-q<n>`);
    if (q?.display !== `Assignment ${entry.display}`) bad.push(`${q?.id}: display is "Assignment ${entry.display}"`);
    bad.push(...challengeProblems(q, { lessonId, k: 99, kind: 'assignment' }));
  });
  const prompts = qs.map((q) => String(q?.prompt || '').trim().toLowerCase());
  if (new Set(prompts).size !== prompts.length) bad.push('questions: no two with the same task');
  return bad;
}

/** A finished lesson's step-through: 4 to 7 steps (picture, prompt, name), one guess, one common mistake, the new
 *  words, every step's prompt and sample answer, and frames that are what lib/pecourse/frames.js gives. */
export function stepsProblems(lesson, lessonId) {
  const bad = [];
  const entry = lessonEntry(lessonId);
  if (lesson?.id !== lessonId) bad.push(`id must be ${lessonId}`);
  if (lesson?.course !== 'pe') bad.push('course: pe');
  if (lesson?.title !== entry?.title) bad.push(`title: "${entry?.title}" (as order.json)`);
  if (!text(lesson?.goal, 240)) bad.push('goal: one line');
  bad.push(...wordsProblems(lesson?.words));
  const steps = lesson?.steps || [];
  if (steps.length < 4 || steps.length > 7) bad.push(`steps: 4 to 7 (now ${steps.length})`);
  const stages = steps.map((s) => s.stage);
  if (!stages.every((s) => STAGES.includes(s))) bad.push(`steps: every step has stage (${STAGES.join(', ')})`);
  else if (stages.some((s, k) => k > 0 && STAGES.indexOf(s) < STAGES.indexOf(stages[k - 1]))) bad.push('steps: stages go picture, prompt, name');
  if (stages[stages.length - 1] !== 'name') bad.push('steps: the last step is the name step');
  for (const [k, s] of steps.entries()) {
    if (!LABELS.includes(s.label)) bad.push(`steps[${k}].label`);
    if (!text(s.title, 80) || !text(s.text, 700)) bad.push(`steps[${k}]: title and text`);
    if (!lines(s.prompt) || !lines(s.answer)) bad.push(`steps[${k}]: prompt and answer, one line each`);
    if (s.newLine !== undefined && s.newLine !== null && !(Number.isInteger(s.newLine) && s.newLine >= 0 && s.newLine < (s.prompt || []).length)) bad.push(`steps[${k}].newLine: a line of the prompt`);
    if (s.label === 'guess') {
      const g = s.guess;
      if (!g || !text(g.question, 200) || !Array.isArray(g.options) || g.options.length < 2 || g.options.length > 4 || !Number.isInteger(g.answer) || !text(g.explain, 300)) bad.push(`steps[${k}].guess: { question, options, answer, explain }`);
    }
    const want = framesOf(s);
    if (JSON.stringify(s.frames) !== JSON.stringify(want.frames) || JSON.stringify(s.revealFrames) !== JSON.stringify(want.revealFrames)) bad.push(`steps[${k}]: frames are not what the prompt and answer give (run node scripts/pe-steps.mjs)`);
  }
  if (steps.filter((s) => s.label === 'guess').length !== 1) bad.push('steps: exactly one guess');
  if (steps.filter((s) => s.label === 'mistake').length !== 1) bad.push('steps: exactly one common mistake');
  if (!Array.isArray(lesson?.keyPoints) || lesson.keyPoints.length < 3 || lesson.keyPoints.length > 6) bad.push('keyPoints: 3 to 6');
  if (!Array.isArray(lesson?.recap) || lesson.recap.length < 2 || lesson.recap.length > 4) bad.push('recap: 2 to 4 lines');
  const used = earlyIdeas(lessonId, steps.flatMap((s) => s.prompt || []).join('\n'));
  if (used.length) bad.push(`steps: a prompt uses what comes later: ${used.join('; ')}`);
  if (NO_LINKS.test(JSON.stringify(lesson))) bad.push('no links out of nm7');
  return bad;
}

/** A finished lesson's extras: a one-page cheat sheet (key points, 1 to 5 example prompts, common mistakes) and 5 MCQs. */
export function extrasProblems(x, lessonId) {
  const bad = [];
  if (!x) return ['extras: missing'];
  for (const k of Object.keys(x)) if (!['_note', 'lesson', 'cheatSheet', 'quiz'].includes(k)) bad.push(`extras: unknown key ${k}`);
  if (x.lesson !== lessonId) bad.push(`lesson must be "${lessonId}"`);
  const c = x.cheatSheet;
  if (!c) bad.push('cheatSheet: missing');
  else {
    if (!Array.isArray(c.keyPoints) || c.keyPoints.length < 3 || c.keyPoints.length > 6) bad.push('cheatSheet.keyPoints: 3 to 6');
    if (!Array.isArray(c.syntax) || c.syntax.length < 1 || c.syntax.length > 5) bad.push('cheatSheet.syntax: 1 to 5 example prompts');
    for (const s of c.syntax || []) if (!text(s.code, 800) || !text(s.note, 300) || s.langs !== undefined) bad.push('cheatSheet.syntax: { code (a prompt), note }');
    if (!Array.isArray(c.mistakes) || c.mistakes.length < 1 || c.mistakes.length > 3 || !c.mistakes.every((m) => text(m?.mistake, 300) && text(m?.fix, 300))) bad.push('cheatSheet.mistakes: 1 to 3 { mistake, fix }');
    const used = earlyIdeas(lessonId, (c.syntax || []).map((s) => s.code).join('\n'));
    if (used.length) bad.push(`cheatSheet.syntax: uses what comes later: ${used.join('; ')}`);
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
  if (NO_LINKS.test(JSON.stringify(x))) bad.push('no links out of nm7');
  return bad;
}
