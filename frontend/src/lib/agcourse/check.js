// Agentic AI course (slug ag): the same rules as the GenAI engineering course's (lib/gecourse/check.js; format in
// content/courses/ag/WRITING.md), run against this course's order. A finished lesson has a step-through
// (content/courses/ag/lessons/<id>.json), extras (cheat sheet and 5 MCQs, content/courses/ag/extras/<id>.json) and a
// course file (content/agcourse/lessons/<id>.json: the intro card, 10 Python problems and 1 assignment).
//
// Every practice item is a Python program run in the browser by Pyodide, with stubs in place of a real model and real
// tools: a scripted practice LLM (llm.py, ask_llm(goal, tools, history) gives a tool call or a final answer as JSON
// text) and small deterministic tools (tools.py), given as the problem's or a test's files. Only the standard library
// and the problem's own stub modules may be imported.
import { courseFileProblems as geCourseFile, stepsProblems as geSteps } from '../gecourse/check';
import { lessonEntry } from './order';

export { HINTS, LABELS, LEVELS, PRACTICE, STAGES, STDLIB, codeOnly, extrasProblems, importsOf, introProblems, programProblems, wordsProblems } from '../gecourse/check';

const AG = { id: 'ag', lessonEntry };
/** A finished lesson's course file: { lesson, finished, intro, questions } with 10 problems and 1 assignment. */
export const courseFileProblems = (file, lessonId) => geCourseFile(file, lessonId, AG);
/** A finished lesson's step-through (frames as lib/gecourse/frames.js gives, written by scripts/ag-steps.mjs). */
export const stepsProblems = (lesson, lessonId) => geSteps(lesson, lessonId, AG);
