// AI product management course (slug pm): the rules every written piece keeps (content/courses/pm/WRITING.md). The
// course is built like the Prompt engineering course and reuses its rules (lib/pecourse/check.js) where they are the
// same. A finished lesson has a step-through (content/courses/pm/lessons/<id>.json), extras (cheat sheet and 5 MCQs,
// content/courses/pm/extras/<id>.json) and a course file (content/pmcourse/lessons/<id>.json: the intro card, 10
// practice tasks and 1 assignment). Every practice item is scored like a prompt challenge (a 5-item checklist and the
// token score, 90 passes) and says what the student writes: "answerKind": "prompt" (a prompt, as in the Prompt
// engineering course) or "written" (a short piece of PM writing: a problem statement, a spec section, a metric choice,
// a rollout plan...). There is no code anywhere. content.test.js runs these on every finished lesson.
import { challengeProblems, extrasProblems as peExtrasProblems, introProblems, wordsProblems, LEVELS, GENERIC } from '../pecourse/check';
import { framesOf, PM_VIEWS } from '../pecourse/frames';
import { lessonEntry, CHAPTERS } from './order';

export { LEVELS, GENERIC, wordsProblems };
export const PRACTICE = LEVELS.length;
/** What a practice item asks the student to write. */
export const ANSWER_KINDS = ['prompt', 'written'];
/** A step's stage: a picture of the idea, the document drafted line by line, then the name. */
export const STAGES = ['picture', 'draft', 'name'];
export const LABELS = ['concept', 'result', 'guess', 'mistake'];
/** The Understand step-through's two views (PM_VIEWS, lib/pecourse/frames.js): the document growing line by line, and
 *  what it leads to. A step may name its own ("views": { "left": "Your problem statement", "right": "What the team hears" }). */
export { PM_VIEWS };
const text = (v, max = 2000) => typeof v === 'string' && v.trim().length > 0 && v.length <= max;
const lines = (v, max = 40) => Array.isArray(v) && v.length <= max && v.every((l) => typeof l === 'string' && l.length <= 300);
const NO_LINKS = /https?:|www\.|\.com\b/i;

const ORDER_IDS = () => CHAPTERS.flatMap((c) => c.lessons.map((l) => l.id));
const before = (lessonId, from) => { const o = ORDER_IDS(); return o.indexOf(lessonId) < o.indexOf(from); };
const shown = (id) => id.replace(/^pm-(\d+)-(\d+)$/, '$1.$2');

/**
 * Nothing before its lesson: an idea a practice item leans on (its model answer or a checklist item) is taught by then.
 * Each rule: the lesson that teaches it, and how it shows in an answer. Add a rule when a lesson brings a new named idea.
 */
export const TEACHES = [
  { lesson: 'pm-5-1', what: 'a test set', re: /\btest sets?\b/i },
  { lesson: 'pm-5-3', what: 'an A/B test', re: /\bA\/B\b/i },
  { lesson: 'pm-6-1', what: 'a north star metric', re: /\bnorth star\b/i },
  { lesson: 'pm-6-1', what: 'retention', re: /\bretention\b/i },
  { lesson: 'pm-6-3', what: 'SQL', re: /\bselect\b[^.]*\bfrom\b|\bSQL\b/i },
  { lesson: 'pm-7-1', what: 'bias', re: /\bbias(ed)?\b/i },
  { lesson: 'pm-7-2', what: "India's DPDP Act", re: /\bDPDP\b/ },
  { lesson: 'pm-7-3', what: 'prompt injection', re: /\binjections?\b/i },
  { lesson: 'pm-7-3', what: 'red-teaming', re: /\bred[- ]?team/i },
  { lesson: 'pm-8-1', what: 'a pilot', re: /\bpilots?\b/i },
  { lesson: 'pm-8-1', what: 'a rollout in stages', re: /\broll ?outs?\b/i },
  { lesson: 'pm-8-1', what: 'a rollback plan', re: /\broll ?backs?\b|\brolled back\b/i },
  { lesson: 'pm-8-2', what: 'a free limit', re: /\bfree limits?\b/i },
  { lesson: 'pm-8-2', what: 'a margin', re: /\bmargins?\b/i },
];
/** The ideas a text uses before the lesson that teaches them (empty: all fine). */
export function earlyIdeas(lessonId, s) {
  return TEACHES.filter((t) => before(lessonId, t.lesson) && t.re.test(String(s || ''))).map((t) => `${t.what} (taught in ${shown(t.lesson)})`);
}

/** A finished lesson's extras: a one-page cheat sheet (key points, 1 to 5 example answers, common mistakes) and 5 MCQs. */
export const extrasProblems = (x, lessonId) => peExtrasProblems(x, lessonId, earlyIdeas);

