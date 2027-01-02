// MLOps course (slug mlops): the same rules as the GenAI engineering course's (lib/gecourse/check.js; format in
// content/courses/mlops/WRITING.md), run against this course's order, like the NLP course (lib/nlcourse/check.js). A
// finished lesson has a step-through (content/courses/mlops/lessons/<id>.json), extras (cheat sheet and 5 MCQs,
// content/courses/mlops/extras/<id>.json) and a course file (content/mlopscourse/lessons/<id>.json: the intro card, 10
// Python problems and 1 assignment).
//
// MLflow, DVC, FastAPI, Docker, GitHub Actions, Evidently and Kubernetes do not run in the browser's Python (Pyodide),
// so every practice item is a Python program in plain Python, numpy and pandas (scikit-learn only where the Machine
// learning course runs it) that works the MLOps logic out itself: input checks, comparing runs, picking a version,
// percentiles, error rates, PSI, a quality gate, release and rollback rules, retrain triggers, old against new model,
// token cost. Its data comes in each test's input lines or in a file of the course data (content/mlopscourse/
// datasets.json: flats.csv, months.csv, runs.csv, requests.csv, logs.csv, hourly.csv, sales.csv, llm_calls.csv, and
// the gate's metrics.json and live_metrics.json), so the hidden tests change the data. A problem that prints a number
// with decimals has a "tolerance" (lib/coding/stdio.js), and random numbers are seeded. The tools' own code appears only
// in the step-through and the cheat sheet, as comments to read and run on your own computer.
import { courseFileProblems as geCourseFile, extrasProblems as geExtras, importsOf, STDLIB, stepsProblems as geSteps } from '../gecourse/check';
import DATASETS from '../../content/mlopscourse/datasets.json';
import { lessonEntry } from './order';

export { HINTS, LABELS, LEVELS, NO_LINKS, PRACTICE, STAGES, STDLIB, codeOnly, importsOf, introProblems, linksOut, programProblems } from '../gecourse/check';

const text = (v, max = 2000) => typeof v === 'string' && v.trim().length > 0 && v.length <= max;
const TELUGU = /[\u0C00-\u0C7F]/;
/** The new words of a lesson: [{ en, meaning }]. The English term students use is the heading, with no Telugu heading
 *  and no coined Telugu name for it (WRITING.md); the meaning is one plain line below it. */
export function wordsProblems(ws, where = 'words') {
  const bad = [];
  if (!Array.isArray(ws) || ws.length < 1 || ws.length > 6) return [`${where}: 1 to 6 new words`];
  ws.forEach((w, k) => {
    for (const key of Object.keys(w || {})) if (!['en', 'meaning'].includes(key)) bad.push(`${where}[${k}].${key}: only en and meaning (the English term is the heading, no Telugu heading)`);
    if (!text(w?.en, 40) || TELUGU.test(w.en)) bad.push(`${where}[${k}].en: the English term`);
    if (!text(w?.meaning, 200)) bad.push(`${where}[${k}].meaning: one plain line`);
  });
  return bad;
}

/** Textbook or coined Telugu words that must not come back in any MLOps text: the లెక్క forms (write calculate or
 *  count) and the Telugu names once coined for technical terms (write the English term: PSI, distribution, seed,
 *  config file...). */
export const TEXTBOOK_TELUGU = /లెక్క|సగటు|నిష్పత్తి|పెట్టె|తేడా|శాతం|పట్టిక|సూత్రం|ఫలితం|నియమం|హెచ్చరిక|జాబితా|ఉదాహరణ|సంఖ్య|విలువ|పంపిణీ|సూచిక|విత్తనం|అమరిక|పరిధి/u;

/** The addresses a lesson may show inside code (never in its text): the student's own computer, http://localhost or
 *  http://localhost:8000, and a Compose service by its name and port, http://api:8000 (5.4). No https, no dots, so no
 *  site out of nm7 gets through. */
export const CODE_ADDRESSES = /\bhttp:\/\/(?:localhost(?::\d{2,5})?|127\.0\.0\.1(?::\d{2,5})?|[a-z][a-z0-9_-]*:\d{2,5})(?![\w.:])/g;
const MLOPS = { id: 'mlops', lessonEntry, codeAddresses: CODE_ADDRESSES, wordsProblems };
/** The course CSV files by name: { "flats.csv": ["size", ...] }. */
export const DATASET_COLUMNS = Object.fromEntries(DATASETS.datasets.map((d) => [d.file, d.columns.map((c) => c.name)]));
/** The course JSON files by name: { "metrics.json": ["error", ...] } (their top-level keys). */
export const JSON_KEYS = Object.fromEntries((DATASETS.jsonFiles || []).map((d) => [d.file, d.keys.map((k) => k.name)]));
/** The packages a problem may load: none (plain Python), numpy, pandas, scikit-learn (as the Machine learning course). */
export const MLOPS_PACKAGES = ['numpy', 'pandas', 'scikit-learn'];
/** The modules a step-through program may import: what the browser has (the tools' lines are comments to read). */
export const STEP_MODULES = new Set([...STDLIB, 'numpy', 'pandas', 'sklearn']);
/** The tools that run only on your own computer: shown to read, never run here. */
/** (yaml counts only as the library, import yaml or yaml.safe_load: the file name config.yaml is a plain word.) */
export const LOCAL_ONLY = /\b(?:mlflow|MlflowClient|dvc|fastapi|FastAPI|uvicorn|pydantic|BaseModel|evidently|Evidently|docker|Docker|kubectl|pytest|TestClient|httpx)\b|\bimport yaml\b|(?<![\w.])yaml\.\w/;
/** The words that mark such code as code to read: it runs on your own computer. */
export const LOCAL_NOTE = /own computer/;

