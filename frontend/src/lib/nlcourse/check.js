// NLP course (slug nl): the same rules as the GenAI engineering course's (lib/gecourse/check.js; format in
// content/courses/nl/WRITING.md), run against this course's order, like the Deep learning course
// (lib/dlcourse/check.js). A finished lesson has a step-through (content/courses/nl/lessons/<id>.json), extras (cheat
// sheet and 5 MCQs, content/courses/nl/extras/<id>.json) and a course file (content/nlcourse/lessons/<id>.json: the
// intro card, 10 Python problems and 1 assignment).
//
// spaCy, sentence-transformers, Hugging Face Transformers, rank_bm25 and Whisper do not run in the browser's Python
// (Pyodide), so every practice item is a Python program in plain Python with re (the standard library), and numpy or
// scikit-learn where a lesson needs them, that works an NLP step out by hand: a regex, cleaning Tenglish, word counts,
// TF-IDF, n-grams, Jaccard, edit distance, cosine, an inverted index, BM25, precision@k, recall@k, MRR, WER, a
// threshold. Its data comes in each test's input lines or in a CSV file of one of the course datasets
// (content/nlcourse/datasets.json: messages.csv, reviews.csv, headlines.csv, bills.csv, notices.csv, queries.csv,
// jobs.csv, resumes.csv, voice_notes.csv), read with the csv module, so the hidden tests change the data. A problem
// that prints a number with decimals has a "tolerance" (lib/coding/stdio.js), and random numbers are seeded. spaCy and
// Hugging Face code appears only in the step-through and the cheat sheet, as comments to read and try in Google Colab.
import { courseFileProblems as geCourseFile, importsOf, STDLIB, stepsProblems as geSteps } from '../gecourse/check';
import DATASETS from '../../content/nlcourse/datasets.json';
import { lessonEntry } from './order';

export { HINTS, LABELS, LEVELS, NO_LINKS, PRACTICE, STAGES, STDLIB, codeOnly, extrasProblems, importsOf, introProblems, programProblems, wordsProblems } from '../gecourse/check';

