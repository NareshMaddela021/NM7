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

/** The top bar's four parts (1 Watch, 2 Guess, 3 Try it, 4 Practise) for where the person is:
 *  { watch, guess, try, practise } each 'now' | 'done' | 'todo'. */
export function topBar({ p, lesson, part, tried }) {
  const guesses = (lesson?.steps || []).map((s, k) => (s.guess ? k : -1)).filter((k) => k >= 0);
  const guessDone = guesses.length > 0 && guesses.every((k) => answered(p, k));
  const onGuess = part === 'watch' && isGuess(lesson, p.step);
  const done = watchDone(p, lesson);
  return {
    watch: part === 'watch' && !onGuess ? 'now' : done ? 'done' : 'todo',
    guess: onGuess ? 'now' : guessDone || (!guesses.length && done) ? 'done' : 'todo',
    try: part === 'try' ? 'now' : tried ? 'done' : 'todo',
    practise: part === 'practise' ? 'now' : 'todo',
  };
}
