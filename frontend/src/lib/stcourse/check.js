// Statistics course (slug st): the same rules as the GenAI engineering course's (lib/gecourse/check.js; format in
// content/courses/st/WRITING.md), run against this course's order. A finished lesson has a step-through
// (content/courses/st/lessons/<id>.json), extras (cheat sheet and 5 MCQs, content/courses/st/extras/<id>.json) and a
// course file (content/stcourse/lessons/<id>.json: the intro card, 10 Python problems and 1 assignment).
//
// Every practice item is a plain Python program run in the browser by Pyodide, on small lists of made-up college data
// read from input(): only the standard library (the statistics module included) is imported, no numpy or pandas.
import { courseFileProblems as geCourseFile, stepsProblems as geSteps } from '../gecourse/check';
import { lessonEntry } from './order';

export { HINTS, LABELS, LEVELS, PRACTICE, STAGES, STDLIB, codeOnly, extrasProblems, importsOf, introProblems, programProblems, wordsProblems } from '../gecourse/check';

const ST = { id: 'st', lessonEntry };
/** A finished lesson's course file: { lesson, finished, intro, questions } with 10 problems and 1 assignment. */
export const courseFileProblems = (file, lessonId) => geCourseFile(file, lessonId, ST);
/** A finished lesson's step-through (frames as lib/gecourse/frames.js gives, written by scripts/st-steps.mjs). */
export const stepsProblems = (lesson, lessonId) => geSteps(lesson, lessonId, ST);