/** A finished lesson's course file: { lesson, finished, intro, questions } with 10 practice tasks and 1 assignment. */
export function courseFileProblems(file, lessonId) {
  const bad = [];
  const entry = lessonEntry(lessonId);
  if (!entry) return [`${lessonId}: not in order.json`];
  if (file?.lesson !== lessonId) bad.push(`lesson must be "${lessonId}"`);
  for (const k of Object.keys(file || {})) if (!['_note', 'lesson', 'finished', 'intro', 'questions'].includes(k)) bad.push(`unknown key ${k}`);
  bad.push(...introProblems(file?.intro));
  const qs = Array.isArray(file?.questions) ? file.questions : [];
  const practice = qs.filter((q) => q?.kind === 'practice');
  const assignment = qs.filter((q) => q?.kind === 'assignment');
  const ctx = { lessonId, early: earlyIdeas, answerKinds: ANSWER_KINDS };
  if (new Set(qs.map((q) => q?.id)).size !== qs.length) bad.push('questions: ids are unique');
  if (practice.length !== PRACTICE) bad.push(`questions: exactly ${PRACTICE} practice tasks (now ${practice.length})`);
  if (assignment.length !== 1 || qs[qs.length - 1]?.kind !== 'assignment') bad.push('questions: exactly 1 assignment, last');
  const idRe = new RegExp(`^${lessonId}-q\\d+$`);
  practice.forEach((q, i) => {
    if (!idRe.test(q?.id || '')) bad.push(`${q?.id}: the id is ${lessonId}-q<n>`);
    if (q?.display !== `${entry.display}.${i + 1}`) bad.push(`${q?.id}: display is ${entry.display}.${i + 1}`);
    bad.push(...challengeProblems(q, { ...ctx, k: i + 1, kind: 'practice' }));
  });
  assignment.forEach((q) => {
    if (!idRe.test(q?.id || '')) bad.push(`${q?.id}: the id is ${lessonId}-q<n>`);
    if (q?.display !== `Assignment ${entry.display}`) bad.push(`${q?.id}: display is "Assignment ${entry.display}"`);
    bad.push(...challengeProblems(q, { ...ctx, k: 99, kind: 'assignment' }));
  });
  const tasks = qs.map((q) => String(q?.prompt || '').trim().toLowerCase());
  if (new Set(tasks).size !== tasks.length) bad.push('questions: no two with the same task');
  return bad;
}

/** A finished lesson's step-through: 4 to 7 steps (picture, draft, name), one guess, one common mistake, the new words,
 *  every step's document lines and what they lead to, and frames that are what lib/pecourse/frames.js gives with
 *  PM_VIEWS. No code and no token count. */
export function stepsProblems(lesson, lessonId) {
  const bad = [];
  const entry = lessonEntry(lessonId);
  if (lesson?.id !== lessonId) bad.push(`id must be ${lessonId}`);
  if (lesson?.course !== 'pm') bad.push('course: pm');
  if (lesson?.title !== entry?.title) bad.push(`title: "${entry?.title}" (as order.json)`);
  if (!text(lesson?.goal, 240)) bad.push('goal: one line');
  bad.push(...wordsProblems(lesson?.words));
  const steps = lesson?.steps || [];
  if (steps.length < 4 || steps.length > 7) bad.push(`steps: 4 to 7 (now ${steps.length})`);
  const stages = steps.map((s) => s.stage);
  if (!stages.every((s) => STAGES.includes(s))) bad.push(`steps: every step has stage (${STAGES.join(', ')})`);
  else if (stages.some((s, k) => k > 0 && STAGES.indexOf(s) < STAGES.indexOf(stages[k - 1]))) bad.push('steps: stages go picture, draft, name');
  if (stages[stages.length - 1] !== 'name') bad.push('steps: the last step is the name step');
  for (const [k, s] of steps.entries()) {
    if (!LABELS.includes(s.label)) bad.push(`steps[${k}].label`);
    if (!text(s.title, 80) || !text(s.text, 700)) bad.push(`steps[${k}]: title and text`);
    if (!lines(s.prompt) || !lines(s.answer)) bad.push(`steps[${k}]: prompt (the document) and answer (what it leads to), one line each`);
    if (s.program !== undefined || s.tokens !== undefined) bad.push(`steps[${k}]: no program and no token count in this course`);
    if (s.views !== undefined && !(text(s.views?.left, 40) && text(s.views?.right, 40) && Object.keys(s.views).length === 2)) bad.push(`steps[${k}].views: { left, right }, short names`);
    if (s.newLine !== undefined && s.newLine !== null && !(Number.isInteger(s.newLine) && s.newLine >= 0 && s.newLine < (s.prompt || []).length)) bad.push(`steps[${k}].newLine: a line of the document`);
    if (s.label === 'guess') {
      const g = s.guess;
      if (!g || !text(g.question, 200) || !Array.isArray(g.options) || g.options.length < 2 || g.options.length > 4 || !Number.isInteger(g.answer) || !text(g.explain, 300)) bad.push(`steps[${k}].guess: { question, options, answer, explain }`);
    }
    const want = framesOf(s, PM_VIEWS);
    if (JSON.stringify(s.frames) !== JSON.stringify(want.frames) || JSON.stringify(s.revealFrames) !== JSON.stringify(want.revealFrames)) bad.push(`steps[${k}]: frames are not what the document and answer give (run node scripts/pe-steps.mjs --course pm)`);
  }
  if (steps.filter((s) => s.label === 'guess').length !== 1) bad.push('steps: exactly one guess');
  if (steps.filter((s) => s.label === 'mistake').length !== 1) bad.push('steps: exactly one common mistake');
  if (!Array.isArray(lesson?.keyPoints) || lesson.keyPoints.length < 3 || lesson.keyPoints.length > 6) bad.push('keyPoints: 3 to 6');
  if (!Array.isArray(lesson?.recap) || lesson.recap.length < 2 || lesson.recap.length > 4) bad.push('recap: 2 to 4 lines');
  const used = earlyIdeas(lessonId, steps.flatMap((s) => s.prompt || []).join('\n'));
  if (used.length) bad.push(`steps: a document uses what comes later: ${used.join('; ')}`);
  if (NO_LINKS.test(JSON.stringify(lesson))) bad.push('no links out of nm7');
  return bad;
}
