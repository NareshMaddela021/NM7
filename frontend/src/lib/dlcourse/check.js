// Deep learning course (slug dl): the same rules as the GenAI engineering course's (lib/gecourse/check.js; format in
// content/courses/dl/WRITING.md), run against this course's order, like the Machine learning course
// (lib/mlcourse/check.js). A finished lesson has a step-through (content/courses/dl/lessons/<id>.json), extras (cheat
// sheet and 5 MCQs, content/courses/dl/extras/<id>.json) and a course file (content/dlcourse/lessons/<id>.json: the
// intro card, 10 Python problems and 1 assignment).
//
// PyTorch does not run in the browser's Python (Pyodide), so every practice item is a Python program with numpy (and
// pandas when it reads a course CSV) that works a deep learning step out by hand: a forward pass, softmax, a loss, a
// gradient step, a convolution, attention. Its data comes in each test's input lines or in a CSV file of one of the
// five course datasets (content/dlcourse/datasets.json: digits.csv, leaves.csv, flats.csv, reviews.csv, power.csv),
// so the hidden tests change the data. A problem that prints a number with decimals has a "tolerance"
// (lib/coding/stdio.js), and random numbers are seeded. PyTorch and Hugging Face code appears only in the step-through
// and the cheat sheet, as comments to read and try in Google Colab.
import { courseFileProblems as geCourseFile, importsOf, STDLIB, stepsProblems as geSteps } from '../gecourse/check';
import DATASETS from '../../content/dlcourse/datasets.json';
import { lessonEntry } from './order';

export { HINTS, LABELS, LEVELS, PRACTICE, STAGES, STDLIB, codeOnly, extrasProblems, importsOf, introProblems, programProblems, wordsProblems } from '../gecourse/check';

const DL = { id: 'dl', lessonEntry };
/** The course datasets by file name: { "reviews.csv": ["review_id", ...] }. */
export const DATASET_COLUMNS = Object.fromEntries(DATASETS.datasets.map((d) => [d.file, d.columns.map((c) => c.name)]));
export const DL_PACKAGES = ['numpy', 'pandas', 'scikit-learn'];
/** The modules a step-through program may import: what the browser has (PyTorch lines are comments to read). */
export const STEP_MODULES = new Set([...STDLIB, 'numpy', 'pandas', 'sklearn']);

/** The first line of a CSV text: its column names. */
const header = (csv) => String(csv || '').split('\n')[0].split(',').map((s) => s.trim());

/** The Deep learning course's own rules for one problem: numpy, each test's own data (input lines or a course CSV),
 *  no dtype or numpy repr in what it prints, a tolerance for decimals, seeded random numbers. */
export function dlProblems(q) {
  const bad = [];
  const at = (m) => bad.push(`${q?.id || '?'}: ${m}`);
  const pk = Array.isArray(q?.packages) ? q.packages : [];
  const tests = Array.isArray(q?.tests) ? q.tests : [];
  const csvs = (f) => Object.keys(f || {}).filter((n) => n.endsWith('.csv'));
  const readsCsv = tests.some((t) => csvs(t?.files).length > 0);
  if (!pk.includes('numpy') || !pk.every((p) => DL_PACKAGES.includes(p))) at('packages: numpy, with pandas (and scikit-learn) as needed');
  if (readsCsv && !pk.includes('pandas')) at('packages: a problem that reads a course CSV also loads pandas');
  if (!tests.every((t) => String(t?.in || '').trim() || csvs(t?.files).length > 0)) at('tests: every test gives its own data (input lines or a course CSV in files)');
  for (const [k, t] of tests.entries()) {
    for (const n of csvs(t?.files)) {
      const cols = DATASET_COLUMNS[n];
      if (!cols) at(`tests[${k}]: ${n} is not a course dataset (${Object.keys(DATASET_COLUMNS).join(', ')})`);
      else if (!header(t.files[n]).every((c) => cols.includes(c))) at(`tests[${k}]: ${n} has columns that are not in content/dlcourse/datasets.json`);
    }
  }
  if (JSON.stringify(q?.files) !== JSON.stringify(tests[0]?.files)) at('files: the first test\'s files (or none)');
  if (tests.some((t) => /dtype:|Name: .*, dtype|np\.(int|float)64\(|tensor\(/.test(String(t?.out || '')))) at('tests: an output prints a dtype, a numpy repr or a tensor (print plain values)');
  if (tests.some((t) => /\b(nan|inf)\b/i.test(String(t?.out || '')))) at('tests: an output prints nan or inf');
  if (tests.some((t) => /\d\.\d/.test(String(t?.out || ''))) && !(q?.tolerance > 0)) at('tolerance: an output has decimals, so give a tolerance (0.01 for 2 decimals)');
  const sol = String(q?.solution?.python || '');
  if (!/\bimport numpy as np\b/.test(sol)) at('solution: import numpy as np');
  if (readsCsv && !/\bimport pandas as pd\b/.test(sol)) at('solution: import pandas as pd (it reads a CSV)');
  if (/np\.random\./.test(sol) && !/np\.random\.(default_rng|seed)\(\s*\d+/.test(sol)) at('solution: random numbers need a seed (np.random.default_rng(0))');
  return bad;
}

/** A step-through's programs run in plain Python with numpy: PyTorch, Keras and Hugging Face only as comments. */
export function stepCodeProblems(lesson) {
  const bad = [];
  for (const [k, s] of (lesson?.steps || []).entries()) {
    const odd = importsOf((s.prompt || []).join('\n')).filter((m) => !STEP_MODULES.has(m));
    if (odd.length) bad.push(`steps[${k}]: imports ${odd.join(', ')}; PyTorch and Hugging Face lines are comments (code to read, try it in Google Colab)`);
    if (/torch|keras|transformers/i.test((s.prompt || []).join('\n')) && !/Google Colab/.test(`${s.text} ${(s.prompt || []).join('\n')}`)) bad.push(`steps[${k}]: PyTorch code needs the note: try it in Google Colab`);
  }
  return bad;
}

/** A finished lesson's course file: { lesson, finished, intro, questions } with 10 problems and 1 assignment. */
export const courseFileProblems = (file, lessonId) => [
  ...geCourseFile(file, lessonId, DL),
  ...(Array.isArray(file?.questions) ? file.questions.flatMap(dlProblems) : []),
];
/** A finished lesson's step-through (frames as lib/gecourse/frames.js gives, written by scripts/dl-steps.mjs). */
export const stepsProblems = (lesson, lessonId) => [...geSteps(lesson, lessonId, DL), ...stepCodeProblems(lesson)];
