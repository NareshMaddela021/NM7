// nm7 Courses: the Watch player's rules, pure (the lesson page runs the frames; this decides what may happen).
// State { step, reached, answers: { step: option }, auto, run }:
//   step      the step on screen (0-based); reached: the furthest step seen. Only reached steps' chips are clickable.
//   answers   the option picked on each Guess step (a Guess step blocks Next until it is answered; the first answer
//             counts, right or wrong, and shows its feedback).
//   auto      Play all: each step plays and the next one starts after a short pause; it stops at an unanswered
//             Guess and at the last step.
//   run       goes up whenever a step must (re)play from its start: arriving at a step, Replay step, Start again.
// Every arrival at a step (Next, Back, a chip, Start again) plays only that step's new part; what came before is
// shown at its end state (lib/lessons/engine.js buildStates).

export const PAUSE_MS = 1200; // Play all: the pause between two steps

export const initPlayer = () => ({ step: 0, reached: 0, answers: {}, auto: false, run: 1 });

export const lastStep = (lesson) => Math.max(0, (lesson?.steps?.length || 1) - 1);
export const isGuess = (lesson, k) => !!lesson?.steps?.[k]?.guess;
export const answered = (p, k) => p.answers[k] !== undefined;
/** A Guess step not answered yet: Next waits for the answer. */
export const blocked = (p, lesson, k = p.step) => isGuess(lesson, k) && !answered(p, k);
export const canNext = (p, lesson) => p.step < lastStep(lesson) && !blocked(p, lesson);
export const canBack = (p) => p.step > 0;
/** A chip is clickable when its step was reached. */
export const canGo = (p, k) => Number.isInteger(k) && k >= 0 && k <= p.reached;
/** Right or wrong for an answered Guess step (null when not answered or not a Guess). */
export function verdict(p, lesson, k = p.step) {
  if (!isGuess(lesson, k) || !answered(p, k)) return null;
  return p.answers[k] === lesson.steps[k].guess.answer ? 'right' : 'wrong';
}
/** Watch is done: the last step was reached and, if it is a Guess, answered. Try it opens then. */
export const watchDone = (p, lesson) => p.reached >= lastStep(lesson) && !blocked(p, lesson, lastStep(lesson));

/** The chips: [{ n, label, state: 'now' | 'seen' | 'locked', clickable }]. */
export const chips = (p, lesson) => (lesson?.steps || []).map((st, k) => ({
  n: k + 1, label: st.label, state: k === p.step ? 'now' : k <= p.reached ? 'seen' : 'locked', clickable: canGo(p, k) && k !== p.step,
}));

const arrive = (p, k) => ({ ...p, step: k, reached: Math.max(p.reached, k), run: p.run + 1 });

export function playerReducer(lesson) {
  return function reduce(p, a) {
    switch (a.type) {
      case 'next': return canNext(p, lesson) ? arrive(p, p.step + 1) : p;
      case 'back': return canBack(p) ? arrive({ ...p, auto: false }, p.step - 1) : p;
      case 'go': return canGo(p, a.to) && a.to !== p.step ? arrive({ ...p, auto: false }, a.to) : p;
      case 'answer': {
        const g = lesson?.steps?.[p.step]?.guess;
        if (!g || answered(p, p.step) || !Number.isInteger(a.option) || a.option < 0 || a.option >= g.options.length) return p;
        return { ...p, answers: { ...p.answers, [p.step]: a.option } };
      }
      case 'replay': return { ...p, run: p.run + 1 };
      case 'restart': return { ...p, step: 0, auto: false, run: p.run + 1 };
      case 'playAll': return { ...p, auto: true };
      case 'stop': return p.auto ? { ...p, auto: false } : p;
      default: return p;
    }
  };
}

/** After a step finished playing (and any reveal), what Play all does next: 'next' (after PAUSE_MS), 'wait' (a Guess
 *  to answer) or 'stop' (the last step, or Play all is off). */
export function afterPlay(p, lesson) {
  if (!p.auto) return 'stop';
  if (blocked(p, lesson)) return 'wait';
  return canNext(p, lesson) ? 'next' : 'stop';
}

/** A lesson's video (the hidden first step): only a `video` with a `src` counts. No lesson has one yet. */
export const hasVideo = (lesson) => typeof lesson?.video?.src === 'string' && lesson.video.src.trim() !== '';
/** The steps a lesson always has (the "x of 3 steps"): Step through (the Watch steps, Guess steps inside it), Try it,
 *  Practise. */
export const CORE_PARTS = ['watch', 'try', 'practise'];
/** The top bar's steps in order: Video first only when the lesson has one, then the three core steps. */
export const lessonParts = (lesson) => (hasVideo(lesson) ? ['video', ...CORE_PARTS] : [...CORE_PARTS]);

/** Which steps are done: Step through when its last step was reached (and answered) now or before, Try it when it
 *  was right, Practise when the lesson is complete (a practice problem solved and saved). */
export const partsDone = ({ p, lesson, watched, tried, complete, videoSeen }) => ({
  video: !!videoSeen || !!complete,
  watch: !!complete || !!watched || watchDone(p, lesson),
  try: !!complete || !!tried,
  practise: !!complete,
});

/** A step can be opened: Video and Step through always; Try it once Step through is done; Practise once Try it is
 *  right. */
export const partOpen = (k, done) => (k === 'try' ? done.watch : k === 'practise' ? done.try : true);

/** The top bar for where the person is: { part: { state: 'now' | 'done' | 'todo', done, open } } for each step of
 *  lessonParts(lesson). 'now' wins over 'done' in `state`; `done` still says it is done (green). */
export function topBar(args) {
  const done = partsDone(args);
  return Object.fromEntries(lessonParts(args.lesson).map((k) => [k, {
    state: args.part === k ? 'now' : done[k] ? 'done' : 'todo', done: done[k], open: partOpen(k, done),
  }]));
}
