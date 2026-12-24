// Data analysis course (slug da): the same rules as the GenAI engineering course's (lib/gecourse/check.js; format in
// content/courses/da/WRITING.md), run against this course's order. A finished lesson has a step-through
// (content/courses/da/lessons/<id>.json), extras (cheat sheet and 5 MCQs, content/courses/da/extras/<id>.json) and a
// course file (content/dacourse/lessons/<id>.json: the intro card, 10 Python problems and 1 assignment).
//
// Every practice item is a Python program with pandas ("packages": ["pandas"], loaded in the browser before it runs,
// lib/coding/engine-coding.js) that reads its data from CSV files written into its folder before each test: every
// test has its own data file, so the hidden tests change the rows. Only pandas and the standard library may be
// imported, and nothing prints a dtype (Name: ..., dtype: ... differs between pandas versions).
import { courseFileProblems as geCourseFile, stepsProblems as geSteps } from '../gecourse/check';
import { lessonEntry } from './order';

export { HINTS, LABELS, LEVELS, PRACTICE, STAGES, STDLIB, codeOnly, extrasProblems, importsOf, introProblems, programProblems, wordsProblems } from '../gecourse/check';

const DA = { id: 'da', lessonEntry };

/** The Data analysis course's own rules for one problem: pandas, a CSV file per test, no dtype in what it prints. */
export function pandasProblems(q) {
  const bad = [];
  const at = (m) => bad.push(`${q?.id || '?'}: ${m}`);
  if (JSON.stringify(q?.packages) !== JSON.stringify(['pandas'])) at('packages: ["pandas"]');
  const tests = Array.isArray(q?.tests) ? q.tests : [];
  const csv = (f) => f && Object.keys(f).some((n) => n.endsWith('.csv'));
  if (!tests.every((t) => csv(t?.files))) at('tests: every test has its own CSV file (files)');
  if (JSON.stringify(q?.files) !== JSON.stringify(tests[0]?.files)) at('files: the first test\'s files');
  if (tests.some((t) => /dtype:|Name: .*, dtype|np\.(int|float)64\(/.test(String(t?.out || '')))) at('tests: an output prints a dtype or a numpy repr (print plain values)');
  if (!/\bimport pandas as pd\b/.test(String(q?.solution?.python || ''))) at('solution: import pandas as pd');
  return bad;
}

/** A finished lesson's course file: { lesson, finished, intro, questions } with 10 problems and 1 assignment. */
export const courseFileProblems = (file, lessonId) => [
  ...geCourseFile(file, lessonId, DA),
  ...(Array.isArray(file?.questions) ? file.questions.flatMap(pandasProblems) : []),
];
/** A finished lesson's step-through (frames as lib/gecourse/frames.js gives, written by scripts/da-steps.mjs). */
export const stepsProblems = (lesson, lessonId) => geSteps(lesson, lessonId, DA);
