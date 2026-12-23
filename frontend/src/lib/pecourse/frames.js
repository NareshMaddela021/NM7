// Prompt engineering course (slug pe): the Understand step-through's snapshots, built from what a writer gives each
// step, so the lesson plays on the same screen as the Python and JavaScript courses (DsaVideoScreen's StepThrough,
// two "console" views of DsaScene.jsx):
//   step.prompt   the prompt at this moment, one line each ([] before the student has written anything)
//   step.newLine  the line just added or changed (lit), or null
//   step.answer   a sample of what an AI could answer to that prompt, one line each (a made-up sample: nothing is called)
//   step.tokens   the prompt's exact token count, written by scripts/pe-steps.mjs (gpt-tokenizer, cl100k_base)
//   step.program  Chapter 7 only: true when step.prompt holds a Python program; the screens are then "Your program"
//                 and "What it prints" (the output, with ask_ai()'s canned reply), and no token count
// A step with a guess shows its prompt and "Guess first" in place of the answer; the answer comes with the reveal.
// scripts/pe-steps.mjs writes frames / revealFrames from these, and lib/pecourse/check.js fails a lesson whose
// frames are not what these give (so nobody edits frames by hand).

export const PROMPT_VIEW = 'Your prompt';
export const ANSWER_VIEW = 'AI answer (a sample)';
export const PROGRAM_VIEW = 'Your program';
export const OUTPUT_VIEW = 'What it prints';
export const HIDDEN = 'Guess first: the answer shows after you pick.';

const promptView = (step) => ({
  kind: 'console',
  name: step.program ? PROGRAM_VIEW : `${PROMPT_VIEW}, ${step.tokens ?? 0} tokens`,
  lines: step.prompt || [],
  ...(Number.isInteger(step.newLine) ? { cur: step.newLine } : {}),
});
const answerView = (lines, program) => ({ kind: 'console', name: program ? OUTPUT_VIEW : ANSWER_VIEW, lines });
const frame = (views) => ({ line: null, vars: [], checks: 0, views });

/** { frames, revealFrames } of one step. */
export function framesOf(step) {
  const p = promptView(step);
  const answer = step.answer || [];
  const pg = step.program === true;
  if (step.guess) return { frames: [frame([p, answerView([HIDDEN], pg)])], revealFrames: [frame([p, answerView(answer, pg)])] };
  return { frames: [frame([p, answerView(answer, pg)])] };
}

/** The lesson with every step's frames filled in (what the script writes). */
export function fillFrames(lesson) {
  return { ...lesson, steps: (lesson.steps || []).map((s) => { const { frames, revealFrames, ...rest } = s; void frames; void revealFrames; return { ...rest, ...framesOf(s) }; }) };
}