const NL = { id: 'nl', lessonEntry };
/** The course datasets by file name: { "messages.csv": ["msg_id", ...] }. */
export const DATASET_COLUMNS = Object.fromEntries(DATASETS.datasets.map((d) => [d.file, d.columns.map((c) => c.name)]));
/** The packages a problem may load: none (plain Python with re), numpy, scikit-learn (as the Machine learning course). */
export const NL_PACKAGES = ['numpy', 'scikit-learn'];
/** The modules a step-through program may import: what the browser has (spaCy, Hugging Face lines are comments to read). */
export const STEP_MODULES = new Set([...STDLIB, 'numpy', 'sklearn']);
/** The libraries that run only in Google Colab: shown to read, never run here. */
export const COLAB_ONLY = /\b(?:spacy|sentence_transformers|SentenceTransformer|transformers|AutoTokenizer|AutoModel\w*|VitsModel|rank_bm25|BM25Okapi|faster_whisper|WhisperModel|whisper|torch|nltk|scipy)\b|\bpipeline\(/;

/** The first line of a CSV text: its column names (a quoted header is never used). */
const header = (csv) => String(csv || '').split('\n')[0].split(',').map((s) => s.trim());

/** The NLP course's own rules for one problem: plain Python (numpy or scikit-learn only when needed), each test's own
 *  data (input lines or a course CSV), no dtype or numpy repr in what it prints, a tolerance for decimals, seeded
 *  random numbers. */
export function nlProblems(q) {
  const bad = [];
  const at = (m) => bad.push(`${q?.id || '?'}: ${m}`);
  const pk = Array.isArray(q?.packages) ? q.packages : [];
  const tests = Array.isArray(q?.tests) ? q.tests : [];
  const csvs = (f) => Object.keys(f || {}).filter((n) => n.endsWith('.csv'));
  if (q?.packages !== undefined && !(pk.length > 0 && pk.every((p) => NL_PACKAGES.includes(p)))) at('packages: leave out for plain Python, or numpy and scikit-learn only (never pandas here)');
  const sol = String(q?.solution?.python || '');
  const mods = importsOf(sol);
  if (mods.includes('numpy') && !pk.includes('numpy')) at('packages: the solution imports numpy, so list "numpy"');
  if (mods.includes('sklearn') && !pk.includes('scikit-learn')) at('packages: the solution imports sklearn, so list "scikit-learn"');
  if (pk.includes('numpy') && !mods.includes('numpy')) at('packages: "numpy" is listed but the solution never imports it');
  if (pk.includes('scikit-learn') && !mods.includes('sklearn')) at('packages: "scikit-learn" is listed but the solution never imports it');
  if (!tests.every((t) => String(t?.in || '').trim() || csvs(t?.files).length > 0)) at('tests: every test gives its own data (input lines or a course CSV in files)');
  for (const [k, t] of tests.entries()) {
    for (const n of csvs(t?.files)) {
      const cols = DATASET_COLUMNS[n];
      if (!cols) at(`tests[${k}]: ${n} is not a course dataset (${Object.keys(DATASET_COLUMNS).join(', ')})`);
      else if (!header(t.files[n]).every((c) => cols.includes(c))) at(`tests[${k}]: ${n} has columns that are not in content/nlcourse/datasets.json`);
    }
  }
  if (JSON.stringify(q?.files) !== JSON.stringify(tests[0]?.files)) at('files: the first test\'s files (or none)');
  if (tests.some((t) => /dtype|np\.(int|float)64\(|array\(|matrix\(|<\d+x\d+ sparse/.test(String(t?.out || '')))) at('tests: an output prints a dtype, a numpy repr or a sparse matrix (print plain values)');
  if (tests.some((t) => /\b(nan|inf)\b/i.test(String(t?.out || '')))) at('tests: an output prints nan or inf');
  if (tests.some((t) => /\d\.\d/.test(String(t?.out || ''))) && !(q?.tolerance > 0)) at('tolerance: an output has decimals, so give a tolerance (0.01 for 2 decimals)');
  if (/\brandom\./.test(sol) && !/(random\.seed\(\s*\d+|default_rng\(\s*\d+|random_state\s*=\s*\d+)/.test(sol)) at('solution: random numbers need a seed (random.seed(0), np.random.default_rng(0) or random_state=0)');
  if (COLAB_ONLY.test(sol.split('\n').filter((l) => !/^\s*#/.test(l)).join('\n'))) at('solution: spaCy, Hugging Face, rank_bm25 and Whisper do not run here; work the step out by hand');
  return bad;
}

/** A step-through's programs run in plain Python (numpy, sklearn): spaCy, Hugging Face and Whisper only as comments. */
export function stepCodeProblems(lesson) {
  const bad = [];
  for (const [k, s] of (lesson?.steps || []).entries()) {
    const code = (s.prompt || []).join('\n');
    const odd = importsOf(code).filter((m) => !STEP_MODULES.has(m));
    if (odd.length) bad.push(`steps[${k}]: imports ${odd.join(', ')}; spaCy and Hugging Face lines are comments (code to read, try it in Google Colab)`);
    if (COLAB_ONLY.test(code) && !/Google Colab/.test(`${s.text} ${code}`)) bad.push(`steps[${k}]: spaCy or Hugging Face code needs the note: try it in Google Colab`);
  }
  return bad;
}

/** A finished lesson's course file: { lesson, finished, intro, questions } with 10 problems and 1 assignment. */
export const courseFileProblems = (file, lessonId) => [
  ...geCourseFile(file, lessonId, NL),
  ...(Array.isArray(file?.questions) ? file.questions.flatMap(nlProblems) : []),
];
/** A finished lesson's step-through (frames as lib/gecourse/frames.js gives, written by scripts/nl-steps.mjs). */
export const stepsProblems = (lesson, lessonId) => [...geSteps(lesson, lessonId, NL), ...stepCodeProblems(lesson)];
