// GenAI engineering course (slug ge): the Understand step-through's snapshots, built from what a writer gives each
// step, so the lesson plays on the same screen as the Python and Prompt engineering courses (DsaVideoScreen's
// StepThrough, two "console" views of DsaScene.jsx), as lib/pecourse/frames.js does:
//   step.prompt   the code at this moment, one line each ([] before anything is written)
//   step.newLine  the line just added or changed (lit), or null
//   step.answer   what it prints, one line each (a made-up sample where an LLM would answer: nothing is called)
//   step.program  true: step.prompt is a Python program and step.answer what it prints ("Your program", "What it
//                 prints"); left out: step.prompt is a prompt or messages sent to an LLM and step.answer a sample
//                 reply ("What is sent", "LLM answer (a sample)")
//   step.chart    (optional) a graph drawn from the step's numbers: { kind: "bars" | "line", title, labels: [...],
//                 series: [{ name, values: [numbers, one per label] }], line?: { name, value } (a level line, e.g.
//                 the alarm line) }. The frame then has the code on the left and the graph on the right (stacked on
//                 phones: DsaScene.jsx Stage, the "chart" view), and the output under them. A guess step shows the
//                 graph only with the reveal (it may give the answer away).
// A step with a guess shows its code and "Guess first" in place of the output; the output comes with the reveal.
// scripts/ge-steps.mjs writes frames / revealFrames from these, and lib/gecourse/check.js fails a lesson whose
// frames are not what these give (so nobody edits frames by hand).

export const PROGRAM_VIEW = 'Your program';
export const OUTPUT_VIEW = 'What it prints';
export const SENT_VIEW = 'What is sent';
export const ANSWER_VIEW = 'LLM answer (a sample)';
export const HIDDEN = 'Guess first: the answer shows after you pick.';

const codeView = (step) => ({
  kind: 'console',
  name: step.program ? PROGRAM_VIEW : SENT_VIEW,
  lines: step.prompt || [],
  ...(Number.isInteger(step.newLine) ? { cur: step.newLine } : {}),
});
const outView = (lines, program) => ({ kind: 'console', name: program ? OUTPUT_VIEW : ANSWER_VIEW, lines });
const chartView = (c) => ({ kind: 'chart', chart: c.kind, name: c.title, labels: c.labels, series: c.series, ...(c.line ? { line: c.line } : {}) });
const frame = (views) => ({ line: null, vars: [], checks: 0, views });

/** { frames, revealFrames } of one step. */
export function framesOf(step) {
  const p = codeView(step);
  const out = step.answer || [];
  const pg = step.program === true;
  const g = step.chart ? [chartView(step.chart)] : [];
  if (step.guess) return { frames: [frame([p, outView([HIDDEN], pg)])], revealFrames: [frame([p, ...g, outView(out, pg)])] };
  return { frames: [frame([p, ...g, outView(out, pg)])] };
}

/** The lesson with every step's frames filled in (what the script writes). */
export function fillFrames(lesson) {
  return { ...lesson, steps: (lesson.steps || []).map((s) => { const { frames, revealFrames, ...rest } = s; void frames; void revealFrames; return { ...rest, ...framesOf(s) }; }) };
}
