// Machine learning course: every piece of written course content keeps the format of content/courses/ml/WRITING.md
// (the rules are lib/gecourse/check.js's, run against this course's order by ./check.js, plus this course's own rules:
// numpy, pandas and scikit-learn, a course dataset per test, a tolerance for decimals, random_state where a model
// shuffles; this runs them on every finished lesson: its course file with "finished": true, its step-through and its
// extras). A lesson not finished yet is a slot: its title and video come from order.json and nothing else is checked.
// scripts/ml-steps.mjs --check keeps the frames.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/ml/course.json';
import ORDER from '../../content/mlcourse/order.json';
import DATASETS from '../../content/mlcourse/datasets.json';
import { DATASET_COLUMNS, courseFileProblems, extrasProblems, mlProblems, stepsProblems, wordsProblems } from './check';
import { fillSteps } from '../../../scripts/ml-steps.mjs';
import { CHAPTERS, courseTotals, lessonEntry, lessonName, lessonsInOrder } from './order';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/mlcourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/ml/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/ml/extras/*.json', { eager: true, import: 'default' }));
const START = byName(import.meta.glob('../../content/mlcourse/start/*.json', { eager: true, import: 'default' }));
const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);
// the 96 video files' names, "<number> <title>" (the file is "<number> <title>.mp4")
const VIDEOS = readFileSync(new URL('../../content/mlcourse/videos.txt', import.meta.url), 'utf8').trim().split('\n');

// the chapter and lesson titles exactly as the syllabus and the video files name them
const TITLES = [
  ['ML foundations', ['Features and labels', 'Types of learning', 'Regression vs classification', 'Train, validation and test split', 'Overfitting and underfitting', 'Bias and variance', 'The ML workflow']],
  ['Preparing data', ['First look at a dataset', 'Missing values', 'Outliers', 'Encoding categories', 'Feature scaling', 'Pipelines', 'Data leakage']],
  ['Linear regression', ['Line of best fit', 'Cost function', 'Gradient descent', 'Multiple linear regression', 'Polynomial regression', 'Assumptions and residuals', 'Regression metrics']],
  ['Regularisation', ['Why regularise', 'Ridge regression', 'Lasso regression', 'Elastic Net']],
  ['Logistic regression', ['From line to probability', 'Decision boundary and threshold', 'Log loss', 'Multi-class classification', 'Imbalanced classes']],
  ['Classification metrics', ['Confusion matrix', 'Accuracy, precision, recall', 'F1 and picking the metric', 'ROC curve and AUC', 'Precision-recall curve']],
  ['KNN and Naive Bayes', ['K-nearest neighbours', 'Choosing k and distance', 'Naive Bayes', 'Spam filter with Naive Bayes']],
  ['Support vector machines', ['Maximum margin', 'Soft margin and C', 'Kernels', 'SVM for regression']],
  ['Decision trees', ['How a tree decides', 'Gini and entropy', 'Depth and pruning', 'Regression trees', 'Feature importance']],
  ['Ensembles', ['Wisdom of the crowd', 'Bagging', 'Random forest', 'Boosting idea', 'AdaBoost and gradient boosting', 'XGBoost and LightGBM', 'Voting and stacking']],
  ['Validation and tuning', ['Cross-validation', 'Grid search', 'Randomised search', 'Learning curves', 'Comparing models fairly']],
  ['Feature engineering', ['Making new features', 'Selecting features', 'Fixing imbalance with resampling', 'Text features']],
  ['Clustering', ['K-means', 'Choosing k', 'Hierarchical clustering', 'DBSCAN', 'Customer segmentation']],
  ['Dimensionality reduction', ['Too many features', 'PCA', 'Explained variance', 'Seeing high-dimensional data']],
  ['Anomalies and association rules', ['Anomaly detection', 'Market basket analysis']],
  ['Time series', ['Trend and seasonality', 'Splitting by time', 'ARIMA basics', 'Forecasting with ML']],
  ['Recommenders', ['Content-based recommendations', 'Collaborative filtering']],
  ['Responsible ML', ['Explaining predictions', 'Fairness and bias', 'Model cards']],
  ['Deploying a model', ['Saving a model', 'A prediction API', 'A demo app']],
  ['Projects and interviews', ['Project - flat price predictor', 'Project - loan default model', 'Project - telecom churn', 'Project - customer segments', 'ML interview questions']],
];
const START_TITLES = [['ml-start-what', '0.1', 'What is machine learning'], ['ml-start-learns', '0.2', 'How a model learns'], ['ml-start-india', '0.3', 'ML around you in India'], ['ml-start-tools', '0.4', 'Your tools']];

describe('the course shape', () => {
  it('Start here 0.1 to 0.4 (Chapter 0 of the syllabus), Chapters 1 to 20, 92 lessons: 96 video slots', () => {
    expect(ORDER.startHere.map((x) => [x.id, x.display, x.title])).toEqual(START_TITLES);
    expect(ORDER.startHere.every((x) => x.kind === 'video')).toBe(true);
    expect(CHAPTERS.map((c) => c.n)).toEqual(Array.from({ length: 20 }, (_, k) => k + 1));
    expect(lessonsInOrder()).toHaveLength(92);
    expect(ORDER.startHere.length + lessonsInOrder().length).toBe(96);
    for (const c of CHAPTERS) c.lessons.forEach((l, k) => { expect(l.display).toBe(`${c.n}.${k + 1}`); expect(l.id).toBe(`ml-${c.n}-${k + 1}`); });
    expect(CHAPTERS.every((c) => c.lang === 'python' && c.id === `ml-ch${c.n}`)).toBe(true);
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
    expect(lessonName('ml-3-3')).toBe('3.3 Gradient descent');
    expect(courseTotals()).toMatchObject({ lessons: 92, chapters: 20 });
  });

  it('chapter and lesson titles are exactly the syllabus\'s', () => {
    expect(CHAPTERS.map((c) => [c.title, c.lessons.map((l) => l.title)])).toEqual(TITLES);
  });

  it('every video file name is "<number> <title>" of its slot, in course order (Upload many matches them)', () => {
    const slots = [...ORDER.startHere, ...lessonsInOrder()].map((x) => `${x.display} ${x.title}`);
    expect(VIDEOS).toHaveLength(96);
    expect(slots).toEqual(VIDEOS);
    expect(VIDEOS).toContain('3.3 Gradient descent');
  });

  it('course.json lists the same chapters and lessons as order.json, and the certificate needs the exam', () => {
    expect(COURSE.chapters.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])])).toEqual(CHAPTERS.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])]));
    expect(COURSE.certificate).toEqual({ title: 'Machine learning, step by step', needs: 'the course exam' });
  });

  it('every file belongs to a lesson in order.json, and all 92 lessons are finished, each with its three files', () => {
    for (const id of [...Object.keys(COURSE_FILES), ...Object.keys(STEPS), ...Object.keys(EXTRAS)]) expect(lessonEntry(id), id).not.toBeNull();
    const all = CHAPTERS.flatMap((c) => c.lessons.map((l) => l.id));
    expect(all.length).toBe(92);
    expect([...FINISHED].sort()).toEqual([...all].sort()); // file order puts ml-10-1 before ml-2-1
    for (const id of all) expect([!!STEPS[id], !!EXTRAS[id]], id).toEqual([true, true]);
  });

  it('every chapter has its quiz', () => {
    expect(COURSE.chapters.map((c) => c.quiz)).toEqual(CHAPTERS.map((c, k) => `ml-q${k + 1}`));
  });

  it('Start here has its four pages, with the same titles as order.json', () => {
    expect(Object.keys(START).sort()).toEqual(['ml-start-india', 'ml-start-learns', 'ml-start-tools', 'ml-start-what']);
    for (const s of ORDER.startHere) expect([START[s.id].id, START[s.id].title, START[s.id].kind]).toEqual([s.id, s.title, s.kind]);
  });
});

describe('the six course datasets', () => {
  it('flat prices, loan defaults, telecom churn, shop customers, spam SMS and monthly shop sales, each a CSV with its columns', () => {
    expect(DATASETS.datasets.map((d) => [d.id, d.file])).toEqual([['flats', 'flats.csv'], ['loans', 'loans.csv'], ['churn', 'churn.csv'], ['customers', 'customers.csv'], ['sms', 'sms.csv'], ['sales', 'sales.csv']]);
    expect(DATASET_COLUMNS['flats.csv']).toEqual(['area_sqft', 'bedrooms', 'age_years', 'locality', 'price_lakh']);
    expect(DATASET_COLUMNS['sales.csv']).toEqual(['month', 'sales_lakh', 'festival']);
    for (const d of DATASETS.datasets) {
      expect(d.sample.split('\n')[0], d.id).toBe(d.columns.map((c) => c.name).join(','));
      expect(d.sample.trim().split('\n').length, d.id).toBeGreaterThanOrEqual(21);
      if (d.target) expect(d.columns.map((c) => c.name), d.id).toContain(d.target);
    }
    expect(JSON.stringify(DATASETS)).not.toMatch(/https?:|www\.|\.com\b/i);
  });
});

describe('the checker runs against this course\'s order and its own rules', () => {
  it('a lesson id of another course is refused', () => {
    expect(courseFileProblems({ lesson: 'da-3-1' }, 'da-3-1')).toEqual(['da-3-1: not in order.json']);
    expect(stepsProblems({ id: 'ml-3-3', course: 'da' }, 'ml-3-3').join('\n')).toContain('course: ml');
  });
  it('refuses a problem without pandas, with a file that is not a course dataset, decimals without a tolerance, or a shuffle without random_state', () => {
    const csv = (rows) => ({ 'flats.csv': `area_sqft,price_lakh\n${rows}` });
    const t = (out, rows = '700,40\n') => ({ in: '', out, files: csv(rows) });
    const good = { id: 'q', packages: ['numpy', 'pandas', 'scikit-learn'], tolerance: 0.01, files: csv('700,40\n'), tests: [t('1.50'), t('2.25', '900,52\n')], solution: { python: 'import pandas as pd\nfrom sklearn.linear_model import SGDRegressor\nm = SGDRegressor(random_state=0)\n' } };
    expect(mlProblems(good)).toEqual([]);
    expect(mlProblems({ ...good, packages: ['numpy'] }).join()).toContain('packages');
    expect(mlProblems({ ...good, tests: [t('1.50'), { in: '', out: '2', files: { 'marks.csv': 'a\n1\n' } }] }).join()).toContain('not a course dataset');
    expect(mlProblems({ ...good, tests: [t('1.50'), { in: '', out: '2', files: { 'flats.csv': 'rent\n1\n' } }] }).join()).toContain('columns');
    expect(mlProblems({ ...good, tolerance: undefined }).join()).toContain('tolerance');
    expect(mlProblems({ ...good, solution: { python: 'import pandas as pd\nm = SGDRegressor()\n' } }).join()).toContain('random_state');
    expect(mlProblems({ ...good, tests: [t('1.50'), t('nan', '900,52\n')] }).join()).toContain('nan');
  });
});

describe.each(FINISHED)('finished lesson %s', (id) => {
  it('its course file: the intro card, 10 Python problems and 1 assignment', () => {
    expect(courseFileProblems(COURSE_FILES[id], id)).toEqual([]);
  });
  it('4 Easy, 4 Medium, 2 Hard, then the assignment (Medium or Hard)', () => {
    const qs = COURSE_FILES[id].questions;
    expect(qs.map((q) => q.level)).toEqual(['Easy', 'Easy', 'Easy', 'Easy', 'Medium', 'Medium', 'Medium', 'Medium', 'Hard', 'Hard', qs[10].level]);
    expect(['Medium', 'Hard']).toContain(qs[10].level);
  });
  it('its step-through: 4 to 7 steps, one guess, one common mistake, the new words', () => {
    expect(STEPS[id], `${id}: content/courses/ml/lessons/${id}.json`).toBeTruthy();
    expect(stepsProblems(STEPS[id], id)).toEqual([]);
    expect(wordsProblems(STEPS[id].words)).toEqual([]);
  });
  it('its extras: a cheat sheet and 5 MCQs', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
  });
  it('the frames are what scripts/ml-steps.mjs writes', () => {
    expect(STEPS[id]).toEqual(fillSteps(STEPS[id]));
  });
  it('no emojis anywhere', () => {
    const all = JSON.stringify([COURSE_FILES[id], STEPS[id], EXTRAS[id]]);
    expect(all).not.toMatch(/\p{Extended_Pictographic}/u);
  });
});