/** The first line of a CSV text: its column names (a quoted header is never used). */
const header = (csv) => String(csv || '').split('\n')[0].split(',').map((s) => s.trim());
/** A JSON file's top-level keys, or null when it is not a JSON object. */
const keysOf = (text) => { try { const x = JSON.parse(text); return x && typeof x === 'object' && !Array.isArray(x) ? Object.keys(x) : null; } catch { return null; } };

/** The MLOps course's own rules for one problem: plain Python (numpy, pandas or scikit-learn only when needed), each
 *  test's own data (input lines or a course file), no dtype or numpy repr in what it prints, a tolerance for decimals,
 *  seeded random numbers. */
export function mlopsProblems(q) {
  const bad = [];
  const at = (m) => bad.push(`${q?.id || '?'}: ${m}`);
  const pk = Array.isArray(q?.packages) ? q.packages : [];
  const tests = Array.isArray(q?.tests) ? q.tests : [];
  const named = (f, ext) => Object.keys(f || {}).filter((n) => n.endsWith(ext));
  if (q?.packages !== undefined && !(pk.length > 0 && pk.every((p) => MLOPS_PACKAGES.includes(p)))) at('packages: leave out for plain Python, or numpy, pandas and scikit-learn only');
  const sol = String(q?.solution?.python || '');
  const mods = importsOf(sol);
  for (const [p, m] of [['numpy', 'numpy'], ['pandas', 'pandas'], ['scikit-learn', 'sklearn']]) {
    if (mods.includes(m) && !pk.includes(p)) at(`packages: the solution imports ${m}, so list "${p}"`);
    if (pk.includes(p) && !mods.includes(m)) at(`packages: "${p}" is listed but the solution never imports it`);
  }
  if (!tests.every((t) => String(t?.in || '').trim() || named(t?.files, '.csv').length + named(t?.files, '.json').length > 0)) at('tests: every test gives its own data (input lines or a course file in files)');
  for (const [k, t] of tests.entries()) {
    for (const n of named(t?.files, '.csv')) {
      const cols = DATASET_COLUMNS[n];
      if (!cols) at(`tests[${k}]: ${n} is not a course dataset (${Object.keys(DATASET_COLUMNS).join(', ')})`);
      else if (!header(t.files[n]).every((c) => cols.includes(c))) at(`tests[${k}]: ${n} has columns that are not in content/mlopscourse/datasets.json`);
    }
    for (const n of named(t?.files, '.json')) {
      const keys = JSON_KEYS[n];
      const have = keysOf(t.files[n]);
      if (!keys) at(`tests[${k}]: ${n} is not a course file (${Object.keys(JSON_KEYS).join(', ')})`);
      else if (!have || !have.every((x) => keys.includes(x))) at(`tests[${k}]: ${n} has keys that are not in content/mlopscourse/datasets.json`);
    }
  }
  if (JSON.stringify(q?.files) !== JSON.stringify(tests[0]?.files)) at('files: the first test\'s files (or none)');
  if (tests.some((t) => /dtype|np\.(int|float)64\(|array\(|Name: .*, dtype/.test(String(t?.out || '')))) at('tests: an output prints a dtype or a numpy repr (print plain values)');
  if (tests.some((t) => /\b(nan|inf)\b/i.test(String(t?.out || '')))) at('tests: an output prints nan or inf');
  if (tests.some((t) => /\d%/.test(String(t?.out || '')))) at('tests: write the word percent, never a % glued to a number (the tolerance check splits on spaces)');
  if (tests.some((t) => /\d\.\d/.test(String(t?.out || ''))) && !(q?.tolerance > 0)) at('tolerance: an output has decimals, so give a tolerance (0.01 for 2 decimals)');
  if (/\b(random\.|default_rng|\.sample\()/.test(sol) && !/(random\.seed\(\s*\d+|default_rng\(\s*\d+|random_state\s*=\s*\d+)/.test(sol)) at('solution: random numbers need a seed (random.seed(0), np.random.default_rng(0) or random_state=0)');
  return bad;
}

/** A step-through's programs run in plain Python (numpy, pandas, sklearn): MLflow, DVC, FastAPI, Docker, GitHub
 *  Actions, Evidently and Kubernetes only as comments, with the note that they run on your own computer. */
export function stepCodeProblems(lesson) {
  const bad = [];
  for (const [k, s] of (lesson?.steps || []).entries()) {
    const code = (s.prompt || []).join('\n');
    const odd = importsOf(code).filter((m) => !STEP_MODULES.has(m));
    if (odd.length) bad.push(`steps[${k}]: imports ${odd.join(', ')}; MLflow, DVC, FastAPI and Docker lines are comments (code to read, run it on your own computer)`);
    if (LOCAL_ONLY.test(code) && !LOCAL_NOTE.test(`${s.text} ${code}`)) bad.push(`steps[${k}]: MLflow, DVC, FastAPI, Docker or Evidently code needs the note: run it on your own computer`);
  }
  return bad;
}

/** A finished lesson's course file: { lesson, finished, intro, questions } with 10 problems and 1 assignment. */
export const courseFileProblems = (file, lessonId) => [
  ...geCourseFile(file, lessonId, MLOPS),
  ...(Array.isArray(file?.questions) ? file.questions.flatMap(mlopsProblems) : []),
];
/** A finished lesson's extras: a cheat sheet and 5 MCQs (addresses on your own computer allowed inside code only). */
export const extrasProblems = (x, lessonId) => geExtras(x, lessonId, MLOPS);
/** A finished lesson's step-through (frames as lib/gecourse/frames.js gives, written by scripts/mlops-steps.mjs). */
export const stepsProblems = (lesson, lessonId) => [...geSteps(lesson, lessonId, MLOPS), ...stepCodeProblems(lesson)];
