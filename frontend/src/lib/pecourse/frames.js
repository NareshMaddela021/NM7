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
// The AI product management course (slug pm, lib/pmcourse) plays its lessons the same way with its own two view names
// (a course's `views`: { left, right, tokens }; a step may name its own with step.views: { left, right }): a document
// growing line by line ("Your spec") and what it leads to ("What the team builds"), and no token count. The Prompt
// engineering course's names are PE_VIEWS below, unchanged. The Power BI course (slug pb, lib/pbcourse) the same way:
// the DAX measure (and the small table it reads) on the left, what the report's visual shows on the right (PB_VIEWS).

export const PROMPT_VIEW = 'Your prompt';
export const ANSWER_VIEW = 'AI answer (a sample)';
export const PROGRAM_VIEW = 'Your program';
export const OUTPUT_VIEW = 'What it prints';
export const HIDDEN = 'Guess first: the answer shows after you pick.';
/** The Prompt engineering course's two views: the prompt with its token count, and a sample AI answer. */
export const PE_VIEWS = { left: PROMPT_VIEW, right: ANSWER_VIEW, tokens: true };
/** The AI product management course's (lib/pmcourse): the document drafted line by line, what it leads to, no count. */
export const PM_VIEWS = { left: 'Your spec', right: 'What the team builds', tokens: false };
/** The Power BI course's (lib/pbcourse): the DAX measure written line by line, what the report shows, no count. */
export const PB_VIEWS = { left: 'Your measure', right: 'What the report shows', tokens: false };

const promptView = (step, v) => {
  const left = step.views?.left || v.left;
  return {
    kind: 'console',
    name: step.program ? PROGRAM_VIEW : v.tokens ? `${left}, ${step.tokens ?? 0} tokens` : left,
    lines: step.prompt || [],
    ...(Number.isInteger(step.newLine) ? { cur: step.newLine } : {}),
  };
};
const answerView = (lines, step, v) => ({ kind: 'console', name: step.program === true ? OUTPUT_VIEW : step.views?.right || v.right, lines });
const frame = (views) => ({ line: null, vars: [], checks: 0, views });

/** { frames, revealFrames } of one step (views: the course's view names, the Prompt engineering course's by default). */
export function framesOf(step, views = PE_VIEWS) {
  const p = promptView(step, views);
  const answer = step.answer || [];
  if (step.guess) return { frames: [frame([p, answerView([HIDDEN], step, views)])], revealFrames: [frame([p, answerView(answer, step, views)])] };
  return { frames: [frame([p, answerView(answer, step, views)])] };
}

/** The lesson with every step's frames filled in (what the script writes). */
export function fillFrames(lesson, views = PE_VIEWS) {
  return { ...lesson, steps: (lesson.steps || []).map((s) => { const { frames, revealFrames, ...rest } = s; void frames; void revealFrames; return { ...rest, ...framesOf(s, views) }; }) };
}
