// MLOps course: every piece of written course content keeps the format of content/courses/mlops/WRITING.md (the rules
// are lib/gecourse/check.js's, run against this course's order by ./check.js, plus this course's own rules: plain
// Python, numpy and pandas practice with each test's own data, a course dataset per CSV or JSON file, a tolerance for
// decimals, MLflow, DVC, FastAPI, Docker and Evidently only as comments in the step-through with the own computer note,
// and a graph beside the code where a step has one; this runs them on every finished lesson: its course file with
// "finished": true, its step-through and its extras). A lesson not finished yet is a slot: its title and video come
// from order.json and nothing else is checked. scripts/mlops-steps.mjs --check keeps the frames.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/mlops/course.json';
import ORDER from '../../content/mlopscourse/order.json';
import DATASETS from '../../content/mlopscourse/datasets.json';
import EXAM from '../../content/courses/mlops/exam.json';
import { CODE_ADDRESSES, DATASET_COLUMNS, JSON_KEYS, NO_LINKS, courseFileProblems, extrasProblems, linksOut, mlopsProblems, stepCodeProblems, stepsProblems, TEXTBOOK_TELUGU, wordsProblems } from './check';
import { fillSteps } from '../../../scripts/mlops-steps.mjs';
import { wordsProblems as geWordsProblems } from '../gecourse/check';
import { CHAPTERS, courseTotals, lessonEntry, lessonName, lessonsInOrder } from './order';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/mlopscourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/mlops/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/mlops/extras/*.json', { eager: true, import: 'default' }));
const QUIZZES = byName(import.meta.glob('../../content/courses/mlops/quizzes/*.json', { eager: true, import: 'default' }));
const START = byName(import.meta.glob('../../content/mlopscourse/start/*.json', { eager: true, import: 'default' }));
const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);
const read = (p) => readFileSync(new URL(p, import.meta.url), 'utf8');
// the 40 video files' names, "<number> <title>" (the file is "<number> <title>.mp4")
const VIDEOS = read('../../content/mlopscourse/videos.txt').trim().split('\n');
const WRITING = read('../../content/courses/mlops/WRITING.md');
const OVERVIEW_TEXT = read('../../content/courses/mlops/overview.json');
const csvRows = (f) => read(`../../content/mlopscourse/data/${f}`).trim().split('\n');

// the chapter and lesson titles exactly as the syllabus and the video files name them
const TITLES = [
  ['From notebook to project', ['Why notebooks break', 'Folders, scripts and settings', 'Virtual environments and versions', 'Testing data and models']],
  ['Tracking experiments', ['Why results get lost', 'MLflow tracking', 'Comparing runs', 'The model registry']],
  ['Versions for data', ['Why data needs versions', 'DVC step by step', 'Rebuilding an old result']],
  ['Serving predictions', ['Live or overnight predictions', 'An API that does not break', 'Checking the inputs', 'Overnight batch predictions']],
  ['Docker', ['What a container is', 'Writing a Dockerfile', 'Running the model in Docker', 'Docker Compose']],
  ['Automatic checks and releases', ['GitHub Actions', 'A quality gate for models', 'Building and publishing the image', 'Safe releases and rollback']],
  ['Watching a live model', ['Logs and health checks', 'Speed and errors', 'Data drift', 'When the model gets worse', 'Alerts that help']],
  ['Retraining', ['When to retrain', 'A retraining pipeline', 'Old model vs new model']],
  ['Bigger systems', ['Kubernetes, the idea', 'Feature stores, the idea', 'LLMOps - prompts, tests and cost']],
  ['Projects and interviews', ['Project - flat price service', 'Project - drift watcher', 'MLOps interview questions']],
];
const START_TITLES = [['mlops-start-what', '0.1', 'What is MLOps'], ['mlops-start-india', '0.2', 'MLOps around you in India'], ['mlops-start-tools', '0.3', 'Your tools']];

describe('the course shape', () => {
  it('Start here 0.1 to 0.3 (Chapter 0 of the syllabus), Chapters 1 to 10, 37 lessons: 40 video slots', () => {
    expect(ORDER.startHere.map((x) => [x.id, x.display, x.title])).toEqual(START_TITLES);
    expect(ORDER.startHere.every((x) => x.kind === 'video')).toBe(true);
    expect(CHAPTERS.map((c) => c.n)).toEqual(Array.from({ length: 10 }, (_, k) => k + 1));
    expect(lessonsInOrder()).toHaveLength(37);
    expect(ORDER.startHere.length + lessonsInOrder().length).toBe(40);
    for (const c of CHAPTERS) c.lessons.forEach((l, k) => { expect(l.display).toBe(`${c.n}.${k + 1}`); expect(l.id).toBe(`mlops-${c.n}-${k + 1}`); });
    expect(CHAPTERS.every((c) => c.lang === 'python' && c.id === `mlops-ch${c.n}`)).toBe(true);
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
    expect(lessonName('mlops-7-3')).toBe('7.3 Data drift');
    expect(courseTotals()).toMatchObject({ lessons: 37, chapters: 10 });
  });

  it('chapter and lesson titles are exactly the syllabus\'s', () => {
    expect(CHAPTERS.map((c) => [c.title, c.lessons.map((l) => l.title)])).toEqual(TITLES);
  });

  it('every video file name is "<number> <title>" of its slot, in course order (Upload many matches them)', () => {
    const slots = [...ORDER.startHere, ...lessonsInOrder()].map((x) => `${x.display} ${x.title}`);
    expect(VIDEOS).toHaveLength(40);
    expect(slots).toEqual(VIDEOS);
    expect(VIDEOS).toContain('7.3 Data drift');
    expect(VIDEOS).toContain('0.3 Your tools');
    expect(VIDEOS).toContain('9.1 Kubernetes, the idea');
    expect(VIDEOS).toContain('9.3 LLMOps - prompts, tests and cost');
    expect(VIDEOS).toContain('10.1 Project - flat price service');
  });

  it('course.json lists the same chapters and lessons as order.json, and the certificate needs the exam', () => {
    expect(COURSE.chapters.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])])).toEqual(CHAPTERS.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])]));
    expect(COURSE.certificate).toEqual({ title: 'MLOps, step by step', needs: 'the course exam' });
    expect(COURSE.title).toBe('MLOps, step by step');
  });

  it('every file belongs to a lesson in order.json, and all 37 lessons are finished, each with its three files', () => {
    for (const id of [...Object.keys(COURSE_FILES), ...Object.keys(STEPS), ...Object.keys(EXTRAS)]) expect(lessonEntry(id), id).not.toBeNull();
    const all = CHAPTERS.flatMap((c) => c.lessons.map((l) => l.id));
    expect(all.length).toBe(37);
    expect([...FINISHED].sort()).toEqual([...all].sort());
    for (const id of all) expect([!!STEPS[id], !!EXTRAS[id]], id).toEqual([true, true]);
  });

  it('every chapter has its quiz, and the course exam has 50 questions, 5 per chapter, 30 a try (3 from every chapter)', () => {
    expect(COURSE.chapters.map((c) => c.quiz)).toEqual(CHAPTERS.map((c, k) => `mlops-q${k + 1}`));
    expect(EXAM.course).toBe('mlops');
    expect(EXAM.questions.map((x) => x.id)).toEqual(CHAPTERS.flatMap((c) => [1, 2, 3, 4, 5].map((k) => `mlops-ch${c.n}-m${k}`)));
    expect(EXAM.questions.every((x) => x.type === 'mcq' && x.chapter === x.id.replace(/-m\d$/, ''))).toBe(true);
    expect([EXAM.settings.count, EXAM.settings.minutes]).toEqual([30, 70]);
    expect(EXAM.settings.mix).toEqual(CHAPTERS.map((c) => ({ chapters: [c.id], mcq: 3, practical: 0 })));
    expect(JSON.stringify(EXAM)).not.toMatch(/\p{Extended_Pictographic}|->|=>|\u2192/u);
    // no exam question repeats a chapter quiz question or a lesson quiz question
    const seen = new Set([...Object.values(QUIZZES).flatMap((x) => x.questions.map((y) => y.q)), ...Object.values(EXTRAS).flatMap((x) => x.quiz.map((y) => y.q))]);
    for (const x of EXAM.questions) expect(seen.has(x.q), x.id).toBe(false);
    expect(Object.keys(QUIZZES).sort()).toEqual(CHAPTERS.map((c) => `mlops-q${c.n}`).sort());
  });

  it('Start here has its three pages, with the same titles as order.json, Telugu first', () => {
    expect(Object.keys(START).sort()).toEqual(['mlops-start-india', 'mlops-start-tools', 'mlops-start-what']);
    for (const s of ORDER.startHere) expect([START[s.id].id, START[s.id].title, START[s.id].kind]).toEqual([s.id, s.title, s.kind]);
    expect(JSON.stringify(START)).not.toMatch(/\p{Extended_Pictographic}|->|=>|\u2192/u);
    expect(JSON.stringify(START)).not.toMatch(NO_LINKS);
    for (const id of ['mlops-start-what', 'mlops-start-india']) for (const x of START[id].inThisVideo) expect(x.text, x.title).toMatch(/^[^A-Za-z]*[\u0C00-\u0C7F]/);
    // the videos' numbers: the notebook model 2.69, the same model month by month, the versions used (real)
    const all = JSON.stringify(START);
    expect(all).toContain('2.69 lakh');
    expect(all).toContain('January లో 2.6 lakh, March లో 3.0, June లో 4.5, September లో 9.7');
    for (const v of ['3.19.0', '3.68.0', '0.170.9', '0.7.23', '9.2.0', 'Python 3.13.18']) expect(all).toContain(v);
    expect(all).toContain('It needs 85% to pass. You get 3 tries, 24 hours apart.');
  });
});

describe('the course data, defined once', () => {
  it('flats, months, requests, runs, hourly, sales and llm_calls as CSVs, metrics and live_metrics as JSON', () => {
    expect(DATASETS.datasets.map((d) => d.file)).toEqual(['flats.csv', 'months.csv', 'requests.csv', 'runs.csv', 'hourly.csv', 'sales.csv', 'llm_calls.csv']);
    expect(DATASET_COLUMNS['flats.csv']).toEqual(['size', 'metro_km', 'age', 'price']);
    expect(DATASET_COLUMNS['months.csv']).toEqual(['month', 'size', 'metro_km', 'age', 'price']);
    expect(DATASET_COLUMNS['requests.csv']).toEqual(['time', 'id', 'path', 'code', 'ms']);
    expect(JSON_KEYS['metrics.json']).toEqual(['error', 'worst', 'by_group']);
    for (const d of DATASETS.datasets) {
      expect(d.sample.split('\n')[0], d.id).toBe(d.columns.map((c) => c.name).join(','));
      expect(d.sample.length, d.id).toBeLessThan(8000);
      if (d.target) expect(d.columns.map((c) => c.name), d.id).toContain(d.target);
    }
    expect(JSON.stringify(DATASETS)).not.toMatch(NO_LINKS);
    expect(JSON.stringify(DATASETS)).not.toMatch(/\p{Extended_Pictographic}/u);
  });
  it('flats.csv is the project\'s real 1200 rows, the same file the videos\' DVC token names', () => {
    const rows = csvRows('flats.csv');
    expect(rows).toHaveLength(1201);
    expect(rows[0]).toBe('size,metro_km,age,price');
    expect(rows[1]).toBe('1100.0,0.9,2,65.4');
    expect(read('../../content/mlopscourse/data/flats.csv').length).toBe(21849);
  });
  it('months.csv is the 7.3 video\'s made-up data: 300 flats a month, average size 1,087, 1,124, 1,238, 1,406', () => {
    const rows = csvRows('months.csv').slice(1).map((r) => r.split(','));
    const avg = (m) => { const s = rows.filter((r) => r[0] === m).map((r) => Number(r[1])); return [s.length, Math.round(s.reduce((a, b) => a + b, 0) / s.length)]; };
    expect(['Jan', 'Mar', 'Jun', 'Sep'].map(avg)).toEqual([[300, 1087], [300, 1124], [300, 1238], [300, 1406]]);
    expect(rows.every((r) => Number(r[1]) >= 450 && Number(r[1]) <= 1666)).toBe(true);
  });
  it('requests.csv is the 7.2 video\'s simulated log: 1000 answers, 40 slower than 1000 ms, 5 errors', () => {
    const rows = csvRows('requests.csv').slice(1).map((r) => r.split(','));
    const ms = rows.map((r) => Number(r[4]));
    expect(rows).toHaveLength(1000);
    expect(Math.round(ms.reduce((a, b) => a + b, 0) / ms.length)).toBe(113);
    expect(ms.filter((x) => x > 1000)).toHaveLength(40);
    expect(rows.filter((r) => r[3] === '500')).toHaveLength(5);
  });
  it('the real project files are kept to read (never imported by the app)', () => {
    for (const f of ['src/train.py', 'src/app.py', 'src/batch.py', 'src/gate.py', 'src/retrain.py', 'src/watch.py', 'tests/test_flat.py', 'Dockerfile', 'compose.yaml', '.github/workflows/check.yml']) {
      expect(read(`../../content/mlopscourse/project/${f}`).length, f).toBeGreaterThan(50);
    }
    expect(read('../../content/mlopscourse/project/src/watch.py')).toContain('mark = "ALERT" if s > 0.2 else "watch" if s > 0.1 else "ok"');
  });
});

describe('WRITING.md keeps the rules for later writers', () => {
  it('the labels, the links that are not repeated, the study words, no keys, and the 10.1 step 6 rule', () => {
    for (const s of ['real', 'simulated', 'example', 'Kubernetes in 9.1', 'LLM prices in 9.3', '/me/courses/git', '/me/courses/ml/ml-19-', '/me/courses/dl/dl-16-', '/me/courses/ge/ge-10-',
      'box, ratio, percent, average, difference, count, wrong, new, old, empty, value, number, row, table, list, example, test, formula, equal, part, result, rule, warning, loss, free',
      'real-looking passwords or keys', 'which step catches', 'behind a reveal',
      'English term is the heading', 'Never coin a Telugu name', 'calculate', 'count']) expect(WRITING, s).toContain(s);
  });
  it('new words: the English term is the heading with a plain meaning, never a Telugu heading or a coined Telugu name', () => {
    expect(wordsProblems([{ en: 'PSI', meaning: 'How far the new data moved from the training data.' }])).toEqual([]);
    expect(wordsProblems([{ te: 'స్థిరత్వ సూచిక', en: 'PSI', meaning: 'x' }]).join()).toContain('no Telugu heading');
    expect(wordsProblems([{ en: 'పంపిణీ', meaning: 'x' }]).join()).toContain('the English term');
    expect(stepsProblems({ ...STEPS['mlops-7-3'], words: [{ te: 'పంపిణీ', en: 'distribution', meaning: 'x' }] }, 'mlops-7-3').join()).toContain('no Telugu heading');
    // the other courses keep their own rule: Telugu first, then the English term
    expect(geWordsProblems([{ en: 'PSI', meaning: 'x' }]).join()).toContain('Telugu script');
  });
  it('no lesson, cheat sheet, quiz, exam, practice or Start here text has a Telugu words heading, a లెక్క form or a coined Telugu name', () => {
    for (const [id, l] of Object.entries(STEPS)) for (const w of l.words) expect(Object.keys(w), id).toEqual(['en', 'meaning']);
    for (const [what, x] of Object.entries({ STEPS, EXTRAS, QUIZZES, COURSE_FILES, START, EXAM, OVERVIEW_TEXT })) {
      const m = JSON.stringify(x).match(new RegExp(`.{0,40}(?:${TEXTBOOK_TELUGU.source}).{0,40}`, 'u'));
      expect(m?.[0], what).toBeUndefined();
    }
  });
});

describe('the checker runs against this course\'s order and its own rules', () => {
  it('a lesson id of another course is refused', () => {
    expect(courseFileProblems({ lesson: 'nl-2-2' }, 'nl-2-2')).toEqual(['nl-2-2: not in order.json']);
    expect(stepsProblems({ id: 'mlops-7-3', course: 'nl' }, 'mlops-7-3').join('\n')).toContain('course: mlops');
  });
  it('refuses a test with no data of its own, a file that is not a course dataset, decimals without a tolerance, unseeded random numbers, a % glued to a number, mlflow in a solution', () => {
    const t = (out, data = '3\n') => ({ in: data, out });
    const good = { id: 'q', tolerance: 0.01, tests: [t('1.50'), t('2.25', '4\n')], solution: { python: 'import math\nprint(math.log(2))\n' } };
    expect(mlopsProblems(good)).toEqual([]);
    expect(mlopsProblems({ ...good, packages: ['torch'] }).join()).toContain('packages');
    expect(mlopsProblems({ ...good, packages: ['numpy'] }).join()).toContain('never imports it');
    expect(mlopsProblems({ ...good, tests: [t('1.50'), { in: '', out: '2' }] }).join()).toContain('its own data');
    expect(mlopsProblems({ ...good, tests: [t('1.50'), { in: '', out: '2', files: { 'marks.csv': 'a\n1\n' } }] }).join()).toContain('not a course dataset');
    expect(mlopsProblems({ ...good, tests: [t('1.50'), { in: '', out: '2', files: { 'flats.csv': 'size,rooms\n1,2\n' } }] }).join()).toContain('columns');
    expect(mlopsProblems({ ...good, tests: [t('1.50'), { in: '', out: '2', files: { 'metrics.json': '{"error": 2.69, "owner": "x"}' } }] }).join()).toContain('keys');
    expect(mlopsProblems({ ...good, tolerance: undefined }).join()).toContain('tolerance');
    expect(mlopsProblems({ ...good, solution: { python: 'import random\nx = random.random()\n' } }).join()).toContain('seed');
    expect(mlopsProblems({ ...good, tests: [t('1.50'), t('error 5%', '5\n')] }).join()).toContain('percent');
    expect(mlopsProblems({ ...good, tests: [t('1.50'), t('np.float64(0.5)', '5\n')] }).join()).toContain('numpy repr');
  });
  it('a step-through may show MLflow, DVC, FastAPI, Docker and Evidently only as comments, with the own computer note', () => {
    const step = (prompt, text = 'x') => ({ steps: [{ prompt, text }] });
    expect(stepCodeProblems(step(['import numpy as np', '# MLflow, to read (run it on your own computer):', '# import mlflow']))).toEqual([]);
    expect(stepCodeProblems(step(['import mlflow'])).join()).toContain('imports mlflow');
    expect(stepCodeProblems(step(['from fastapi import FastAPI'])).join()).toContain('imports fastapi');
    expect(stepCodeProblems(step(['x = 1', '# r = Report([DataDriftPreset()])  # Evidently'])).join()).toContain('own computer');
    // yaml is the library (import yaml, yaml.safe_load), not the file name config.yaml
    expect(stepCodeProblems(step(['print("config.yaml")', 'cfg = {"seed": 7}  # from config.yaml']))).toEqual([]);
    expect(stepCodeProblems(step(['# cfg = yaml.safe_load(open("config.yaml"))'])).join()).toContain('own computer');
    expect(stepCodeProblems(step(['# import yaml'])).join()).toContain('own computer');
  });
  it('an address on your own computer (http://localhost:8000, http://api:8000) is allowed inside code only; every other link is refused', () => {
    const mlops = (x) => linksOut(x, { codeAddresses: CODE_ADDRESSES });
    expect(mlops({ text: 'x', prompt: ['# curl http://localhost:8000/health', '# API_URL: http://api:8000'], answer: ['http://api:8000/predict'] })).toBe(false);
    expect(mlops({ cheatSheet: { syntax: [{ code: 'url = "http://localhost/predict"' }] } })).toBe(false);
    expect(mlops({ solution: { python: 'print("http://api:8000")' } })).toBe(false);
    expect(mlops({ text: 'open http://localhost:8000', prompt: ['x = 1'] })).toBe(true); // in the text: refused
    expect(mlops({ prompt: ['# https://localhost:8000'] })).toBe(true);
    expect(mlops({ prompt: ['# http://example.com:80/x'] })).toBe(true);
    expect(mlops({ prompt: ['# http://localhost.example.org'] })).toBe(true);
    expect(mlops({ prompt: ['# http://api/predict'] })).toBe(true); // a bare name needs its port
    expect(mlops({ prompt: ['# www.example.org'] })).toBe(true);
    expect(linksOut({ prompt: ['# http://localhost:8000'] })).toBe(true); // other courses keep the plain rule
    // the course's own checker uses it: a cheat sheet and a step with http://api:8000 in code pass, in a note they do not
    const ex = EXTRAS['mlops-7-3'];
    const withCode = { ...ex, cheatSheet: { ...ex.cheatSheet, syntax: [...ex.cheatSheet.syntax.slice(0, 4), { code: '# own computer: requests.post("http://api:8000/predict")', note: 'A service by its name.' }] } };
    expect(extrasProblems(withCode, 'mlops-7-3')).toEqual([]);
    const withNote = { ...withCode, cheatSheet: { ...withCode.cheatSheet, syntax: [...ex.cheatSheet.syntax.slice(0, 4), { code: 'x = 1', note: 'Open http://api:8000 in the browser.' }] } };
    expect(extrasProblems(withNote, 'mlops-7-3').join()).toContain('no links');
  });
});

describe.each(FINISHED)('finished lesson %s', (id) => {
  it('its course file: the intro card, 10 Python problems and 1 assignment', () => {
    expect(courseFileProblems(COURSE_FILES[id], id)).toEqual([]);
  });
  it('4 Easy, 4 Medium, 2 Hard, then the assignment (Medium or Hard), each with 6 tests whose data differ', () => {
    const qs = COURSE_FILES[id].questions;
    expect(qs.map((q) => q.level)).toEqual(['Easy', 'Easy', 'Easy', 'Easy', 'Medium', 'Medium', 'Medium', 'Medium', 'Hard', 'Hard', qs[10].level]);
    expect(['Medium', 'Hard']).toContain(qs[10].level);
    for (const q of qs) {
      expect(q.tests, q.id).toHaveLength(6);
      expect(new Set(q.tests.map((t) => JSON.stringify([t.in, t.files || null]))).size, q.id).toBe(6);
    }
  });
  it('its step-through: 4 to 7 steps, one guess, one common mistake, the new words', () => {
    expect(STEPS[id], `${id}: content/courses/mlops/lessons/${id}.json`).toBeTruthy();
    expect(stepsProblems(STEPS[id], id)).toEqual([]);
    expect(wordsProblems(STEPS[id].words)).toEqual([]);
  });
  it('its step text is Telugu-first: every step opens with a Telugu sentence', () => {
    for (const s of STEPS[id].steps) expect(s.text, s.title).toMatch(/^[^A-Za-z]*[\u0C00-\u0C7F]/);
  });
  it('its extras: a cheat sheet and 5 MCQs', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
  });
  it('the frames are what scripts/mlops-steps.mjs writes', () => {
    expect(STEPS[id]).toEqual(fillSteps(STEPS[id]));
  });
  it('no emojis, no arrows, no real-looking keys anywhere', () => {
    const all = JSON.stringify([COURSE_FILES[id], STEPS[id], EXTRAS[id]]);
    expect(all).not.toMatch(/\p{Extended_Pictographic}/u);
    expect(all).not.toMatch(/->|=>|\u2192/);
    expect(all).not.toMatch(/\b(?:sk-[A-Za-z0-9]{8,}|AKIA[A-Z0-9]{8,}|ghp_[A-Za-z0-9]{8,})|password\s*[=:]\s*["'][^"']+["']/i);
  });
});

describe('Chapters 1 to 3 use the videos\' numbers (real runs), with their graphs beside the code', () => {
  const answers = (id) => STEPS[id].steps.map((x) => x.answer.join('\n')).join('\n');
  const charts = (id) => STEPS[id].steps.map((x) => x.chart).filter(Boolean).map((c) => [c.kind, c.title, c.labels, c.series.map((x) => x.values)]);
  it.each([
    ['mlops-1-1', ['72.0\n84.0', 'once    100.7 sq metres', 'twice   9.35 sq metres', '1200 sq ft gives 64.8 lakh', 'same flat in m2 gives -4.8 lakh', 'best 2.61 worst 3.34', 'with a seed: 2.69 2.69 2.69']],
    ['mlops-1-2', ['error 2.69 lakh', 'features: [size]                   error 4.27', 'features: [size, metro_km]         error 3.4']],
    ['mlops-1-3', ['numpy 2: AttributeError: `np.float_` was removed in the NumPy 2.0 release', 'InconsistentVersionWarning', 'TypeError: __cinit__() takes exactly 3 positional arguments (4 given)', '5 packages, 5 pinned with ==']],
    ['mlops-1-4', ['5 passed in 0.75s', 'error 10923.68 lakh', '2 failed, 3 passed', '40 zeros 6.04 lakh']],
    ['mlops-2-1', ['best depth 8 error 3.48 lakh', '27 tries a day x 20 days = 540 results']],
    ['mlops-2-2', ['run linear     error 2.69', 'run forest 300 error 3.00', "untrusted types ['sklearn.tree._tree.Tree']"]],
    ['mlops-2-3', ['tree full train 0.01 test 3.96', 'forest 300 one answer  26.1 ms', 'tree full  worst answer 21.2 lakh wrong', 'gap 0.03, seed noise 0.06']],
    ['mlops-2-4', ["Created version '1' of model 'flat-price'", 'v2 live: 69.5', 'back to v1: 67.0', 'Registered model alias liv not found']],
    ['mlops-3-1', ['error 2.69 lakh', 'error 3.18 lakh', '11a0cd5dc45e4b605e8e...', '14c0584b613208235437...', 'error 2.75, not 2.69']],
    ['mlops-3-2', ['- md5: 11a0cd5dc45e4b605e8e118de0eac48b', '  size: 21849', 'the token is 90 bytes', 'ERROR: failed to pull data']],
    ['mlops-3-3', ['wrong data version error 3.18', 'seed 8, not 7      error 2.75', "Stage 'train' didn't change, skipping"]],
  ])('%s', (id, want) => {
    const a = answers(id);
    for (const w of want) expect(a, w).toContain(w);
  });
  it('the graphs are the videos\' GRAPH lines', () => {
    expect(['mlops-1-1', 'mlops-1-2', 'mlops-1-4', 'mlops-2-1', 'mlops-2-2', 'mlops-2-3', 'mlops-2-4', 'mlops-3-1', 'mlops-3-2', 'mlops-3-3'].flatMap(charts)).toEqual([
      ['bars', 'Average flat size', ['sq feet', 'once', 'twice'], [[1084, 101, 9]]],
      ['bars', 'Error, same code, 6 runs (lakh)', ['1', '2', '3', '4', '5', '6'], [[3.09, 3.07, 2.61, 2.86, 2.74, 3.34]]],
      ['bars', 'Average error (lakh)', ['size', '+ metro', '+ age'], [[4.27, 3.4, 2.69]]],
      ['bars', 'Average error (lakh)', ['clean data', '1 bad row'], [[3, 10924]]],
      ['bars', 'Average error (lakh)', ['clean', '40 zeros'], [[2.69, 6.04]]],
      ['line', 'Error by depth (lakh)', ['1', '2', '3', '4', '5', '6', '8', '10', '15'], [[8.13, 5.88, 4.97, 4.38, 4.05, 3.84, 3.48, 3.78, 3.88]]],
      ['bars', 'Test error (lakh)', ['linear', 'tree 3', 'tree full', 'forest 50', 'forest 300'], [[2.69, 4.97, 3.96, 3.06, 3.0]]],
      ['bars', 'Test error (lakh)', ['linear', 'forest 300', 'forest 50', 'tree full', 'tree 3'], [[2.69, 3.0, 3.06, 3.96, 4.97]]],
      ['bars', 'Train error and test error', ['linear', 'forest', 'tree full'], [[2.86, 1.24, 0.01], [2.69, 3.0, 3.96]]],
      ['bars', 'Time for one answer (ms)', ['linear', 'forest 50', 'forest 300'], [[0.5, 3.5, 26.1]]],
      ['bars', 'Same flat, price from live (lakh)', ['v1 live', 'v2 live', 'back to v1'], [[67.0, 69.5, 67.0]]],
      ['bars', 'Same code, same seed (lakh)', ['1200 rows', '1800 rows'], [[2.69, 3.18]]],
      ['bars', 'Rows in flats.csv', ['v1', 'main (v2)'], [[1200, 1800]]],
      ['bars', 'Error when one key is missing', ['all 5 keys', 'data', 'order', 'seed'], [[2.69, 3.18, 2.75, 2.75]]],
    ]);
    expect(charts('mlops-1-3')).toEqual([]);
  });
  it('1.1\'s -4.8 lakh is the video\'s run, said so; the md5 of flats.csv is the real file\'s', () => {
    expect(STEPS['mlops-1-1'].steps[2].text).toContain('Video లో real run');
    expect(STEPS['mlops-1-1'].steps[2].text).toContain('-4.8 lakh');
    expect(read('../../content/mlopscourse/data/flats.csv').length).toBe(21849);
  });
});

describe('Chapters 4 to 6 use the videos\' numbers, with their graphs beside the code', () => {
  const answers = (id) => STEPS[id].steps.map((x) => x.answer.join('\n')).join('\n');
  const charts = (id) => STEPS[id].steps.map((x) => x.chart).filter(Boolean).map((c) => [c.kind, c.title, c.labels, c.series.map((x) => x.values), c.line?.value ?? null]);
  it.each([
    ['mlops-4-1', ['one by one: 7.4 seconds', 'together:   0.001 seconds', 'together is 7400 times faster', '50000 messages: overnight']],
    ['mlops-4-2', ['load every time: 60 ms', 'load once:       12 ms', '/predict 200 {"price_lakh": 69.5, "version": "1"}', '/health {"ok": false}', '/predict 500 Internal Server Error']],
    ['mlops-4-3', ['size 120000: 7531.0 lakh', 'size      0: -5.8 lakh', 'size    112: 1.2 lakh', "size '1200 sqft': Input should be a valid number, unable to parse string as a number", 'training sizes: 450 to 1666']],
    ['mlops-4-4', ['rejected ids: [11, 78, 501, 9001]', 'the real run: 20000 read, 19995 priced, 5 rejected', '2000 flats came with size 0: too many bad rows, stop', '1, 924.0, 4.3, 4, 49.4, 1, 2027-01-01']],
    ['mlops-5-1', ['memory while running: 121 MB', 'image on disk: 720 MB', 'libraries: 390 MB = 54 percent of the image']],
    ['mlops-5-2', ['build times (real): first 27.9 s, again 0.4 s, code changed 0.5 s', "good: from line 5: ['COPY']  0.5 s (real)", "bad: from line 3: ['COPY', 'RUN pip']  41.5 s (real)"]],
    ['mlops-5-3', ['no -p           curl: (7) failed to connect', 'host 127.0.0.1  Connection reset by peer', 'problem 3 (real): docker ps -a > flat Exited (3)', 'docker logs > FileNotFoundError: models/model.joblib', '{"price_lakh":69.5,"version":"1"}']],
    ['mlops-5-4', ['http://api:8000        1200 sq ft flat: 69.5 lakh', 'http://localhost:8000  price not available now (Connection refused)', 'API_URL: http://prices:8000']],
    ['mlops-6-1', ['5 spaces | - run: pip install', '6 spaces | - run: pytest -q', 'cron 30 20 * * * runs at 2:00 am in India']],
    ['mlops-6-2', ['average error 2.69 lakh', 'worst answer  10.1 lakh', 'group small 2.65', 'group big 2.91', 'group far 2.46', 'tree, depth 5     4.05  above the limit', 'line: live + 0.1 = 2.79', 'FAIL group far (>8km): 6.38', 'FAIL worst answer 20.7', 'FAIL small: 5.8']],
    ['mlops-6-3', ['ghcr.io      which shop', 'v1.4         which version', 'a cloud registry  inside your own cloud']],
    ['mlops-6-4', ['all at once: wrong answers 2060', 'v2 served 50 then stopped', 'canary: wrong answers 11']],
  ])('%s', (id, want) => {
    const a = answers(id);
    for (const w of want) expect(a, w).toContain(w);
  });
  it('the graphs are the videos\' GRAPH lines', () => {
    expect(['mlops-4-1', 'mlops-4-2', 'mlops-4-3', 'mlops-5-1', 'mlops-5-2', 'mlops-6-2', 'mlops-6-4'].flatMap(charts)).toEqual([
      ['bars', '20,000 prices (seconds)', ['one by one', 'together'], [[7.4, 0.001]], null],
      ['bars', 'One answer, forest model (ms)', ['load every time', 'load once'], [[60, 12]], null],
      ['bars', 'Price the model gave (lakh)', ['1200', '120000'], [[69.5, 7531.0]], null],
      ['bars', 'Our real box (MB)', ['memory', 'libraries', 'whole image'], [[121, 390, 720]], null],
      ['bars', 'Build time (seconds)', ['first', 'again', 'code changed'], [[27.9, 0.4, 0.5]], null],
      ['bars', 'After one code change (seconds)', ['good order', 'bad order'], [[0.5, 41.5]], null],
      ['bars', 'Error of each new model (lakh)', ['same', 'no age', 'tree 5', 'forest'], [[2.69, 3.4, 4.05, 3.0]], 2.79],
      ['bars', 'Error by group (lakh)', ['average', 'small', 'big', 'far'], [[3.36, 3.93, 3.4, 6.38]], 5],
      ['bars', 'People who got a bad price', ['all at once', 'canary'], [[2060, 11]], null],
    ]);
    for (const id of ['mlops-4-4', 'mlops-5-3', 'mlops-5-4', 'mlops-6-1', 'mlops-6-3']) expect(charts(id), id).toEqual([]);
  });
  it('the labels: 6.1\'s two pushes are an example, 6.4\'s two stories simulated, 6.2\'s groups the course\'s rule; 6.3 names no cloud brand', () => {
    expect(STEPS['mlops-6-1'].steps[2].text).toContain('example');
    expect(STEPS['mlops-6-4'].steps[2].title).toContain('(simulated)');
    expect(STEPS['mlops-6-2'].steps[3].text).toContain('small అంటే size 900 లోపు, big అంటే 1250 లేదా ఎక్కువ, far అంటే metro కి 8 km పైన');
    expect(JSON.stringify(DATASETS)).toContain('{\\"small\\": 2.65, \\"big\\": 2.91, \\"far\\": 2.46}');
    expect(STEPS['mlops-5-4'].steps[1].prompt.join('\n')).toContain('API_URL: http://api:8000');
    expect(answers('mlops-6-3')).toContain('a cloud registry');
  });
});

describe('the sample lesson 7.3 uses the video\'s numbers', () => {
  const answers = () => STEPS['mlops-7-3'].steps.map((x) => x.answer.join('\n')).join('\n');
  const charts = () => STEPS['mlops-7-3'].steps.map((x) => x.chart).filter(Boolean);
  it('example 1: average size 1,087 to 1,406 and error 2.6, 3.0, 4.5, 9.7 lakh; September\'s last box 75 percent', () => {
    const a = answers();
    expect(a).toContain('Jan avg size 1087 sq ft | error 2.6 lakh');
    expect(a).toContain('Sep avg size 1406 sq ft | error 9.7 lakh');
    expect(a).toContain('box 5: training 20 percent, September 75 percent');
  });
  it('PSI by hand 0.069 + 0.041 + 0.067 = 0.177; the real run 0.03, 0.04, 0.56, 1.83 with the alarm in June', () => {
    const a = answers();
    for (const s of ['part 0.069', 'part 0.041', 'part 0.067', 'PSI 0.177', 'Jan PSI 0.03 quiet', 'Mar PSI 0.04 quiet', 'Jun PSI 0.56 ALARM', 'Sep PSI 1.83 ALARM']) expect(a).toContain(s);
    expect(STEPS['mlops-7-3'].steps[4].guess.answer).toBe(1);
    expect(a).toContain('false alarm 54 percent with 20 flats, 0 percent with 300');
    expect(a).toContain('Avg error: 9.0 lakh!');
  });
  it('code left, graph right: the four graphs of the video, with their numbers', () => {
    expect(charts().map((c) => [c.kind, c.labels, c.series.map((s) => s.values)])).toEqual([
      ['line', ['Jan', 'Mar', 'Jun', 'Sep'], [[2.6, 3.0, 4.5, 9.7]]],
      ['bars', ['<900', '900+', '1034+', '1120+', '1250+'], [[20, 20, 20, 20, 20], [1, 3, 7, 14, 75]]],
      ['bars', ['A', 'B', 'C'], [[0.2, 0.3, 0.5], [0.1, 0.2, 0.7]]],
      ['line', ['Jan', 'Mar', 'Jun', 'Sep'], [[0.03, 0.04, 0.56, 1.83]]],
      ['bars', ['20 flats', '300 flats'], [[54, 0]]],
    ]);
    expect(charts()[3].line).toEqual({ name: 'alarm line 0.2', value: 0.2 });
    expect(STEPS['mlops-7-3'].steps[0].frames[0].views.map((v) => v.kind)).toEqual(['console', 'chart', 'console']);
  });
  it('the practice keeps the video\'s numbers where it uses them', () => {
    const qs = COURSE_FILES['mlops-7-3'].questions;
    expect(qs[2].tests[0].out).toBe('PSI 0.177');
    expect(qs[7].tests[0].out).toBe('Jan 0.03 ok\nMar 0.04 ok\nJun 0.56 ALARM\nSep 1.83 ALARM\nfirst alarm Jun');
    expect(qs[0].tests[1].out).toBe('total 300\n0.01 0.03 0.07 0.14 0.75');
  });
});

describe('Chapters 7 to 10 use the videos\' numbers, with their graphs beside the code', () => {
  const answers = (id) => STEPS[id].steps.map((x) => x.answer.join('\n')).join('\n');
  const charts = (id) => STEPS[id].steps.map((x) => x.chart).filter(Boolean).map((c) => [c.kind, c.title, c.labels, c.series.map((x) => x.values), c.line?.value ?? null]);
  it.each([
    ['mlops-7-1', ['"time": "2027-01-01T15:24:38", "id": "03a118fa"', '"ms": 70.1', '/predict 200 70.1', '/predict 422 0.8', '/predict 200 3.0']],
    ['mlops-7-2', ['average 113 ms', 'p50 41 ms', 'p95 79 ms', 'p99 2070 ms', 'slow rows 40 of 1000']],
    ['mlops-7-4', ['Jan  error 2.8 lakh', 'Aug  error 9.6 lakh', 'PSI at most 0.02 every month: quiet', "video bias: {'Feb': 0.3, 'Mar': 0.9, 'May': 4.7, 'Jun': 6.1, 'Aug': 9.6}"]],
    ['mlops-7-5', ['rule A | false 29 | real 1 | found in hour 1', 'rule B | false 0 | real 1 | found in hour 3']],
    ['mlops-8-1', ['never retrain: average error over the year 5.43', 'every month   average 3.23  retrains 12', 'trigger at 4  average 3.54  retrains 3']],
    ['mlops-8-2', ['run 1: new 2.87, live 2.89, gate STOP: new is not better', 'run 2: new 3.99, live 8.06, gate open', 'run 3: STOP at check (5 percent bad rows)']],
    ['mlops-8-3', ['old 2.77  new 4.69', 'old 7.76  new 3.86', 'B won 2000 of 2000', 'wins 26 against 24', 'difference from a coin: 1 flat']],
    ['mlops-9-1', ['9 pm   12000 users  20 boxes', '1 am     300 users   2 boxes', 'app with festival peaks:   a ready cloud service']],
    ['mlops-9-2', ['size only: average error 13.20 lakh', 'average error 2.93 lakh', 'notebook said 2.52, live gave 2.93', 'average error 745 lakh']],
    ['mlops-9-3', ['v7 48 of 50, v8 41 of 50, 7 refund questions fail', 'first:        Rs 2700', 'short prompt: Rs 1800', '+ cache:      Rs 1260']],
    ['mlops-10-1', ['Numbers: error 2.69, p95 79 ms', 'our real run: 6 passed, gate open, health ok true: caught by nothing']],
    ['mlops-10-2', ['metro_km  PSI 0.43  ALERT', '2027-01-03  7.37   0.01  0.02  300', 'rows 300 | missing 0']],
    ['mlops-10-3', ['PSI 0.56 error 2.9: data drift', 'PSI 0.03 error 9.0: concept drift', '"Our average was 113 ms, but p99 was 2 seconds"']],
  ])('%s', (id, want) => {
    const a = answers(id);
    for (const w of want) expect(a, w).toContain(w);
  });
  it('the graphs are the videos\' GRAPH lines (10.3 borrows 7.2\'s and says so)', () => {
    expect(['mlops-7-2', 'mlops-7-4', 'mlops-7-5', 'mlops-8-1', 'mlops-8-2', 'mlops-8-3', 'mlops-9-1', 'mlops-9-2', 'mlops-9-3', 'mlops-10-2', 'mlops-10-3'].flatMap(charts)).toEqual([
      ['bars', '1000 answers (milliseconds)', ['average', 'p50', 'p95', 'p99'], [[113, 41, 79, 2070]], null],
      ['line', 'Average error (lakh)', ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug'], [[2.8, 2.6, 2.9, 3.7, 5, 6.3, 7.8, 9.6]], null],
      ['bars', 'Average miss, with its sign (lakh)', ['Feb', 'Mar', 'May', 'Jun', 'Aug'], [[0.3, 0.9, 4.7, 6.1, 9.6]], null],
      ['bars', 'Error: all 300 vs only 20 (lakh)', ['Jan', 'Mar', 'May', 'Aug'], [[2.8, 2.9, 5, 9.6], [2.4, 2.6, 6, 10.6]], null],
      ['bars', 'Alerts in 30 days', ['rule A', 'rule B'], [[29, 0], [1, 1]], null],
      ['line', 'Error each month (lakh)', ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D'], [[2.8, 2.8, 2.6, 2.6, 2.9, 3.4, 4.9, 6, 7.8, 9.1, 10, 10.3]], null],
      ['line', 'Error each month (lakh)', ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D'], [[2.8, 2.8, 2.6, 2.6, 2.8, 3.3, 4.5, 5.3, 6.5, 7.4, 7.8, 7.6], [2.8, 2.8, 2.5, 2.6, 2.8, 3.1, 3.9, 4, 3.9, 3.9, 3.5, 2.9]], null],
      ['bars', 'Average error over the year', ['never', 'monthly', 'trigger'], [[5.43, 3.23, 3.54]], null],
      ['bars', 'Error on the newest month (lakh)', ['live (v1)', 'new (v2)'], [[8.06, 3.99]], null],
      ['bars', 'Error (lakh)', ['last year', 'this month'], [[2.77, 7.76], [4.69, 3.86]], null],
      ['bars', 'Error on this month (lakh)', ['A', 'B'], [[3.86, 3.31]], null],
      ['bars', 'Boxes running (example day)', ['6 am', '12 pm', '6 pm', '9 pm', '1 am'], [[2, 6, 14, 20, 2]], null],
      ['bars', 'Average error (lakh)', ['size only', '+ area rate'], [[13.2, 2.93]], null],
      ['bars', 'Average error (lakh)', ['in notebook', 'live'], [[2.52, 2.93]], null],
      ['bars', 'Cost per day (Rs, example price)', ['first', 'short prompt', '+ cache'], [[2700, 1800, 1260]], null],
      ['bars', 'PSI on day 2', ['size', 'metro_km', 'age'], [[0.05, 0.43, 0.01]], 0.2],
      ['bars', 'From 7.2: 1000 answers (milliseconds)', ['average', 'p50', 'p95', 'p99'], [[113, 41, 79, 2070]], null],
    ]);
    for (const id of ['mlops-7-1', 'mlops-10-1']) expect(charts(id), id).toEqual([]);
  });
  it('the labels: Kubernetes in 9.1 and the LLM prices in 9.3 are examples; 10.1 step 6 keeps its answer behind the reveal, from the real run', () => {
    expect(STEPS['mlops-9-1'].steps[2].title).toContain('(example)');
    expect(STEPS['mlops-9-3'].steps[3].text).toContain('example');
    expect(STEPS['mlops-10-1'].steps[3].guess.explain).toContain('Real run');
    expect(STEPS['mlops-10-1'].steps[3].text).toContain('guess');
    for (const id of ['mlops-7-2', 'mlops-7-4', 'mlops-7-5', 'mlops-8-1', 'mlops-8-3', 'mlops-9-2']) expect(JSON.stringify(STEPS[id].steps.filter((x) => x.chart).map((x) => x.title)), id).toMatch(/simulated/);
    expect(STEPS['mlops-10-3'].steps[3].text).toContain('lesson 7.2 నుంచి');
    expect(COURSE_FILES['mlops-9-1'].questions[7].prompt).toContain('simplified rule');
  });
});
