// Machine learning course (slug ml): the same rules as the GenAI engineering course's (lib/gecourse/check.js; format
// in content/courses/ml/WRITING.md), run against this course's order. A finished lesson has a step-through
// (content/courses/ml/lessons/<id>.json), extras (cheat sheet and 5 MCQs, content/courses/ml/extras/<id>.json) and a
// course file (content/mlcourse/lessons/<id>.json: the intro card, 10 Python problems and 1 assignment).
//
// Every practice item is a Python program with numpy, pandas and scikit-learn ("packages", loaded in the browser before
// it runs, lib/coding/engine-coding.js) that reads its data from a CSV file of one of the six course datasets
// (content/mlcourse/datasets.json: flats.csv, loans.csv, churn.csv, customers.csv, sms.csv, sales.csv), written into
// its folder before each test: every test has its own file, so the hidden tests change the rows. A problem that
// prints a number with decimals has a "tolerance" (lib/coding/stdio.js), and a model or split that shuffles gets
// random_state.
import { courseFileProblems as geCourseFile, stepsProblems as geSteps } from '../gecourse/check';
import DATASETS from '../../content/mlcourse/datasets.json';
import { lessonEntry } from './order';

export { HINTS, LABELS, LEVELS, PRACTICE, STAGES, STDLIB, codeOnly, extrasProblems, importsOf, introProblems, programProblems, wordsProblems } from '../gecourse/check';

const ML = { id: 'ml', lessonEntry };
/** The course datasets by file name: { "flats.csv": ["area_sqft", ...] }. */
export const DATASET_COLUMNS = Object.fromEntries(DATASETS.datasets.map((d) => [d.file, d.columns.map((c) => c.name)]));
export const ML_PACKAGES = ['numpy', 'pandas', 'scikit-learn'];
// scikit-learn's classes and helpers that shuffle or pick at random: a program using one must set random_state
const RANDOM = /\b(train_test_split|SGDRegressor|SGDClassifier|KFold|StratifiedKFold|ShuffleSplit|RandomForest\w*|ExtraTrees\w*|GradientBoosting\w*|HistGradientBoosting\w*|AdaBoost\w*|Bagging\w*|DecisionTree\w*|KMeans|MiniBatchKMeans|RandomizedSearchCV|IsolationForest)\s*\(/;

/** The first line of a CSV text: its column names. */
const header = (csv) => String(csv || '').split('\n')[0].split(',').map((s) => s.trim());

/** The Machine learning course's own rules for one problem: the packages, a course dataset per test, no dtype or numpy
 *  repr in what it prints, a tolerance for decimals, random_state where scikit-learn shuffles. */
export function mlProblems(q) {
  const bad = [];
  const at = (m) => bad.push(`${q?.id || '?'}: ${m}`);
  const pk = Array.isArray(q?.packages) ? q.packages : [];
  if (!pk.includes('pandas') || !pk.every((p) => ML_PACKAGES.includes(p))) at('packages: pandas, with numpy and scikit-learn as needed');
  const tests = Array.isArray(q?.tests) ? q.tests : [];
  const csvs = (f) => Object.keys(f || {}).filter((n) => n.endsWith('.csv'));
  if (!tests.every((t) => csvs(t?.files).length > 0)) at('tests: every test has its own CSV file (files)');
  for (const [k, t] of tests.entries()) {
    for (const n of csvs(t?.files)) {
      const cols = DATASET_COLUMNS[n];
      if (!cols) at(`tests[${k}]: ${n} is not a course dataset (${Object.keys(DATASET_COLUMNS).join(', ')})`);
      else if (!header(t.files[n]).every((c) => cols.includes(c))) at(`tests[${k}]: ${n} has columns that are not in content/mlcourse/datasets.json`);
    }
  }
  if (JSON.stringify(q?.files) !== JSON.stringify(tests[0]?.files)) at('files: the first test\'s files');
  if (tests.some((t) => /dtype:|Name: .*, dtype|np\.(int|float)64\(/.test(String(t?.out || '')))) at('tests: an output prints a dtype or a numpy repr (print plain values)');
  if (tests.some((t) => /\b(nan|inf)\b/i.test(String(t?.out || '')))) at('tests: an output prints nan or inf');
  if (tests.some((t) => /\d\.\d/.test(String(t?.out || ''))) && !(q?.tolerance > 0)) at('tolerance: an output has decimals, so give a tolerance (0.01 for 2 decimals)');
  const sol = String(q?.solution?.python || '');
  if (!/\bimport pandas as pd\b/.test(sol)) at('solution: import pandas as pd');
  if (RANDOM.test(sol) && !/random_state\s*=/.test(sol)) at('solution: a model or split that shuffles needs random_state=');
  return bad;
}

/** A finished lesson's course file: { lesson, finished, intro, questions } with 10 problems and 1 assignment. */
export const courseFileProblems = (file, lessonId) => [
  ...geCourseFile(file, lessonId, ML),
  ...(Array.isArray(file?.questions) ? file.questions.flatMap(mlProblems) : []),
];
/** A finished lesson's step-through (frames as lib/gecourse/frames.js gives, written by scripts/ml-steps.mjs). */
export const stepsProblems = (lesson, lessonId) => geSteps(lesson, lessonId, ML);
