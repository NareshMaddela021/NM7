// nm7 Courses, the 6-step lesson (PR L1), pure. Every lesson shows the same 6 steps in the step bar:
//   1 Watch       the lesson's video; only when the lesson has one (lesson.video.src), else "No video" and skipped
//   2 Understand  Step through (the animated steps, player.js)
//   3 Cheat sheet one page: key points, syntax lines, common mistakes, PDF download (extras)
//   4 Quiz        5 questions, the explanation after each answer (extras)
//   5 Practise    Try it (1 small task) and the lesson's 3 nm7 practice problems, in the real engine
//   6 Assignment  1 task, auto-checked, each check shown (extras)
// A step is "applicable" when the lesson has what it needs: Watch only with a video; Cheat sheet, Quiz and Assignment
// only with their extras (lib/lessons/extras). A step with nothing yet shows as "Coming soon" and is skipped for
// completion, so nobody gets stuck. A lesson is complete only when every applicable step is done.
// Existing progress is kept: a lesson already complete (it has a lesson_progress record, the old rule) stays complete
// whatever steps were added since (worked out on read, nothing is rewritten), and its 5 points are never given again.
import { hasVideo, watchDone } from './player';
import { extrasParts } from './extras';

export const STEPS = ['watch', 'understand', 'cheatsheet', 'quiz', 'practise', 'assignment'];
// PR L6-SQL: before Watch, two reading steps that are in the bar only where the lesson has them (never "Coming soon"):
//   Topic  the chapter's topic intro (lib/lessons/extras/intros.js), on the chapter's first lesson only: reading it
//          ("I've read this, start lesson N.1") is a step of that lesson
//   Intro  the lesson intro card, "What is X?" in about a minute, above the step bar
// Both count for completion like any step. `extras` carries them as extras.topicIntro and extras.lessonIntro
// (loadLessonExtras in lib/lessons/extras/intros.js).
export const INTRO_STEPS = ['topic', 'intro'];
export const ALL_STEPS = [...INTRO_STEPS, ...STEPS];

/** Why a step is not there: 'novideo' (Watch without a video), 'soon' (no content yet), 'none' (a reading step this
 *  lesson does not have: not in the bar at all), or '' (it is there). */
export function stepMissing(k, lesson, extras) {
  if (k === 'topic' || k === 'intro') return extrasParts(extras)[k] ? '' : 'none';
  if (k === 'watch') return hasVideo(lesson) ? '' : 'novideo';
  if (k === 'understand' || k === 'practise') return '';
  return extrasParts(extras)[k] ? '' : 'soon';
}

/** The steps in the bar, in order: the 6 steps, after Topic and Intro when the lesson has them. */
export const barSteps = (lesson, extras) => ALL_STEPS.filter((k) => stepMissing(k, lesson, extras) !== 'none');

/** The steps that count for completion, in order. */
export const applicableSteps = (lesson, extras) => ALL_STEPS.filter((k) => !stepMissing(k, lesson, extras));

/** Which steps are done, from everything known: the server's record (`saved`: step names), this browser's marks,
 *  the player on screen, Try it and Practise. Practise (Coding practice, PR L7) is done once Try it is right and every
 *  one of the lesson's practice problems is solved (`practiceTotal`; without it, at least 1, the old rule), or the
 *  server recorded it (a Practise recorded before stays done). */
export function stepsDone({ lesson, p, saved = [], marks = {}, tried = false, solvedHere = 0, practiceTotal = 1, local = {} }) {
  const has = (k) => saved.includes(k) || !!local[k];
  return {
    topic: has('topic') || !!marks.topic,
    intro: has('intro') || !!marks.intro,
    watch: has('watch'),
    understand: has('understand') || !!marks.watched || (!!p && watchDone(p, lesson)),
    cheatsheet: has('cheatsheet'),
    quiz: has('quiz'),
    practise: has('practise') || (!!(tried || marks.tried) && solvedHere > 0 && solvedHere >= practiceTotal),
    assignment: has('assignment'),
  };
}

/** Complete: every applicable step done. `grandfathered` (the lesson was complete before the 6 steps) wins. */
export const lessonComplete = (applicable, done, grandfathered = false) => !!grandfathered || applicable.every((k) => !!done[k]);

/** { done, total } of the applicable steps. */
export const stepCount = (applicable, done) => ({ done: applicable.filter((k) => done[k]).length, total: applicable.length });

/** The step bar: { step: { state: 'now' | 'done' | 'todo' | 'skip', done, open, missing } } for all 6 steps (and
 *  Topic and Intro first when the lesson has them). Every step that is there can be opened at any time (Next always
 *  goes on); a missing step is shown but not opened. */
export function stepBar({ lesson, extras, part, done }) {
  return Object.fromEntries(barSteps(lesson, extras).map((k) => {
    const missing = stepMissing(k, lesson, extras);
    const d = !missing && !!done[k];
    return [k, { state: part === k ? 'now' : missing ? 'skip' : d ? 'done' : 'todo', done: d, open: !missing, missing }];
  }));
}

/** The step after / before `k` that is there (null at the end / start). */
export function nextStep(k, lesson, extras) {
  const list = applicableSteps(lesson, extras);
  const i = ALL_STEPS.indexOf(k);
  return list.find((s) => ALL_STEPS.indexOf(s) > i) || null;
}
export function prevStep(k, lesson, extras) {
  const list = applicableSteps(lesson, extras);
  const i = ALL_STEPS.indexOf(k);
  return [...list].reverse().find((s) => ALL_STEPS.indexOf(s) < i) || null;
}

/** Where a lesson opens: the first applicable step not done (Understand when all are done or nothing is known). The
 *  reading steps are not where it opens: the intro card shows above the step bar, open until it is read, and the topic
 *  intro opens from the course page before the chapter's first lesson (PR L6-SQL). */
export function firstStep(lesson, extras, done) {
  const list = applicableSteps(lesson, extras).filter((k) => !INTRO_STEPS.includes(k));
  return list.find((k) => !done[k]) || 'understand';
}

/* ---------- the Quiz (5 questions, the explanation after each answer) ---------- */

/** Quiz state: answers[k] is the option picked for question k (the first pick counts, like a Guess step). */
export const quizInit = () => ({ at: 0, answers: [] });
export function quizReducer(quiz) {
  return (s, a) => {
    switch (a.type) {
      case 'answer': {
        const it = quiz[s.at];
        if (!it || s.answers[s.at] !== undefined || !Number.isInteger(a.option) || a.option < 0 || a.option >= it.options.length) return s;
        const answers = [...s.answers];
        answers[s.at] = a.option;
        return { ...s, answers };
      }
      case 'next': return s.answers[s.at] !== undefined && s.at < quiz.length ? { ...s, at: s.at + 1 } : s;
      case 'again': return quizInit();
      default: return s;
    }
  };
}
/** { right, total, finished } for the answers so far. */
export function quizScore(quiz, answers) {
  const right = quiz.filter((it, k) => answers[k] === it.answer).length;
  const finished = quiz.length > 0 && quiz.every((_, k) => answers[k] !== undefined);
  return { right, total: quiz.length, finished };
}
